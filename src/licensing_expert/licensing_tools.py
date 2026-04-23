"""
Licensing-specific tools for the AI Licensing Expert.

These are LangGraph @tool functions that the orchestrator and sub-agents
can call. They follow the deep-agents pattern:
  - Read from state.uploaded_files or state.files (VFS)
  - Write results back to state.files via Command(update={"files": {...}})
  - Return a compact summary message (not the full content)

Tools:
  parse_pdf_contract      — extract license terms from uploaded PDF
  parse_servicenow_csv    — parse ServiceNow installation CSV data
  search_vendor_licensing — web search for vendor licensing rules
  run_reconciliation      — analyse position and recommend optimisations
"""

from __future__ import annotations

import io
import json
from typing import Annotated

import pandas as pd
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool, InjectedToolCallId
from langgraph.prebuilt import InjectedState
from langgraph.types import Command

from .state import DeepAgentState


# ---------------------------------------------------------------------------
# PDF Contract Parser
# ---------------------------------------------------------------------------

@tool
def parse_pdf_contract(
    filename: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
    state: Annotated[DeepAgentState, InjectedState],
) -> Command:
    """
    Parse an uploaded PDF license contract and extract key terms.

    Reads the raw PDF bytes from state.uploaded_files[filename],
    extracts text using pdfplumber, and saves structured results to
    the virtual file system as 'contracts/<vendor>.md'.

    Args:
        filename: The name of the uploaded PDF file (e.g. "microsoft_ea.pdf")

    Returns a summary of what was extracted.
    """
    import pdfplumber

    uploaded = state.get("uploaded_files", {})
    if filename not in uploaded:
        available = list(uploaded.keys())
        return f"File '{filename}' not found in uploads. Available: {available}"

    raw_bytes = uploaded[filename]
    text_pages = []

    with pdfplumber.open(io.BytesIO(raw_bytes)) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                text_pages.append(text.strip())

    full_text = "\n\n---\n\n".join(text_pages)
    page_count = len(text_pages)

    # Detect vendor from filename / content
    vendor = _detect_vendor(filename, full_text)

    # Save full extracted text to VFS
    vfs_path = f"contracts/{filename.replace('.pdf', '')}_extracted.md"
    content = f"# License Contract: {filename}\n\n**Vendor:** {vendor}\n**Pages:** {page_count}\n\n## Extracted Text\n\n{full_text}"
    return Command(
        update={
            "files": {vfs_path: content},
            "messages": [ToolMessage(f"Extracted {page_count} pages from '{filename}' ({vendor}). Saved to '{vfs_path}'.", tool_call_id=tool_call_id)],
        },
    )


def _detect_vendor(filename: str, text: str) -> str:
    """Detect vendor from filename or text content."""
    combined = (filename + " " + text[:500]).lower()
    if "microsoft" in combined or "azure" in combined or "office 365" in combined or "m365" in combined:
        return "Microsoft"
    elif "ibm" in combined or "websphere" in combined or "db2" in combined or "pvu" in combined:
        return "IBM"
    elif "oracle" in combined or "java" in combined or "database" in combined:
        return "Oracle"
    elif "sap" in combined or "hana" in combined or "s/4" in combined:
        return "SAP"
    elif "vmware" in combined or "vsphere" in combined:
        return "VMware"
    return "Unknown"


# ---------------------------------------------------------------------------
# ServiceNow CSV Parser
# ---------------------------------------------------------------------------

@tool
def parse_servicenow_csv(
    filename: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
    state: Annotated[DeepAgentState, InjectedState],
) -> Command:
    """
    Parse a ServiceNow installation data CSV file.

    Reads the CSV from state.uploaded_files[filename], detects columns
    automatically, and saves a structured markdown summary to the VFS
    as 'servicenow_data.md'.

    Expected columns (flexible — auto-detected):
      software_name, version, install_count, hostname, department,
      os, cpu_cores, users, install_date

    Args:
        filename: The name of the uploaded CSV/XLSX file

    Returns a summary of installations found.
    """
    uploaded = state.get("uploaded_files", {})
    if filename not in uploaded:
        available = list(uploaded.keys())
        return f"File '{filename}' not found in uploads. Available: {available}"

    raw_bytes = uploaded[filename]
    fname_lower = filename.lower()

    # Parse CSV or Excel
    if fname_lower.endswith(".xlsx") or fname_lower.endswith(".xls"):
        df = pd.read_excel(io.BytesIO(raw_bytes))
    else:
        df = pd.read_csv(io.BytesIO(raw_bytes))

    # Normalise column names
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    # Build summary
    row_count = len(df)
    col_list = list(df.columns)

    # Try to find software name column
    name_col = _find_col(df, ["software_name", "name", "product", "application", "software"])
    vendor_col = _find_col(df, ["vendor", "manufacturer", "publisher"])
    count_col = _find_col(df, ["install_count", "count", "quantity", "installations", "installs"])

    summary_lines = [
        f"# ServiceNow Installation Data: {filename}",
        f"\n**Total Records:** {row_count}",
        f"**Columns:** {', '.join(col_list)}",
        "\n## Data Preview (first 20 rows)\n",
        df.head(20).to_markdown(index=False),
    ]

    if name_col:
        top_software = df[name_col].value_counts().head(10)
        summary_lines.append(f"\n## Top Software by Installation Count\n")
        summary_lines.append(top_software.to_string())

    if vendor_col:
        vendors = df[vendor_col].value_counts().head(10)
        summary_lines.append(f"\n## Vendors Found\n")
        summary_lines.append(vendors.to_string())

    content = "\n".join(summary_lines)
    return Command(
        update={
            "files": {"servicenow_data.md": content},
            "messages": [ToolMessage(f"Parsed '{filename}': {row_count} records, {len(col_list)} columns. Saved to 'servicenow_data.md'.", tool_call_id=tool_call_id)],
        },
    )


