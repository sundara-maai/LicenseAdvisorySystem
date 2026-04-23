import asyncio
from src.licensing_expert.todo_tools import write_todos
from src.licensing_expert.state import DeepAgentState

async def main():
    try:
        cmd = write_todos.invoke({
            "todos": [{"content": "Test", "status": "pending"}],
            "tool_call_id": "call_123",
            "state": {}
        })
        print("Success:", cmd)
    except Exception as e:
        import traceback
        traceback.print_exc()

asyncio.run(main())
