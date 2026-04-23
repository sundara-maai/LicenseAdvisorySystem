#!/usr/bin/env python3
"""
AI Licensing Expert v2.0 — Server Entry Point
Run: python run.py
     python run.py --reload     (development with auto-reload)
     python run.py --port 9000  (custom port)
"""

import os
try:
    from dotenv import load_dotenv
    _env_path = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(_env_path):
        load_dotenv(_env_path, override=False)
        print(f"[config] Loaded .env from {_env_path}")
    else:
        print(f"[config] No .env file found at {_env_path} — using shell environment")
except ImportError:
    print("[config] python-dotenv not installed — relying on shell environment variables")

import argparse
import sys
from pathlib import Path

# Add src/ to path so licensing_expert package is importable
sys.path.insert(0, str(Path(__file__).parent / "src"))


def main():
    parser = argparse.ArgumentParser(description="AI Licensing Expert Server")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8002, help="Port to bind (default: 8002)")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload (development)")
    args = parser.parse_args()

    import uvicorn

    print(f"""
╔══════════════════════════════════════════════════════════╗
║     🤖 AI Licensing Expert v2.0                         ║
║     Architecture: Deep Agents (LangGraph)               ║
║     Platform: Apple Silicon (ARM64)                     ║
╠══════════════════════════════════════════════════════════╣
║  Server:  http://{args.host}:{args.port}                         ║
║  API Docs: http://localhost:{args.port}/docs                  ║
║  Health:   http://localhost:{args.port}/api/health            ║
╚══════════════════════════════════════════════════════════╝
""")

    uvicorn.run(
        "licensing_expert.server:socket_app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level="info",
    )


if __name__ == "__main__":
    main()