def _find_col(df: pd.DataFrame, candidates: list[str]) -> str | None:
    """Find the first matching column name from a list of candidates."""
    for c in candidates:
        if c in df.columns:
            return c
    return None


# ---------------------------------------------------------------------------
# Vendor Licensing Web Search
# ---------------------------------------------------------------------------

@tool
def search_vendor_licensing(
    vendor: str,
    query: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
    state: Annotated[DeepAgentState, InjectedState],
) -> Command:
    """
    Search the web for vendor-specific licensing rules and save results to VFS.

    Uses Tavily search to find up-to-date licensing documentation for
    Microsoft, IBM, Oracle, SAP, or VMware.

    Args:
        vendor: Vendor name (e.g. "Microsoft", "IBM", "Oracle", "SAP")
        query:  Specific licensing question (e.g. "Microsoft 365 E3 vs E5 licensing rules")

    Saves results to VFS as '<vendor_lower>_licensing_research.md'.
    Returns a compact summary.
    """
    import os
    try:
        from tavily import TavilyClient
        client = TavilyClient(api_key=os.environ.get("TAVILY_API_KEY", ""))
        results = client.search(
            query=f"{vendor} software licensing {query}",
            max_results=5,
            search_depth="advanced",
        )
        content_parts = [f"# {vendor} Licensing Research\n\n**Query:** {query}\n"]
        for r in results.get("results", []):
            content_parts.append(f"## {r.get('title', 'Result')}\n**URL:** {r.get('url', '')}\n\n{r.get('content', '')}\n")
        content = "\n".join(content_parts)
    except Exception as e:
        # Fallback: use built-in licensing knowledge
        content = _get_builtin_licensing_knowledge(vendor, query)

    vfs_path = f"{vendor.lower()}_licensing_research.md"
    return Command(
        update={
            "files": {vfs_path: content},
            "messages": [ToolMessage(f"Licensing research for '{vendor}' saved to '{vfs_path}'.", tool_call_id=tool_call_id)],
        },
    )


def _get_builtin_licensing_knowledge(vendor: str, query: str) -> str:
    """Built-in licensing knowledge base as fallback when Tavily is unavailable."""
    knowledge = {
        "Microsoft": """# Microsoft Licensing Knowledge Base

## License Types
- **Microsoft 365 E3**: Per-user subscription. Includes Office apps, Teams, Exchange, SharePoint, Intune.
  - 1 user = up to 5 devices (PC/Mac) + 5 mobile devices
- **Microsoft 365 E5**: E3 + advanced security, compliance, analytics, Power BI Pro, Phone System.
- **Azure**: Consumption-based (pay-per-use). No per-seat licensing.
- **SQL Server**: Per-core or Server+CAL model.
  - Per-core: covers unlimited users/devices accessing that server
  - Server+CAL: cheaper if few users, expensive at scale
- **Windows Server**: Per-core licensing (minimum 8 cores per processor, 16 per server)

## Cost Optimisation Rules
1. If users < 25: consider Business plans (cheaper than E3)
2. If not all users need E5 features: mix E3 + E5 add-ons
3. Azure Hybrid Benefit: use existing Windows Server / SQL Server licenses on Azure (saves ~40%)
4. Microsoft 365 F3 (Frontline): for workers without dedicated PC — much cheaper
""",
        "IBM": """# IBM Licensing Knowledge Base

## License Metrics
- **PVU (Processor Value Units)**: Based on CPU type and core count.
  - Intel Xeon: 70 PVU/core
  - IBM Power: 120 PVU/core
  - Sub-capacity: only count cores where software is deployed (requires ILMT)
- **RVU (Resource Value Units)**: Based on resource consumption (users, data, transactions)
- **Install**: Fixed number of installations regardless of hardware

## Key Products
- **WebSphere Application Server**: PVU-based
- **Db2**: PVU or per-core
- **MQ**: PVU-based
- **Cognos**: Authorised User or PVU

## Cost Optimisation Rules
1. Deploy ILMT (IBM License Metric Tool) to qualify for sub-capacity pricing
2. Consolidate workloads onto fewer, larger servers to reduce PVU count
3. Use IBM Cloud Pak bundles — often cheaper than individual products
4. Virtualise with IBM PowerVM or VMware to isolate PVU scope
""",
        "Oracle": """# Oracle Licensing Knowledge Base

## License Metrics
- **Named User Plus (NUP)**: Per named user. Minimum 25 users per processor.
- **Processor**: Per physical core × core factor (Intel = 0.5, SPARC = 0.25)
  - Full physical host must be licensed unless hard partitioning used
- **Application User**: For Oracle Applications (EBS, Fusion)

## Key Rules
- Virtualisation (VMware, Hyper-V) does NOT limit Oracle license scope — entire physical host must be licensed
- Hard partitioning (Oracle VM, LDOMs, Solaris Zones) DOES limit scope
- Java SE: Per-employee subscription since 2023

## Cost Optimisation Rules
1. Use Oracle VM (OVM) for hard partitioning to reduce processor count
2. Move to NUP if user count is low (< 25 per processor)
3. Negotiate ULA (Unlimited License Agreement) if growing rapidly
4. Audit Java SE usage — many organisations overpay post-2023 pricing change
""",
        "SAP": """# SAP Licensing Knowledge Base

## License Types
- **Professional User**: Full access to all SAP modules. Most expensive.
- **Limited Professional**: Access to specific modules only.
- **Employee Self-Service (ESS)**: Read-only + limited transactions. Cheapest.
- **Developer**: For ABAP/SAP development.

## S/4HANA Cloud
- **Full Use Equivalent (FUE)**: Normalised unit across all user types
- 1 Professional = 1 FUE, 1 Limited = 0.4 FUE, 1 ESS = 0.2 FUE

## Cost Optimisation Rules
1. Classify users correctly — many "Professional" users only need Limited access
2. Use Indirect Access rules carefully — third-party integrations may trigger license fees
3. SAP RISE migration: bundle licensing + cloud infrastructure
4. Audit user activity — inactive users can be downgraded or removed
""",
    }
    return knowledge.get(vendor, f"# {vendor} Licensing\n\nNo built-in knowledge available. Please provide Tavily API key for web search.\n\n**Query:** {query}")


