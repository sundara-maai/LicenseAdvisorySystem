"""
DeepAgentState — mirrors deep-agents-from-scratch state.py exactly.

Uses LangGraph TypedDict with two custom reducer functions:
  - message_reducer : appends new messages to the existing list
  - file_reducer    : merges new files into the existing dict (upsert)

This allows multiple agents to write to the same state without
overwriting each other's work.
"""

from __future__ import annotations

from typing import Annotated, Any
from typing_extensions import TypedDict
from langchain_core.messages import BaseMessage, AnyMessage
from langgraph.graph.message import add_messages


def file_reducer(existing: dict[str, str], new: dict[str, str]) -> dict[str, str]:
    """
    Merge new files into the existing VFS dict.
    New files overwrite existing files with the same name.
    Mirrors the reducer pattern from deep-agents-from-scratch.
    """
    if existing is None:
        return new or {}
    if new is None:
        return existing
    return {**existing, **new}


class DeepAgentState(TypedDict):
    """
    Shared state passed between all agents in the LangGraph pipeline.

    Mirrors DeepAgentState from deep-agents-from-scratch with additions
    for the licensing domain.
    """

    # LangGraph message history — uses add_messages reducer (append-only)
    messages: Annotated[list[AnyMessage], add_messages]

    # TODO list — replaced wholesale by write_todos tool
    todos: list[dict]  # [{content: str, status: pending|in_progress|completed}]

    # Virtual File System — merged by file_reducer (upsert semantics)
    files: Annotated[dict[str, str], file_reducer]

    # Session metadata
    session_id: str
    user_goal: str

    # Uploaded binary files (PDF contracts, CSV files) — keyed by filename
    # Values are raw bytes — not serialised to JSON
    uploaded_files: dict[str, bytes]

    # OpenLicenseClaw Sandboxing attributes
    current_plan: str
    vendor_research: str
    sandbox_logs: list[str]
    critic_feedback: str
    # OpenLicenseClaw Sandboxing attributes
    current_plan: str
    sandbox_logs: list[str]
    critic_feedback: str
