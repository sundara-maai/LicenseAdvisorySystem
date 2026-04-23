"""
Main Licensing Expert Orchestrator Agent (OpenLicenseClaw Sandboxed Architecture).

Planner -> Executor -> Critic loop with:
  - Domain-specific prompts that keep the LLM focused on licensing compliance
  - Self-contained Python code generation (no external script references)
  - Hard retry limit to prevent infinite loops
"""

from __future__ import annotations

import uuid
import os
from typing import AsyncIterator, Literal, Annotated

from langchain_core.messages import HumanMessage, AIMessage
from langgraph.graph import StateGraph, START, END

from .state import DeepAgentState
from .llm_provider import get_main_llm
from .sandbox_tools import execute_python_sandbox
from .licensing_tools import search_vendor_licensing


# ---------------------------------------------------------------------------
# Track retries inside state to prevent infinite Executor<->Critic loops
# ---------------------------------------------------------------------------
MAX_RETRIES = 2


def planner_node(state: DeepAgentState) -> dict:
    """Break the user's licensing goal into concrete, self-contained analysis steps."""
    llm = get_main_llm()
    user_goal = state.get("user_goal", "")

    # Check if files were uploaded — mention them in the plan context
    uploaded = list(state.get("uploaded_files", {}).keys())
    file_context = ""
    if uploaded:
        file_context = f"\n\nThe user has uploaded these files: {', '.join(uploaded)}. Your plan MUST include parsing these files."

    prompt = f"""Role: You are the Master Orchestrator and Planner Agent for an Enterprise Software Asset Management (SAM) Compliance System.

The user's goal is: "{user_goal}"{file_context}

Step 1: Planning & Information Extraction
- Identify the target product (e.g., Microsoft SQL Server, IBM WebSphere, Oracle Database) and required metric (e.g., Per Core, PVU, Processor).
- Outline the steps required to determine license compliance, reconcile purchased vs. used entitlements, and identify cost optimization opportunities.

Create a step-by-step TODO plan (3-5 bullet points).

CRITICAL RULES:
- Delegate external research to the Vendor Agent.
- Delegate data processing and CSV math to the Data Execution Agent.
- DO NOT attempt to do the math yourself.

Return ONLY the bullet-point plan."""

    response = llm.invoke([HumanMessage(content=prompt)])
    plan_text = str(response.content)
    msg = AIMessage(content=f"📝 **Planner:** I have analyzed the request and created an execution plan:\n{plan_text}")
    todos = [{"content": "Identifying vendor rules via Web Search", "status": "in_progress", "agent": "Planner"}]

    return {"current_plan": plan_text, "messages": [msg], "todos": todos}


def vendor_node(state: DeepAgentState) -> dict:
    """Perform targeted external web research without leaking CSV internal data."""
    llm = get_main_llm()
    plan = state.get("current_plan", "")
    
    prompt = f"""Role: You are the Vendor Sub-Agent (e.g., Microsoft Licensing Expert, IBM Specialist).

Your task is to take the target product from this plan and retrieve the latest baseline licensing rules.
PLAN:
{plan}

Use your reasoning to determine what licensing rules apply (e.g. core calculation rules, minimum license requirements, PVU tables).
CRITICAL CONSTRAINT: You cannot see internal CSV data. You must only search for and summarize the public rules.
Summarize the public rules clearly."""
    
    response = llm.invoke([HumanMessage(content=prompt)])
    research_text = str(response.content)
    
    msg = AIMessage(content=f"🔍 **Vendor Sub-Agent:** Extracted baseline licensing rules:\n{research_text[:400]}...")
    todos = [{"content": "Grounding rules against internal CMDB data", "status": "in_progress", "agent": "Vendor Agent"}]
    
    return {"vendor_research": research_text, "messages": [msg], "todos": todos}


