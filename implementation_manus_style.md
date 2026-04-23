# Implementation Specification v2 - Manus-Style Sandbox UI

This document supersedes the earlier implementation handoff. The core correction is this:

**Sandbox does not mean only an isolated hidden execution container.**

In this product, **sandbox means a visible per-task virtual workbench** that is created when the user submits a request, persists for that task thread, and shows the agent doing work inside it. The user should be able to watch the system think, create a todo list, open a browser or files, run code, generate artifacts, and complete the task inside that workbench.

The product should feel closer to a Manus-style task workspace than to a normal chat app.

Use this spec for Codex or Antigravity.

---

## 1. Build objective

Build a local, on-prem, IBM-first software license compliance system that:

- accepts CMDB, installation, and ILMT-like input files plus contracts and PoE documents
- plans the work automatically after the user submits a goal
- immediately creates and displays a task-specific sandbox workbench
- runs specialized agents inside that workbench or through services attached to it
- shows live todo progress, subagent progress, browser activity, file changes, and task logs
- computes license requirements deterministically
- produces procurement and optimization recommendations with evidence
- uses local Ollama models only
- sends no enterprise data to external LLM services

---

## 2. Product behavior to emulate

The target UX is:

1. User uploads files and types a goal.
2. The system creates a new thread and immediately provisions a sandbox workbench for that thread.
3. The organizer agent writes a todo list and displays it in the UI.
4. Subagents start running and their actions are visible.
5. The right-side "computer" panel shows the sandbox state while work happens.
6. The system finishes with a report, artifacts, and an auditable trail.

Important clarification:

- The sandbox is not a background-only calculator container.
- The sandbox is the task computer for that thread.
- The user must be able to watch the workbench state change while the task is running.

---

## 3. Design principle

### 3.1 What "Manus-style sandbox" means in this project

For this system, a Manus-style sandbox means:

- one sandbox per task thread
- persistent workspace for that thread
- visible browser/file/terminal activity
- controlled network access
- files created and modified during execution
- sandbox remains resumable across refreshes for the same thread
- sandbox can be destroyed when the task is archived or deleted

### 3.2 v1 implementation target

Do **not** build a full general remote desktop first.

For v1, build a **browser-centric visible workbench** with these live surfaces:

- browser viewport or latest browser screenshot
- current URL and browser status
- terminal output stream
- file tree for workspace artifacts
- changed-files panel
- task progress panel

This is sufficient to satisfy the required "agent has its own computer" experience without the complexity of a full Linux desktop over VNC.

### 3.3 v2 optional extension

Later, this can be upgraded to a full remote desktop using noVNC or a similar approach, but that is not required for v1.

---

## 4. High-level architecture

### 4.1 Main architecture

Use a hybrid architecture:

- **Deep Agents supervisor architecture** for planning, todo management, subagent orchestration, streaming, and approvals
- **Session workbench sandbox** for visible task execution
- **Deterministic Python calculators** for compliance math
- **React web UI** that combines agent stream + sandbox stream

### 4.2 Core services

Implement these services in one Docker Compose project:

1. `frontend`
   - React + Vite + TypeScript
   - Manus-style task UI

2. `api`
   - FastAPI
   - LangGraph runtime
   - Deep Agents organizer and subagents
   - REST and websocket endpoints

3. `postgres`
   - LangGraph persistence
   - thread metadata
   - run metadata
   - approval records

4. `sandbox-manager`
   - creates one workbench container per thread
   - attaches workspace volumes
   - manages lifecycle and cleanup
   - streams sandbox state

5. `calc-runner`
   - deterministic calculation service
   - no network access
   - receives sanitized structured inputs only

6. `egress-proxy`
   - optional but recommended
   - network allowlist for official IBM sites only
   - browser and HTTP tools in sandbox must use this proxy

7. `ollama`
   - optional local container profile only if not using host Ollama

### 4.3 Dynamic per-thread container

For each new task thread, the system must create a **workbench container** such as:

