"""
Provider-neutral chat types shared by every model adapter and the Agent loop.

Application code only ever sees these types, so switching between Claude, an
OpenAI-compatible server, or a scripted test model is a one-line change.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Protocol, Sequence, Union, runtime_checkable

# Normalised stop reasons returned by every ChatModel adapter.
END_TURN = "end_turn"          # the model finished its answer
TOOL_USE = "tool_use"          # the model wants tools executed
MAX_TOKENS = "max_tokens"      # output was cut off by the token limit
REFUSAL = "refusal"            # the provider's safety system declined the request
PAUSE_TURN = "pause_turn"      # provider paused a long turn; re-send to continue


@dataclass
class ToolCall:
    """A request from the model to run one tool."""

    id: str
    name: str
    arguments: Dict[str, Any] = field(default_factory=dict)
    # Set by an adapter when the model produced arguments it could not parse;
    # the Agent then reports the problem back to the model instead of running the tool.
    error: Optional[str] = None


@dataclass
class Message:
    """One conversation turn.

    ``role`` is ``"user"``, ``"assistant"`` or ``"tool"`` (a tool result, linked
    to its request by ``tool_call_id``).

    ``provider_data`` holds the provider's native form of an assistant turn
    (keyed by provider name). Adapters replay it verbatim so provider-specific
    content the neutral fields cannot express — e.g. Claude's thinking blocks —
    survives multi-step tool use. Leave it alone in application code.
    """

    role: str
    content: str = ""
    tool_calls: List[ToolCall] = field(default_factory=list)
    tool_call_id: Optional[str] = None
    is_error: bool = False
    provider_data: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def user(cls, content: str) -> "Message":
        return cls(role="user", content=content)

    @classmethod
    def assistant(cls, content: str = "", tool_calls: Optional[List[ToolCall]] = None) -> "Message":
        return cls(role="assistant", content=content, tool_calls=list(tool_calls or []))

    @classmethod
    def tool(cls, tool_call_id: str, content: str, is_error: bool = False) -> "Message":
        return cls(role="tool", content=content, tool_call_id=tool_call_id, is_error=is_error)


@dataclass
class Usage:
    """Token usage, summed over every model call of a run."""

    input_tokens: int = 0
    output_tokens: int = 0

    def add(self, other: "Usage") -> None:
        self.input_tokens += other.input_tokens
        self.output_tokens += other.output_tokens

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


@dataclass
class ChatResponse:
    """One model reply: the assistant message plus why generation stopped."""

    message: Message
    stop_reason: str = END_TURN
    usage: Usage = field(default_factory=Usage)


@runtime_checkable
class ChatModel(Protocol):
    """The port every LLM adapter implements (dependency-inversion boundary).

    Implement this single method to plug in any provider or a test double.
    ``tools`` are ``corewishlib.ai.Tool`` objects; ``system`` is the system prompt.
    """

    async def complete(
        self,
        messages: Sequence[Message],
        tools: Sequence[Any] = (),
        system: Optional[str] = None,
    ) -> ChatResponse: ...


class ScriptedChatModel:
    """
    Deterministic ChatModel for tests — replies with a fixed script, no network.

    Each script entry is one model turn:
      - ``str``                -> a final text answer
      - ``ToolCall`` / list    -> the model asks for those tools
      - ``ChatResponse``       -> used as-is

    Example::

        model = ScriptedChatModel([
            ToolCall(id="1", name="get_weather", arguments={"city": "Paris"}),
            "It is sunny in Paris.",
        ])
        result = await Agent(model, tools=[get_weather]).run("Weather in Paris?")
        assert result.output == "It is sunny in Paris."
        assert model.calls[1][-1].role == "tool"     # the tool result was sent back
    """

    def __init__(self, script: Sequence[Union[str, ToolCall, List[ToolCall], ChatResponse]]) -> None:
        self._script = list(script)
        self.calls: List[List[Message]] = []  # the messages received on each call

    async def complete(
        self,
        messages: Sequence[Message],
        tools: Sequence[Any] = (),
        system: Optional[str] = None,
    ) -> ChatResponse:
        self.calls.append(list(messages))
        if not self._script:
            raise AssertionError("ScriptedChatModel ran out of scripted replies")
        step = self._script.pop(0)
        if isinstance(step, ChatResponse):
            return step
        if isinstance(step, str):
            return ChatResponse(Message.assistant(step), END_TURN)
        calls = [step] if isinstance(step, ToolCall) else list(step)
        return ChatResponse(Message.assistant(tool_calls=calls), TOOL_USE)
