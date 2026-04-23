"""
FastAPI + Socket.io server for the AI Licensing Expert.

Endpoints:
  POST /api/sessions           — start a new analysis session
  GET  /api/sessions/{id}      — get session state (todos, files, messages)
  POST /api/sessions/{id}/files — upload PDF/CSV files to a session
  GET  /api/sessions/{id}/report — get the final report

Socket.io events (server → client):
  todo_update   — {session_id, todos: [{content, status}]}
  file_write    — {session_id, filename, preview}
  agent_message — {session_id, role, content}
  done          — {session_id}
  error         — {session_id, message}
"""

from __future__ import annotations
import asyncio
import uuid
from pathlib import Path
from typing import Any

# Load .env early so LLM_PROVIDER and API keys are available when modules import
import os
os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_PROJECT"] = os.getenv("LANGCHAIN_PROJECT", "Licensing Expert v2")
try:
    from dotenv import load_dotenv
    _env_path = Path(__file__).parent.parent.parent.parent / ".env"  # project root
    if _env_path.exists():
        load_dotenv(_env_path, override=False)
except ImportError:
    pass

import socketio
from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from .agent import stream_licensing_session, create_initial_state
from .task_store import save_task, list_tasks, load_task
from .auth import (
    create_user, authenticate_user, create_access_token,
    get_current_user, get_optional_user,
)

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(
    title="AI Licensing Expert",
    description="Deep Agents-based software license optimisation assistant",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

sio = socketio.AsyncServer(async_mode="asgi", cors_allowed_origins="*")
socket_app = socketio.ASGIApp(sio, app)

# In-memory session store (replace with Redis/DB for production)
sessions: dict[str, dict] = {}


# ---------------------------------------------------------------------------
# REST endpoints
# ---------------------------------------------------------------------------

class StartSessionRequest(BaseModel):
    goal: str
    session_id: str | None = None


@app.get("/", response_class=HTMLResponse)
async def root():
    return """
    <html><body style="font-family:monospace;background:#0d1117;color:#58a6ff;padding:2rem">
    <h1>🤖 AI Licensing Expert</h1>
    <p>Deep Agents Architecture — LangGraph + FastAPI + Socket.io</p>
    <ul>
      <li><a href="/docs" style="color:#58a6ff">📖 API Documentation</a></li>
      <li><a href="/api/health" style="color:#58a6ff">❤️ Health Check</a></li>
    </ul>
    <h2>Quick Start</h2>
    <pre style="background:#161b22;padding:1rem;border-radius:8px">
# 1. Start a session
curl -X POST http://localhost:8001/api/sessions \\
  -H "Content-Type: application/json" \\
  -d '{"goal": "Analyse my Microsoft licenses and suggest optimisations"}'

# 2. Upload files
curl -X POST http://localhost:8001/api/sessions/{id}/files \\
  -F "files=@microsoft_ea.pdf" \\
  -F "files=@servicenow_data.csv"

# 3. Connect Socket.io for real-time updates
# See /docs for Socket.io event schema
    </pre>
    </body></html>
    """


@app.get("/api/health")
async def health():
    return {"status": "ok", "version": "2.0.0", "architecture": "deep-agents"}

@app.get("/api/config")
async def get_config():
    import os
    return {
        "agent_name": os.getenv("AGENT_NAME", "Alex"),
        "agent_job_title": os.getenv("AGENT_JOB_TITLE", "Licensing Auditor"),
        "agent_email": os.getenv("AGENT_EMAIL", "alex.auditor@company.com"),
    }


# ---------------------------------------------------------------------------
# Auth endpoints (public — no token required)
# ---------------------------------------------------------------------------

class SignupRequest(BaseModel):
    username: str
    email: str
    password: str

class LoginRequest(BaseModel):
    email: str
    password: str

@app.post("/api/auth/signup")
async def signup(request: SignupRequest):
    """Create a new user account."""
    try:
        user = create_user(request.username, request.email, request.password)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    token = create_access_token(user["user_id"], user["username"])
    return {"token": token, "user": user}

@app.post("/api/auth/login")
async def login(request: LoginRequest):
    """Login with email and password."""
    user = authenticate_user(request.email, request.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = create_access_token(user["user_id"], user["username"])
    return {
        "token": token,
        "user": {
            "user_id": user["user_id"],
            "username": user["username"],
            "email": user["email"],
        }
    }

@app.get("/api/auth/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    """Get the current authenticated user."""
    return {"user": current_user}


@app.post("/api/sessions")
async def start_session(request: StartSessionRequest, current_user: dict = Depends(get_current_user)):
    """Start a new licensing analysis session."""
    session_id = request.session_id or str(uuid.uuid4())
    user_id = current_user["user_id"]
    sessions[session_id] = {
        "id": session_id,
        "goal": request.goal,
        "status": "created",
        "todos": [],
        "files": {},
        "messages": [],
        "uploaded_files": {},
        "user_id": user_id,
    }
    # Persist to disk with user_id
    save_task(session_id, user_goal=request.goal, status="created", user_id=user_id)
    return {"session_id": session_id, "status": "created"}


@app.get("/api/tasks")
async def get_all_tasks(current_user: dict = Depends(get_current_user)):
    """List all saved task sessions for the current user."""
    return {"tasks": list_tasks(limit=50, user_id=current_user["user_id"])}


@app.post("/api/sessions/{session_id}/files")
async def upload_files(
    session_id: str,
    files: list[UploadFile] = File(...),
):
    """Upload PDF contracts and CSV files to a session."""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")

    uploaded = {}
    for f in files:
        content = await f.read()
        sessions[session_id]["uploaded_files"][f.filename] = content
        uploaded[f.filename] = len(content)

    return {"session_id": session_id, "uploaded": uploaded}


@app.post("/api/sessions/{session_id}/run")
async def run_session(session_id: str):
    """Start running the agent for a session (non-blocking — use Socket.io for updates)."""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")

    session = sessions[session_id]
    if session["status"] == "running":
        return {"session_id": session_id, "status": "already_running"}

    sessions[session_id]["status"] = "running"

    # Run in background
    asyncio.create_task(_run_agent_background(session_id))

    return {"session_id": session_id, "status": "running"}


@app.get("/api/sessions/{session_id}")
async def get_session(session_id: str):
    """Get current session state."""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    session = sessions[session_id].copy()
    # Don't return raw bytes
    session["uploaded_files"] = list(session.get("uploaded_files", {}).keys())
    return session


@app.get("/api/sessions/{session_id}/report")
async def get_report(session_id: str):
    """Get the final report for a completed session."""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")

    files = sessions[session_id].get("files", {})
    report = files.get("report.md", files.get("reconciliation.md", "Report not yet generated."))
    return {"session_id": session_id, "report": report}


@app.get("/api/sessions/{session_id}/todos")
async def get_todos(session_id: str):
    """Get the current TODO list for a session."""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"session_id": session_id, "todos": sessions[session_id].get("todos", [])}


@app.get("/api/sessions/{session_id}/files")
async def list_files(session_id: str):
    """List all VFS files for a session."""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    files = sessions[session_id].get("files", {})
    return {"session_id": session_id, "files": list(files.keys())}


@app.get("/api/sessions/{session_id}/files/{filename:path}")
async def get_file(session_id: str, filename: str):
    """Get a specific VFS file content."""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    files = sessions[session_id].get("files", {})
    if filename not in files:
        raise HTTPException(status_code=404, detail=f"File '{filename}' not found")
    return {"session_id": session_id, "filename": filename, "content": files[filename]}


@app.post("/api/sessions/{session_id}/voice")
async def process_voice(session_id: str, request: StartSessionRequest):
    """Process a voice transcript from the user and return a spoken response."""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = sessions[session_id]
    from .voice_agent import run_voice_interaction
    
    # Run voice interaction
    response = await run_voice_interaction(
        session_id=session_id,
        transcript=request.goal,
        files=session.get("files", {}),
        todos=session.get("todos", [])
    )
    
    # Log the interaction in the session messages
    sessions[session_id]["messages"].append({
        "role": "user",
        "content": f"🎤 {request.goal}"
    })
    sessions[session_id]["messages"].append({
        "role": "agent",
        "agent": "voice",
        "content": f"🔊 {response}"
    })
    
    # Broadcast to other clients (optional, if multiple tabs open)
    await sio.emit("agent_message", {
        "session_id": session_id,
        "role": "agent",
        "agent": "voice",
        "content": f"🔊 {response}"
    }, room=session_id)
    
    return {"response": response}
    
from .sandbox_manager import create_sandbox, destroy_sandbox, list_workspace_files

# ---------------------------------------------------------------------------
# Background agent runner
# ---------------------------------------------------------------------------

async def _sync_sandbox_files(session_id: str):
    """Sync files from the sandbox workspace back to the frontend."""
    loop = asyncio.get_running_loop()
    files = await loop.run_in_executor(None, list_workspace_files, session_id)
    if "files" not in sessions[session_id]:
        sessions[session_id]["files"] = {}
        
    for f in files:
        fname = f["path"]
        preview = f["preview"]
        # Only emit if it's new or changed (poor man's diff for now)
        if fname not in sessions[session_id]["files"] or sessions[session_id]["files"][fname] != preview:
            sessions[session_id]["files"][fname] = preview
            await sio.emit("file_write", {
                "session_id": session_id,
                "path": fname,
                "filename": fname,
                "preview": preview,
            }, room=session_id)


from .sandbox_manager import get_session_dir
import base64

async def _poll_browser_screenshot(session_id: str):
    """Polls the sandbox workspace for browser screenshots every 2 seconds."""
    session_dir = get_session_dir(session_id)
    screenshot_path = session_dir / "artifacts" / "browser.png"
    last_mtime = 0
    
    while True:
        try:
            if screenshot_path.exists():
                mtime = screenshot_path.stat().st_mtime
                if mtime > last_mtime:
                    # File has updated
                    last_mtime = mtime
                    with open(screenshot_path, "rb") as f:
                        b64 = base64.b64encode(f.read()).decode("utf-8")
                        data_url = f"data:image/png;base64,{b64}"
                        await sio.emit("sandbox_browser", {
                            "session_id": session_id,
                            "screenshot": data_url
                        }, room=session_id)
        except Exception:
            pass # Ignore read errors (e.g., file being written)
            
        await asyncio.sleep(2.0)


async def _run_agent_background(session_id: str):
    """Run the agent in the background and emit Socket.io events."""
    session = sessions[session_id]
    goal = session["goal"]
    uploaded_files = session.get("uploaded_files", {})

    # Emit sandbox lifecycle: creating → ready → running
    await sio.emit("sandbox_status", {
        "session_id": session_id,
        "status": "creating",
    }, room=session_id)

    # Boot up the persistent Docker sandbox container
    success = await asyncio.to_thread(create_sandbox, session_id)
    if not success:
        await sio.emit("error", {
            "session_id": session_id,
            "message": "Failed to create sandbox container. Ensure Docker is running.",
        }, room=session_id)
        return

    # Seed the workspace with the uploaded files
    if uploaded_files:
        session_dir = get_session_dir(session_id)
        for fname, fbytes in uploaded_files.items():
            (session_dir / "uploads" / fname).write_bytes(fbytes)

    await sio.emit("sandbox_status", {
        "session_id": session_id,
        "status": "ready",
    }, room=session_id)

    await asyncio.sleep(0.2)

    await sio.emit("sandbox_status", {
        "session_id": session_id,
        "status": "running",
    }, room=session_id)

    # Start browser polling task
    polling_task = asyncio.create_task(_poll_browser_screenshot(session_id))

    try:
        async for event in stream_licensing_session(
            user_goal=goal,
            uploaded_files=uploaded_files,
            session_id=session_id,
        ):

            event_type = event.get("type")

            if event_type == "todo_update":
                todos = event["data"]
                sessions[session_id]["todos"] = todos
                await sio.emit("todo_update", {
                    "session_id": session_id,
                    "todos": todos,
                }, room=session_id)

            elif event_type == "file_write":
                # Fallback handler for agent-generated virtual files (like report.md)
                # But we also do polling to get real sandbox files.
                fname = event["data"]["filename"]
                full_content = event["data"].get("content", event["data"].get("preview", ""))
                preview = full_content[:300] if full_content else ""
                if "files" not in sessions[session_id]:
                    sessions[session_id]["files"] = {}
                sessions[session_id]["files"][fname] = preview
                await sio.emit("file_write", {
                    "session_id": session_id,
                    "path": fname,
                    "filename": fname,
                    "preview": preview,
                }, room=session_id)

            elif event_type == "message":
                msg = event["data"]
                node = event.get("node", "")
                sessions[session_id]["messages"].append(msg)
                await sio.emit("agent_message", {
                    "session_id": session_id,
                    "agent": node,
                    **msg,
                }, room=session_id)

                # Emit sandbox_command for executor output (terminal-like)
                if node == "executor_node" and "Sandbox results" in msg.get("content", ""):
                    content = msg.get("content", "")
                    # Extract the code block from the message
                    code_start = content.find("```\n")
                    code_end = content.rfind("\n```")
                    output_text = content[code_start+4:code_end] if code_start >= 0 and code_end > code_start else content[:300]
                    await sio.emit("sandbox_command", {
                        "session_id": session_id,
                        "command": "python sandbox_script.py",
                        "output": output_text[:1000],
                        "exit_code": 0,
                        "agent": "Executor",
                    }, room=session_id)
                    
                    # After an execution, sync files from the sandbox volume!
                    await _sync_sandbox_files(session_id)

            elif event_type == "done":
                # Final sync
                await _sync_sandbox_files(session_id)
                
                sessions[session_id]["status"] = "completed"
                files = sessions[session_id].get("files", {})
                report = files.get("report.md", files.get("reports/reconciliation.md", ""))
                # Persist completed state
                save_task(
                    session_id,
                    user_goal=sessions[session_id].get("goal", ""),
                    status="completed",
                    messages=sessions[session_id].get("messages", []),
                    todos=sessions[session_id].get("todos", []),
                    report=report,
                )
                # Emit sandbox completed
                await sio.emit("sandbox_status", {
                    "session_id": session_id,
                    "status": "completed",
                }, room=session_id)
                await sio.emit("done", {
                    "session_id": session_id,
                    "report": report,
                }, room=session_id)

    except Exception as e:
        sessions[session_id]["status"] = "error"
        save_task(session_id, user_goal=sessions[session_id].get("goal", ""), status="failed")
        await sio.emit("sandbox_status", {
            "session_id": session_id,
            "status": "failed",
        }, room=session_id)
        await sio.emit("error", {
            "session_id": session_id,
            "message": str(e),
        }, room=session_id)
        
    finally:
        # Cancel the browser polling
        if polling_task and not polling_task.done():
            polling_task.cancel()
        
        # After execution completes, keep the sandbox container alive for a while? 
        # Actually, for Manus-style, we might want to keep it alive until the user 
        # closes the session or starts a new one, but for resource limits we can 
        # destroy it after 15 minutes of inactivity or just let docker clean it up.
        # We will leave `lcs-workbench` running. It sleep loop runs infinitely.
        pass


# ---------------------------------------------------------------------------
# Socket.io events
# ---------------------------------------------------------------------------

@sio.event
async def connect(sid, environ):
    print(f"[Socket.io] Client connected: {sid}")


@sio.event
async def disconnect(sid):
    print(f"[Socket.io] Client disconnected: {sid}")


@sio.event
async def join_session(sid, data):
    """Client joins a session room to receive updates."""
    session_id = data.get("session_id")
    if session_id:
        await sio.enter_room(sid, session_id)
        await sio.emit("joined", {"session_id": session_id}, room=sid)
