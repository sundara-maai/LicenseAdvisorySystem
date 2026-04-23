"""
AI Licensing Expert — Deep Agents Architecture

Built on the deep-agents-from-scratch pattern from LangChain/LangGraph.

Key components:
  - DeepAgentState   : LangGraph TypedDict with file_reducer and message_reducer
  - write_todos      : Create and update the TODO plan
  - read_todos       : Inspect current task status
  - ls / read_file / write_file : Virtual file system for context offloading
  - think            : Deliberate reasoning tool
  - task()           : Sub-agent delegation with context isolation
  - create_licensing_agent() : Main orchestrator factory
  - run_licensing_session()  : Run a complete analysis session
  - stream_licensing_session(): Stream events in real-time
"""

from .state import DeepAgentState
from .agent import create_licensing_agent, run_licensing_session, stream_licensing_session, create_initial_state

__all__ = [
    "DeepAgentState",
    "create_licensing_agent",
    "run_licensing_session",
    "stream_licensing_session",
    "create_initial_state",
]
