import pytest
from src.licensing_expert.sandbox_manager import execute_in_sandbox, create_sandbox, destroy_sandbox

def test_sandbox_lifecycle():
    """Tests that the Docker sandbox is properly spun up and destroyed."""
    session_id = "test-sandbox-456"
    success = create_sandbox(session_id)
    assert success is True
    
    output = execute_in_sandbox(session_id, "print('Hello Validation')")
    assert "Hello Validation" in output
    
    destroy_sandbox(session_id)
