"""Persistent relocation project and task endpoints."""
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.agent.planner import generate_plan_preview
from app.database import engine
from app.models import AgentRun, RelocationProject, RelocationTask, TaskDependency
from app.schemas import (
    PersistedTaskResponse, RelocationCreateResponse, RelocationIntake,
    RelocationListItem, RelocationListResponse, TaskStatusUpdate,
)

router = APIRouter(tags=["relocations"])
# Temporary single-user identity for the local MVP. Replace with verified JWT subject
# before exposing this API to multiple users or production traffic.
LOCAL_USER_ID = UUID("00000000-0000-0000-0000-000000000001")


def _load_plan(session: Session, project: RelocationProject) -> dict:
    tasks = list(session.scalars(
        select(RelocationTask).where(RelocationTask.relocation_id == project.id)
        .order_by(RelocationTask.sort_order)
    ))
    edges = list(session.scalars(
        select(TaskDependency).where(TaskDependency.relocation_id == project.id)
    ))
    key_by_id = {task.id: task.task_key for task in tasks}
    dependency_map: dict[UUID, list[str]] = {task.id: [] for task in tasks}
    for edge in edges:
        dependency_map.setdefault(edge.task_id, []).append(key_by_id[edge.depends_on_task_id])
    run = session.scalar(
        select(AgentRun).where(AgentRun.relocation_id == project.id)
        .order_by(AgentRun.created_at.desc()).limit(1)
    )
    return {
        "relocation_id": str(project.id),
        "plan_version": project.plan_version,
        "plan_title": project.plan_title,
        "summary": project.summary,
        "destination": f"{project.destination_locality_text}, {project.destination_city}",
        "move_date": project.move_date,
        "planning_start_date": project.planning_start_date,
        "planning_end_date": project.planning_end_date,
        "tasks": [{
            "id": str(task.id), "key": task.task_key, "category": task.category,
            "title": task.title, "description": task.description, "priority": task.priority,
            "requirement_level": task.requirement_level, "due_date": task.due_date,
            "offset_from_move_days": task.offset_from_move_days,
            "estimated_duration_minutes": task.estimated_duration_minutes,
            "dependencies": dependency_map.get(task.id, []), "rationale": task.rationale,
            "origin": task.origin, "status": task.status,
        } for task in tasks],
        "agent_trace": (run.output_summary or {}).get("agent_trace", []) if run else [],
        "llm_enhanced": project.llm_enhanced,
        "warnings": project.warnings or [],
    }


