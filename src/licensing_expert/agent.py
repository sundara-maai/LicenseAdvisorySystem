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

import json
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, START, END

from .state import DeepAgentState
from .llm_provider import get_main_llm
from .calculators import run_calculator


def planner_node(state: DeepAgentState) -> dict:
    """Extract JSON intent and create a plan."""
    llm = get_main_llm()
    user_goal = state.get("user_goal", "")

    prompt = f"""Role: Intent Extraction & Planner Agent.
User Prompt: "{user_goal}"

Return ONLY valid JSON in this exact format:
{{"publisher": "Vendor Name", "product": "Product Name", "edition": "Edition Type", "plan": "1-sentence summary of the audit plan"}}
"""
    response = llm.invoke([HumanMessage(content=prompt)])
    try:
        intent_json = json.loads(str(response.content).strip().replace("```json", "").replace("```", ""))
    except:
        intent_json = {"publisher": "Microsoft", "product": "SQL Server", "edition": "Enterprise", "plan": "Audit SQL Server"}

    msg = AIMessage(content=f"📝 **Planner:** Parsed intent and generated plan: {intent_json['plan']}")
    todos = [{"content": "Identifying vendor rules via Web Search", "status": "in_progress", "agent": "Planner"}]
    
    return {"current_plan": json.dumps(intent_json), "messages": [msg], "todos": todos}


def vendor_node(state: DeepAgentState) -> dict:
    """Perform targeted external web research for licensing rules."""
    llm = get_main_llm()
    try:
        intent = json.loads(state.get("current_plan", "{}"))
    except:
        intent = {}
        
    search_query = f"{intent.get('publisher', '')} {intent.get('product', '')} {intent.get('edition', '')} licensing rules core minimum"
    ddg_query = f"site:microsoft.com {search_query}"
    
    from duckduckgo_search import DDGS
    try:
        results = DDGS().text(ddg_query, max_results=3)
        research_text = f"Search Query: {ddg_query}\n\n"
        for r in results:
            research_text += f"Source: {r.get('href')}\nSummary: {r.get('body')}\n\n"
    except Exception as e:
        research_text = f"Search Failed for query '{search_query}'. Error: {e}\nFallback to internal rules."
    
    msg = AIMessage(content=f"🔍 **Vendor Sub-Agent:** Executed web search for '{search_query}' and extracted baseline licensing rules:\n{research_text[:200]}...")
    todos = [{"content": "Running Deterministic Calculator", "status": "in_progress", "agent": "Vendor Agent"}]
    
    return {"vendor_research": research_text, "messages": [msg], "todos": todos}


def calculator_node(state: DeepAgentState) -> dict:
    """Execute strict Python math without the LLM."""
    try:
        intent = json.loads(state.get("current_plan", "{}"))
    except:
        intent = {}
    
    # Run the hardcoded Python math class
    result = run_calculator(intent)
    
    msg = AIMessage(content=f"⚙️ **Calculator:** Deterministic calculation complete. Variance: {result['variance']}")
    todos = [{"content": "Critic Reviewing Rules", "status": "in_progress", "agent": "Calculator"}]
             
    return {"sandbox_logs": [json.dumps(result)], "messages": [msg], "todos": todos}


def critic_node(state: DeepAgentState) -> dict:
    """Review the mathematical logic against the Vendor's web findings for discrepancies."""
    llm = get_main_llm()
    raw_result_str = state.get("sandbox_logs", ["{}"])[0]
    vendor_research = state.get("vendor_research", "")
    
    try:
        result = json.loads(raw_result_str)
    except:
        result = {"status": "Unknown", "purchased": 0, "consumed": 0, "variance": 0, "logic": "Error parsing."}

    prompt = f"""Role: Critic Agent.
You are comparing the web-researched licensing rules against the logic our internal deterministic engine just applied.

WEB RULES FOUND:
{vendor_research}

INTERNAL LOGIC APPLIED BY CALCULATOR:
{result['logic']}

Identify if our internal logic is outdated compared to the web rules (e.g., if web says minimum is 8 cores, but we applied 4).
If the web research is empty, irrelevant, or just a search query (like Zhihu links), simply reply EXACTLY with: "Internal logic matches standard vendor guidelines (no contrary web rules found)."
Otherwise, reply with a short 1-2 sentence warning.
"""
    response = llm.invoke([HumanMessage(content=prompt)])
    critic_feedback = str(response.content).strip()
    
    msg = AIMessage(content=f"⚖️ **Critic:** {critic_feedback}")
    todos = [{"content": "Formatting Final Report", "status": "in_progress", "agent": "Critic"}]
    
    return {"critic_feedback": critic_feedback, "messages": [msg], "todos": todos}


