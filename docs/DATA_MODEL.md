# Data Model — SettleIn AI

## 1. Data principles

- PostgreSQL is the source of truth for user, relocation, task, approval and audit entities.
- LangGraph checkpointer stores workflow state; it does not replace normalized product tables.
- Use UUID primary keys, UTC timestamps (`timestamptz`) and JSONB only for bounded/variable metadata.
- Separate the destination city entity from locality text so the city can be changed through configuration.
- Keep provider data source-aware. For Google Places, persist Place IDs where permitted, not copied business content that Google's terms restrict.
- Minimize personal data. Do not store Aadhaar/PAN/passport or employment documents in MVP.

## 2. Entity relationship overview

```mermaid
erDiagram
  USERS ||--o{ RELOCATION_PROJECTS : owns
  CITIES ||--o{ RELOCATION_PROJECTS : destination
  RELOCATION_PROJECTS ||--o{ RELOCATION_TASKS : contains
  RELOCATION_TASKS ||--o{ TASK_DEPENDENCIES : predecessor
  RELOCATION_TASKS ||--o{ TASK_DEPENDENCIES : successor
  RELOCATION_PROJECTS ||--o{ PROVIDER_SHORTLISTS : references
  RELOCATION_TASKS ||--o{ PROVIDER_SHORTLISTS : relates_to
  RELOCATION_PROJECTS ||--o{ AGENT_RUNS : has
  AGENT_RUNS ||--o{ APPROVAL_REQUESTS : requests
  APPROVAL_REQUESTS ||--o{ ACTION_EXECUTIONS : results_in
  RELOCATION_PROJECTS ||--o{ NOTIFICATIONS : emits
  RELOCATION_PROJECTS ||--o{ AUDIT_EVENTS : records
  USERS ||--o{ USER_PREFERENCES : configures
```

## 3. Core tables

### `users`

- `id UUID PK`
- `auth_subject TEXT UNIQUE NOT NULL` — identity-provider subject, never a password.
- `email CITEXT UNIQUE NOT NULL`
- `display_name TEXT NULL`
- `timezone TEXT NOT NULL DEFAULT 'Asia/Kolkata'`
- `locale TEXT NOT NULL DEFAULT 'en-IN'`
- `created_at`, `updated_at TIMESTAMPTZ`
- `deleted_at TIMESTAMPTZ NULL`

### `cities`

- `id UUID PK`
- `slug TEXT UNIQUE NOT NULL`
- `name TEXT NOT NULL`
- `state_or_region TEXT NULL`
- `country_code CHAR(2) NOT NULL`
- `timezone TEXT NOT NULL`
- `is_enabled BOOLEAN NOT NULL DEFAULT false`
- `is_pilot BOOLEAN NOT NULL DEFAULT false`
- `created_at`, `updated_at`

The app reads enabled cities from configuration/database. Do not hard-code Bengaluru or another city in business logic.

### `relocation_projects`

- `id UUID PK`
- `user_id UUID FK -> users.id`
- `destination_city_id UUID FK -> cities.id`
- `origin_city_text TEXT NULL`
- `destination_locality_text TEXT NULL`
- `move_date DATE NOT NULL`
- `planning_start_date DATE NOT NULL` — default move date minus 14 days.
- `planning_end_date DATE NOT NULL` — default move date plus 14 days.
- `accommodation_status TEXT CHECK IN ('secured','searching','temporary','other','unknown')`
- `household_type TEXT CHECK IN ('individual','couple','family','shared','other','unknown')`
- `employer_support TEXT CHECK IN ('none','partial','full','unknown')`
- `budget_band TEXT NULL`
- `currency CHAR(3) NOT NULL DEFAULT 'INR'`
- `status TEXT CHECK IN ('draft','planning','active','completed','archived')`
- `profile JSONB NOT NULL DEFAULT '{}'` — validated, non-sensitive optional profile fields.
- `plan_version INTEGER NOT NULL DEFAULT 0`
- `created_at`, `updated_at`, `completed_at`

### `user_preferences`

- `id UUID PK`
- `user_id UUID FK -> users.id`
- `preference_key TEXT NOT NULL`
- `preference_value JSONB NOT NULL`
- `consent_source TEXT NOT NULL` — user-entered / explicit save.
- `created_at`, `updated_at`
- Unique (`user_id`, `preference_key`).

### `relocation_tasks`

- `id UUID PK`
- `relocation_id UUID FK -> relocation_projects.id`
- `parent_task_id UUID NULL FK -> relocation_tasks.id`
- `category TEXT NOT NULL`
- `title TEXT NOT NULL`
- `description TEXT NULL`
- `task_type TEXT NOT NULL DEFAULT 'action'`
- `priority TEXT CHECK IN ('low','normal','high','urgent')`
- `requirement_level TEXT CHECK IN ('required','recommended','optional')`
- `status TEXT CHECK IN ('not_started','in_progress','waiting_provider','blocked','completed','skipped')`
- `suggested_start_at TIMESTAMPTZ NULL`
- `due_at TIMESTAMPTZ NULL`
- `estimated_duration_minutes INTEGER NULL`
- `origin TEXT CHECK IN ('template','agent','user')`
- `template_key TEXT NULL`
- `rationale TEXT NULL`
- `source_refs JSONB NOT NULL DEFAULT '[]'` — source URLs/IDs and retrieval metadata, not unlicensed copied content.
- `sort_order INTEGER NOT NULL DEFAULT 0`
- `completed_at TIMESTAMPTZ NULL`
- `created_at`, `updated_at`

### `task_dependencies`

