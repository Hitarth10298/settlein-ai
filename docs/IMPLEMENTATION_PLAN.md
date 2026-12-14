# Implementation & Release Plan — SettleIn AI

## 1. Delivery approach

Build a vertical slice first: create relocation → generate plan → review/activate → discover a provider → shortlist → mark progress → replan. Every milestone should leave the application runnable and testable. Do not build a large static UI before backend contracts and data ownership are understood.

## 2. Proposed repository structure

```text
settlein-ai/
├── apps/
│   └── web/                    # Next.js responsive app
├── services/
│   ├── api/                    # FastAPI public API
│   └── mcp-local-services/     # Add only if MCP interoperability is justified
├── packages/
│   ├── contracts/              # OpenAPI and shared schemas
│   └── prompts/                # Versioned agent prompts and task templates
├── db/
│   ├── migrations/
│   └── seeds/
├── tests/
│   ├── api/
│   ├── agent-evals/
│   └── e2e/
├── infra/
│   ├── Dockerfile.api
│   ├── Dockerfile.mcp
│   └── docker-compose.yml
├── docs/
│   ├── PRD.md
│   ├── DATA_MODEL.md
│   ├── API_SPEC.md
│   ├── AGENT_ARCHITECTURE.md
│   └── IMPLEMENTATION_PLAN.md
├── .github/workflows/ci.yml
├── .env.example
├── .gitignore
└── README.md
```

## 3. Technology choices

| Layer | Recommendation | Notes |
|---|---|---|
| Web | Next.js + TypeScript + Tailwind | Responsive dashboard; accessible components |
| API | Python 3.11+ + FastAPI + Pydantic | Authenticated domain API |
| Workflow | LangGraph | Conditional graph, state, interrupts, resumable runs |
| Database | PostgreSQL | Source of truth and LangGraph checkpointer |
| ORM/migrations | SQLAlchemy 2 + Alembic | Explicit migrations and typed persistence |
| Queue | Start with a simple worker process; add Redis-backed queue if load requires it | Avoid premature infrastructure |
| MCP | Optional: official Python MCP SDK + `langchain-mcp-adapters` | Add only if a second MCP client or separate tool gateway is genuinely needed |
| Maps | Google Places API (New) + Routes API | Field masks, attribution, quota controls, policy review |
| LLM | Provider adapter supporting one selected model first | Choose after latency/cost/JSON-schema smoke tests |
| Observability | Structured logs + Langfuse or equivalent | Trace runs, tools, token/cost metrics; redact PII |
| Tests | Pytest + Playwright | API/agent/e2e coverage |
| Deploy | Docker on Railway or Render + managed PostgreSQL | Confirm account access, pricing and region before launch |

## 4. Milestones and exit criteria

### M0 — Product and technical setup

Deliverables:
- Confirm pilot city and service categories.
- Create repository and branch protection/CI baseline.
- Create environment variable contract and secret policy.
- Implement shared Pydantic schemas and API skeleton.

Exit criteria:
- App starts locally with Docker Compose.
- `/health/live` and `/health/ready` pass.
- CI installs dependencies, runs lint/type checks and tests.

### M1 — User, relocation and task foundation

Deliverables:
- Authentication integration.
- City configuration table.
- Relocation CRUD and onboarding screens.
- PostgreSQL migrations for users, projects, tasks and dependencies.
- Responsive dashboard with seeded demo project.

Exit criteria:
- User A cannot read User B's relocation or tasks.
- User can create/edit a relocation and manually manage tasks.
- Database migrations run from a clean database.

### M2 — Agentic planning vertical slice

Deliverables:
- LangGraph state schema and graph.
- Versioned task-template catalogue.
- LLM structured plan generation.
- Deterministic validators for task schema, dependency cycle, date windows and duplicates.
- Postgres checkpointer and `agent_runs` tracking.
- Clarification and plan-review interrupts.

Exit criteria:
- At least 20 golden scenarios produce schema-valid plans.
- Graph resumes after clarification/restart.
- No external action is performed while generating a plan.
- User can edit and activate a plan.

### M3 — Local discovery and external tool integrations

Deliverables:
- Provider category model and typed Places/Routes adapters.
- LangGraph tools for read-only search/details/route operations.
- Provider source/freshness/attribution display.
- User shortlist persistence using permitted identifiers only.
- **MCP decision gate:** confirm whether another MCP-compatible client or independently deployed tool gateway is actually required. If yes, add the small read-only `settlein-local-services` MCP server and adapter; otherwise keep direct typed tools.

Exit criteria:
- Agent can call each selected tool and recover from timeout/empty results.
- If MCP is enabled, MCP Inspector can call the server tools and the LangGraph MCP client contract tests pass.
- Provider facts are traceable; no fabricated listings.
- Google Maps data-retention policy reviewed before production.