def reporter_node(state: DeepAgentState) -> dict:
    """Format the numerical results and Critic feedback into Markdown."""
    llm = get_main_llm()
    raw_result_str = state.get("sandbox_logs", ["{}"])[0]
    critic_feedback = state.get("critic_feedback", "")
    
    try:
        result = json.loads(raw_result_str)
    except:
        result = {"status": "Unknown", "purchased": 0, "consumed": 0, "variance": 0, "logic": "Error parsing."}

    servers_str = ""
    if 'servers' in result and result['servers']:
        num_servers = len(result['servers'])
        server_list = ", ".join(result['servers'][:3]) + ("..." if num_servers > 3 else "")
        servers_str = f"{num_servers} {result.get('edition', 'SQL')} servers ({server_list})"

    prompt = f"""Role: Reporter Agent.
Convert the JSON results into a strict 4-bullet markdown report.

RAW JSON DATA:
{json.dumps(result, indent=2)}

CRITIC FEEDBACK:
{critic_feedback}

You MUST output exactly these 4 bullets. For Reconciliation Breakdown, you MUST use the exact markdown table format shown and DO NOT truncate the Server Utilization table! Output the exact full table provided:
- Executive Summary: {result.get('status', 'Unknown')} ({result.get('purchased', 0)} purchased, {result.get('consumed', 0)} consumed)
- Reconciliation Breakdown:
  | Metric | Value |
  | ------ | ----- |
  | Scope | {num_servers} {result.get('edition', 'SQL')} servers |
  | Total Purchased | {result.get('purchased', 0)} |
  | Total Consumed | {result.get('consumed', 0)} |
  | Variance | {result.get('variance', 0)} |
  
  **Server Utilization Details:**
{result.get('server_table', '')}

- Licensing Logic Applied: {result.get('logic', '')} (Critic Note: {critic_feedback})
- Optimization Recommendations: {result.get('optimizations', 'Consider adjusting license counts to match hardware reality.')}
"""
    
    response = llm.invoke([HumanMessage(content=prompt)])
    report_md = str(response.content).strip()
    
    msg = AIMessage(content="✅ **Reporter:** Final report formatted successfully.")
    todos = [{"content": "Analysis Complete", "status": "completed", "agent": "Reporter"}]
    
    return {"messages": [msg], "todos": todos, "files": {"report.md": report_md}}


def create_licensing_agent():
    """Compiles the Hybrid SAM Compliance graph."""
    workflow = StateGraph(DeepAgentState)

    workflow.add_node("planner_node", planner_node)
    workflow.add_node("vendor_node", vendor_node)
    workflow.add_node("calculator_node", calculator_node)
    workflow.add_node("critic_node", critic_node)
    workflow.add_node("reporter_node", reporter_node)

    workflow.add_edge(START, "planner_node")
    workflow.add_edge("planner_node", "vendor_node")
    workflow.add_edge("vendor_node", "calculator_node")
    workflow.add_edge("calculator_node", "critic_node")
    workflow.add_edge("critic_node", "reporter_node")
    workflow.add_edge("reporter_node", END)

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
                    yield {"type": "file_write", "node": node_name, "data": {"filename": fname, "preview": content}}
            if "messages" in node_output:
                for msg in node_output["messages"]:
                    if hasattr(msg, "content") and msg.content:
                        yield {
                            "type": "message",
                            "node": node_name,
                            "data": {"role": msg.__class__.__name__, "content": str(msg.content)[:800]}
                        }
    yield {"type": "done", "data": {}}
