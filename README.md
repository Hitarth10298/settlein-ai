# SettleIn AI

**A thoughtful start to your next chapter.**

SettleIn AI is an agentic relocation-planning product for professionals moving to a new city in India. It turns a user's move details and service needs into a personalized, editable plan, then will progressively add local provider discovery, coordination, progress tracking and replanning.

> Product status: first implementation slice. The current working feature is a LangGraph-powered plan preview. Persistence, authentication, provider search, approvals and production deployment are not implemented yet.

## Decisions locked

- Product: SettleIn AI
- Platform: Responsive web application
- Initial audience: Professionals relocating for work
- Geographic model: One destination city for the pilot; city configurable, not hard-coded
- Brand: Modern, premium, minimal, trustworthy
- Business model hypothesis: Free/basic experience plus a one-time paid relocation plan or assisted premium tier; willingness to pay is unvalidated

## Repository layout

```text
settlein-ai/
├── apps/web/                 # Next.js responsive interface
├── services/api/             # FastAPI API and LangGraph planner
├── infra/                    # Dockerfiles and Compose
├── docs/                     # Product and engineering blueprint
├── api/openapi.yaml          # Initial API contract
├── db/schema.sql             # Database design baseline
├── artifacts/                # Versioned implementation package snapshots
└── .env.example
```

## Implementation package — increment 1

The first implementation package is available at [artifacts/settlein-ai-increment-1.zip](artifacts/settlein-ai-increment-1.zip).

It contains:
- Next.js responsive relocation intake and planner interface.
- FastAPI service with health and agent planning endpoints.
- LangGraph workflow for intake normalization, bounded template selection, task composition, validation and deterministic repair.
- Curated relocation task templates.
- Pydantic request/response contracts.
- API and planner tests.
- Dockerfiles, Docker Compose and local environment template.

To use the package, download the ZIP from the repository and extract its `settlein-ai/` folder into the repository root, merging folders while preserving the existing `docs/`, `api/` and `db/` blueprint files.

## Quick start (local)

Requirements: Python 3.11+, Node.js 20.9+, npm.

1. Extract the implementation package into the repository root.
2. Copy `.env.example` to `.env` and configure optional model credentials.
3. Start the API:

```bash
cd services/api
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -e '.[dev]'
uvicorn app.main:app --reload --port 8000
```

4. In a second terminal, start the web app:

```bash
cd apps/web
npm install
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000 npm run dev
```

5. Open http://localhost:3000. API documentation is available at http://localhost:8000/api/v1/docs.

### Optional LLM configuration

Set `OPENAI_API_KEY` and `OPENAI_MODEL` in the root `.env` to enable structured, model-assisted selection from the approved relocation task-template catalogue. Without a key, the same LangGraph workflow uses deterministic curated fallback rules and labels the result as `llm_enhanced: false`.

## Current implementation status

Implemented in increment 1:
- Relocation intake form in the web app.
- FastAPI `POST /api/v1/agent/plan-preview` endpoint.
- LangGraph nodes for context normalization, bounded template selection, task composition, validation and deterministic repair.
- Visible agent activity trace and an editable task-completion preview.
- Explicit warnings that the plan is a draft and no provider is contacted or booked.
- API and agent tests.
- Docker build files and local development instructions.

Not implemented yet:
- Authentication and user ownership enforcement.
- PostgreSQL persistence and Alembic migrations.
- Durable LangGraph Postgres checkpointer / interrupt-resume.
- Live provider discovery (Places / Routes).
- Approval records, external actions and audit persistence.
- Production deployment and live end-to-end verification.

## Run tests

```bash
cd services/api
pip install -e '.[dev]'
pytest
```

## Agentic AI and MCP strategy

The product is Agentic AI-focused: LangGraph coordinates multi-step planning, model-assisted template selection, validation and later human-in-the-loop execution/replanning. We are not adding MCP just for the label. The first increment calls typed in-process capabilities directly. An MCP server will be added when an independent MCP client or reusable tool gateway creates a concrete need (for example, shared provider search and route tools).

## Product and architecture documents

- [PRD](docs/PRD.md)
- [Agentic AI architecture and MCP strategy](docs/AGENT_ARCHITECTURE.md)
- [Data model](docs/DATA_MODEL.md)
- [API specification](docs/API_SPEC.md)
- [Implementation plan](docs/IMPLEMENTATION_PLAN.md)

## Safety and data integrity

- Planning is a draft; no external action is taken by plan generation.
- Provider availability, prices, opening hours and bookings are never fabricated.
- External side effects require explicit user approval in future integrations.
- Sensitive identity documents are out of scope for the MVP.
- Secrets must remain in environment variables and deployment secret stores.
