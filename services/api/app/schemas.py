"""Validated API and agent contracts."""

from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AccommodationStatus(StrEnum):
    SECURED = "secured"
    SEARCHING = "searching"
    TEMPORARY = "temporary"
    OTHER = "other"
    UNKNOWN = "unknown"


class HouseholdType(StrEnum):
    INDIVIDUAL = "individual"
    COUPLE = "couple"
    FAMILY = "family"
    SHARED = "shared"
    OTHER = "other"
    UNKNOWN = "unknown"


class EmployerSupport(StrEnum):
    NONE = "none"
    PARTIAL = "partial"
    FULL = "full"
    UNKNOWN = "unknown"


class ServiceCategory(StrEnum):
    SOCIETY_MOVE_IN = "society_move_in"
    INTERNET = "internet"
    HOME_CLEANING = "home_cleaning"
    UTILITIES = "utilities"
    FURNITURE_APPLIANCES = "furniture_appliances"
    LOCAL_ESSENTIALS = "local_essentials"
    DOCUMENTS = "documents"


class Priority(StrEnum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class RequirementLevel(StrEnum):
    REQUIRED = "required"
    RECOMMENDED = "recommended"
    OPTIONAL = "optional"


class RelocationIntake(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    origin_city: str | None = Field(default=None, max_length=120)
    destination_city: str = Field(min_length=2, max_length=120)
    destination_locality: str = Field(min_length=2, max_length=120)
    move_date: date
    accommodation_status: AccommodationStatus = AccommodationStatus.UNKNOWN
    household_type: HouseholdType = HouseholdType.INDIVIDUAL
    employer_support: EmployerSupport = EmployerSupport.NONE
    service_needs: list[ServiceCategory] = Field(default_factory=list, max_length=7)
    request_text: str | None = Field(default=None, max_length=4000)

    @field_validator("move_date")
    @classmethod
    def move_date_must_be_reasonable(cls, value: date) -> date:
        from datetime import date as date_type, timedelta

        today = date_type.today()
        if value < today - timedelta(days=30):
            raise ValueError("Move date cannot be more than 30 days in the past.")
        if value > today + timedelta(days=365):
            raise ValueError("Move date cannot be more than 12 months in the future.")
        return value


class PlannedTask(BaseModel):
    key: str
    category: ServiceCategory
    title: str
    description: str
    priority: Priority
    requirement_level: RequirementLevel
    due_date: date
    offset_from_move_days: int
    estimated_duration_minutes: int = Field(ge=5, le=480)
    dependencies: list[str] = Field(default_factory=list)
    rationale: str
    origin: str = "template"


class AgentTraceStep(BaseModel):
    step: str
    status: str = "completed"
    detail: str


class PlanPreviewRequest(BaseModel):
    relocation: RelocationIntake


class PlanPreviewResponse(BaseModel):
    plan_title: str
    summary: str
    destination: str
    move_date: date
    planning_start_date: date
    planning_end_date: date
    tasks: list[PlannedTask]
    agent_trace: list[AgentTraceStep]
    llm_enhanced: bool
    warnings: list[str] = Field(default_factory=list)


class TemplateSelection(BaseModel):
    """Constrained model output: the LLM may select only known template keys."""

    selected_template_keys: list[str] = Field(min_length=1, max_length=7)
    planning_summary: str = Field(min_length=10, max_length=400)
    additional_considerations: list[str] = Field(default_factory=list, max_length=5)


class PersistedTaskResponse(PlannedTask):
    id: str
    status: str = "not_started"


class RelocationCreateResponse(PlanPreviewResponse):
    relocation_id: str
    plan_version: int = 1
    tasks: list[PersistedTaskResponse]


class TaskStatusUpdate(BaseModel):
    status: str = Field(pattern="^(not_started|in_progress|waiting_provider|blocked|completed|skipped)$")


class RelocationListItem(BaseModel):
    relocation_id: str
    plan_title: str
    destination: str
    move_date: date
    status: str
    plan_version: int
    created_at: datetime


class RelocationListResponse(BaseModel):
    items: list[RelocationListItem]
