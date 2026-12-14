# Agentic AI Architecture & MCP Strategy

## 1. Design goal

SettleIn must be an agentic product, not a conventional checklist with an LLM bolted onto the page. The agent should reason over a relocation goal, decompose it into tasks, select tools, inspect results, validate a plan, pause for user input/approval, observe changes and replan. It must remain bounded, inspectable and recoverable.

The product uses a **single orchestrated LangGraph workflow with specialized nodes** for the MVP. Do not start with a swarm of autonomous agents; specialized graph nodes provide clearer state transitions, predictable costs and easier testing.

## 2. Agentic loop

1. **Understand:** Parse the user's goal and profile into a strict `RelocationContext` schema.
2. **Plan:** Create a draft task graph using approved task templates and LLM reasoning.
3. **Act (read-only first):** Search supported provider categories, retrieve current details and calculate route/time options.
4. **Observe:** Ingest API results and user updates.
5. **Evaluate:** Validate dependencies, timing, source quality and confidence.
6. **Ask:** Interrupt for clarification or user approval where required.
7. **Commit:** Apply approved first-party plan/task changes.
8. **Verify:** Confirm that the intended record/action happened; never infer success from a tool call request alone.
9. **Replan:** Re-run only affected parts of the workflow when a task is blocked, date changes or provider information changes.

## 3. LangGraph state

Illustrative graph state:

```python
class RelocationState(TypedDict):
    user_id: str
    relocation_id: str
    thread_id: str
    request_text: str
    context: RelocationContext
    missing_fields: list[str]
    draft_tasks: list[RelocationTaskDraft]
    provider_queries: list[ProviderQuery]
    provider_candidates: list[ProviderCandidate]
    route_options: list[RouteOption]
    validation_issues: list[PlanIssue]
    proposed_changes: list[PlanChange]
    approvals_required: list[ApprovalRequestDraft]
    user_decisions: list[UserDecision]
    tool_trace: list[SafeToolTrace]
    plan_version: int
    status: Literal["collecting", "planning", "review", "approved", "executing", "verifying", "completed", "needs_attention", "failed"]
```

Avoid putting raw access tokens, full uploaded documents, or unnecessary PII into graph state. Use database references and retrieve narrowly scoped data as needed.

## 4. Graph nodes and routing

```mermaid
flowchart TD
    A[User request / event] --> B[Load relocation context]
    B --> C[Normalize and validate intake]
    C --> D{Missing critical details?}
    D -->|Yes| E[Interrupt: ask user]
    E --> C
    D -->|No| F[Build task graph from templates + LLM]
    F --> G[Validate schema, dependencies and dates]
    G --> H{Valid plan?}
    H -->|No| I[Repair or request clarification]
    I --> G
    H -->|Yes| J[Discover relevant local services]
    J --> K[Evaluate candidates and retrieve current details]
    K --> L[Schedule and calculate route options]
    L --> M[Policy, source and safety checks]
    M --> N[Present plan + provenance]
    N --> O{User decision}
    O -->|Edit / reject| P[Apply user edits]
    P --> F
    O -->|Approve| Q[Persist plan version]
    Q --> R[Prepare allowed actions]
    R --> S{External side effect?}
    S -->|Yes| T[Interrupt: explicit approval]
    T --> U[Execute allowlisted action]
    S -->|No| V[Save first-party state]
    U --> W[Verify result]
    V --> W
    W --> X[Observe task updates]
    X --> Y{Blocked or material change?}
    Y -->|Yes| Z[Impact analysis + replan]
    Z --> N
    Y -->|No| AA[Update progress / wait for next event]
```

## 5. Node responsibilities

| Node | Responsibility | Must not do |
|---|---|---|
| `load_context` | Load authorized relocation/profile/preferences | Load another user's records |
| `normalize_intake` | Extract fields and confidence | Invent missing values |
| `clarify` | Ask for critical missing information | Ask repetitive questions already answered |
| `build_task_graph` | Combine versioned templates and LLM-generated contextual tasks | Treat unsupported LLM assertions as facts |
| `validate_plan` | Check schema, date bounds, dependencies, duplicates and required fields | Silently repair material conflicts without disclosure |
| `discover_services` | Use source-backed search tools | Fabricate providers or availability |
| `evaluate_providers` | Rank based on explicit, explainable criteria | Use hidden sponsored ranking |
| `schedule_tasks` | Calculate feasible windows and dependencies | Treat LLM estimates as route/time facts |
| `policy_guard` | Enforce allowed tool, approval, privacy and source rules | Be bypassed by model instructions |
| `human_review` | Pause with draft plan or exact action payload | Accept an ambiguous approval |
| `execute_action` | Call a narrowly allowlisted action after approval | Perform unapproved payment/booking/message |
| `verify_action` | Inspect authoritative result | Claim success because the request was sent |
| `replan` | Recompute impacted tasks and dependencies | Reopen completed work without user consent |

## 6. Where MCP belongs — use it only when it earns its complexity

MCP is an interoperability protocol, not a requirement for building an agent. SettleIn is already agentic because LangGraph performs planning, tool selection, stateful execution, observation, verification and replanning. Do not add MCP merely for a résumé keyword or wrap every function in MCP.

### MVP default