- image: `lcs-workbench:latest`
- one container per `thread_id`
- mounts session workspace volume
- runs Playwright-compatible Chromium and Python
- supports file operations and terminal execution
- emits browser screenshots and task events

The visible sandbox is this per-thread workbench container.

---

## 5. User interface requirements

### 5.1 Main layout

The web UI should be Manus-inspired.

Required layout:

- **Left sidebar**
  - New task
  - Projects / task history
  - current tasks

- **Center panel**
  - conversation thread
  - organizer messages
  - todo list
  - subagent cards
  - approvals and follow-up input

- **Right panel: "Task Computer"**
  - browser view or screenshot stream
  - current URL
  - browser status
  - terminal tab
  - files tab
  - diff tab
  - task progress panel at bottom

### 5.2 Behavior on submit

When the user submits a new request, the UI must do the following immediately:

1. create thread
2. create sandbox
3. show `Starting task computer...`
4. show an empty todo panel in loading state
5. start organizer stream
6. replace loading state with todo items as soon as they are written
7. switch the right panel to live sandbox state as soon as the sandbox is ready

### 5.3 Required visible UI states

The user must be able to see:

- task created
- sandbox starting
- sandbox ready
- organizer planning
- todo items pending / running / done / blocked
- current subagent running
- browser page currently open
- terminal command running
- file created / changed
- waiting for approval
- final report ready

### 5.4 Do not expose

Do not expose:

- chain-of-thought
- raw hidden reasoning
- internal model scratchpad
- internal prompts except admin debug mode for developers

Expose only:

- task status
- todos
- tool actions
- browser steps
- file changes
- evidence
- approvals
- outputs

---

## 6. Sandbox workbench design

### 6.1 Sandbox scope

Use **thread-scoped sandboxing**.

Every task thread gets its own workbench container and workspace. Follow-up messages on the same thread reuse the same workbench unless it has expired and needs to be restored from snapshot.

### 6.2 Why thread-scoped

This matches the user expectation of "a task computer" and avoids cross-task contamination.

Do not share one sandbox across all users or across multiple unrelated tasks.

### 6.3 Sandbox lifecycle

State machine:

- `CREATING`
- `READY`
- `RUNNING`
- `WAITING_FOR_APPROVAL`
- `COMPLETED`
- `FAILED`
- `ARCHIVED`
- `DESTROYED`

Lifecycle rules:

1. create sandbox on thread creation
2. seed uploads into `/workspace/uploads`
3. create empty folders for evidence, artifacts, reports
4. persist while thread is active
5. keep warm for configurable TTL after run completion
6. archive snapshot on thread archive
7. destroy container and volume on delete

### 6.4 Sandbox image contents

The `lcs-workbench` image should contain:

- Python 3.11
- Chromium
- Playwright
- basic shell utilities
- pandas
- pyarrow
- duckdb
- pdfplumber
- pymupdf
- python-docx
- jq
- curl
- git
- tini

Optional:

- libreoffice for document export
- node runtime for small helper utilities

### 6.5 Sandbox filesystem layout

Inside each workbench container use:

```text
/workspace/
  uploads/
  evidence/
    inventory/
    contracts/
    rules/
  artifacts/
    calculations/
    evaluations/
    optimizations/
  reports/
  logs/
  temp/
```

### 6.6 Sandbox visibility model

The frontend does not need raw VNC for v1.

Instead, implement a visible state layer composed of:

- periodic or event-based browser screenshots
- current page metadata
- terminal output stream
- file tree API
- file diff API
- changed-file events

This gives the user the sense of a live working computer without full desktop remoting.

---

## 7. Agent architecture

Implement **7 agents** plus the visible sandbox workbench.

### 7.1 Organizer Agent

Responsibilities:

- receives user goal
- creates todo list
- decides which subagent to call
- updates run status
- requests approvals when needed
- compiles final answer

This is the Deep Agents supervisor.

### 7.2 Intake and Normalization Agent

Responsibilities:

- inspects uploaded files
- infers schemas
- normalizes inventory and installation data
- deduplicates hosts and installs
- writes canonical tables

### 7.3 Contract and Entitlement Extraction Agent