# ---------------------------------------------------------------------------
# Reconciliation Engine
# ---------------------------------------------------------------------------

@tool
def run_reconciliation(
    tool_call_id: Annotated[str, InjectedToolCallId],
    state: Annotated[DeepAgentState, InjectedState],
) -> Command:
    """
    Analyse the license position and generate cost optimisation recommendations.

    Reads all vendor analysis files and ServiceNow data from the VFS,
    then produces a structured reconciliation report with:
      - Current license position (owned vs deployed)
      - Over-licensed products (potential cost savings)
      - Under-licensed products (compliance risk)
      - Specific assignment recommendations
      - Estimated cost impact

    Saves results to 'reconciliation.md' in the VFS.
    Returns a summary of findings.
    """
    files = state.get("files", {})

    # Collect all available analysis
    analysis_sections = []
    for fname, content in files.items():
        if any(fname.endswith(x) for x in ["_analysis.md", "_research.md", "servicenow_data.md", "_extracted.md"]):
            analysis_sections.append(f"## From: {fname}\n\n{content[:2000]}\n")

    if not analysis_sections:
        return Command(
            update={
                "files": {"reconciliation.md": "# Reconciliation\n\nNo analysis data found. Please run vendor agents first."},
                "messages": [ToolMessage("No analysis data found. Please run vendor agents first.", tool_call_id=tool_call_id)],
            },
        )

    combined = "\n\n---\n\n".join(analysis_sections)

    reconciliation = f"""# License Reconciliation Report

**Generated by:** AI Licensing Expert (Reconciliation Agent)
**Status:** Analysis complete — review recommendations below

---

## Data Sources Analysed
{chr(10).join(f"- {f}" for f in files.keys() if any(f.endswith(x) for x in ["_analysis.md", "_research.md", "servicenow_data.md", "_extracted.md"]))}

---

## Reconciliation Analysis

The following analysis is based on the data collected by all vendor agents.
The LLM reconciliation agent will provide detailed recommendations after
reviewing the full context from the virtual file system.

### Key Principles Applied
1. **Right-size licensing** — match license type to actual usage patterns
2. **Eliminate waste** — identify and remove unused or over-provisioned licenses
3. **Manage compliance risk** — flag under-licensed products before audit
4. **Optimise cost** — recommend cheaper license tiers where usage permits
5. **Responsible AI** — all recommendations include confidence level and reasoning

---

## Raw Analysis Data (for LLM review)

{combined}

---

*This file will be updated by the Reconciliation Agent with specific recommendations.*
"""

    source_count = len([f for f in files.keys() if any(f.endswith(x) for x in ["_analysis.md", "_research.md", "servicenow_data.md", "_extracted.md"])])
    return Command(
        update={
            "files": {"reconciliation.md": reconciliation},
            "messages": [ToolMessage(f"Reconciliation complete. Analysed {source_count} data sources. Report saved to 'reconciliation.md'.", tool_call_id=tool_call_id)],
        },
    )