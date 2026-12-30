"""Create durable relocation projects, tasks and agent run records."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_persistent_plans"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("auth_subject", sa.String(160), nullable=False, unique=True),
        sa.Column("email", sa.String(320), nullable=False, unique=True),
        sa.Column("display_name", sa.String(160)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "relocation_projects",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("origin_city_text", sa.String(120)),
        sa.Column("destination_city", sa.String(120), nullable=False),
        sa.Column("destination_locality_text", sa.String(120), nullable=False),
        sa.Column("move_date", sa.Date(), nullable=False),
        sa.Column("planning_start_date", sa.Date(), nullable=False),
        sa.Column("planning_end_date", sa.Date(), nullable=False),
        sa.Column("accommodation_status", sa.String(24), nullable=False),
        sa.Column("household_type", sa.String(24), nullable=False),
        sa.Column("employer_support", sa.String(24), nullable=False),
        sa.Column("service_needs", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("request_text", sa.Text()),
        sa.Column("plan_title", sa.String(200), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("llm_enhanced", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("warnings", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("status", sa.String(24), nullable=False, server_default="draft"),
        sa.Column("plan_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_relocation_projects_user_id", "relocation_projects", ["user_id"])
    op.create_table(
        "relocation_tasks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("relocation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("relocation_projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("task_key", sa.String(100), nullable=False),
        sa.Column("category", sa.String(48), nullable=False),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("priority", sa.String(16), nullable=False),
        sa.Column("requirement_level", sa.String(20), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column("offset_from_move_days", sa.Integer(), nullable=False),
        sa.Column("estimated_duration_minutes", sa.Integer(), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("origin", sa.String(20), nullable=False, server_default="template"),
        sa.Column("status", sa.String(20), nullable=False, server_default="not_started"),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("id", "relocation_id", name="uq_task_id_relocation"),
    )
    op.create_index("ix_relocation_tasks_relocation_id", "relocation_tasks", ["relocation_id"])
    op.create_table(
        "task_dependencies",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("relocation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("relocation_projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("task_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("relocation_tasks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("depends_on_task_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("relocation_tasks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("dependency_type", sa.String(24), nullable=False, server_default="finish_to_start"),
        sa.UniqueConstraint("task_id", "depends_on_task_id", name="uq_task_dependency"),
    )
    op.create_index("ix_task_dependencies_task_id", "task_dependencies", ["task_id"])
    op.create_table(
        "agent_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("relocation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("relocation_projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("graph_name", sa.String(80), nullable=False, server_default="relocation_planner"),
        sa.Column("trigger_type", sa.String(32), nullable=False, server_default="initial_plan"),
        sa.Column("status", sa.String(20), nullable=False, server_default="succeeded"),
        sa.Column("output_summary", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_agent_runs_relocation_id", "agent_runs", ["relocation_id"])
    op.execute(
        "INSERT INTO users (id, auth_subject, email, display_name) "
        "VALUES ('00000000-0000-0000-0000-000000000001', 'local-development', "
        "'local@settlein.ai', 'Local SettleIn User')"
    )


def downgrade() -> None:
    op.drop_index("ix_agent_runs_relocation_id", table_name="agent_runs")
    op.drop_table("agent_runs")
    op.drop_index("ix_task_dependencies_task_id", table_name="task_dependencies")
    op.drop_table("task_dependencies")
    op.drop_index("ix_relocation_tasks_relocation_id", table_name="relocation_tasks")
    op.drop_table("relocation_tasks")
    op.drop_index("ix_relocation_projects_user_id", table_name="relocation_projects")
    op.drop_table("relocation_projects")
    op.drop_table("users")