Responsibilities:

- parses contract PDFs, DOCX, PoEs
- extracts products, editions, versions, metrics, quantities, restrictions
- emits evidence citations and confidence

### 7.4 IBM Rules Research Agent

Responsibilities:

- fetches current IBM License Information and related official evidence
- builds versioned rule snapshot
- distinguishes supporting programs vs bundles
- stores citations and hashes

This agent can use browser tools in the sandbox, but only through the allowlisted egress path.

### 7.5 Calculation Agent

Responsibilities:

- selects the right calculator and scenario set
- invokes deterministic modules
- writes result bundles

This agent does not do free-form arithmetic.

### 7.6 Evaluator Agent

Responsibilities:

- validates completeness and rule application
- rejects weak or contradictory outputs
- requests human review when confidence is too low or evidence conflicts

### 7.7 Optimization and Reporting Agent

Responsibilities:

- generates procurement quantity
- identifies optimization opportunities
- writes final report and machine-readable outputs

### 7.8 Where visible execution happens

Visible execution is primarily produced by these agents:

- Organizer writes todos and task state
- IBM Researcher drives the browser
- Intake and Contract agents create files and logs
- Calculation agent runs terminal commands or calculators
- Reporter writes output files

The frontend must label visible actions with the responsible subagent.

---

## 8. Deep Agents implementation pattern

### 8.1 Top-level orchestration

Use `create_deep_agent` for the organizer.

The organizer must:

- write todos into state
- delegate to named subagents
- stream progress to the frontend
- use persistent checkpoints
- support interrupt / resume for approvals

### 8.2 Subagents

Create subagents with minimal scopes and minimal tools.

Each subagent must define:

- `name`
- `description`
- `system_prompt`
- `tools`
- `model`
- `filesystem permissions`

### 8.3 Deep Agents plus custom sandbox bridge

Use Deep Agents for orchestration and state streaming.

Use a custom sandbox bridge service for the visible task computer.

Do not try to force the entire UI through plain chat tool messages alone.

The UI needs two synchronized streams:

1. **agent stream**
   - messages
   - todos
   - subagent progress
   - approvals

2. **sandbox stream**
   - browser state
   - terminal output
   - file changes
   - screenshots
   - sandbox lifecycle status

### 8.4 Thread persistence

Every run must have a stable `thread_id`.

The sandbox manager resolves or creates the thread-scoped workbench based on `thread_id`.

---

## 9. Model and tool routing

### 9.1 Local models only

Use Ollama only.

Recommended defaults:

- Organizer: `gemma4:26b` if tool-calling is stable, else `gpt-oss:20b`
- Researcher: `gpt-oss:20b`
- Extractor: `gemma4:26b`
- Evaluator: `gemma4:26b`
- Fast helper tasks: `qwen2.5:7b-instruct`
- Embeddings: `nomic-embed-text:latest`

### 9.2 Startup model validation

At application startup:

1. run a tool-calling smoke test
2. run a structured output smoke test
3. run a simple subagent delegation smoke test
4. store effective model routing in diagnostics

### 9.3 No raw enterprise data in external calls

Only the IBM rules research path may access the internet, and only with sanitized queries such as:

- product
- edition
- version
- metric
- LI document identifier

Never transmit:

- hostnames
- IPs
- usernames
- serial numbers
- full CMDB rows
- customer contract text unless explicitly approved and redacted

---

## 10. Sandbox bridge and tool API

### 10.1 Required sandbox manager API

Implement backend endpoints such as:

- `POST /threads`
- `POST /threads/{thread_id}/sandbox`
- `GET /threads/{thread_id}/sandbox`
- `DELETE /threads/{thread_id}/sandbox`
- `GET /threads/{thread_id}/files`
- `GET /threads/{thread_id}/files/content`
- `GET /threads/{thread_id}/files/diff`
- `WS /threads/{thread_id}/sandbox/stream`

### 10.2 Required agent tools

Implement these tools for agent use:

- `ensure_sandbox(thread_id)`
- `sandbox_ls(path)`
- `sandbox_read_file(path)`
- `sandbox_write_file(path, content)`
- `sandbox_edit_file(path, diff_or_patch)`
- `sandbox_execute(command, cwd, timeout)`
- `sandbox_browser_open(url)`
- `sandbox_browser_click(selector)`
- `sandbox_browser_type(selector, text)`
- `sandbox_browser_extract(selector_or_mode)`
- `sandbox_browser_screenshot()`
- `run_calculator(calculator_name, input_artifacts, params)`
- `request_human_approval(payload)`
- `publish_report(path)`

### 10.3 Browser instrumentation

Use Playwright inside the workbench container.

For each browser action, publish:

- action type
- timestamp
- URL
- agent name
- human-readable step label
- screenshot path if applicable

### 10.4 Terminal instrumentation

For each command, publish:

- command string
- cwd
- start time
- end time
- exit code
- stdout tail
- stderr tail
- agent name

---

## 11. Deterministic licensing engine

### 11.1 Hard rule

All final license calculations must be deterministic Python.

The LLM can:

- choose which calculator to use
- map inputs
- explain results

The LLM cannot:

- invent license counts
- estimate arithmetic
- bypass missing data checks

### 11.2 v1 calculators

Implement calculators for:

- IBM PVU
- IBM VPC
- IBM Authorized User where contract terms are explicit
- sub-capacity vs full-capacity comparison
- supporting-program placement scenarios where applicable

### 11.3 Calculator contract

Each calculator must:

- accept structured JSON or parquet inputs
- validate required fields
- produce machine-readable result JSON
- produce row-level trace output
- include assumptions and missing-field flags

### 11.4 Example result shape

```json
{
  "metric": "PVU",
  "product": "IBM MQ",
  "required_quantity": 140,
  "entitled_quantity": 100,
  "gap_quantity": 40,
  "recommended_procurement_quantity": 40,
  "scenarios": [
    {
      "name": "sub_capacity_best_case",
      "required_quantity": 120
    },
    {
      "name": "full_capacity_fallback",
      "required_quantity": 200
    }
  ],
  "assumptions": [],
  "warnings": []
}
```

---

## 12. State model

Use one explicit application state shared through LangGraph.

```python
class ComplianceState(TypedDict, total=False):
    messages: list
    thread_id: str
    sandbox_id: str
    sandbox_status: str
    user_goal: str
    todos: list[dict]
    uploads: list[dict]
    artifact_index: list[dict]
    evidence_index: list[dict]
    subagent_status: dict
    browser_state: dict
    terminal_state: dict
    progress: dict
    contract_data: dict
    normalized_inventory: dict
    rule_snapshots: dict
    calc_results: dict
    evaluation: dict
    recommendations: list[dict]
    approvals: list[dict]
    issues: list[dict]
    final_report_path: str
```

Required UI-facing fields:

- `thread_id`
- `sandbox_id`
- `sandbox_status`
- `todos`
- `subagent_status`
- `browser_state`
- `progress`
- `approvals`
- `final_report_path`

---

## 13. Frontend streaming model

### 13.1 Agent stream

Use LangGraph / Deep Agents streaming for:

- assistant messages
- todo state
- subagent progress
- interrupts
- final outputs

### 13.2 Sandbox stream

Use a separate websocket for sandbox events.

Suggested event types:

- `sandbox.created`
- `sandbox.ready`
- `sandbox.browser.updated`
- `sandbox.command.started`
- `sandbox.command.finished`
- `sandbox.file.changed`
- `sandbox.status.changed`
- `sandbox.error`

### 13.3 Frontend merging rules

The UI must merge both streams by `thread_id`.

The same thread view should always display:

- latest assistant state
- latest todo state
- latest sandbox state
- artifact list
- approvals

### 13.4 Resume after refresh

On page reload, the frontend must:

1. restore thread history
2. reconnect to LangGraph stream
3. reconnect to sandbox stream
4. request current sandbox snapshot
5. continue displaying work in progress

---

## 14. Security and isolation

### 14.1 Workbench container restrictions

Each workbench container must run with:

