# Implementation status

## Increment 1 — Agentic planning preview

Implemented:
- FastAPI application and liveness/readiness endpoints.
- Pydantic intake, task and preview contracts.
- LangGraph workflow with intake normalization, bounded LLM-assisted template selection, deterministic fallback, task composition, validation and repair.
- Curated relocation task templates with priorities, target dates, dependencies and rationales.
- Responsive Next.js intake and plan preview interface.
- Agent activity trace and client-side task completion preview.
- Dockerfiles and local Docker Compose configuration.
- API and planner tests.

Not implemented yet:
- Authentication and project ownership enforcement.
- PostgreSQL persistence and Alembic migrations.
- Durable LangGraph Postgres checkpointer / interrupt-resume.
- Live provider discovery (Places / Routes).
- Server-side task progress persistence.
- Approval records, external actions and audit persistence.
- MCP server (deferred until a second MCP client or separate tool gateway is required).
- Production deployment and end-to-end verification.

## Verification

Python source compilation and basic Pydantic/template composition checks passed in the development environment. Full pytest and Next.js production build have not yet been verified because LangGraph/LangChain packages and frontend npm dependencies were not available in that environment.