### M4 — Coordination, approvals and replanning

Deliverables:
- Contact message drafts.
- Calendar `.ics` export.
- Approval request and decision UI for any future external side effect.
- Task status lifecycle and audit events.
- Replanning on move-date changes and blocked tasks.

Exit criteria:
- Duplicate approval submissions are idempotent.
- Expired or changed payload approvals cannot execute.
- Replanning preserves completed tasks and explains changes.

### M5 — Production hardening and pilot

Deliverables:
- User-facing terms/privacy pages and data deletion workflow.
- Rate limits, quotas, log redaction, error reporting and backups.
- CI/CD deployment and migration strategy.
- 30+ agent-evaluation scenarios.
- Pilot feedback instrumentation.

Exit criteria:
- New user can complete the full MVP flow in production.
- Smoke/e2e suite passes after deployment.
- Backup restore tested.
- No critical/high security findings in launch checklist.
- Cost per plan measured under representative test load.

## 5. Testing strategy

### Unit tests
- Task template selection.
- Dependency graph cycle detection.
- Date/window calculations and timezone conversions.
- Task state transitions.
- Approval payload hashing/expiry/idempotency.
- Provider-result normalization and source metadata.

### Integration tests
- PostgreSQL repositories and migrations.
- Places/Routes adapter with mocked HTTP fixtures.
- MCP client/server contract and auth only if MCP is enabled; otherwise adapter contract tests.
- LangGraph checkpointer persistence, interrupt and resume.
- LLM structured-output parsing and fallback.

### Agent evaluations
Maintain a versioned dataset of synthetic user requests with expected required tasks, prohibited claims and accepted clarifications. Run it on every prompt/model/graph change. Track structured validity, task completeness, unsupported claims, tool-selection errors, latency and cost.

### End-to-end tests
- New user creates relocation and approves plan.
- Provider search with results and with no results.
- User shortlists provider and creates contact draft.
- User blocks a task and agent replans.
- User changes move date.
- User rejects a proposed action.
- Unauthorized user attempts to access another project.

## 6. CI/CD and deployment

- Pull request: formatting, lint, type checking, unit tests, API tests, agent evaluation smoke set, frontend build.
- Main branch: build immutable Docker images; deploy staging; run DB migration; smoke test; promote to production after checks.
- Never run destructive DB migrations without a rollback/forward-fix plan.
- Keep LLM, Maps and auth secrets in deployment secret manager, never in GitHub files or frontend variables.
- Configure budget/quota alerts for Maps and LLM providers.
- Keep staging and production data separate; use synthetic data in demos.

## 7. Environment variables (initial contract)

```env
APP_ENV=development
APP_BASE_URL=http://localhost:3000
API_BASE_URL=http://localhost:8000
DATABASE_URL=postgresql+psycopg://...
LANGGRAPH_CHECKPOINT_DATABASE_URL=postgresql://...
AUTH_ISSUER_URL=
AUTH_AUDIENCE=
AUTH_JWKS_URL=
LLM_PROVIDER=
LLM_API_KEY=
LLM_MODEL=
GOOGLE_MAPS_API_KEY=
PILOT_DESTINATION_CITY_SLUG=
MCP_LOCAL_SERVICES_URL=http://mcp-local-services:8001/mcp
MCP_SERVICE_TOKEN=
LANGFUSE_PUBLIC_KEY=
LANGFUSE_SECRET_KEY=
```

Use separate restricted Google keys for server-side Places/Routes and browser map display if a JS map is included. Apply API restrictions and quotas.

## 8. Launch checklist

- [ ] Pilot city selected and configured, not hard-coded.
- [ ] City-specific task templates reviewed.
- [ ] Provider categories and data sources confirmed.
- [ ] Google Maps attribution and storage rules checked against current terms.
- [ ] User can edit/delete profile and relocation data.
- [ ] No sensitive identity documents requested by default.
- [ ] Agent traces redact secrets and unnecessary PII.
- [ ] Human approval gates cover every external side effect.
- [ ] Provider unavailability and tool failures have safe empty states.
- [ ] Terms, privacy policy and support contact published.
- [ ] Production smoke test and backup restore completed.
- [ ] Pilot users recruited and feedback collection ready.

## 9. Suggested sequence for the first coding session

1. Confirm destination city and initial categories.
2. Create the new GitHub repository `settlein-ai` (or confirm an existing empty repo to use).
3. Scaffold monorepo, Docker Compose, lint/test and `.env.example`.
4. Implement API schemas, city configuration and health endpoints.
5. Implement the first database migration and relocation CRUD.
6. Build the first onboarding/dashboard vertical slice.

Do not start with agent prompts before the data contract and basic workflow are testable.
