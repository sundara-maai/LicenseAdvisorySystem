import pytest
import asyncio
from src.licensing_expert.state import DeepAgentState
from src.licensing_expert.agent import create_licensing_agent, create_initial_state

@pytest.mark.asyncio
async def test_initial_state_generation():
    """Test that the graph begins with valid state parameters."""
    state = create_initial_state("Audit Microsoft licenses", None, "test-session-123")
    assert state['user_goal'] == "Audit Microsoft licenses"
    assert state['session_id'] == "test-session-123"
    assert len(state['messages']) == 1

def test_agent_compilation():
    """Test that the ReAct agent compiles successfully without Pydantic crashes."""
    agent = create_licensing_agent()
    assert agent is not None
    assert hasattr(agent, "ainvoke")
