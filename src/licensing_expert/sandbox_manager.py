import os
import subprocess
import shutil
import json
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).parent.parent.parent
WORKSPACE_ROOT = BASE_DIR / "data" / "workspaces"

def _get_docker_cmd():
    """Find the docker executable."""
    docker_paths = ["docker", "/usr/local/bin/docker", "/Applications/Docker.app/Contents/Resources/bin/docker"]
    for p in docker_paths:
        if shutil.which(p) or os.path.isfile(p):
            return p
    return "docker"

def get_session_dir(session_id: str) -> Path:
    return WORKSPACE_ROOT / session_id

def create_sandbox(session_id: str) -> bool:
    """Creates a persistent Docker container for the session to ensure UI workspace visibility."""
    session_dir = get_session_dir(session_id)
    session_dir.mkdir(parents=True, exist_ok=True)
    
    # Create subdirectories per spec
    (session_dir / "uploads").mkdir(exist_ok=True)
    (session_dir / "evidence").mkdir(exist_ok=True)
    (session_dir / "artifacts").mkdir(exist_ok=True)
    (session_dir / "reports").mkdir(exist_ok=True)

    container_name = f"lcs_sandbox_{session_id}"
    docker_cmd = _get_docker_cmd()

    # Check if a container already exists and remove it
    subprocess.run([docker_cmd, "rm", "-f", container_name], capture_output=True)

    # Start a new detached container sleeping in the background
    inventory_path = (BASE_DIR / "data" / "inventory").resolve()
    rulebooks_path = (BASE_DIR / "data" / "rulebooks").resolve()
    
    # Ensure they exist so Docker doesn't crash on mount
    inventory_path.mkdir(parents=True, exist_ok=True)
    rulebooks_path.mkdir(parents=True, exist_ok=True)

    cmd = [
        docker_cmd, "run", "-d",
        "--name", container_name,
        "--network", "none", # Isolated network
        "-v", f"{session_dir.resolve()}:/workspace",
        "-v", f"{inventory_path}:/workspace/inventory:ro",
        "-v", f"{rulebooks_path}:/workspace/rulebooks:ro",
        "lcs-workbench:latest"
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"Failed to create sandbox: {e.stderr}")
        return False

def execute_in_sandbox(session_id: str, script_content: str, timeout: int = 30) -> str:
    """Executes a python script inside the running session sandbox."""
    session_dir = get_session_dir(session_id)
    if not session_dir.exists():
        return "[Sandbox Error]: Sandbox workspace does not exist."
        
    script_path = session_dir / ".agent_script.py"
    with open(script_path, "w") as f:
        f.write(script_content)

    container_name = f"lcs_sandbox_{session_id}"
    docker_cmd = _get_docker_cmd()
    
    # Exec command
    cmd = [
        docker_cmd, "exec",
        container_name,
        "python", "/workspace/.agent_script.py"
    ]
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        output = result.stdout
        if result.stderr:
            output += "\n[Error Output]:\n" + result.stderr
            
        return output if output.strip() else "[Sandbox Output]: Execution Complete, No direct output."
        
    except subprocess.TimeoutExpired:
        # Kill the running process in the container if possible
        # Actually easiest is just restarting the container to cleanly kill stray processes
        subprocess.run([docker_cmd, "restart", container_name], capture_output=True)
        return f"[Sandbox Error]: Timeout Expired (> {timeout}s)."
    except Exception as e:
        return f"[Sandbox Execution Error]: {str(e)}"

def destroy_sandbox(session_id: str):
    """Destroys the session container."""
    container_name = f"lcs_sandbox_{session_id}"
    docker_cmd = _get_docker_cmd()
    subprocess.run([docker_cmd, "rm", "-f", container_name], capture_output=True)

def read_workspace_file(session_id: str, filepath: str) -> str:
    """Reads a file from the sandbox workspace."""
    # Prevent path traversal
    safe_path = os.path.normpath(f"/{filepath}").lstrip("/")
    full_path = get_session_dir(session_id) / safe_path
    
    if not full_path.exists() or not full_path.is_file():
        return f"[Error]: File {filepath} not found."
        
    try:
        with open(full_path, "r", encoding="utf-8") as f:
            return f.read()
    except UnicodeDecodeError:
        return f"[Error]: File {filepath} is binary or not UTF-8 text."
    except Exception as e:
        return f"[Error]: Could not read file: {e}"

def list_workspace_files(session_id: str) -> list[dict]:
    """Returns a flat list of files in the workspace (for VFS)."""
    session_dir = get_session_dir(session_id)
    if not session_dir.exists():
        return []
        
    files = []
    for root, _, filenames in os.walk(session_dir):
        for name in filenames:
            if name.startswith("."):
                continue # Skip hidden files like .agent_script.py
            full_path = Path(root) / name
            rel_path = full_path.relative_to(session_dir).as_posix()
            
            # Simple preview for text files
            preview = ""
            if full_path.suffix.lower() in [".txt", ".md", ".py", ".csv", ".json"]:
                try:
                    with open(full_path, "r", encoding="utf-8") as f:
                        preview = f.read(300)
                except:
                    pass
                    
            files.append({
                "path": rel_path,
                "preview": preview,
                "timestamp": int(full_path.stat().st_mtime * 1000)
            })
    return files
