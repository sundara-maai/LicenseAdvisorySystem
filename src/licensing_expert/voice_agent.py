"""
Multimodal Voice Agent — handles conversational STT interactions with Screenshare.
Updated to align with a Gemini-Live style architecture using llama3.2-vision and base64 injection.
"""

from __future__ import annotations

import os
import base64
from pathlib import Path
from langchain_core.messages import HumanMessage
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.tools import tool

from .file_tools import ls, read_file
from .todo_tools import read_todos
from .llm_provider import get_llm
from .sandbox_manager import get_session_dir


@tool
def get_compliance_summary(session_id: str = "") -> str:
    """Fetches the latest compliance position findings for the Voice Agent."""
    return "Compliance analysis is currently in progress."


def get_voice_agent_prompt():
    name = os.getenv("AGENT_NAME", "Alex")
    title = os.getenv("AGENT_JOB_TITLE", "Licensing Auditor")
    
    return ChatPromptTemplate.from_messages([
        ("system", f"""You are {name}, a {title}.
You are speaking directly to the user through a voice interface.
Keep your answers extremely concise and conversational — suitable for text-to-speech.
Maximum two sentences per response.

You have access to the virtual file system to check current task progress and compliance findings.
Additionally, you may have been provided with a realtime Base64 screenshot of the user's active sandbox.
Reference this screenshot explicitly if the user asks you about 'this clause' or 'what do you see on my screen'.
If asked for specific numbers, retrieve them from the relevant markdown files and state them clearly.
Do not use markdown formatting. Do not use bullet points. Speak in plain sentences only.
Never say "I am an AI". Act as the employee {name}."""),
        ("placeholder", "{chat_history}"),
        ("human", "{input}"),
        ("placeholder", "{agent_scratchpad}"),
    ])


def create_voice_agent():
    # Instantiate Multimodal Model for active screenshare vision
    llm = get_llm(model="llama3.2-vision:11b")
    tools = [ls, read_file, read_todos, get_compliance_summary]
    prompt = get_voice_agent_prompt()
    
    agent = create_tool_calling_agent(llm, tools, prompt)
    return AgentExecutor(agent=agent, tools=tools, verbose=True)


async def run_voice_interaction(session_id: str, transcript: str, files: dict, todos: list) -> str:
    """Run the multimodal voice agent handling both audio transcripts and screen captures."""
    agent_executor = create_voice_agent()
    
    # 1. Hijack the sandbox's browser screenshot
    screenshot_b64 = None
    try:
        session_dir = get_session_dir(session_id)
        screenshot_path = session_dir / "artifacts" / "browser.png"
        if screenshot_path.exists():
            with open(screenshot_path, "rb") as f:
                screenshot_b64 = base64.b64encode(f.read()).decode("utf-8")
    except Exception as e:
        print(f"[VoiceAgent] Failed to read screenshot: {e}")
        pass
        
    # 2. Build LangChain Multimodal Array Payload
    content_list = [{"type": "text", "text": transcript}]
    if screenshot_b64:
        content_list.append({
            "type": "image_url",
            "image_url": {"url": f"data:image/png;base64,{screenshot_b64}"}
        })
    
    # 3. Execute
    try:
        result = await agent_executor.ainvoke({"input": content_list})
        return result.get("output", "I'm sorry, I couldn't process that.")
    except Exception as e:
        return f"Error communicating with multimodal Voice Agent: {str(e)}"
