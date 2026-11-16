"""
LangGraph integration — build a graph-based agent from corewishlib tools.

Use this instead of ``corewishlib.ai.Agent`` when you need what a graph gives
you: persistence/checkpointing per conversation thread, human-in-the-loop
interrupts, streaming of intermediate steps, or extra nodes around the agent.

    from langchain_anthropic import ChatAnthropic          # any LangChain chat model
    from langgraph.checkpoint.memory import MemorySaver
    from corewishlib.ai import create_langgraph_agent, run_langgraph_agent, tool

    @tool
    async def get_order_status(order_id: str) -> dict:
        '''Look up the current status of an order by its id.'''
        ...

    graph = create_langgraph_agent(
        ChatAnthropic(model="claude-opus-5-5"),
        tools=[get_order_status],
        system_prompt="You are a support assistant.",
        checkpointer=MemorySaver(),                        # remembers each thread
    )
    answer = await run_langgraph_agent(graph, "Where is ORD-1042?", thread_id="user-42")

The returned object is a normal compiled LangGraph graph: ``ainvoke``,
``astream``, ``get_state`` etc. all work, and it can be embedded as a node in
a larger graph.

Requires: ``pip install corewishlib[langgraph]`` plus the LangChain package of
your model provider (``langchain-anthropic``, ``langchain-openai``, ...).
"""

from __future__ import annotations

from typing import Any, Callable, Iterable, List, Optional, Union

from corewishlib.ai.tools import Tool, ToolRegistry, serialize_result


def _require_langgraph() -> None:
    try:
        import langchain_core  # noqa: F401
        import langgraph  # noqa: F401
    except ImportError as exc:
        raise ImportError(
            "LangGraph support is not installed. Install with: pip install corewishlib[langgraph]"
        ) from exc


def to_langchain_tools(
    tools: Union[ToolRegistry, Iterable[Union[Tool, Callable[..., Any]]]],
    context: Any = None,
) -> List[Any]:
    """Convert corewishlib tools to LangChain ``StructuredTool`` objects.

    The JSON Schema built by ``@tool`` is reused as-is, and ``context`` is
    injected into tools that declare a ``context`` parameter — exactly as
    ``Agent.run(context=...)`` does.
    """
    _require_langgraph()
    from langchain_core.tools import StructuredTool

    registry = tools if isinstance(tools, ToolRegistry) else ToolRegistry(tools)

    def convert(registered: Tool) -> Any:
        async def call(**arguments: Any) -> str:
            # Raising is fine here: LangGraph's ToolNode turns the exception
            # into an error message for the model.
            return serialize_result(await registered.run(arguments, context=context))

        return StructuredTool.from_function(
            coroutine=call,
            name=registered.name,
            description=registered.description,
            args_schema=registered.parameters,
            infer_schema=False,
        )

    return [convert(registered) for registered in registry.list()]


def create_langgraph_agent(
    model: Any,
    tools: Union[ToolRegistry, Iterable[Union[Tool, Callable[..., Any]]]] = (),
    system_prompt: Optional[str] = None,
    checkpointer: Any = None,
    context: Any = None,
) -> Any:
    """
    Build a ReAct-style tool-calling agent as a compiled LangGraph graph::

        START -> agent -> (tool calls?) -> tools -> agent -> ... -> END

    Args:
        model: A LangChain chat model instance (anything with ``bind_tools``).
        tools: corewishlib ``@tool`` functions or a ``ToolRegistry``.
        system_prompt: Instructions prepended to every model call.
        checkpointer: LangGraph checkpointer (e.g. ``MemorySaver()`` or a
            Postgres/Redis saver) to persist conversations per ``thread_id``.
        context: Trusted data injected into tools that take ``context``.
    """
    _require_langgraph()
    from langchain_core.messages import SystemMessage
    from langgraph.graph import START, MessagesState, StateGraph
    from langgraph.prebuilt import ToolNode, tools_condition

    langchain_tools = to_langchain_tools(tools, context=context)
    bound_model = model.bind_tools(langchain_tools) if langchain_tools else model

    async def call_model(state: MessagesState) -> dict:
        messages = list(state["messages"])
        if system_prompt:
            messages = [SystemMessage(content=system_prompt)] + messages
        return {"messages": [await bound_model.ainvoke(messages)]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", call_model)
    graph.add_edge(START, "agent")
    if langchain_tools:
        graph.add_node("tools", ToolNode(langchain_tools))
        # tools_condition routes to "tools" when the last message has tool calls, else to END.
        graph.add_conditional_edges("agent", tools_condition)
        graph.add_edge("tools", "agent")
    return graph.compile(checkpointer=checkpointer)


async def run_langgraph_agent(
    graph: Any,
    prompt: str,
    thread_id: Optional[str] = None,
    recursion_limit: int = 25,
) -> str:
    """
    Send one user message through the graph and return the final answer text.

    Args:
        graph: A graph from ``create_langgraph_agent``.
        prompt: The user message.
        thread_id: Conversation id — required when the graph has a checkpointer;
            the same id continues the same conversation.
        recursion_limit: Max graph steps (bounds runaway tool loops).
    """
    config: dict = {"recursion_limit": recursion_limit}
    if thread_id is not None:
        config["configurable"] = {"thread_id": thread_id}
    state = await graph.ainvoke({"messages": [("user", prompt)]}, config=config)
    content = state["messages"][-1].content
    if isinstance(content, str):
        return content
    # Some providers return a list of content blocks; keep only the text.
    return "".join(
        block.get("text", "") if isinstance(block, dict) else str(block)
        for block in content
        if not isinstance(block, dict) or block.get("type") == "text"
    )