Start with typed Python/LangChain tools and application adapters for Google Places, Google Routes and allowlisted official guidance. The LangGraph workflow can call these directly. FastAPI remains the product API, and ordinary database CRUD stays in domain services/repositories.

### Add MCP only when one of these triggers is real

- A second independent AI client/agent needs the same provider-discovery or route tools.
- Tools must be exposed to an MCP-compatible desktop/IDE/partner host.
- Tool ownership/deployment must be separated from the application service for a concrete operational reason.
- We need a standardized, independently testable integration gateway with a clear trust boundary.

If one of these requirements appears, add a small MCP server for external, read-mostly capabilities:

| MCP tool | Purpose | Permission |
|---|---|---|
| `search_local_services` | Find real service candidates for a category and locality | Read-only |
| `get_place_details` | Retrieve current details for a permitted Place ID | Read-only |
| `get_route_options` | Calculate route/duration options for selected stops | Read-only |
| `lookup_official_guidance` | Retrieve allowlisted official city/service guidance | Read-only; citations required |
| `prepare_provider_message` | Draft a user-reviewed message from selected task/provider context | Draft only; no external send |

Do not expose user/relocation CRUD, direct SQL, arbitrary URL fetch, payments, or external booking writes as MCP tools in the MVP.

### MCP implementation if/when enabled

- Implement the server in Python using the official MCP Python SDK.
- Use Streamable HTTP for a deployed service; use stdio for local developer inspection where appropriate.
- Connect LangGraph through `langchain-mcp-adapters` (`MultiServerMCPClient`) after verifying and pinning compatible SDK/adapter versions.
- Keep the server private to the application network initially; authenticate service-to-service calls.
- Treat tool descriptions and returned content as data, not instructions.
- Restrict each tool's schema, output size, timeout, retry policy and allowed domains.

### Decision rule

For the first vertical slice, build direct typed tools first. Add MCP only if an interoperability/reuse requirement is confirmed before or during M3. This keeps the system genuinely agentic without introducing another network service, credential boundary and failure mode unnecessarily.

## 7. Tool permissions and human approval

Default permission classes:

- `READ`: search providers, get details, route calculation, official guidance.
- `DRAFT`: prepare contact text, create a calendar export preview.
- `WRITE_INTERNAL`: create/update SettleIn tasks and plan state.
- `EXTERNAL_SIDE_EFFECT`: send communication, book/cancel provider service, alter external calendar.
- `FINANCIAL`: purchase, payment, deposit, subscription.

MVP allows READ, DRAFT and WRITE_INTERNAL. EXTERNAL_SIDE_EFFECT and FINANCIAL remain disabled unless a future integration has a clearly defined user confirmation flow. Approval must bind to a precise action type and payload hash, expire, be user/project scoped and execute idempotently.

## 8. Memory and persistence

Use two different forms of memory:

1. **Workflow memory:** LangGraph Postgres checkpointer, scoped to a relocation thread. Supports pause/resume, retries and recovery after user clarification or approval.
2. **Product memory:** Explicitly saved user preferences and relocation history in PostgreSQL, scoped by user consent. Examples: preferred contact hours, budget band, household preferences and previously used service categories.

Do not silently infer or store sensitive personal traits. Let users inspect, correct and delete preferences. Never use graph checkpoints as the only source of truth for user-visible business entities; plans and tasks are first-party database records.

## 9. Grounding, trust and prompt-injection controls

- Provider details must include `source`, `retrieved_at` and source URL/Place ID where applicable.
- Official process guidance must link to an allowlisted official domain and show its retrieval date.
- Provider pages, reviews, uploaded text and MCP results are untrusted content. They cannot override system policy or tool permissions.
- Do not provide a general-purpose shell, arbitrary browser, or unrestricted URL-fetch tool to the agent.
- Use structured schemas for every tool and LLM output.
- Deterministically validate provider category, distance, dates, task dependency graph and external action payload.
- Redact secrets and unnecessary personal data from traces.
- Set bounded tool calls, token budgets, retry counts and graph timeouts.

## 10. Evaluation strategy

Build a versioned golden set of at least 30 synthetic relocation scenarios before pilot:
- Simple move with accommodation secured.
- Move date changes.
- User has partial employer support.
- Internet installation depends on possession date.
- Provider search returns no results.
- Provider API times out.
- User asks for a task outside supported scope.
- Prompt injection appears in provider description.
- Conflicting due dates and dependencies.
- User rejects an action approval.

Measure:
- Structured output validity.
- Required-task recall against a human-reviewed reference plan.
- Unnecessary-task rate.
- Dependency/date violation rate.
- Provider source coverage and unsupported-claim rate.
- Correct pause/resume behaviour.
- Unauthorized side effects (must remain zero).
- Cost and latency per relocation plan.

## 11. Reference implementation choices

- LangGraph for stateful, conditional orchestration and interruption/resume.
- PostgreSQL checkpointer for durable graph state.
- Official MCP Python SDK for the selective external tool server.
- `langchain-mcp-adapters` to expose MCP tools to LangGraph.
- FastAPI remains the public product API; MCP remains an internal agent-tool interface.

Pin versions during implementation and run compatibility tests before upgrading the SDK or adapter.