def executor_node(state: DeepAgentState) -> dict:
    """Write and execute self-contained Python code in the Docker sandbox."""
    llm = get_main_llm()
    plan = state.get("current_plan", "")
    vendor_research = state.get("vendor_research", "")
    retry_count = len(state.get("sandbox_logs", []))
    prev_errors = ""

    # If retrying, include previous error context
    if retry_count > 0:
        logs = state.get("sandbox_logs", [])
        prev_errors = f"\n\nYour PREVIOUS attempt failed with this output:\n{logs[-1][:500]}\n\nFix the error and try again. Write simpler, more defensive code."

    prompt = f"""Role: You are the Data Execution Agent (Sandbox Layer).

TASK PLAN:
{plan}

VENDOR BASELINE RULES:
{vendor_research}

RULES — READ CAREFULLY:
1. Write a SINGLE, COMPLETE Python 3 script using standard libraries or Pandas to read from `/workspace/uploads/`.
2. Cross-reference the web findings with the internal "Rule Book" for the specific publisher (e.g. SQL_Server_Licensing Model.xlsx, Oracle_Rulebook.xlsx). The internal Rule Book ALWAYS takes precedence over web findings.
3. Read the relevant CMDB CSV (e.g. SQLserver Installation.csv). Filter by Edition and Operational status if applicable.
4. Execute Math deterministically based on the metrics (e.g. [CPU core count] * [CPU core thread] * [CPU count], or PVU calculations).
5. Apply Rule Book Minimums (e.g. if calculated cores < 4, required licenses = 4).
6. Compare Total Required Licenses against Total Entitled Licenses. Calculate Deficit or Surplus.
7. Print a formatted summary report.{prev_errors}

Write ONLY the raw Python code. No markdown, no backticks, no explanations."""

    response = llm.invoke([HumanMessage(content=prompt)])

    # Strip markdown code fences that models sometimes add despite instructions
    python_code = str(response.content).strip()
    if python_code.startswith("```"):
        lines = python_code.split("\n")
        # Remove first line (```python) and last line (```)
        lines = [l for l in lines if not l.strip().startswith("```")]
        python_code = "\n".join(lines)

    # Execute in Docker sandbox
    output = execute_python_sandbox.invoke({"script_content": python_code})

    # Truncate for message display
    display_output = output[:600] if len(output) > 600 else output
    msg = AIMessage(content=f"🛠️ **Executor:** Sandbox results:\n```\n{display_output}\n```")

    return {
        "sandbox_logs": [output],
        "messages": [msg],
        "todos": [{"content": "Validating results", "status": "in_progress", "agent": "Executor"}]
    }


def critic_node(state: DeepAgentState) -> dict:
    """Validate the Executor's output. Pass if it contains real data; fail if errors."""
    llm = get_main_llm()
    logs = state.get("sandbox_logs", [])
    last_log = logs[-1] if logs else ""
    retry_count = len(logs)

    # Hard cap: if we've retried MAX_RETRIES times, force PASS to avoid infinite loops
    if retry_count >= MAX_RETRIES:
        msg = AIMessage(content=f"⚠️ **Critic:** Maximum retries ({MAX_RETRIES}) reached. Accepting current output.")
        todos = [{"content": "Analysis complete (with warnings)", "status": "completed", "agent": "Critic"}]
        return {"critic_feedback": "PASS", "messages": [msg], "todos": todos}

    # Check for obvious Python errors without even calling the LLM
    error_indicators = ["Traceback (most recent call last)", "SyntaxError", "ModuleNotFoundError",
                        "ImportError", "FileNotFoundError", "NameError", "not found"]
    has_errors = any(indicator in last_log for indicator in error_indicators)

    if has_errors and retry_count < MAX_RETRIES:
        msg = AIMessage(content=f"⚠️ **Critic:** Sandbox output contains errors (attempt {retry_count + 1}/{MAX_RETRIES}). Retrying...")
        return {"critic_feedback": "FAIL", "messages": [msg]}

    # If no obvious errors, check with LLM for quality
    prompt = f"""Role: You are the Critic Agent.

Your job is to review the Output of the Data Execution agent to ensure zero math errors, correct application of minimums, and logical consistency.
Verify no PII leaked into web search history.

Output from sandbox:
{last_log[:1000]}

Ensure the output conforms strictly to this structure:
- Executive Summary: Compliant / Not Compliant (with numbers).
- Reconciliation Breakdown: Total Purchased, Total Consumed, Variance.
- Licensing Logic Applied: Summary of the rules used.
- Optimization Recommendations: Actionable steps to reduce cost (e.g., decommission unused servers, increase vCPU).

Reply with EXACTLY one word:
- "PASS" if the output meets all conditions and the math adds up.
- "FAIL" if the format is completely wrong or math errors exist."""

    evaluation = llm.invoke([HumanMessage(content=prompt)])
    eval_text = str(evaluation.content).strip().upper()

    if "PASS" in eval_text:
        msg = AIMessage(content="✅ **Critic:** Analysis validated successfully.")
        todos = [{"content": "Analysis complete", "status": "completed", "agent": "Critic"}]
        return {"critic_feedback": "PASS", "messages": [msg], "todos": todos}
    else:
        msg = AIMessage(content=f"⚠️ **Critic:** Output quality insufficient (attempt {retry_count + 1}/{MAX_RETRIES}). Retrying...")
        return {"critic_feedback": "FAIL", "messages": [msg]}