@router.post("/relocations", response_model=RelocationCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_relocation(payload: RelocationIntake) -> RelocationCreateResponse:
    """Generate a plan and persist its project, tasks, dependencies and agent trace atomically."""
    try:
        plan = await generate_plan_preview(payload)
        with Session(engine) as session, session.begin():
            project = RelocationProject(
                user_id=LOCAL_USER_ID, origin_city_text=payload.origin_city,
                destination_city=payload.destination_city,
                destination_locality_text=payload.destination_locality,
                move_date=payload.move_date, planning_start_date=plan.planning_start_date,
                planning_end_date=plan.planning_end_date,
                accommodation_status=payload.accommodation_status.value,
                household_type=payload.household_type.value,
                employer_support=payload.employer_support.value,
                service_needs=[item.value for item in payload.service_needs],
                request_text=payload.request_text, plan_title=plan.plan_title,
                summary=plan.summary, llm_enhanced=plan.llm_enhanced, warnings=plan.warnings,
            )
            session.add(project)
            session.flush()
            task_by_key: dict[str, RelocationTask] = {}
            for index, item in enumerate(plan.tasks):
                task = RelocationTask(
                    relocation_id=project.id, task_key=item.key, category=item.category.value,
                    title=item.title, description=item.description, priority=item.priority.value,
                    requirement_level=item.requirement_level.value, due_date=item.due_date,
                    offset_from_move_days=item.offset_from_move_days,
                    estimated_duration_minutes=item.estimated_duration_minutes,
                    rationale=item.rationale, origin=item.origin, sort_order=index,
                )
                session.add(task)
                task_by_key[item.key] = task
            session.flush()
            for item in plan.tasks:
                for dependency_key in item.dependencies:
                    dependency = task_by_key.get(dependency_key)
                    if dependency:
                        session.add(TaskDependency(
                            relocation_id=project.id, task_id=task_by_key[item.key].id,
                            depends_on_task_id=dependency.id,
                        ))
            session.add(AgentRun(
                relocation_id=project.id, user_id=LOCAL_USER_ID,
                output_summary={"agent_trace": [step.model_dump() for step in plan.agent_trace]},
            ))
            session.flush()
            response = _load_plan(session, project)
        return RelocationCreateResponse.model_validate(response)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Could not save the relocation plan. Please retry.") from exc


@router.get("/relocations", response_model=RelocationListResponse)
def list_relocations() -> RelocationListResponse:
    """Return the current user's saved relocation plans, newest first."""
    with Session(engine) as session:
        projects = list(session.scalars(
            select(RelocationProject)
            .where(RelocationProject.user_id == LOCAL_USER_ID)
            .order_by(RelocationProject.created_at.desc())
            .limit(100)
        ))
        if not projects:
            return RelocationListResponse(items=[])

        project_ids = [project.id for project in projects]
        task_rows = session.execute(
            select(RelocationTask.relocation_id, RelocationTask.status)
            .where(RelocationTask.relocation_id.in_(project_ids))
        ).all()
        statuses_by_project: dict[UUID, list[str]] = {}
        for relocation_id, task_status in task_rows:
            statuses_by_project.setdefault(relocation_id, []).append(task_status)

        items = []
        for project in projects:
            task_statuses = statuses_by_project.get(project.id, [])
            if task_statuses and all(value in {"completed", "skipped"} for value in task_statuses):
                progress_status = "completed"
            elif any(value != "not_started" for value in task_statuses):
                progress_status = "in_progress"
            else:
                progress_status = "not_started"
            items.append(RelocationListItem(
                relocation_id=str(project.id),
                plan_title=project.plan_title,
                destination=f"{project.destination_locality_text}, {project.destination_city}",
                move_date=project.move_date,
                status=progress_status,
                plan_version=project.plan_version,
                created_at=project.created_at,
            ))
        return RelocationListResponse(items=items)


@router.get("/relocations/{relocation_id}", response_model=RelocationCreateResponse)
def get_relocation(relocation_id: UUID) -> RelocationCreateResponse:
    with Session(engine) as session:
        project = session.scalar(select(RelocationProject).where(
            RelocationProject.id == relocation_id, RelocationProject.user_id == LOCAL_USER_ID,
        ))
        if project is None:
            raise HTTPException(status_code=404, detail="Relocation not found.")
        return RelocationCreateResponse.model_validate(_load_plan(session, project))


@router.get("/relocations/{relocation_id}/next-action")
async def get_next_action(relocation_id: UUID) -> dict:
    """Recommend the next actionable task without changing plan state."""
    from app.agent.next_action import recommend_next_action

    with Session(engine) as session:
        project = session.scalar(select(RelocationProject).where(
            RelocationProject.id == relocation_id, RelocationProject.user_id == LOCAL_USER_ID,
        ))
        if project is None:
            raise HTTPException(status_code=404, detail="Relocation not found.")
        plan = _load_plan(session, project)

    return await recommend_next_action(plan["tasks"])


@router.get("/relocations/{relocation_id}/tasks/{task_id}/guidance")
async def get_task_guidance(relocation_id: UUID, task_id: UUID) -> dict:
    """Generate grounded, non-executing guidance for one task in the user's plan."""
    from app.agent.task_guidance import generate_task_guidance

    with Session(engine) as session:
        project = session.scalar(select(RelocationProject).where(
            RelocationProject.id == relocation_id, RelocationProject.user_id == LOCAL_USER_ID,
        ))
        if project is None:
            raise HTTPException(status_code=404, detail="Relocation not found.")
        task = session.scalar(select(RelocationTask).where(
            RelocationTask.id == task_id, RelocationTask.relocation_id == relocation_id,
        ))
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found in this relocation.")
        all_tasks = list(session.scalars(select(RelocationTask).where(
            RelocationTask.relocation_id == relocation_id,
        )))
        task_by_id = {item.id: item for item in all_tasks}
        edges = list(session.scalars(select(TaskDependency).where(
            TaskDependency.relocation_id == relocation_id,
        )))
        unmet = []
        for edge in edges:
            if edge.task_id == task.id:
                prerequisite = task_by_id.get(edge.depends_on_task_id)
                if prerequisite and prerequisite.status not in {"completed", "skipped"}:
                    unmet.append(prerequisite.title)
        task_data = {
            "key": task.task_key, "category": task.category, "title": task.title,
            "description": task.description, "priority": task.priority,
            "requirement_level": task.requirement_level, "due_date": task.due_date.isoformat(),
            "rationale": task.rationale, "status": task.status,
            "destination_locality": project.destination_locality_text,
            "destination_city": project.destination_city,
            "move_date": project.move_date.isoformat(),
            "accommodation_status": project.accommodation_status,
            "household_type": project.household_type,
        }

    guidance = await generate_task_guidance(task_data, unmet)
    return {
        "relocation_id": str(relocation_id),
        "task_id": str(task_id),
        "task_title": task_data["title"],
        "blocked_by": unmet,
        **guidance,
    }


@router.patch("/tasks/{task_id}", response_model=PersistedTaskResponse)
def update_task_status(task_id: UUID, payload: TaskStatusUpdate) -> PersistedTaskResponse:
    with Session(engine) as session:
        task = session.scalar(
            select(RelocationTask).join(
                RelocationProject, RelocationProject.id == RelocationTask.relocation_id
            ).where(RelocationTask.id == task_id, RelocationProject.user_id == LOCAL_USER_ID)
        )
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found.")
        task.status = payload.status
        task.completed_at = datetime.now(timezone.utc) if payload.status == "completed" else None
        session.commit()
        return PersistedTaskResponse(
            id=str(task.id), key=task.task_key, category=task.category, title=task.title,
            description=task.description, priority=task.priority,
            requirement_level=task.requirement_level, due_date=task.due_date,
            offset_from_move_days=task.offset_from_move_days,
            estimated_duration_minutes=task.estimated_duration_minutes,
            dependencies=[], rationale=task.rationale, origin=task.origin, status=task.status,
        )
