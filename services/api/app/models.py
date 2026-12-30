"""SQLAlchemy models for durable relocation planning."""
from datetime import date, datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    auth_subject: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    display_name: Mapped[str | None] = mapped_column(String(160))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class RelocationProject(Base):
    __tablename__ = "relocation_projects"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    origin_city_text: Mapped[str | None] = mapped_column(String(120))
    destination_city: Mapped[str] = mapped_column(String(120), nullable=False)
    destination_locality_text: Mapped[str] = mapped_column(String(120), nullable=False)
    move_date: Mapped[date] = mapped_column(Date, nullable=False)
    planning_start_date: Mapped[date] = mapped_column(Date, nullable=False)
    planning_end_date: Mapped[date] = mapped_column(Date, nullable=False)
    accommodation_status: Mapped[str] = mapped_column(String(24), nullable=False)
    household_type: Mapped[str] = mapped_column(String(24), nullable=False)
    employer_support: Mapped[str] = mapped_column(String(24), nullable=False)
    service_needs: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    request_text: Mapped[str | None] = mapped_column(Text)
    plan_title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    llm_enhanced: Mapped[bool] = mapped_column(default=False, nullable=False)
    warnings: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="draft", nullable=False)
    plan_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    tasks: Mapped[list["RelocationTask"]] = relationship(back_populates="relocation", cascade="all, delete-orphan", order_by="RelocationTask.sort_order")


class RelocationTask(Base):
    __tablename__ = "relocation_tasks"
    __table_args__ = (UniqueConstraint("id", "relocation_id", name="uq_task_id_relocation"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    relocation_id: Mapped[UUID] = mapped_column(ForeignKey("relocation_projects.id", ondelete="CASCADE"), nullable=False, index=True)
    task_key: Mapped[str] = mapped_column(String(100), nullable=False)
    category: Mapped[str] = mapped_column(String(48), nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(String(16), nullable=False)
    requirement_level: Mapped[str] = mapped_column(String(20), nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    offset_from_move_days: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    origin: Mapped[str] = mapped_column(String(20), default="template", nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="not_started", nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    relocation: Mapped[RelocationProject] = relationship(back_populates="tasks")
    dependencies: Mapped[list["TaskDependency"]] = relationship(
        foreign_keys="TaskDependency.task_id", cascade="all, delete-orphan"
    )


class TaskDependency(Base):
    __tablename__ = "task_dependencies"
    __table_args__ = (
        UniqueConstraint("task_id", "depends_on_task_id", name="uq_task_dependency"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    relocation_id: Mapped[UUID] = mapped_column(ForeignKey("relocation_projects.id", ondelete="CASCADE"), nullable=False)
    task_id: Mapped[UUID] = mapped_column(ForeignKey("relocation_tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    depends_on_task_id: Mapped[UUID] = mapped_column(ForeignKey("relocation_tasks.id", ondelete="CASCADE"), nullable=False)
    dependency_type: Mapped[str] = mapped_column(String(24), default="finish_to_start", nullable=False)


class AgentRun(Base):
    __tablename__ = "agent_runs"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    relocation_id: Mapped[UUID] = mapped_column(ForeignKey("relocation_projects.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    graph_name: Mapped[str] = mapped_column(String(80), default="relocation_planner", nullable=False)
    trigger_type: Mapped[str] = mapped_column(String(32), default="initial_plan", nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="succeeded", nullable=False)
    output_summary: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
