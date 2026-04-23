import asyncio
from src.licensing_expert.agent import run_licensing_session
from pprint import pprint

async def main():
    print("🚀 Starting Licensing Session Test...")
    result = await run_licensing_session(
        user_goal="Audit IBM PVU licenses", 
        uploaded_files={},
        session_id="test-session-ibm"
    )
    print("\n✅ Execution Finished. Final state:")
    pprint(result)

if __name__ == "__main__":
    asyncio.run(main())
