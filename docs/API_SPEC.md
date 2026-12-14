# API Specification — SettleIn AI

**Base path:** `/api/v1`  
**Format:** JSON over HTTPS  
**Authentication:** OIDC/JWT bearer token from the selected identity provider. Exact provider is a deployment decision.  
**Authorization:** Every relocation-scoped request must verify ownership server-side.

## 1. API conventions

- UUID identifiers.
- UTC timestamps in ISO 8601.
- Request validation with Pydantic.
- Standard errors: `{ "error": { "code": "...", "message": "...", "details": {} , "request_id": "..." } }`.
- Paginated list response: `{ "items": [], "next_cursor": null }`.
- Mutations accept `Idempotency-Key` where retries could duplicate work.
- Use `ETag`/`If-Match` or `version` to prevent lost updates to plans.
- API responses never contain provider data the source terms do not allow us to display or retain.

## 2. Authentication and profile

### `GET /me`
Returns the signed-in profile and basic preferences.

### `PATCH /me`
Updates display name, timezone and locale. Does not accept an arbitrary user ID.

## 3. City configuration

### `GET /cities?enabled=true`
Returns cities enabled for relocation destinations. The API is configuration-driven; a pilot city is not hard-coded in the frontend.

Response example:

```json
{
  "items": [
    {
      "id": "city_uuid",
      "slug": "pilot-city-slug",
      "name": "Pilot City",
      "region": "State",
      "country_code": "IN",
      "timezone": "Asia/Kolkata"
    }
  ]
}
```

## 4. Relocation projects

### `POST /relocations`
Creates a draft relocation project.

Request:

```json
{
  "origin_city_text": "Ahmedabad",
  "destination_city_id": "city_uuid",
  "destination_locality_text": "Example locality",
  "move_date": "2027-01-10",
  "accommodation_status": "secured",
  "household_type": "individual",
  "employer_support": "none",
  "budget_band": "moderate",
  "service_needs": ["broadband", "cleaning", "furniture"]
}
```

Response: `201 Created` with `id`, `status`, normalized dates, `plan_version: 0`.

### `GET /relocations`
Lists only the authenticated user's relocation projects.

### `GET /relocations/{relocation_id}`
Returns project profile and current plan version summary.

### `PATCH /relocations/{relocation_id}`
Updates editable profile fields. A material change (e.g., move date/city/locality) may trigger a replan recommendation/run, but the API must not silently overwrite an active plan.

### `POST /relocations/{relocation_id}/archive`
Archives a project after user confirmation.

## 5. Agent workflow and plans

### `POST /relocations/{relocation_id}/agent-runs`
Starts an agent workflow. Supports `initial_plan`, `user_message` or `replan` triggers.

Request:

```json
{
  "trigger_type": "initial_plan",
  "message": "I am moving for work. Help me arrange internet, cleaning and furniture setup.",
  "allow_provider_discovery": true
}
```

Response: `202 Accepted`:

```json
{
  "agent_run_id": "run_uuid",
  "status": "queued",
  "thread_id": "opaque_thread_id",
  "status_url": "/api/v1/agent-runs/run_uuid"
}
```

### `GET /agent-runs/{agent_run_id}`
Returns current status, safe progress summary and whether user input/approval is required. Does not expose chain-of-thought or secrets; expose concise decision summaries and tool events.

### `GET /relocations/{relocation_id}/plan`
Returns active plan version, tasks, dependencies, assumptions, source references and review status.

### `POST /relocations/{relocation_id}/plan/validate`
Runs deterministic plan validation (dependencies, date range, duplicate tasks, unsupported task categories).

### `POST /relocations/{relocation_id}/plan/activate`
Activates the user-reviewed draft plan. Requires `If-Match`/plan version. Activation is a first-party write, not an external booking.

## 6. User input and human approval

### `POST /agent-runs/{agent_run_id}/resume`
Resumes a graph paused for clarification or a decision.

Request for clarification:

```json
{
  "resume_type": "user_input",
  "answers": {
    "internet_installation_needed": true,
    "preferred_contact_window": "weekday_evening"
  }
}
```

Request for plan review:

```json
{
  "resume_type": "plan_decision",
  "decision": "approve_draft",
  "plan_version": 1
}
```

An approval resume must reference a pending approval ID rather than accepting arbitrary tool arguments from the client.

### `GET /approvals`
Returns pending approvals for the authenticated user.

### `POST /approvals/{approval_id}/decision`
Request:

