import os
import tempfile
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from .sandbox_manager import execute_in_sandbox

@tool
def execute_python_sandbox(script_content: str, config: RunnableConfig) -> str:
    """Executes arbitrary Python code inside a secure, persistent Docker sandbox for the current session.
    
    Use this to dynamically parse raw CSVs, calculate core math, or interact with datasets safely.
    It prints the Standard Output (stdout) and Standard Error (stderr) back to you.
    File paths for workspace items should be absolute based on '/workspace/'.
    """
    session_id = config.get("configurable", {}).get("session_id")
    if not session_id:
        return "[Sandbox Error]: No session_id found in config. Cannot execute."
        
    return execute_in_sandbox(session_id, script_content)

