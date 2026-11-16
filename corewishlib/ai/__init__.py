"""
corewishlib.ai — tool calling and agents for backend services.

Building blocks (each usable on its own):

- ``@tool`` / ``ToolRegistry`` — describe Python functions once, export them to
  any provider (Anthropic, OpenAI-compatible, LangChain/LangGraph).
- ``ChatModel`` adapters — ``AnthropicChatModel`` (Claude) and
  ``OpenAIChatModel`` (OpenAI and any compatible server); ``ScriptedChatModel``
  for tests. Implement ``ChatModel.complete()`` to add your own.
- ``Agent`` — a small provider-neutral tool-calling loop.
- ``create_langgraph_agent`` — the same tools as a LangGraph graph, for
  persistence, human-in-the-loop and custom workflows.

Nothing here imports a provider SDK until you construct the matching class,
so ``import corewishlib.ai`` works with no extras installed:

    pip install corewishlib[ai]          # Claude  (anthropic)
    pip install corewishlib[ai-openai]   # OpenAI-compatible (openai)
    pip install corewishlib[langgraph]   # LangGraph agents
"""

from corewishlib.ai.agent import Agent, AgentResult, ToolExecution
from corewishlib.ai.langgraph_agent import create_langgraph_agent, run_langgraph_agent, to_langchain_tools
from corewishlib.ai.providers import AnthropicChatModel, OpenAIChatModel
from corewishlib.ai.tools import Tool, ToolError, ToolRegistry, tool
from corewishlib.ai.types import ChatModel, ChatResponse, Message, ScriptedChatModel, ToolCall, Usage

__all__ = [
    # Tools
    "tool", "Tool", "ToolRegistry", "ToolError",
    # Models
    "ChatModel", "ChatResponse", "Message", "ToolCall", "Usage",
    "AnthropicChatModel", "OpenAIChatModel", "ScriptedChatModel",
    # Agents
    "Agent", "AgentResult", "ToolExecution",
    "create_langgraph_agent", "run_langgraph_agent", "to_langchain_tools",
]
