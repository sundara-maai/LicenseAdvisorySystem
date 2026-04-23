"""
Virtual File System tools — mirrors deep-agents-from-scratch file_tools.py exactly.

The LLM uses these tools to offload context into the virtual file system,
keeping the active message window small while preserving all information.

Tools:
  ls          — list all files in the VFS
  read_file   — read a file from the VFS
  write_file  — write / update a file in the VFS
"""

from __future__ import annotations

from typing import Annotated
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool, InjectedToolCallId
from langgraph.prebuilt import InjectedState
from langgraph.types import Command

from .state import DeepAgentState


@tool
def ls(
    state: Annotated[DeepAgentState, InjectedState],
) -> str:
    """
    List all files currently stored in the virtual file system.

    Returns a newline-separated list of filenames, or a message if empty.
    Use this to discover what context has already been saved before reading.
    """
    files = state.get("files", {})
    if not files:
        return "(virtual file system is empty)"
    return "\n".join(sorted(files.keys()))


@tool
def read_file(
    file_path: str,
    state: Annotated[DeepAgentState, InjectedState],
) -> str:
    """
    Read the contents of a file from the virtual file system.

    Args:
        file_path: The filename to read (e.g. "microsoft_licenses.md")

    Returns the file content as a string, or an error if not found.
    Use this to retrieve previously saved analysis results.
    """
    files = state.get("files", {})
    if file_path not in files:
        available = list(files.keys())
        return f"File '{file_path}' not found. Available files: {available}"
    return files[file_path]


@tool
def write_file(
    file_path: str,
    text: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
    state: Annotated[DeepAgentState, InjectedState],
) -> Command:
    """
    Write text to a file in the virtual file system.

    Args:
        file_path: The filename to write (e.g. "ibm_analysis.md")
        text:   The full text content to store

    Use this to save analysis results, extracted data, and intermediate
    findings so they persist across agent turns without filling the context window.

    Naming conventions:
      user_request.md          — original user goal
      todo.md                  — current task plan
      contracts/<vendor>.md    — extracted license contract terms
      servicenow_data.md       — parsed installation data
      <vendor>_analysis.md     — vendor-specific licensing analysis
      reconciliation.md        — final cost optimisation recommendations
      report.md                — final executive summary report
    """
    return Command(
        update={
            "files": {file_path: text},
            "messages": [ToolMessage(f"Written '{file_path}' ({len(text)} chars)", tool_call_id=tool_call_id)],
        },
    )

