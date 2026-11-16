"""
Tool calling: turn plain Python functions into tools any LLM can call.

``@tool`` reads the function's signature, type hints and docstring once and
builds a JSON Schema from them. The same ``Tool`` then exports to every
provider format (Anthropic, OpenAI-compatible, LangChain/LangGraph).

    from corewishlib.ai import tool

    @tool
    async def get_order_status(order_id: str, context: dict) -> dict:
        '''Look up the current status of an order.

        Args:
            order_id: The order's public id, e.g. "ORD-1042".
        '''
        return await orders.status(order_id, tenant=context["tenant_id"])

Rules of thumb:
  - The docstring is the model's only documentation — say *when* to use the tool.
  - A parameter named ``context`` is never shown to the model. It is filled
    from ``agent.run(..., context=...)``, which is how you pass trusted
    per-request data (current user, tenant, db session). Never let the model
    choose whose data it reads.
  - Sync functions are supported; they run in a worker thread.
  - Exceptions become an error result the model can read and react to.
"""

from __future__ import annotations

import asyncio
import enum
import inspect
import json
import re
from typing import Any, Callable, Dict, Iterable, List, Optional, Union, get_type_hints

from loguru import logger

CONTEXT_PARAM = "context"

_JSON_TYPES = {str: "string", int: "integer", float: "number", bool: "boolean", dict: "object", list: "array"}
_TOOL_NAME = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")
_ARG_LINE = re.compile(r"^\s*(\w+)\s*(?:\([^)]*\))?\s*:\s*(.+)$")


class ToolError(Exception):
    """Raise inside a tool to return a clean, model-readable error message."""


class Tool:
    """A callable exposed to the model: name, description, JSON-Schema parameters."""

    def __init__(
        self,
        func: Callable[..., Any],
        name: Optional[str] = None,
        description: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> None:
        self.func = func
        self.name = name or func.__name__
        if not _TOOL_NAME.match(self.name):
            raise ValueError(f"Invalid tool name '{self.name}': use letters, digits, '_' or '-' (max 64 chars)")
        summary, arg_docs = _parse_docstring(inspect.getdoc(func) or "")
        self.description = description or summary
        if not self.description:
            raise ValueError(f"Tool '{self.name}' needs a docstring or description — the model relies on it")
        self.timeout = timeout
        self._signature = inspect.signature(func)
        self._hints = _safe_type_hints(func)
        self.accepts_context = CONTEXT_PARAM in self._signature.parameters
        self.parameters = self._build_schema(arg_docs)

    # -- schema ---------------------------------------------------------------

    def _build_schema(self, arg_docs: Dict[str, str]) -> Dict[str, Any]:
        properties: Dict[str, Any] = {}
        required: List[str] = []
        for name, param in self._signature.parameters.items():
            if name == CONTEXT_PARAM or name in ("self", "cls"):
                continue
            if param.kind in (param.VAR_POSITIONAL, param.VAR_KEYWORD):
                continue
            schema = _schema_for(self._hints.get(name, Any))
            if name in arg_docs:
                schema["description"] = arg_docs[name]
            properties[name] = schema
            if param.default is param.empty:
                required.append(name)
        return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}

    # -- provider formats -----------------------------------------------------

    def to_anthropic(self, strict: bool = False) -> Dict[str, Any]:
        """Anthropic Messages API tool definition."""
        definition: Dict[str, Any] = {
            "name": self.name, "description": self.description, "input_schema": self.parameters,
        }
        if strict:
            definition["strict"] = True
        return definition

    def to_openai(self) -> Dict[str, Any]:
        """OpenAI Chat Completions tool definition (also used by compatible servers)."""
        return {
            "type": "function",
            "function": {"name": self.name, "description": self.description, "parameters": self.parameters},
        }

    # -- execution ------------------------------------------------------------

    async def run(self, arguments: Optional[Dict[str, Any]] = None, context: Any = None) -> Any:
        """Call the function with model-supplied *arguments* (+ trusted *context*)."""
        kwargs = dict(arguments or {})
        kwargs.pop(CONTEXT_PARAM, None)  # the model must never supply the context
        for name, value in list(kwargs.items()):
            kwargs[name] = _coerce(self._hints.get(name), value)
        if self.accepts_context:
            kwargs[CONTEXT_PARAM] = context
        try:
            self._signature.bind(**kwargs)
        except TypeError as exc:
            raise ToolError(f"Invalid arguments for {self.name}: {exc}") from None

        if inspect.iscoroutinefunction(self.func):
            call = self.func(**kwargs)
        else:
            call = asyncio.to_thread(self.func, **kwargs)
        if self.timeout is not None:
            try:
                return await asyncio.wait_for(call, timeout=self.timeout)
            except asyncio.TimeoutError:
                raise ToolError(f"{self.name} timed out after {self.timeout}s") from None
        return await call

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        """Calling the Tool calls the original function, so it stays usable as normal code."""
        return self.func(*args, **kwargs)

    def __repr__(self) -> str:
        return f"Tool(name={self.name!r})"


