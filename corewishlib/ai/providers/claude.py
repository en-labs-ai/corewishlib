"""
Claude adapter — implements ``ChatModel`` with the official ``anthropic`` SDK.

    from corewishlib.ai import AnthropicChatModel

    model = AnthropicChatModel()                              # claude-opus-5-5
    model = AnthropicChatModel(effort="high", max_tokens=32000)

Credentials are resolved by the SDK (``ANTHROPIC_API_KEY`` and friends); pass
``api_key=`` or a ready ``client=`` only when you need to inject one.

Notes on the request this adapter sends:
  - Thinking is left at the model's default (adaptive on current models).
    Tune depth/cost with ``effort`` ("low" | "medium" | "high" | "xhigh" | "max").
  - On models that support it, a request declined by a safety classifier is
    automatically retried on Anthropic's recommended fallback model
    (``refusal_fallback``). A turn that is still declined comes back with
    ``stop_reason == "refusal"``.
  - The SDK already retries rate limits, 5xx and connection errors; other
    failures surface as its typed exceptions (``anthropic.BadRequestError`` ...).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

from corewishlib.ai.tools import Tool
from corewishlib.ai.types import END_TURN, ChatResponse, Message, ToolCall, Usage

PROVIDER = "anthropic"
DEFAULT_MODEL = "claude-opus-5-5"

# Server-side refusal fallback ("default" routing) and the models that accept it.
_FALLBACK_BETA = "server-side-fallback-2026-07-01"
_FALLBACK_MODELS = {"claude-fable-5-1", "claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5"}


class AnthropicChatModel:
    """
    Args:
        model: Claude model id.
        client: An ``anthropic.AsyncAnthropic`` (or platform) client to reuse.
        api_key: Explicit API key; omit to use the SDK's credential resolution.
        max_tokens: Output cap per model call.
        effort: Thinking depth / token spend; ``None`` keeps the model default.
        refusal_fallback: Retry classifier-declined requests on a fallback model.
            ``None`` (default) enables it when the model and client support it
            (first-party Claude API client); set False to opt out.
        strict_tools: Send tools with ``strict: true`` so tool arguments are
            guaranteed to match their schema.
        **request_params: Extra ``messages.create`` parameters, e.g.
            ``thinking={"type": "adaptive", "display": "summarized"}``.
    """

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        *,
        client: Any = None,
        api_key: Optional[str] = None,
        max_tokens: int = 16000,
        effort: Optional[str] = None,
        refusal_fallback: Optional[bool] = None,
        strict_tools: bool = False,
        **request_params: Any,
    ) -> None:
        try:
            import anthropic
        except ImportError as exc:
            raise ImportError("anthropic is not installed. Install with: pip install corewishlib[ai]") from exc

        self.model = model
        self.max_tokens = max_tokens
        self.effort = effort
        self.strict_tools = strict_tools
        self.request_params = request_params
        if client is None:
            client = anthropic.AsyncAnthropic(api_key=api_key) if api_key else anthropic.AsyncAnthropic()
        self.client = client
        if refusal_fallback is None:
            # Server-side fallback exists on the first-party API only, not on
            # Bedrock / Vertex / Foundry clients.
            refusal_fallback = model in _FALLBACK_MODELS and type(client).__name__ == "AsyncAnthropic"
        self.refusal_fallback = refusal_fallback

    async def complete(
        self,
        messages: Sequence[Message],
        tools: Sequence[Tool] = (),
        system: Optional[str] = None,
    ) -> ChatResponse:
        params: Dict[str, Any] = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "messages": _to_anthropic_messages(messages),
        }
        if system:
            params["system"] = system
        if tools:
            params["tools"] = [t.to_anthropic(strict=self.strict_tools) for t in tools]
        if self.effort:
            params["output_config"] = {"effort": self.effort}
        params.update(self.request_params)

        if self.refusal_fallback:
            response = await self.client.beta.messages.create(
                betas=[_FALLBACK_BETA], fallbacks="default", **params,
            )
        else:
            response = await self.client.messages.create(**params)

        text_parts: List[str] = []
        tool_calls: List[ToolCall] = []
        for block in response.content:
            if block.type == "text":
                text_parts.append(block.text)
            elif block.type == "tool_use":
                tool_calls.append(ToolCall(id=block.id, name=block.name, arguments=dict(block.input or {})))

        message = Message.assistant("".join(text_parts), tool_calls)
        # Keep the native blocks: thinking / fallback blocks must be sent back
        # unchanged on the next request of the same tool loop.
        message.provider_data[PROVIDER] = response.content
        stop_reason = END_TURN if response.stop_reason == "stop_sequence" else (response.stop_reason or END_TURN)
        usage = Usage(
            input_tokens=getattr(response.usage, "input_tokens", 0) or 0,
            output_tokens=getattr(response.usage, "output_tokens", 0) or 0,
        )
        return ChatResponse(message, stop_reason, usage)


def _to_anthropic_messages(messages: Sequence[Message]) -> List[Dict[str, Any]]:
    """Neutral messages -> Messages API format.

    All tool results that answer one assistant turn are merged into a single
    user message, as the API requires.
    """
    converted: List[Dict[str, Any]] = []
    for message in messages:
        if message.role == "tool":
            block: Dict[str, Any] = {
                "type": "tool_result", "tool_use_id": message.tool_call_id, "content": message.content,
            }
            if message.is_error:
                block["is_error"] = True
            last = converted[-1] if converted else None
            if last and last["role"] == "user" and isinstance(last["content"], list) \
                    and last["content"] and last["content"][0].get("type") == "tool_result":
                last["content"].append(block)
            else:
                converted.append({"role": "user", "content": [block]})
        elif message.role == "assistant":
            native = message.provider_data.get(PROVIDER)
            if native is not None:
                converted.append({"role": "assistant", "content": native})
                continue
            blocks: List[Dict[str, Any]] = []
            if message.content:
                blocks.append({"type": "text", "text": message.content})
            for call in message.tool_calls:
                blocks.append({"type": "tool_use", "id": call.id, "name": call.name, "input": call.arguments})
            if blocks:  # an empty assistant turn is not a valid message
                converted.append({"role": "assistant", "content": blocks})
        else:
            converted.append({"role": "user", "content": message.content})
    return converted
