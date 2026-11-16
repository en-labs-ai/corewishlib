"""
Agent — a small, provider-neutral tool-calling loop.

The model decides which tools to call; the Agent executes them, feeds the
results back and repeats until the model answers in plain text:

    from corewishlib.ai import Agent, AnthropicChatModel, tool

    @tool
    async def get_order_status(order_id: str) -> dict:
        '''Look up the current status of an order by its id.'''
        return {"order_id": order_id, "status": "shipped"}

    agent = Agent(
        model=AnthropicChatModel(),            # or OpenAIChatModel(...), or your own ChatModel
        tools=[get_order_status],
        system_prompt="You are a support assistant for an online shop.",
    )
    result = await agent.run("Where is order ORD-1042?")
    print(result.output)

An Agent holds no conversation state, so one instance can serve concurrent
requests. For multi-turn chat, pass the previous ``result.messages`` back in:

    first = await agent.run("Where is order ORD-1042?")
    second = await agent.run("And when will it arrive?", messages=first.messages)

For graph-shaped workflows (branching, human-in-the-loop, persistence) use
``corewishlib.ai.create_langgraph_agent`` instead — it runs the same tools.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, List, Optional, Sequence, Union

from loguru import logger

from corewishlib.ai.tools import Tool, ToolRegistry
from corewishlib.ai.types import MAX_TOKENS, PAUSE_TURN, REFUSAL, ChatModel, Message, ToolCall, Usage
from corewishlib.tracing.setup import get_tracer

MAX_ITERATIONS = "max_iterations"


@dataclass
class ToolExecution:
    """Audit record of one tool call made during a run."""

    name: str
    arguments: dict
    result: str
    is_error: bool = False


@dataclass
class AgentResult:
    """Outcome of ``Agent.run()``.

    Attributes:
        output: The model's final text answer (may be empty — check ``stop_reason``).
        stop_reason: ``"end_turn"`` on success. Otherwise ``"max_tokens"`` (answer
            cut off), ``"refusal"`` (provider declined) or ``"max_iterations"``
            (the tool loop did not converge).
        messages: Full conversation including this run — pass it back to
            ``run(messages=...)`` to continue the chat.
        tool_executions: Every tool call made, in order (for auditing/debugging).
        usage: Tokens consumed across all model calls of this run.
        iterations: Number of model calls made.
    """

    output: str
    stop_reason: str
    messages: List[Message] = field(default_factory=list)
    tool_executions: List[ToolExecution] = field(default_factory=list)
    usage: Usage = field(default_factory=Usage)
    iterations: int = 0

    @property
    def completed(self) -> bool:
        """True when the model finished its answer normally."""
        return self.stop_reason == "end_turn"


class Agent:
    """
    Runs a tool-calling loop against any ``ChatModel``.

    Args:
        model: A ``ChatModel`` adapter (``AnthropicChatModel``, ``OpenAIChatModel``,
            ``ScriptedChatModel`` for tests, or your own).
        tools: ``@tool`` functions (plain functions are wrapped automatically)
            or a ready ``ToolRegistry``.
        system_prompt: Instructions that frame every run.
        max_iterations: Upper bound on model calls per run — a safety net
            against a model that keeps calling tools forever (and its cost).
        name: Label used in logs and trace spans.
    """

    def __init__(
        self,
        model: ChatModel,
        tools: Union[ToolRegistry, Iterable[Union[Tool, Callable[..., Any]]]] = (),
        system_prompt: Optional[str] = None,
        max_iterations: int = 10,
        name: str = "agent",
    ) -> None:
        if max_iterations < 1:
            raise ValueError("max_iterations must be >= 1")
        self.model = model
        self.tools = tools if isinstance(tools, ToolRegistry) else ToolRegistry(tools)
        self.system_prompt = system_prompt
        self.max_iterations = max_iterations
        self.name = name

    async def run(
        self,
        prompt: Optional[str] = None,
        *,
        messages: Optional[Sequence[Message]] = None,
        context: Any = None,
    ) -> AgentResult:
        """
        Answer *prompt*, calling tools as needed.

        Args:
            prompt: The new user message.
            messages: Earlier conversation (``AgentResult.messages``) to continue.
            context: Trusted per-request data handed to tools that declare a
                ``context`` parameter (current user, tenant, db session...).
                It is never sent to the model.
        """
        history: List[Message] = list(messages or [])
        if prompt is not None:
            history.append(Message.user(prompt))
        if not history:
            raise ValueError("Agent.run() needs a prompt or existing messages")

        result = AgentResult(output="", stop_reason=MAX_ITERATIONS, messages=history)
        with get_tracer().start_as_current_span(f"agent.run {self.name}"):
            while result.iterations < self.max_iterations:
                result.iterations += 1
                response = await self.model.complete(history, tools=self.tools.list(), system=self.system_prompt)
                history.append(response.message)
                result.usage.add(response.usage)
                result.output = response.message.content

                if response.stop_reason == PAUSE_TURN:
                    continue  # provider paused a long turn: send it back to resume
                if response.stop_reason in (REFUSAL, MAX_TOKENS) or not response.message.tool_calls:
                    # Tool calls from a refused or truncated turn are never executed:
                    # their arguments may be incomplete.
                    result.stop_reason = response.stop_reason
                    break

                # Run all requested tools concurrently; results go back in one batch.
                outcomes = await asyncio.gather(
                    *(self._execute(call, context) for call in response.message.tool_calls)
                )
                for call, outcome in zip(response.message.tool_calls, outcomes):
                    history.append(Message.tool(call.id, outcome.content, is_error=outcome.is_error))
                    result.tool_executions.append(
                        ToolExecution(call.name, call.arguments, outcome.content, outcome.is_error)
                    )
            else:
                logger.warning(f"Agent '{self.name}' stopped after {self.max_iterations} iterations without a final answer")

        logger.debug(
            f"Agent '{self.name}' finished: stop_reason={result.stop_reason}, iterations={result.iterations}, "
            f"tools={len(result.tool_executions)}, tokens={result.usage.total_tokens}"
        )
        return result

    async def _execute(self, call: ToolCall, context: Any):
        """Execute one tool call; failures come back as error results for the model."""
        if call.error:
            from corewishlib.ai.tools import ToolOutcome

            return ToolOutcome(call.error, True)
        with get_tracer().start_as_current_span(f"agent.tool {call.name}"):
            outcome = await self.tools.execute(call.name, call.arguments, context=context)
        logger.debug(f"Agent '{self.name}' tool {call.name} -> {'error' if outcome.is_error else 'ok'}")
        return outcome