def tool(
    func: Optional[Callable[..., Any]] = None,
    *,
    name: Optional[str] = None,
    description: Optional[str] = None,
    timeout: Optional[float] = None,
) -> Any:
    """Decorator that turns a function into a ``Tool`` (use bare or with options).

    Args:
        name: Tool name shown to the model (default: the function name).
        description: Overrides the docstring summary.
        timeout: Seconds before the call is aborted and reported as an error.
    """
    def wrap(fn: Callable[..., Any]) -> Tool:
        return Tool(fn, name=name, description=description, timeout=timeout)

    return wrap(func) if func is not None else wrap


class ToolRegistry:
    """A named set of tools: lookup, provider export, and safe execution."""

    def __init__(self, tools: Iterable[Union[Tool, Callable[..., Any]]] = ()) -> None:
        self._tools: Dict[str, Tool] = {}
        for item in tools:
            self.add(item)

    def add(self, item: Union[Tool, Callable[..., Any]]) -> Tool:
        """Register a Tool (plain functions are wrapped automatically)."""
        registered = item if isinstance(item, Tool) else Tool(item)
        if registered.name in self._tools:
            raise ValueError(f"A tool named '{registered.name}' is already registered")
        self._tools[registered.name] = registered
        return registered

    def get(self, name: str) -> Optional[Tool]:
        return self._tools.get(name)

    def list(self) -> List[Tool]:
        return list(self._tools.values())

    def __len__(self) -> int:
        return len(self._tools)

    def to_anthropic(self, strict: bool = False) -> List[Dict[str, Any]]:
        return [t.to_anthropic(strict=strict) for t in self._tools.values()]

    def to_openai(self) -> List[Dict[str, Any]]:
        return [t.to_openai() for t in self._tools.values()]

    async def execute(self, name: str, arguments: Optional[Dict[str, Any]] = None, context: Any = None) -> "ToolOutcome":
        """Run a tool and always return an outcome — failures become ``is_error``
        results the model can read, never exceptions that kill the agent loop."""
        registered = self._tools.get(name)
        if registered is None:
            return ToolOutcome(f"Unknown tool '{name}'. Available: {', '.join(self._tools) or 'none'}", True)
        try:
            return ToolOutcome(serialize_result(await registered.run(arguments, context=context)), False)
        except ToolError as exc:
            return ToolOutcome(str(exc), True)
        except Exception as exc:
            # Log the full error for operators; give the model only a short reason
            # (tracebacks may contain internals that should not reach the prompt).
            logger.exception(f"Tool '{name}' failed")
            return ToolOutcome(f"{name} failed: {type(exc).__name__}: {exc}", True)


