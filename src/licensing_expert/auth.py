"""
Authentication module — JWT-based signup/login with bcrypt password hashing.

Users are stored as JSON files in data/users/ (one file per user).
No database required.
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import bcrypt
from jose import JWTError, jwt

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

SECRET_KEY = os.getenv("JWT_SECRET_KEY", "lcs-secret-change-me-in-production-2026")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 72  # 3 days

USERS_DIR = Path(os.getenv("USERS_DIR", os.path.join(os.path.dirname(__file__), "..", "..", "data", "users")))

security = HTTPBearer(auto_error=False)


# ---------------------------------------------------------------------------
# User storage
# ---------------------------------------------------------------------------

def _ensure_dir():
    USERS_DIR.mkdir(parents=True, exist_ok=True)


def _user_file(user_id: str) -> Path:
    return USERS_DIR / f"{user_id}.json"


def _find_user_by_email(email: str) -> Optional[dict]:
    """Search all user files for a matching email."""
    _ensure_dir()
    for filepath in USERS_DIR.glob("*.json"):
        try:
            with open(filepath, "r") as f:
                user = json.load(f)
            if user.get("email", "").lower() == email.lower():
                return user
        except (json.JSONDecodeError, KeyError):
            continue
    return None


def _find_user_by_username(username: str) -> Optional[dict]:
    """Search all user files for a matching username."""
    _ensure_dir()
    for filepath in USERS_DIR.glob("*.json"):
        try:
            with open(filepath, "r") as f:
                user = json.load(f)
            if user.get("username", "").lower() == username.lower():
                return user
        except (json.JSONDecodeError, KeyError):
            continue
    return None


def _load_user(user_id: str) -> Optional[dict]:
    _ensure_dir()
    filepath = _user_file(user_id)
    if not filepath.exists():
        return None
    with open(filepath, "r") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Auth operations
# ---------------------------------------------------------------------------

def _hash_password(password: str) -> str:
    """Hash a password with bcrypt, handling the 72-byte limit."""
    pw_bytes = password.encode("utf-8")[:72]
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pw_bytes, salt).decode("utf-8")


def _verify_password(password: str, hashed: str) -> bool:
    """Verify a password against a bcrypt hash."""
    pw_bytes = password.encode("utf-8")[:72]
    return bcrypt.checkpw(pw_bytes, hashed.encode("utf-8"))

def create_user(username: str, email: str, password: str) -> dict:
    """Create a new user account. Raises ValueError if email/username exists."""
    _ensure_dir()

    if _find_user_by_email(email):
        raise ValueError("An account with this email already exists.")
    if _find_user_by_username(username):
        raise ValueError("This username is already taken.")

    user_id = str(uuid.uuid4())
    user_data = {
        "user_id": user_id,
        "username": username,
        "email": email.lower(),
        "password_hash": _hash_password(password),
        "created_at": datetime.now().isoformat(),
    }

    with open(_user_file(user_id), "w") as f:
        json.dump(user_data, f, indent=2)

    return {"user_id": user_id, "username": username, "email": email}


def authenticate_user(email: str, password: str) -> Optional[dict]:
    """Verify email + password. Returns user dict or None."""
    user = _find_user_by_email(email)
    if not user:
        return None
    if not _verify_password(password, user["password_hash"]):
        return None
    return user


def create_access_token(user_id: str, username: str) -> str:
    """Create a JWT access token."""
    expire = datetime.utcnow() + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    payload = {
        "sub": user_id,
        "username": username,
        "exp": expire,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


# ---------------------------------------------------------------------------
# FastAPI dependency — use as Depends(get_current_user)
# ---------------------------------------------------------------------------

async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> dict:
    """Extract and validate the current user from the Authorization header."""
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        username: str = payload.get("username")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user = _load_user(user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")

    return {"user_id": user_id, "username": username, "email": user.get("email", "")}


async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> Optional[dict]:
    """Like get_current_user but returns None instead of 401 for unauthenticated requests."""
    if credentials is None:
        return None
    try:
        return await get_current_user(credentials)
    except HTTPException:
        return None