```json
{
  "decision": "approve",
  "note": "I reviewed this exact action."
}
```

The server validates ownership, expiry, payload hash and idempotency. `approve` does not guarantee the external action succeeded; execution status is returned separately.

## 7. Tasks

### `GET /relocations/{relocation_id}/tasks?status=&category=&cursor=`
Returns tasks in the relocation project.

### `POST /relocations/{relocation_id}/tasks`
Creates a user-authored task.

### `PATCH /tasks/{task_id}`
Updates title, due date, priority, user notes or status. Status transitions are validated. Marking completed is an explicit user assertion unless a trusted integration confirms completion.

### `POST /tasks/{task_id}/reopen`
Reopens a completed/skipped task with a reason; writes an audit event and may trigger impact analysis.

## 8. Provider discovery and shortlists

### `POST /relocations/{relocation_id}/providers/search`

Request:

```json
{
  "category": "broadband",
  "near_locality": "Example locality",
  "radius_km": 8,
  "required_on": "2027-01-12",
  "preferences": {
    "budget_band": "moderate"
  }
}
```

Response contains source-backed, freshly retrieved results, subject to provider terms:

```json
{
  "source": "google_places",
  "retrieved_at": "2026-12-13T10:00:00Z",
  "items": [
    {
      "place_id": "permitted_stable_place_identifier",
      "display_name": "Live source result",
      "address": "Live source result",
      "category_match": "broadband",
      "maps_uri": "https://...",
      "attribution": [],
      "availability": "not_verified"
    }
  ]
}
```

The displayed fields are transient source results; do not persist restricted fields. No result may be represented as an appointment slot unless a provider integration confirms availability.

### `POST /relocations/{relocation_id}/provider-shortlists`
Stores the user's shortlist choice and the external identifier (e.g., Place ID), category and user-written notes. Does not copy restricted listing details.

### `GET /relocations/{relocation_id}/provider-shortlists`
Returns saved shortlist records and refreshes provider detail when displaying a provider sourced from Google.

### `DELETE /provider-shortlists/{shortlist_id}`
Removes a shortlist record.

## 9. Route planning

### `POST /relocations/{relocation_id}/route-options`
Accepts a small list of user-selected stops and a travel mode. Returns source-provided route/duration estimates and retrieval time. Route results are not durable business records; store only what is permitted by the relevant Maps terms. MVP route ordering is advisory and should not promise real-time traffic accuracy unless the selected API response supports it.

## 10. Contact drafts and calendar export

### `POST /tasks/{task_id}/contact-draft`
Creates a draft message using the selected task and current provider details. No message is sent.

### `GET /relocations/{relocation_id}/calendar.ics`
Returns an `.ics` export for user-selected tasks. This is a user-initiated download, not an external calendar write.

## 11. Notifications and audit

### `GET /notifications`
Lists user notifications.

### `PATCH /notifications/{notification_id}`
Marks a notification read.

### `GET /relocations/{relocation_id}/activity`
Returns an end-user-safe activity history: tasks created/changed, agent runs, provider searches, approvals and user decisions. Do not expose hidden chain-of-thought, raw model prompts or secrets.

## 12. Operational endpoints

- `GET /health/live` — process liveness.
- `GET /health/ready` — database and required dependency readiness.
- `GET /metrics` — protected internal metrics endpoint, not public by default.

## 13. Error codes

- `VALIDATION_ERROR`
- `AUTHENTICATION_REQUIRED`
- `FORBIDDEN_RELOCATION_ACCESS`
- `RELOCATION_NOT_FOUND`
- `AGENT_RUN_NOT_FOUND`
- `AGENT_RUN_NOT_RESUMABLE`
- `APPROVAL_EXPIRED`
- `APPROVAL_PAYLOAD_CHANGED`
- `IDEMPOTENCY_CONFLICT`
- `PROVIDER_SOURCE_UNAVAILABLE`
- `NO_PROVIDER_RESULTS`
- `PLAN_VERSION_CONFLICT`
- `DEPENDENCY_CYCLE`
- `RATE_LIMITED`
- `INTERNAL_ERROR`

## 14. Security requirements

- Enforce per-user ownership in every relocation/task/approval query.
- Do not accept `user_id` from client as authorization evidence.
- Validate all JSON payloads and enum values.
- Apply per-user rate limits to agent runs and provider searches.
- Restrict MCP tools to the application network and authenticate service calls.
- Store provider API keys and LLM keys only as server-side secrets.
- Log correlation IDs and safe summaries, not credentials or complete personal files.
