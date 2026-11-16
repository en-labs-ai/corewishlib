"""
OpenAI-compatible adapter — implements ``ChatModel`` with the ``openai`` SDK's
Chat Completions API.

Because that API is the de-facto standard, the same adapter talks to any
compatible server — a self-hosted vLLM / Ollama / LiteLLM gateway included —
by pointing ``base_url`` at it:

    from corewishlib.ai import OpenAIChatModel

    model = OpenAIChatModel("<model-name>")                                   # api.openai.com
    model = OpenAIChatModel("<served-model>", base_url="http://vllm:8000/v1",   # on-prem
                            api_key="not-needed")

The model name is always explicit: pick the one your account or server serves.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Sequence

from corewishlib.ai.tools import Tool
from corewishlib.ai.types import END_TURN, MAX_TOKENS, REFUSAL, TOOL_USE, ChatResponse, Message, ToolCall, Usage

PROVIDER = "openai"

_STOP_REASONS = {"stop": END_TURN, "tool_calls": TOOL_USE, "length": MAX_TOKENS, "content_filter": REFUSAL}


class OpenAIChatModel:
    """
    Args:
        model: Model name served by the endpoint.
        client: An ``openai.AsyncOpenAI`` client to reuse.
        api_key: Explicit API key; omit to use ``OPENAI_API_KEY``.
        base_url: Endpoint of an OpenAI-compatible server.
        **request_params: Extra ``chat.completions.create`` parameters
            (``temperature``, ``max_completion_tokens``, ...).
    """

    def __init__(
        self,
        model: str,
        *,
        client: Any = None,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        **request_params: Any,
    ) -> None:
        if client is None:
            try:
                import openai
            except ImportError as exc:
                raise ImportError("openai is not installed. Install with: pip install corewishlib[ai-openai]") from exc
            client_kwargs: Dict[str, Any] = {}
            if api_key:
                client_kwargs["api_key"] = api_key
            if base_url:
                client_kwargs["base_url"] = base_url
            client = openai.AsyncOpenAI(**client_kwargs)
        self.model = model
        self.client = client
        self.request_params = request_params

    async def complete(
        self,
        messages: Sequence[Message],
        tools: Sequence[Tool] = (),
        system: Optional[str] = None,
    ) -> ChatResponse:
        params: Dict[str, Any] = {"model": self.model, "messages": _to_openai_messages(messages, system)}
        if tools:
            params["tools"] = [t.to_openai() for t in tools]
        params.update(self.request_params)

        response = await self.client.chat.completions.create(**params)
        choice = response.choices[0]
        reply = choice.message

        tool_calls: List[ToolCall] = []
        for call in reply.tool_calls or []:
            function = getattr(call, "function", None)
            if function is None:
                continue  # not a function tool call
            try:
                arguments = json.loads(function.arguments or "{}")
                error = None if isinstance(arguments, dict) else "Tool arguments must be a JSON object"
            except json.JSONDecodeError as exc:
                arguments, error = {}, f"Tool arguments were not valid JSON: {exc}"
            tool_calls.append(ToolCall(
                id=call.id, name=function.name,
                arguments=arguments if isinstance(arguments, dict) else {}, error=error,
            ))

        message = Message.assistant(reply.content or "", tool_calls)
        # Replay the provider's own assistant message on the next request.
        message.provider_data[PROVIDER] = reply.model_dump(exclude_none=True)
        stop_reason = TOOL_USE if tool_calls else _STOP_REASONS.get(choice.finish_reason, END_TURN)
        usage = Usage(
            input_tokens=getattr(response.usage, "prompt_tokens", 0) or 0,
            output_tokens=getattr(response.usage, "completion_tokens", 0) or 0,
        )
        return ChatResponse(message, stop_reason, usage)


def _to_openai_messages(messages: Sequence[Message], system: Optional[str]) -> List[Dict[str, Any]]:
    """Neutral messages -> Chat Completions format."""
    converted: List[Dict[str, Any]] = []
    if system:
        converted.append({"role": "system", "content": system})
    for message in messages:
        if message.role == "tool":
            converted.append({"role": "tool", "tool_call_id": message.tool_call_id, "content": message.content})
        elif message.role == "assistant":
            native = message.provider_data.get(PROVIDER)
            if native is not None:
                converted.append(native)
                continue
            entry: Dict[str, Any] = {"role": "assistant", "content": message.content or None}
            if message.tool_calls:
                entry["tool_calls"] = [
                    {
                        "id": call.id, "type": "function",
                        "function": {"name": call.name, "arguments": json.dumps(call.arguments)},
                    }
                    for call in message.tool_calls
                ]
            converted.append(entry)
        else:
            converted.append({"role": "user", "content": message.content})
    return converted
