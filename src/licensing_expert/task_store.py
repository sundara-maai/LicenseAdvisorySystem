"""
Task persistence layer — stores sessions and their results to disk as JSON.

Each user session is saved with:
  - session_id
  - user_goal
  - created_at
  - status (running / completed / failed)
  - messages (serialised)
  - todos
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

# Storage directory — sits inside the project data folder
TASKS_DIR = Path(os.getenv("TASKS_DIR", os.path.join(os.path.dirname(__file__), "..", "..", "data", "tasks")))


def _ensure_dir():
    TASKS_DIR.mkdir(parents=True, exist_ok=True)


def save_task(session_id: str, user_goal: str, status: str = "running", 
              messages: list[dict] | None = None, todos: list[dict] | None = None,
              report: str | None = None, user_id: str | None = None) -> dict:
    """Save or update a task session to disk."""
    _ensure_dir()
    filepath = TASKS_DIR / f"{session_id}.json"
    
    # Load existing if updating
    existing = {}
    if filepath.exists():
        with open(filepath, "r") as f:
            existing = json.load(f)
    
    task_data = {
        "session_id": session_id,
        "user_id": user_id or existing.get("user_id"),
        "user_goal": user_goal or existing.get("user_goal", ""),
        "created_at": existing.get("created_at", datetime.now().isoformat()),
        "updated_at": datetime.now().isoformat(),
        "status": status,
        "messages": messages or existing.get("messages", []),
        "todos": todos or existing.get("todos", []),
        "report": report or existing.get("report"),
    }
    
    with open(filepath, "w") as f:
        json.dump(task_data, f, indent=2, default=str)
    
    return task_data


def load_task(session_id: str) -> dict | None:
    """Load a saved task by session ID."""
    _ensure_dir()
    filepath = TASKS_DIR / f"{session_id}.json"
    if not filepath.exists():
        return None
    with open(filepath, "r") as f:
        return json.load(f)


def list_tasks(limit: int = 50, user_id: str | None = None) -> list[dict]:
    """List all saved tasks, most recent first. Optionally filter by user_id."""
    _ensure_dir()
    tasks = []
    for filepath in sorted(TASKS_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            with open(filepath, "r") as f:
                data = json.load(f)
            # Filter by user_id if provided
            if user_id and data.get("user_id") != user_id:
                continue
            tasks.append({
                "session_id": data["session_id"],
                "user_goal": data.get("user_goal", ""),
                "status": data.get("status", "unknown"),
                "created_at": data.get("created_at", ""),
                "updated_at": data.get("updated_at", ""),
            })
        except (json.JSONDecodeError, KeyError):
            continue
    return tasks[:limit]


def delete_task(session_id: str) -> bool:
    """Delete a saved task."""
    _ensure_dir()
    filepath = TASKS_DIR / f"{session_id}.json"
    if filepath.exists():
        filepath.unlink()
        return True
    return False
