from src.licensing_expert.sandbox_manager import create_sandbox, execute_in_sandbox, destroy_sandbox, list_workspace_files
import time

sid = "test_session_123"
print(f"Creating sandbox {sid}...")
res = create_sandbox(sid)
print("Create success:", res)

print("\nExecuting code...")
output = execute_in_sandbox(sid, "print('Hello from background sandbox!')\nimport os\nwith open('artifacts/hello.txt', 'w') as f:\n  f.write('World')\n")
print("Output:", output)

print("\nFiles in workspace:")
files = list_workspace_files(sid)
for f in files:
    print("  ", f["path"], "-", f["preview"])

print("\nDestroying...")
destroy_sandbox(sid)
print("Done.")
