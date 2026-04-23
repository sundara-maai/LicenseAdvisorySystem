"""
TODO tools — mirrors deep-agents-from-scratch todo_tools.py exactly.

The LLM uses these tools to:
1. write_todos  — create or update the full TODO list
2. read_todos   — inspect current TODO status

Status values: pending | in_progress | completed
Icons:         ⏳ pending  |  🔄 in_progress  |  ✅ completed
"""

from __future__ import annotations

from typing import Annotated
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool, InjectedToolCallId
from langgraph.prebuilt import InjectedState
from langgraph.types import Command

from .state import DeepAgentState


STATUS_ICONS = {
    "pending": "⏳",
    "in_progress": "🔄",
    "completed": "✅",
}


def _format_todos(todos: list[dict]) -> str:
    if not todos:
        return "No todos yet."
    lines = ["Current TODO List:"]
    for i, todo in enumerate(todos, 1):
        icon = STATUS_ICONS.get(todo.get("status", "pending"), "⏳")
        lines.append(f"{i}. {icon} {todo['content']} ({todo.get('status', 'pending')})")
    return "\n".join(lines)


@tool
def write_todos(
    todos: list[dict],
    tool_call_id: Annotated[str, InjectedToolCallId],
    state: Annotated[DeepAgentState, InjectedState],
) -> Command:
    """
    Write (replace) the entire TODO list.

    Each todo must have:
      - content: str   — description of the task
      - status:  str   — one of: pending | in_progress | completed

    Call this at the START of a session to create the plan,
    then call again whenever you update task statuses.
    """
    # Validate and normalise
    normalised = []
    for item in todos:
        normalised.append({
            "content": str(item.get("content", "")),
            "status": item.get("status", "pending"),
        })

    done = sum(1 for t in normalised if t["status"] == "completed")
    total = len(normalised)
    return Command(
        update={
            "todos": normalised,
            "messages": [ToolMessage(f"TODO list updated: {done}/{total} completed.", tool_call_id=tool_call_id)],
        },
    )



@tool
def read_todos(
    state: Annotated[DeepAgentState, InjectedState],
) -> str:
    """
    Read the current TODO list and return a formatted summary.

    Use this to check what tasks remain before deciding your next action.
    """
    todos = state.get("todos", [])
    return _format_todos(todos)
