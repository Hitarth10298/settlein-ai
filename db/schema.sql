-- SettleIn AI initial PostgreSQL schema (planning baseline)
-- Apply through Alembic migrations in the application; this file is a readable starting point.

CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS citext;

CREATE TABLE users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  auth_subject TEXT NOT NULL UNIQUE,
  email CITEXT NOT NULL UNIQUE,
  display_name TEXT,
  timezone TEXT NOT NULL DEFAULT 'Asia/Kolkata',
  locale TEXT NOT NULL DEFAULT 'en-IN',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  deleted_at TIMESTAMPTZ
);

CREATE TABLE cities (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  slug TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  state_or_region TEXT,
  country_code CHAR(2) NOT NULL,
  timezone TEXT NOT NULL,
  is_enabled BOOLEAN NOT NULL DEFAULT false,
  is_pilot BOOLEAN NOT NULL DEFAULT false,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE relocation_projects (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  destination_city_id UUID NOT NULL REFERENCES cities(id),
  origin_city_text TEXT,
  destination_locality_text TEXT,
  move_date DATE NOT NULL,
  planning_start_date DATE NOT NULL,
  planning_end_date DATE NOT NULL,
  accommodation_status TEXT NOT NULL DEFAULT 'unknown'
    CHECK (accommodation_status IN ('secured','searching','temporary','other','unknown')),
  household_type TEXT NOT NULL DEFAULT 'unknown'
    CHECK (household_type IN ('individual','couple','family','shared','other','unknown')),
  employer_support TEXT NOT NULL DEFAULT 'unknown'
    CHECK (employer_support IN ('none','partial','full','unknown')),
  budget_band TEXT,
  currency CHAR(3) NOT NULL DEFAULT 'INR',
  status TEXT NOT NULL DEFAULT 'draft'
    CHECK (status IN ('draft','planning','active','completed','archived')),
  profile JSONB NOT NULL DEFAULT '{}'::jsonb,
  plan_version INTEGER NOT NULL DEFAULT 0 CHECK (plan_version >= 0),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  completed_at TIMESTAMPTZ,
  CHECK (planning_start_date <= move_date),
  CHECK (planning_end_date >= move_date),
  UNIQUE (id, user_id)
);
CREATE INDEX ix_relocation_user_status ON relocation_projects(user_id, status, updated_at DESC);
CREATE INDEX ix_relocation_destination_move_date ON relocation_projects(destination_city_id, move_date);

CREATE TABLE user_preferences (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  preference_key TEXT NOT NULL,
  preference_value JSONB NOT NULL,
  consent_source TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(user_id, preference_key)
);

CREATE TABLE relocation_tasks (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  relocation_id UUID NOT NULL REFERENCES relocation_projects(id) ON DELETE CASCADE,
  parent_task_id UUID REFERENCES relocation_tasks(id) ON DELETE SET NULL,
  category TEXT NOT NULL,
  title TEXT NOT NULL,
  description TEXT,
  task_type TEXT NOT NULL DEFAULT 'action',
  priority TEXT NOT NULL DEFAULT 'normal' CHECK (priority IN ('low','normal','high','urgent')),
  requirement_level TEXT NOT NULL DEFAULT 'recommended' CHECK (requirement_level IN ('required','recommended','optional')),
  status TEXT NOT NULL DEFAULT 'not_started'
    CHECK (status IN ('not_started','in_progress','waiting_provider','blocked','completed','skipped')),
  suggested_start_at TIMESTAMPTZ,
  due_at TIMESTAMPTZ,
  estimated_duration_minutes INTEGER CHECK (estimated_duration_minutes IS NULL OR estimated_duration_minutes > 0),
  origin TEXT NOT NULL DEFAULT 'agent' CHECK (origin IN ('template','agent','user')),
  template_key TEXT,
  rationale TEXT,
  source_refs JSONB NOT NULL DEFAULT '[]'::jsonb,
  sort_order INTEGER NOT NULL DEFAULT 0,
  completed_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(id, relocation_id)
);
CREATE INDEX ix_tasks_relocation_status_due ON relocation_tasks(relocation_id, status, due_at);
CREATE INDEX ix_tasks_template_key ON relocation_tasks(template_key) WHERE template_key IS NOT NULL;

CREATE TABLE task_dependencies (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  relocation_id UUID NOT NULL REFERENCES relocation_projects(id) ON DELETE CASCADE,
  task_id UUID NOT NULL,
  depends_on_task_id UUID NOT NULL,
  dependency_type TEXT NOT NULL DEFAULT 'finish_to_start'
    CHECK (dependency_type IN ('finish_to_start','start_to_start')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  FOREIGN KEY (task_id, relocation_id) REFERENCES relocation_tasks(id, relocation_id) ON DELETE CASCADE,
  FOREIGN KEY (depends_on_task_id, relocation_id) REFERENCES relocation_tasks(id, relocation_id) ON DELETE CASCADE,
  CHECK (task_id <> depends_on_task_id),
  UNIQUE(task_id, depends_on_task_id)
);

CREATE TABLE provider_shortlists (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  relocation_id UUID NOT NULL REFERENCES relocation_projects(id) ON DELETE CASCADE,
  task_id UUID,
  source TEXT NOT NULL CHECK (source IN ('google_places','partner','manual')),
  external_place_id TEXT,
  partner_provider_id TEXT,
  category TEXT NOT NULL,
  user_status TEXT NOT NULL DEFAULT 'shortlisted'
    CHECK (user_status IN ('shortlisted','selected','contacted','not_selected','removed')),
  user_notes TEXT,
  last_viewed_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  FOREIGN KEY (task_id) REFERENCES relocation_tasks(id) ON DELETE SET NULL,
  -- Application validation must ensure the task belongs to this same relocation.
  CHECK ((source = 'google_places' AND external_place_id IS NOT NULL) OR source <> 'google_places')
);
CREATE INDEX ix_provider_shortlists_relocation ON provider_shortlists(relocation_id, user_status);

CREATE TABLE agent_runs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  relocation_id UUID NOT NULL REFERENCES relocation_projects(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  thread_id TEXT NOT NULL,
  graph_name TEXT NOT NULL,
  trigger_type TEXT NOT NULL CHECK (trigger_type IN ('initial_plan','user_message','task_update','date_change','replan','scheduled_event')),
  status TEXT NOT NULL DEFAULT 'queued'
    CHECK (status IN ('queued','running','waiting_input','waiting_approval','succeeded','failed','cancelled')),
  input_summary JSONB NOT NULL DEFAULT '{}'::jsonb,
  output_summary JSONB,
  error_code TEXT,
  started_at TIMESTAMPTZ,
  finished_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_agent_runs_relocation_created ON agent_runs(relocation_id, created_at DESC);
CREATE INDEX ix_agent_runs_status ON agent_runs(status, created_at);
CREATE INDEX ix_agent_runs_thread ON agent_runs(thread_id);

CREATE TABLE approval_requests (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  relocation_id UUID NOT NULL REFERENCES relocation_projects(id) ON DELETE CASCADE,
  agent_run_id UUID NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  action_type TEXT NOT NULL,
  payload JSONB NOT NULL,
  payload_sha256 TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending'
    CHECK (status IN ('pending','approved','rejected','expired','executed','failed')),
  expires_at TIMESTAMPTZ NOT NULL,
  decided_at TIMESTAMPTZ,
  decision_note TEXT,
  idempotency_key TEXT NOT NULL UNIQUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_approval_user_status ON approval_requests(user_id, status, expires_at);

CREATE TABLE action_executions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  approval_request_id UUID NOT NULL REFERENCES approval_requests(id) ON DELETE RESTRICT,
  action_type TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('started','succeeded','failed','unknown')),
  request_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  result_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  idempotency_key TEXT NOT NULL UNIQUE,
  started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  finished_at TIMESTAMPTZ
);

CREATE TABLE notifications (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  relocation_id UUID NOT NULL REFERENCES relocation_projects(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  notification_type TEXT NOT NULL,
  title TEXT NOT NULL,
  body TEXT NOT NULL,
  scheduled_at TIMESTAMPTZ,
  delivered_at TIMESTAMPTZ,
  read_at TIMESTAMPTZ,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_notifications_user_scheduled ON notifications(user_id, scheduled_at) WHERE read_at IS NULL;

CREATE TABLE audit_events (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  relocation_id UUID NOT NULL REFERENCES relocation_projects(id) ON DELETE CASCADE,
  actor_type TEXT NOT NULL CHECK (actor_type IN ('user','agent','system','integration')),
  actor_id UUID,
  event_type TEXT NOT NULL,
  entity_type TEXT NOT NULL,
  entity_id UUID,
  correlation_id TEXT,
  safe_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_audit_relocation_created ON audit_events(relocation_id, created_at DESC);

-- Production notes:
-- 1) Apply with Alembic, not ad-hoc production SQL.
-- 2) Add ownership-aware repository checks (and optionally row-level security).
-- 3) Add a deferred constraint trigger or application validation to prevent dependency cycles.
-- 4) Configure LangGraph's official Postgres checkpointer migrations separately.
-- 5) Do not store Google Places business names/addresses/ratings/reviews in this schema.