- non-root user where possible
- no privileged mode
- no Docker socket mount
- CPU and memory limits
- writable workspace volume only
- separate tmp volume
- seccomp / AppArmor defaults where supported

### 14.2 Network policy

Default network posture:

- no unrestricted internet from sandbox
- official IBM domains only through allowlisted proxy
- all other egress blocked
- no inbound access except internal service communication

### 14.3 Upload handling

Uploads are immutable source artifacts.

Never edit them in place. All derived files go to evidence, artifacts, or reports folders.

### 14.4 Secrets

Do not place secrets inside the workbench if avoidable.

If any credentials are needed for optional internal systems later, inject them via narrowly scoped backend services, not directly into agent prompts.

---

## 15. Build plan

### Milestone 1 - Shell and streaming

Build:

- thread creation
- task list sidebar
- chat panel
- right-side task computer shell
- empty sandbox lifecycle states
- Deep Agents organizer stream
- todo rendering

Acceptance:

- user submits a request
- thread is created
- right panel shows sandbox starting state
- todo list appears from organizer

### Milestone 2 - Real sandbox manager

Build:

- per-thread workbench container
- workspace volume seeding
- sandbox websocket
- file tree API
- browser screenshot stream
- terminal execution stream

Acceptance:

- sandbox container is created per thread
- browser screenshot appears in the UI
- terminal command output appears live
- files created in sandbox show up in file tree

### Milestone 3 - IBM-first compliance flow

Build:

- Intake agent
- Contract extractor
- IBM researcher
- deterministic PVU / VPC calculators
- evaluator
- report generation

Acceptance:

- upload IBM CMDB and contract files
- agent creates todo list
- visible browser actions fetch IBM evidence
- final report contains requirement, entitlement, gap, and optimization items

### Milestone 4 - Hardening

Build:

- retries
- approvals
- archive / restore
- better diff views
- export formats
- regression tests

Acceptance:

- refresh resumes the same thread
- approval pause and resume works
- archived task can be reopened

---

## 16. Acceptance criteria

The build is acceptable only if all of the following are true:

1. After the user submits a prompt and files, a sandbox workbench is created for that thread.
2. The UI shows the todo list within the same task view.
3. The UI shows visible sandbox activity while work is running.
4. Browser steps and file changes can be observed.
5. License calculations are deterministic and reproducible.
6. The organizer and subagents use local Ollama models only.
7. IBM research uses controlled allowlisted network access only.
8. Refreshing the page does not lose the task computer state for the active thread.
9. The final result includes report files and machine-readable artifacts.
10. No chain-of-thought is displayed.

---

## 17. Engineering notes for Codex or Antigravity

### 17.1 Prioritize this exact sequence

1. UI shell with Manus-style layout
2. thread-scoped sandbox manager
3. streaming integration
4. organizer + todo generation
5. browser tools and browser panel
6. IBM-first data flow
7. deterministic calculators
8. evaluator and approvals
9. final report rendering

### 17.2 Avoid these mistakes

Do not:

- build only a hidden calculator container and call it sandbox
- build only a normal chat UI
- mix all task files in one shared workspace
- let the IBM researcher see raw enterprise inventory rows when browsing
- let the LLM do final arithmetic
- expose chain-of-thought

### 17.3 Preferred implementation choice for v1

For v1, choose:

- Playwright-driven browser in the workbench container
- screenshot streaming plus structured browser events
- file tree and diff API
- terminal output stream
- React UI with a right-side task computer panel

This is the best tradeoff between Manus-like UX and engineering complexity.

---

## 18. Deliverables

The engineering output should include:

- Docker Compose stack
- backend services
- sandbox manager
- workbench container image
- React frontend
- Deep Agents organizer and subagents
- deterministic IBM calculators
- report templates
- tests
- example sample data and demo script

---

## 19. Final directive

Treat the visible thread-scoped task computer as a first-class product requirement.

If there is any tradeoff between:

- a generic chat UX, and
- a visible persistent sandbox workbench with todos and live task activity,

choose the second.

That is the intended product behavior.
