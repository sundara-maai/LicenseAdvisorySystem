import asyncio
from src.licensing_expert.agent import run_licensing_session

async def main():
    try:
        out = await run_licensing_session(user_goal="Generate licensing math", session_id="test-555")
        print("SUCCESS")
    except Exception as e:
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    from dotenv import load_dotenv
    load_dotenv()
    asyncio.run(main())
