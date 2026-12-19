# SettleIn AI API

FastAPI service and LangGraph relocation-planning workflow.

## Local development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
uvicorn app.main:app --reload --port 8000
```

The API docs are available at http://localhost:8000/api/v1/docs.

## Current endpoint

- `POST /api/v1/agent/plan-preview`: runs the planning graph and returns a draft plan. It does not persist the plan or perform external actions.
- `GET /health/live`: process liveness.
- `GET /health/ready`: application readiness placeholder.

## Agent behavior

The LangGraph workflow normalizes intake, selects from a bounded task template catalogue, composes a task graph, validates dates/dependencies/cycles and performs deterministic repair. If no model key is configured, it uses curated templates. A configured OpenAI model may select templates with structured output.

Provider discovery, persistence, authentication and resumable approvals are not implemented in this increment.
