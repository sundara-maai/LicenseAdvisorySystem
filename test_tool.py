import asyncio
from langchain_core.runnables.config import RunnableConfig
from src.licensing_expert.sandbox_tools import execute_python_sandbox

config = {"configurable": {"session_id": "test-1234", "thread_id": "test-1234"}}
try:
    print("Invoking tool...")
    out = execute_python_sandbox.invoke({"script_content": "print('hello')"}, config=config)
    print("SUCCESS: ", out)
except Exception as e:
    print("FAILED: ", str(e))
    import traceback
    traceback.print_exc()
