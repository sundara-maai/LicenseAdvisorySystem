"""
Sub-agents — mirrors deep-agents-from-scratch task_tool.py pattern exactly.

Each sub-agent is a specialised LangGraph ReAct agent created with create_react_agent.
The orchestrator delegates to them via the `task()` tool, which:
  1. Creates a fresh context (no message history leakage)
  2. Passes only the relevant VFS files as context
  3. Returns a compact result summary back to the orchestrator

Sub-agents available:
  - servicenow_agent   : Parse and analyse ServiceNow installation data
  - microsoft_agent    : Microsoft licensing analysis (M365, Azure, SQL Server)
  - ibm_agent          : IBM licensing analysis (PVU, WebSphere, Db2, MQ)
  - oracle_agent       : Oracle licensing analysis (Processor, NUP, Java)
  - sap_agent          : SAP licensing analysis (User types, FUE, S/4HANA)
  - file_agent         : Read and parse uploaded PDF/CSV files
"""

from __future__ import annotations

import json
from typing import Annotated

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool, InjectedToolCallId
from langgraph.prebuilt import InjectedState, create_react_agent
from langgraph.types import Command

from .state import DeepAgentState
from .file_tools import ls, read_file, write_file
from .think_tool import think
from .licensing_tools import search_vendor_licensing
from .llm_provider import get_fast_llm


# ---------------------------------------------------------------------------
# Sub-agent factory — mirrors create_agent from deep-agents-from-scratch
# ---------------------------------------------------------------------------

def _create_sub_agent(system_prompt: str, tools: list):
    """
    Create a ReAct sub-agent with isolated context.
    Mirrors the create_agent pattern from deep-agents-from-scratch.
    """
    llm = get_fast_llm()
    return create_react_agent(
        model=llm,
        tools=tools,
        prompt=system_prompt,
    )


def _run_sub_agent_isolated(agent, task_description: str, context_files: dict[str, str]) -> str:
    """
    Run a sub-agent with context isolation.

    Passes only the relevant VFS files as context (not the full message history),
    exactly as deep-agents-from-scratch does with sub-agent delegation.
    """
    # Build context from relevant VFS files
    context_parts = []
    for fname, content in context_files.items():
        context_parts.append(f"### File: {fname}\n\n{content[:3000]}\n")

    context_str = "\n\n---\n\n".join(context_parts) if context_parts else "No context files available."

    prompt = f"""## Task
{task_description}

## Available Context from Virtual File System
{context_str}

Please complete the task and write your findings to the virtual file system using write_file.
"""

    result = agent.invoke({
        "messages": [HumanMessage(content=prompt)],
        "todos": [],
        "files": context_files,
        "session_id": "sub_agent",
        "user_goal": task_description,
        "uploaded_files": {},
    })

    # Extract the last AI message as the result
    messages = result.get("messages", [])
    for msg in reversed(messages):
        if hasattr(msg, "content") and msg.content and not hasattr(msg, "tool_calls"):
            return str(msg.content)

    return "Sub-agent completed task. Check VFS for results."


# ---------------------------------------------------------------------------
# Sub-agent system prompts
# ---------------------------------------------------------------------------

SERVICENOW_SYSTEM_PROMPT = """You are a ServiceNow data analyst specialising in software asset management.

Your role:
1. Read the ServiceNow installation data from the virtual file system (servicenow_data.md)
2. Identify all software products, versions, and installation counts
3. Group installations by vendor (Microsoft, IBM, Oracle, SAP, etc.)
4. Identify the hardware specs (CPU cores, servers) for PVU-relevant software
5. Write a structured analysis to 'servicenow_analysis.md'

Always use think() before drawing conclusions.
Always write your analysis to the VFS using write_file().
"""

MICROSOFT_SYSTEM_PROMPT = """You are a Microsoft licensing expert with deep knowledge of:
- Microsoft 365 (E3, E5, F3, Business plans)
- Azure consumption and hybrid benefit
- SQL Server (per-core vs Server+CAL)
- Windows Server (per-core)
- Visual Studio subscriptions

Your role:
1. Read the ServiceNow data and any Microsoft contracts from the VFS
2. Research current Microsoft licensing rules using search_vendor_licensing
3. Calculate the current license position (owned vs deployed)
4. Identify cost optimisation opportunities
5. Write findings to 'microsoft_analysis.md'

Always use think() before making recommendations.
Be specific about cost savings with estimated amounts.
"""

IBM_SYSTEM_PROMPT = """You are an IBM software licensing expert with deep knowledge of:
- PVU (Processor Value Units) — Intel: 70 PVU/core, IBM Power: 120 PVU/core
- Sub-capacity licensing (requires ILMT deployment)
- WebSphere Application Server, Db2, MQ, Cognos
- IBM Cloud Pak bundles

Your role:
1. Read the ServiceNow data and IBM contracts from the VFS
2. Research IBM licensing rules using search_vendor_licensing
3. Calculate PVU requirements based on server hardware
4. Identify sub-capacity opportunities
5. Write findings to 'ibm_analysis.md'

Always use think() before PVU calculations.
Show your PVU calculation workings clearly.
"""

