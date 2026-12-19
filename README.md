# SettleIn AI

**A thoughtful start to your next chapter.**

SettleIn AI is an agentic relocation-planning product for professionals moving to a new city in India. It turns move details and service needs into a personalized, editable plan. The first implementation increment provides a LangGraph-powered planning preview through a responsive Next.js app and FastAPI service.

> **Current status:** First planning vertical slice is implemented in source. Authentication, persistence, live provider discovery, approvals, resumable workflows and production deployment are not implemented yet.

## Product decisions

- **Audience:** Professionals relocating for work without comprehensive employer relocation support.
- **Platform:** Responsive web application.
- **Geography:** One pilot destination city, configured rather than hard-coded.
- **Brand:** Modern, premium, minimal and trustworthy.
- **Commercial hypothesis:** Free/basic experience plus a one-time paid plan or assisted add-on. Willingness to pay is unvalidated.

## Repository structure

```text
settlein-ai/
├── apps/web/                 # Next.js responsive application
├── services/api/             # FastAPI and LangGraph planning workflow
├── infra/                    # Dockerfiles and Docker Compose
├── docs/                     # PRD and engineering blueprint
├── api/openapi.yaml          # Initial API contract
├── db/schema.sql             # Initial PostgreSQL schema
├── .env.example
└── IMPLEMENTATION_STATUS.md
```

## Implemented in increment 1

- Relocation intake form and responsive plan-preview interface.
- FastAPI `POST /api/v1/agent/plan-preview` endpoint.
- LangGraph nodes for context normalization, bounded LLM-assisted template selection, deterministic fallback, task composition, validation and repair.
- Curated relocation task templates with priorities, dates, dependencies and rationales.
- Pydantic request/response contracts.
- Visible agent activity trace and client-side task completion preview.
- Dockerfiles and local Docker Compose.
- API and planner test cases.

The planner returns an editable draft only. It does not contact or book providers. Model selection is limited to an approved task-template catalogue; task composition and validation are deterministic.

## Run locally

Requirements: Python 3.11+, Node.js 20.9+, npm.

1. Copy `.env.example` to `.env`. The OpenAI key is optional; without it the graph uses curated fallback rules.
2. Start the API:

```bash
cd services/api
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -e '.[dev]'
uvicorn app.main:app --reload --port 8000
```

3. In a second terminal, start the web app:

```bash
cd apps/web
npm install
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000 npm run dev
```

4. Open http://localhost:3000. API docs: http://localhost:8000/api/v1/docs.

## Run tests

```bash
cd services/api
pip install -e '.[dev]'
pytest
```

The project includes planner and API tests. The complete pytest suite and Next.js production build must be run in an environment where dependencies can be installed before considering this increment fully verified.

## Agentic AI and MCP approach

LangGraph coordinates a stateful multi-step workflow: understand relocation context, select from bounded capabilities, compose a plan, validate constraints and repair invalid dependencies. This is the first agentic planning slice, not yet a fully autonomous execution agent.

MCP is deliberately deferred. Direct typed Python tools are simpler for the current single application. We will add an MCP server when a second independent MCP client, a reusable tool gateway or an explicit interoperability requirement exists. MCP will not be added just for a résumé keyword.

## Not implemented yet

- Authentication and user/project ownership enforcement.
- PostgreSQL persistence and Alembic migrations.
- Durable LangGraph Postgres checkpointer and interrupt/resume.
- Live Places/Routes provider discovery.
- Server-side task progress and audit persistence.
- Approval records and external action integrations.
- MCP tool server, subject to the decision gate above.
- Production deployment and end-to-end verification.

## Blueprint documents

- [Product Requirements Document](docs/PRD.md)
- [Agentic AI Architecture and MCP Strategy](docs/AGENT_ARCHITECTURE.md)
- [Data Model](docs/DATA_MODEL.md)
- [API Specification](docs/API_SPEC.md)
- [Implementation Plan](docs/IMPLEMENTATION_PLAN.md)
- [OpenAPI starter](api/openapi.yaml)
- [PostgreSQL schema baseline](db/schema.sql)

## Safety and data integrity

- Plan generation does not perform external side effects.
- Provider availability, prices, opening hours and bookings must never be fabricated.
- External actions require explicit user approval.
- Sensitive identity documents are out of scope for the MVP.
- Secrets must remain in environment variables and deployment secret stores.
