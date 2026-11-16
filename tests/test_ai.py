"""corewishlib.ai: tool schemas, the agent loop, and the provider adapters (no network)."""

import enum
from types import SimpleNamespace
from typing import List, Optional

import pytest

from corewishlib.ai import (
    Agent,
    AnthropicChatModel,
    ChatResponse,
    Message,
    OpenAIChatModel,
    ScriptedChatModel,
    ToolCall,
    ToolError,
    ToolRegistry,
    tool,
)


class Unit(enum.Enum):
    CELSIUS = "celsius"
    FAHRENHEIT = "fahrenheit"


@tool
async def get_weather(city: str, unit: Unit = Unit.CELSIUS, days: Optional[int] = None) -> dict:
    """Get the weather forecast for a city.

    Args:
        city: City name, e.g. "Paris".
        unit: Temperature unit.
    """
    return {"city": city, "unit": unit.value, "days": days}


@tool
def whoami(context: dict) -> str:
    """Return the id of the current user."""
    return context["user_id"]


@tool(name="explode", timeout=5)
def failing_tool(reason: str) -> str:
    """Always fails (used to test error reporting)."""
    raise ToolError(f"cannot do that: {reason}")


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

def test_tool_schema_from_signature_and_docstring():
    schema = get_weather.parameters
    assert get_weather.description == "Get the weather forecast for a city."
    assert schema["required"] == ["city"]
    assert schema["additionalProperties"] is False
    assert schema["properties"]["city"] == {"type": "string", "description": 'City name, e.g. "Paris".'}
    assert schema["properties"]["unit"]["enum"] == ["celsius", "fahrenheit"]
    assert schema["properties"]["days"] == {"type": "integer"}


def test_context_parameter_is_hidden_from_the_model():
    assert whoami.parameters["properties"] == {}
    assert whoami.accepts_context


def test_provider_formats():
    anthropic_def = get_weather.to_anthropic(strict=True)
    assert anthropic_def["name"] == "get_weather" and anthropic_def["strict"] is True
    assert anthropic_def["input_schema"] is get_weather.parameters
    openai_def = get_weather.to_openai()
    assert openai_def["type"] == "function"
    assert openai_def["function"]["parameters"] is get_weather.parameters


def test_tool_requires_description():
    def undocumented(x: int) -> int:
        return x

    with pytest.raises(ValueError):
        tool(undocumented)


async def test_registry_execute_coerces_and_reports_errors():
    registry = ToolRegistry([get_weather, whoami, failing_tool])

    ok = await registry.execute("get_weather", {"city": "Paris", "unit": "fahrenheit"})
    assert not ok.is_error and '"unit": "fahrenheit"' in ok.content

    # The model cannot override the trusted context.
    who = await registry.execute("whoami", {"context": {"user_id": "attacker"}}, context={"user_id": "u1"})
    assert who.content == "u1"

    assert (await registry.execute("explode", {"reason": "nope"})).content == "cannot do that: nope"
    assert (await registry.execute("get_weather", {})).is_error            # missing required argument
    assert (await registry.execute("get_weather", {"city": "x", "unit": "kelvin"})).is_error
    assert "Unknown tool" in (await registry.execute("missing", {})).content


def test_registry_rejects_duplicate_names():
    with pytest.raises(ValueError):
        ToolRegistry([get_weather, get_weather])


# ---------------------------------------------------------------------------
# Agent loop
# ---------------------------------------------------------------------------

async def test_agent_runs_tools_then_answers():
    model = ScriptedChatModel([
        [ToolCall("1", "get_weather", {"city": "Paris"}), ToolCall("2", "whoami", {})],
        "Sunny in Paris.",
    ])
    agent = Agent(model, tools=[get_weather, whoami], system_prompt="be brief")

    result = await agent.run("Weather?", context={"user_id": "u1"})

    assert result.completed and result.output == "Sunny in Paris."
    assert result.iterations == 2
    assert [e.name for e in result.tool_executions] == ["get_weather", "whoami"]
    assert result.tool_executions[1].result == "u1"
    # Both tool results were sent back to the model, linked by id.
    tool_messages = [m for m in model.calls[1] if m.role == "tool"]
    assert [m.tool_call_id for m in tool_messages] == ["1", "2"]


async def test_agent_continues_a_conversation():
    model = ScriptedChatModel(["first", "second"])
    agent = Agent(model)
    first = await agent.run("hello")
    second = await agent.run("again", messages=first.messages)
    assert [m.role for m in model.calls[1]] == ["user", "assistant", "user"]
    assert second.output == "second"


async def test_agent_stops_at_max_iterations():
    model = ScriptedChatModel([ToolCall(str(i), "whoami", {}) for i in range(5)])
    result = await Agent(model, tools=[whoami], max_iterations=3).run("loop", context={"user_id": "u"})
    assert result.stop_reason == "max_iterations" and result.iterations == 3


async def test_agent_does_not_run_tools_of_a_refused_turn():
    refused = ChatResponse(Message.assistant(tool_calls=[ToolCall("1", "whoami", {})]), "refusal")
    result = await Agent(ScriptedChatModel([refused]), tools=[whoami]).run("x")
    assert result.stop_reason == "refusal" and result.tool_executions == []


async def test_agent_reports_unparseable_arguments_to_the_model():
    model = ScriptedChatModel([ToolCall("1", "whoami", {}, error="Tool arguments were not valid JSON"), "done"])
    result = await Agent(model, tools=[whoami]).run("x")
    assert result.tool_executions[0].is_error


# ---------------------------------------------------------------------------
# Anthropic adapter (fake client — verifies the request/response mapping)
# ---------------------------------------------------------------------------