- `id UUID PK`
- `task_id UUID FK -> relocation_tasks.id`
- `depends_on_task_id UUID FK -> relocation_tasks.id`
- `dependency_type TEXT CHECK IN ('finish_to_start','start_to_start') DEFAULT 'finish_to_start'`
- Unique (`task_id`, `depends_on_task_id`)
- Constraint/transaction logic must prevent self-dependencies and cycles.

### `provider_shortlists`

Stores the user's shortlist relationship, not a shadow copy of a third-party directory.

- `id UUID PK`
- `relocation_id UUID FK -> relocation_projects.id`
- `task_id UUID NULL FK -> relocation_tasks.id`
- `source TEXT CHECK IN ('google_places','partner','manual')`
- `external_place_id TEXT NULL` — Google Place ID where applicable.
- `partner_provider_id TEXT NULL` — partner's stable identifier where applicable.
- `category TEXT NOT NULL`
- `user_status TEXT CHECK IN ('shortlisted','selected','contacted','not_selected','removed')`
- `user_notes TEXT NULL` — user-authored only.
- `last_viewed_at TIMESTAMPTZ NULL`
- `created_at`, `updated_at`

Do not persist Google-returned business name/address/phone/reviews/ratings as ordinary columns. Fetch required fields live and comply with current storage, caching and attribution terms. If a future licensed partner feed permits persistence, store its terms/source and fields explicitly.

### `agent_runs`

- `id UUID PK`
- `relocation_id UUID FK -> relocation_projects.id`
- `user_id UUID FK -> users.id`
- `thread_id TEXT NOT NULL` — LangGraph thread/checkpointer key.
- `graph_name TEXT NOT NULL`
- `trigger_type TEXT CHECK IN ('initial_plan','user_message','task_update','date_change','replan','scheduled_event')`
- `status TEXT CHECK IN ('queued','running','waiting_input','waiting_approval','succeeded','failed','cancelled')`
- `input_summary JSONB NOT NULL DEFAULT '{}'`
- `output_summary JSONB NULL`
- `error_code TEXT NULL`
- `started_at`, `finished_at`, `created_at`
- Indexes on (`relocation_id`, `created_at`) and (`thread_id`).

LangGraph's Postgres checkpointer owns its checkpoint tables. Apply its documented migrations; don't hand-design or overwrite those tables.

### `approval_requests`

- `id UUID PK`
- `relocation_id UUID FK -> relocation_projects.id`
- `agent_run_id UUID FK -> agent_runs.id`
- `user_id UUID FK -> users.id`
- `action_type TEXT NOT NULL`
- `payload JSONB NOT NULL`
- `payload_sha256 TEXT NOT NULL`
- `status TEXT CHECK IN ('pending','approved','rejected','expired','executed','failed')`
- `expires_at TIMESTAMPTZ NOT NULL`
- `decided_at TIMESTAMPTZ NULL`
- `decision_note TEXT NULL`
- `idempotency_key TEXT UNIQUE NOT NULL`
- `created_at`, `updated_at`

Approval must bind to the exact action payload. Any material payload change requires a new approval.

### `action_executions`

- `id UUID PK`
- `approval_request_id UUID FK -> approval_requests.id`
- `action_type TEXT NOT NULL`
- `status TEXT CHECK IN ('started','succeeded','failed','unknown')`
- `request_metadata JSONB NOT NULL DEFAULT '{}'` — redacted.
- `result_metadata JSONB NOT NULL DEFAULT '{}'` — redacted, provider reference only where permitted.
- `idempotency_key TEXT UNIQUE NOT NULL`
- `started_at`, `finished_at`

### `notifications`

- `id UUID PK`
- `relocation_id UUID FK -> relocation_projects.id`
- `user_id UUID FK -> users.id`
- `notification_type TEXT NOT NULL`
- `title TEXT NOT NULL`
- `body TEXT NOT NULL`
- `scheduled_at TIMESTAMPTZ NULL`
- `delivered_at TIMESTAMPTZ NULL`
- `read_at TIMESTAMPTZ NULL`
- `metadata JSONB NOT NULL DEFAULT '{}'`
- `created_at`

### `audit_events`

Append-only business/security audit trail:
- `id UUID PK`
- `relocation_id UUID FK -> relocation_projects.id`
- `actor_type TEXT CHECK IN ('user','agent','system','integration')`
- `actor_id UUID NULL`
- `event_type TEXT NOT NULL`
- `entity_type TEXT NOT NULL`
- `entity_id UUID NULL`
- `correlation_id TEXT NULL`
- `safe_metadata JSONB NOT NULL DEFAULT '{}'`
- `created_at`

Never log secrets, full tokens, full document text or unnecessary PII. Audit events should be append-only for application roles.

## 4. Indexing and constraints

- B-tree indexes: user/project ownership, relocation status, task due date/status, notification due date, agent run status.
- Unique and check constraints for status enums and provider source identifiers.
- Use a transaction when activating a plan and writing its task/dependency graph.
- Confirm every task and provider shortlist belongs to the same relocation/user scope as the route request.
- Add row-level security only if the chosen DB access model supports it cleanly; at minimum enforce ownership in every repository/service query.
- Use optimistic concurrency (`updated_at` or a version integer) for plan edits.

## 5. Retention and privacy

- User can delete a relocation and request account deletion.
- Keep only task and provider metadata required for the product.
- Provider place IDs may be retained only under applicable provider terms; refresh data when displayed.
- No raw Aadhaar/PAN/passport document storage in MVP.
- Uploaded user files, if introduced later, require explicit purpose, malware scanning, encryption, access controls and a retention policy.
- LangGraph checkpoint retention must align with product retention/deletion requests.