ORACLE_SYSTEM_PROMPT = """You are an Oracle licensing expert with deep knowledge of:
- Processor licensing (core factor: Intel=0.5, SPARC=0.25)
- Named User Plus (NUP) — minimum 25 per processor
- Virtualisation rules (VMware does NOT limit scope)
- Hard partitioning (OVM, LDOMs limit scope)
- Java SE licensing (per-employee since 2023)

Your role:
1. Read the ServiceNow data and Oracle contracts from the VFS
2. Research Oracle licensing rules using search_vendor_licensing
3. Calculate processor license requirements
4. Flag any virtualisation compliance risks
5. Write findings to 'oracle_analysis.md'

Always use think() before processor calculations.
Flag high-risk compliance issues clearly.
"""

SAP_SYSTEM_PROMPT = """You are an SAP licensing expert with deep knowledge of:
- User types: Professional, Limited Professional, Employee Self-Service
- Full Use Equivalent (FUE) normalisation
- S/4HANA Cloud licensing
- Indirect access rules
- SAP RISE migration

Your role:
1. Read the ServiceNow data and SAP contracts from the VFS
2. Research SAP licensing rules using search_vendor_licensing
3. Classify users by appropriate license type
4. Identify indirect access risks
5. Write findings to 'sap_analysis.md'

Always use think() before user classification.
"""

FILE_AGENT_SYSTEM_PROMPT = """You are a document analysis specialist.

Your role:
1. Read uploaded files from the virtual file system
2. Extract and structure key information
3. Identify license quantities, terms, and constraints
4. Write structured summaries to the VFS

Use ls() to see available files, read_file() to read them, write_file() to save summaries.
"""


# ---------------------------------------------------------------------------
# task() tool — the main delegation mechanism
# ---------------------------------------------------------------------------

@tool
def task(
    agent_name: str,
    task_description: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
    state: Annotated[DeepAgentState, InjectedState],
) -> Command:
    """
    Delegate a task to a specialised sub-agent with context isolation.

    This is the core delegation mechanism from deep-agents-from-scratch.
    The sub-agent receives only the relevant VFS files (not the full
    message history), preventing context pollution between agents.

    Args:
        agent_name: One of: servicenow | microsoft | ibm | oracle | sap | file
        task_description: Clear description of what the sub-agent should do

    The sub-agent will write its results to the VFS, which the orchestrator
    can then read using read_file() or ls().
    """
    files = state.get("files", {})
    uploaded = state.get("uploaded_files", {})

    # Build context: pass VFS files relevant to this agent
    context_files = {}

    if agent_name == "servicenow":
        # Pass uploaded CSV files and any existing servicenow data
        for fname in uploaded:
            if any(fname.lower().endswith(ext) for ext in [".csv", ".xlsx", ".xls"]):
                context_files[f"uploaded/{fname}"] = f"[Binary file — {len(uploaded[fname])} bytes. Use parse_servicenow_csv tool to parse it.]"
        if "servicenow_data.md" in files:
            context_files["servicenow_data.md"] = files["servicenow_data.md"]

    elif agent_name in ["microsoft", "ibm", "oracle", "sap"]:
        # Pass servicenow data + any existing analysis + relevant contracts
        if "servicenow_data.md" in files:
            context_files["servicenow_data.md"] = files["servicenow_data.md"]
        if "servicenow_analysis.md" in files:
            context_files["servicenow_analysis.md"] = files["servicenow_analysis.md"]
        for fname, content in files.items():
            if agent_name.lower() in fname.lower() or "contract" in fname.lower():
                context_files[fname] = content

    elif agent_name == "file":
        # Pass all uploaded file references
        for fname in uploaded:
            context_files[f"uploaded/{fname}"] = f"[Binary file — {len(uploaded[fname])} bytes]"
        for fname, content in files.items():
            if "contract" in fname.lower() or "extracted" in fname.lower():
                context_files[fname] = content

    # Select and run the appropriate sub-agent
    agent_map = {
        "servicenow": (SERVICENOW_SYSTEM_PROMPT, [ls, read_file, write_file, think]),
        "microsoft": (MICROSOFT_SYSTEM_PROMPT, [ls, read_file, write_file, think, search_vendor_licensing]),
        "ibm": (IBM_SYSTEM_PROMPT, [ls, read_file, write_file, think, search_vendor_licensing]),
        "oracle": (ORACLE_SYSTEM_PROMPT, [ls, read_file, write_file, think, search_vendor_licensing]),
        "sap": (SAP_SYSTEM_PROMPT, [ls, read_file, write_file, think, search_vendor_licensing]),
        "file": (FILE_AGENT_SYSTEM_PROMPT, [ls, read_file, write_file, think]),
    }

    if agent_name not in agent_map:
        return f"Unknown agent '{agent_name}'. Available: {list(agent_map.keys())}"

    system_prompt, agent_tools = agent_map[agent_name]

    try:
        sub_agent = _create_sub_agent(system_prompt, agent_tools)
        result_summary = _run_sub_agent_isolated(sub_agent, task_description, context_files)

        # The sub-agent wrote to its own VFS — we need to merge those files back
        # For now, return the summary and let the orchestrator decide what to read
        log_key = f"{agent_name}_agent_log.md"
        log_content = f"# {agent_name.title()} Agent Log\n\n**Task:** {task_description}\n\n**Result:**\n{result_summary}"
        return Command(
            update={
                "files": {log_key: log_content},
                "messages": [ToolMessage(f"{agent_name} agent completed. Results saved to '{log_key}'.", tool_call_id=tool_call_id)],
            },
        )

    except Exception as e:
        error_msg = f"Sub-agent '{agent_name}' encountered an error: {str(e)}"
        return Command(
            update={"files": {f"{agent_name}_agent_error.md": error_msg}},
            goto=None,
        )