class _FakeAnthropicMessages:
    def __init__(self, responses):
        self.responses = list(responses)
        self.requests: List[dict] = []

    async def create(self, **params):
        self.requests.append(params)
        return self.responses.pop(0)


def _anthropic_response(blocks, stop_reason):
    return SimpleNamespace(
        content=blocks, stop_reason=stop_reason,
        usage=SimpleNamespace(input_tokens=10, output_tokens=5),
    )


async def test_anthropic_adapter_round_trip():
    pytest.importorskip("anthropic")
    thinking = SimpleNamespace(type="thinking", thinking="", signature="sig")
    tool_use = SimpleNamespace(type="tool_use", id="tu_1", name="get_weather", input={"city": "Paris"})
    messages_api = _FakeAnthropicMessages([
        _anthropic_response([thinking, tool_use], "tool_use"),
        _anthropic_response([SimpleNamespace(type="text", text="Sunny.")], "end_turn"),
    ])
    client = SimpleNamespace(messages=messages_api)
    model = AnthropicChatModel(client=client, effort="high")
    assert model.refusal_fallback is False  # not a first-party AsyncAnthropic client

    result = await Agent(model, tools=[get_weather], system_prompt="sys").run("Weather in Paris?")

    assert result.output == "Sunny." and result.usage.total_tokens == 30
    first, second = messages_api.requests
    assert first["model"] == "claude-opus-5-5" and first["system"] == "sys"
    assert first["output_config"] == {"effort": "high"}
    assert first["tools"][0]["name"] == "get_weather"
    # The assistant turn is replayed with its native blocks (thinking included)...
    assert second["messages"][1] == {"role": "assistant", "content": [thinking, tool_use]}
    # ...followed by ONE user message carrying the tool result.
    tool_result = second["messages"][2]["content"][0]
    assert tool_result["type"] == "tool_result" and tool_result["tool_use_id"] == "tu_1"


async def test_anthropic_adapter_uses_server_side_fallback_on_first_party_client():
    anthropic = pytest.importorskip("anthropic")
    client = anthropic.AsyncAnthropic(api_key="test-key")
    model = AnthropicChatModel(client=client)
    assert model.refusal_fallback is True

    beta = _FakeAnthropicMessages([_anthropic_response([SimpleNamespace(type="text", text="hi")], "end_turn")])
    model.client = SimpleNamespace(beta=SimpleNamespace(messages=beta))
    response = await model.complete([Message.user("hello")])

    assert response.message.content == "hi"
    assert beta.requests[0]["fallbacks"] == "default"
    assert beta.requests[0]["betas"] == ["server-side-fallback-2026-07-01"]


# ---------------------------------------------------------------------------
# OpenAI-compatible adapter (fake client)
# ---------------------------------------------------------------------------

class _FakeOpenAIMessage(SimpleNamespace):
    def model_dump(self, exclude_none=True):
        data = {"role": "assistant", "content": self.content}
        if self.tool_calls:
            data["tool_calls"] = [
                {"id": c.id, "type": "function", "function": {"name": c.function.name, "arguments": c.function.arguments}}
                for c in self.tool_calls
            ]
        return data


def _openai_response(content=None, tool_calls=None, finish_reason="stop"):
    message = _FakeOpenAIMessage(content=content, tool_calls=tool_calls)
    return SimpleNamespace(
        choices=[SimpleNamespace(message=message, finish_reason=finish_reason)],
        usage=SimpleNamespace(prompt_tokens=7, completion_tokens=3),
    )


async def test_openai_adapter_round_trip():
    call = SimpleNamespace(id="c1", function=SimpleNamespace(name="get_weather", arguments='{"city": "Paris"}'))
    completions = _FakeAnthropicMessages([
        _openai_response(tool_calls=[call], finish_reason="tool_calls"),
        _openai_response(content="Sunny."),
    ])
    client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    model = OpenAIChatModel("some-model", client=client, temperature=0)

    result = await Agent(model, tools=[get_weather], system_prompt="sys").run("Weather in Paris?")

    assert result.output == "Sunny." and result.usage.total_tokens == 20
    first, second = completions.requests
    assert first["messages"][0] == {"role": "system", "content": "sys"}
    assert first["tools"][0]["function"]["name"] == "get_weather" and first["temperature"] == 0
    assert second["messages"][2]["tool_calls"][0]["id"] == "c1"
    assert second["messages"][3]["role"] == "tool" and second["messages"][3]["tool_call_id"] == "c1"


async def test_openai_adapter_flags_invalid_json_arguments():
    call = SimpleNamespace(id="c1", function=SimpleNamespace(name="get_weather", arguments="{not json"))
    completions = _FakeAnthropicMessages([_openai_response(tool_calls=[call], finish_reason="tool_calls")])
    model = OpenAIChatModel("m", client=SimpleNamespace(chat=SimpleNamespace(completions=completions)))
    response = await model.complete([Message.user("x")], tools=[get_weather])
    assert response.message.tool_calls[0].error


# ---------------------------------------------------------------------------
# LangGraph integration
# ---------------------------------------------------------------------------

async def test_langgraph_agent_calls_corewishlib_tools():
    pytest.importorskip("langgraph")
    from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
    from langchain_core.messages import AIMessage

    from corewishlib.ai import create_langgraph_agent, run_langgraph_agent

    class FakeToolModel(GenericFakeChatModel):
        def bind_tools(self, tools, **kwargs):
            return self

    model = FakeToolModel(messages=iter([
        AIMessage(content="", tool_calls=[{"name": "whoami", "args": {}, "id": "call_1"}]),
        AIMessage(content="You are u1."),
    ]))
    graph = create_langgraph_agent(model, tools=[whoami], system_prompt="sys", context={"user_id": "u1"})

    assert await run_langgraph_agent(graph, "who am I?") == "You are u1."
