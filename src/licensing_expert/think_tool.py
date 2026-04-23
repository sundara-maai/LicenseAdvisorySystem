"""
Think tool — mirrors deep-agents-from-scratch think_tool.py exactly.

Gives the LLM a structured way to reason before taking action,
improving decision quality without consuming extra tool calls.
"""

from langchain_core.tools import tool


@tool
def think(reflection: str = "", content: str = "") -> str:
    """
    Use this tool to think through a problem before taking action.
    This is a no-op tool — it does not change state or call any API.
    Use it to:
      - Reason about which agent to delegate to next
      - Evaluate whether a license constraint applies
      - Plan the reconciliation approach before writing recommendations
      - Check your reasoning before finalising the report
    Args:
        reflection: Your internal reasoning or analysis (also accepts 'content')
    Returns the reflection back so it appears in the message history.
    """
    text = reflection or content
    return f"[Thought]\n{text}"