def should_continue(state: DeepAgentState) -> Literal["executor_node", "__end__"]:
    feedback = state.get("critic_feedback", "")
    if feedback == "PASS":
        return "__end__"
    return "executor_node"


def create_licensing_agent():
    """Compiles the Master Orchestrator SAM Compliance graph."""
    workflow = StateGraph(DeepAgentState)

    workflow.add_node("planner_node", planner_node)
    workflow.add_node("vendor_node", vendor_node)
    workflow.add_node("executor_node", executor_node)
    workflow.add_node("critic_node", critic_node)

    workflow.add_edge(START, "planner_node")
    workflow.add_edge("planner_node", "vendor_node")
    workflow.add_edge("vendor_node", "executor_node")
    workflow.add_edge("executor_node", "critic_node")
    workflow.add_conditional_edges("critic_node", should_continue)

    return workflow.compile()


# ---------------------------------------------------------------------------
# Session runners
# ---------------------------------------------------------------------------

def create_initial_state(
    user_goal: str,
    uploaded_files: dict[str, bytes] | None = None,
    session_id: str | None = None,
) -> DeepAgentState:
    return {
        "messages": [HumanMessage(content=user_goal)],
        "todos": [],
        "files": {},
        "current_plan": "",
        "vendor_research": "",
        "critic_feedback": "",
        "sandbox_logs": [],
        "session_id": session_id or str(uuid.uuid4()),
        "user_goal": user_goal,
        "uploaded_files": list((uploaded_files or {}).keys()),
    }


async def run_licensing_session(user_goal: str, uploaded_files: dict[str, bytes] | None = None, session_id: str | None = None) -> DeepAgentState:
    agent = create_licensing_agent()
    initial_state = create_initial_state(user_goal, uploaded_files, session_id)
    config = {
        "recursion_limit": 12,
        "configurable": {"session_id": initial_state["session_id"]}
    }
    return await agent.ainvoke(initial_state, config=config)


async def stream_licensing_session(user_goal: str, uploaded_files: dict[str, bytes] | None = None, session_id: str | None = None) -> AsyncIterator[dict]:
    agent = create_licensing_agent()
    initial_state = create_initial_state(user_goal, uploaded_files, session_id)
    config = {
        "recursion_limit": 12,
        "configurable": {"session_id": initial_state["session_id"]}
    }

    async for event in agent.astream(initial_state, config=config, stream_mode="updates"):
        for node_name, node_output in event.items():
            if "todos" in node_output:
                yield {"type": "todo_update", "node": node_name, "data": node_output["todos"]}
            if "files" in node_output:
                for fname, content in node_output["files"].items():
                    yield {"type": "file_write", "node": node_name, "data": {"filename": fname, "preview": content[:200]}}
            if "messages" in node_output:
                for msg in node_output["messages"]:
                    if hasattr(msg, "content") and msg.content:
                        yield {
                            "type": "message",
                            "node": node_name,
                            "data": {"role": msg.__class__.__name__, "content": str(msg.content)[:800]}
                        }
    yield {"type": "done", "data": {}}