class ToolOutcome:
    """Result of one tool execution, as text for the model."""

    __slots__ = ("content", "is_error")

    def __init__(self, content: str, is_error: bool) -> None:
        self.content = content
        self.is_error = is_error


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def serialize_result(value: Any) -> str:
    """Convert a tool's return value to the text sent back to the model."""
    if isinstance(value, str):
        return value
    if value is None:
        return "ok"
    dump_json = getattr(value, "model_dump_json", None)  # pydantic model
    if callable(dump_json):
        return dump_json()
    try:
        return json.dumps(value, default=_json_default, ensure_ascii=False)
    except (TypeError, ValueError):
        return str(value)


def _json_default(value: Any) -> Any:
    dump = getattr(value, "model_dump", None)
    return dump() if callable(dump) else str(value)


def _safe_type_hints(func: Callable[..., Any]) -> Dict[str, Any]:
    try:
        return get_type_hints(func)
    except Exception:
        return dict(getattr(func, "__annotations__", {}))


def _parse_docstring(doc: str) -> tuple:
    """Split a Google-style docstring into (summary, {arg_name: description})."""
    summary_lines: List[str] = []
    arg_docs: Dict[str, str] = {}
    section = "summary"
    current: Optional[str] = None
    for line in doc.splitlines():
        stripped = line.strip()
        if stripped.rstrip(":").lower() in ("args", "arguments", "parameters"):
            section = "args"
            continue
        if stripped.rstrip(":").lower() in ("returns", "raises", "yields", "example", "examples", "note", "notes"):
            section = "other"
            continue
        if section == "summary":
            summary_lines.append(stripped)
        elif section == "args":
            match = _ARG_LINE.match(line)
            if match:
                current = match.group(1)
                arg_docs[current] = match.group(2).strip()
            elif stripped and current:
                arg_docs[current] += " " + stripped  # continuation line
    return " ".join(part for part in summary_lines if part).strip(), arg_docs


def _schema_for(annotation: Any) -> Dict[str, Any]:
    """JSON Schema for one parameter annotation (covers the common typing forms)."""
    if annotation is Any or annotation is inspect.Parameter.empty:
        return {}
    if annotation in _JSON_TYPES:
        return {"type": _JSON_TYPES[annotation]}

    model_schema = getattr(annotation, "model_json_schema", None)  # pydantic BaseModel
    if callable(model_schema):
        return model_schema()
    if inspect.isclass(annotation) and issubclass(annotation, enum.Enum):
        return {"enum": [member.value for member in annotation]}

    origin = getattr(annotation, "__origin__", None)
    args = getattr(annotation, "__args__", ()) or ()
    if origin is Union or type(annotation).__name__ == "UnionType":  # Optional[X] / X | None
        non_none = [a for a in args if a is not type(None)]
        if len(non_none) == 1:
            return _schema_for(non_none[0])
        return {"anyOf": [_schema_for(a) for a in non_none]}
    if origin in (list, set, tuple, frozenset):
        return {"type": "array", "items": _schema_for(args[0])} if args else {"type": "array"}
    if origin is dict:
        return {"type": "object"}
    if str(origin) == "typing.Literal":
        return {"enum": list(args)}

    try:  # anything else: let pydantic describe it when available
        from pydantic import TypeAdapter

        return TypeAdapter(annotation).json_schema()
    except Exception:
        return {}


def _coerce(annotation: Any, value: Any) -> Any:
    """Turn JSON values into the richer Python types a tool asked for."""
    if annotation is None or value is None:
        return value
    validate = getattr(annotation, "model_validate", None)  # dict -> pydantic model
    if callable(validate) and isinstance(value, dict):
        return validate(value)
    if inspect.isclass(annotation) and issubclass(annotation, enum.Enum) and not isinstance(value, annotation):
        try:
            return annotation(value)
        except ValueError:
            raise ToolError(f"'{value}' is not a valid {annotation.__name__}") from None
    return value
