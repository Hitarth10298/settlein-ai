"""Preview and apply a revised relocation schedule while preserving user progress."""
from datetime import date, timedelta, datetime, timezone
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.agent.planner import generate_plan_preview
from app.database import engine
from app.models import AgentRun, RelocationProject, RelocationTask, TaskDependency
from app.schemas import RelocationIntake

LOCAL_USER_ID = UUID("00000000-0000-0000-0000-000000000001")

router = APIRouter(tags=["replanning"])


class ReplanRequest(BaseModel):
    move_date: date
    expected_plan_version: int = Field(ge=1)

    @field_validator("move_date")
    @classmethod
    def move_date_must_be_reasonable(cls, value: date) -> date:
        today = date.today()
        if value < today - timedelta(days=30) or value > today + timedelta(days=365):
            raise ValueError("New move date must be within the next 12 months (or no more than 30 days in the past).")
        return value


def _project_and_intake(session: Session, relocation_id: UUID):
    project = session.scalar(select(RelocationProject).where(
        RelocationProject.id == relocation_id,
        RelocationProject.user_id == LOCAL_USER_ID,
    ))
    if project is None:
        raise HTTPException(status_code=404, detail="Relocation not found.")
    intake = RelocationIntake(
        origin_city=project.origin_city_text,
        destination_city=project.destination_city,
        destination_locality=project.destination_locality_text,
        move_date=project.move_date,
        accommodation_status=project.accommodation_status,
        household_type=project.household_type,
        employer_support=project.employer_support,
        service_needs=project.service_needs or [],
        request_text=project.request_text,
    )
    return project, intake


def _build_candidate(intake: RelocationIntake, new_move_date: date):
    revised = intake.model_copy(update={"move_date": new_move_date})
    return revised


@router.post("/relocations/{relocation_id}/replan/preview")
async def preview_replan(relocation_id: UUID, payload: ReplanRequest):
    with Session(engine) as session:
        project, intake = _project_and_intake(session, relocation_id)
        if payload.expected_plan_version != project.plan_version:
            raise HTTPException(status_code=409, detail="This plan has changed. Refresh it before previewing a replan.")
        current_tasks = list(session.scalars(select(RelocationTask).where(
            RelocationTask.relocation_id == relocation_id
        )))
        old_date = project.move_date
        version = project.plan_version

    if payload.move_date == old_date:
        raise HTTPException(status_code=422, detail="Choose a different move-in date.")
    candidate = await generate_plan_preview(_build_candidate(intake, payload.move_date), allow_llm=False)
    current_by_key = {task.task_key: task for task in current_tasks}
    proposed_keys = {task.key for task in candidate.tasks}
    completed_kept = [
        task.task_key for task in current_tasks
        if task.status in {"completed", "skipped"} and task.task_key not in proposed_keys
    ]
    preserved = [
        task.key for task in candidate.tasks
        if task.key in current_by_key and current_by_key[task.key].status in {"completed", "skipped", "in_progress", "waiting_provider", "blocked"}
    ]
    added = [task.key for task in candidate.tasks if task.key not in current_by_key]
    removed = [
        task.task_key for task in current_tasks
        if task.task_key not in proposed_keys and task.task_key not in completed_kept
    ]
    return {
        "relocation_id": str(relocation_id),
        "current_plan_version": version,
        "old_move_date": old_date,
        "new_move_date": payload.move_date,
        "proposed_plan": candidate,
        "changes": {
            "preserved_progress": preserved,
            "completed_tasks_retained": completed_kept,
            "new_tasks": added,
            "removed_tasks": removed,
            "rescheduled_tasks": [
                {"task_key": task.key, "old_due_date": current_by_key[task.key].due_date,
                 "new_due_date": task.due_date}
                for task in candidate.tasks
                if task.key in current_by_key and current_by_key[task.key].due_date != task.due_date
            ],
        },
        "requires_confirmation": True,
    }


@router.post("/relocations/{relocation_id}/replan/apply")
async def apply_replan(relocation_id: UUID, payload: ReplanRequest):
    with Session(engine) as session:
        project, intake = _project_and_intake(session, relocation_id)
        if payload.expected_plan_version != project.plan_version:
            raise HTTPException(status_code=409, detail="This plan has changed. Refresh it and preview the replan again.")
        current_tasks = list(session.scalars(select(RelocationTask).where(
            RelocationTask.relocation_id == relocation_id
        )))
        old_by_key = {task.task_key: task for task in current_tasks}
        old_date = project.move_date

    if payload.move_date == old_date:
        raise HTTPException(status_code=422, detail="Choose a different move-in date.")
    candidate = await generate_plan_preview(_build_candidate(intake, payload.move_date), allow_llm=False)
    candidate_by_key = {task.key: task for task in candidate.tasks}

    try:
        with Session(engine) as session, session.begin():
            project = session.scalar(select(RelocationProject).where(
                RelocationProject.id == relocation_id,
                RelocationProject.user_id == LOCAL_USER_ID,
            ).with_for_update())
            if project is None:
                raise HTTPException(status_code=404, detail="Relocation not found.")
            if project.plan_version != payload.expected_plan_version:
                raise HTTPException(status_code=409, detail="This plan changed while replanning. Refresh and try again.")

            existing = list(session.scalars(select(RelocationTask).where(
                RelocationTask.relocation_id == relocation_id
            )))
            existing_by_key = {task.task_key: task for task in existing}
            kept_keys = set(candidate_by_key)
            # Completed work is historical truth: retain it even if a revised template no longer includes it.
            kept_keys.update(task.task_key for task in existing if task.status in {"completed", "skipped"})

            session.execute(delete(TaskDependency).where(TaskDependency.relocation_id == relocation_id))
            for task in existing:
                if task.task_key not in kept_keys:
                    session.delete(task)
            session.flush()

            ordered_keys = [task.key for task in candidate.tasks]
            ordered_keys += [task.task_key for task in existing if task.status in {"completed", "skipped"} and task.task_key not in candidate_by_key]
            task_rows = {}
            for index, key in enumerate(ordered_keys):
                planned = candidate_by_key.get(key)
                previous = existing_by_key.get(key)
                if planned is None and previous is not None:
                    previous.sort_order = index
                    task_rows[key] = previous
                    continue
                if previous is not None and previous.status in {"completed", "skipped"}:
                    # Preserve historical task details and target date for work already closed.
                    previous.sort_order = index
                    task_rows[key] = previous
                    continue
                if previous is None:
                    previous = RelocationTask(
                        relocation_id=relocation_id, task_key=key,
                        category=planned.category.value, title=planned.title,
                        description=planned.description, priority=planned.priority.value,
                        requirement_level=planned.requirement_level.value,
                        due_date=planned.due_date, offset_from_move_days=planned.offset_from_move_days,
                        estimated_duration_minutes=planned.estimated_duration_minutes,
                        rationale=planned.rationale, origin=planned.origin,
                        status="not_started", sort_order=index,
                    )
                    session.add(previous)
                else:
                    previous.category = planned.category.value
                    previous.title = planned.title
                    previous.description = planned.description
                    previous.priority = planned.priority.value
                    previous.requirement_level = planned.requirement_level.value
                    previous.due_date = planned.due_date
                    previous.offset_from_move_days = planned.offset_from_move_days
                    previous.estimated_duration_minutes = planned.estimated_duration_minutes
                    previous.rationale = planned.rationale
                    previous.origin = planned.origin
                    previous.sort_order = index
                task_rows[key] = previous

            session.flush()
            for planned in candidate.tasks:
                task_row = task_rows[planned.key]
                for dependency_key in planned.dependencies:
                    dependency_row = task_rows.get(dependency_key)
                    if dependency_row is not None:
                        session.add(TaskDependency(
                            relocation_id=relocation_id, task_id=task_row.id,
                            depends_on_task_id=dependency_row.id,
                        ))

            project.move_date = payload.move_date
            project.planning_start_date = candidate.planning_start_date
            project.planning_end_date = candidate.planning_end_date
            project.summary = candidate.summary
            project.llm_enhanced = candidate.llm_enhanced
            project.warnings = candidate.warnings
            project.plan_version += 1
            project.updated_at = datetime.now(timezone.utc)
            session.add(AgentRun(
                relocation_id=relocation_id, user_id=project.user_id,
                graph_name="relocation_replanner", trigger_type="date_change",
                status="succeeded",
                output_summary={
                    "old_move_date": old_date.isoformat(),
                    "new_move_date": payload.move_date.isoformat(),
                    "plan_version": project.plan_version,
                    "preserved_completed_tasks": [
                        task.task_key for task in existing if task.status == "completed"
                    ],
                },
            ))
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Could not apply the revised plan. No changes were saved.") from exc

    from app.routers.relocations import get_relocation
    saved = get_relocation(relocation_id)
    return {
        "message": "Revised plan applied. Existing task progress was preserved where possible.",
        "changes": {
            "previous_move_date": old_date,
            "new_move_date": payload.move_date,
            "new_plan_version": saved.plan_version,
        },
        "plan": saved,
    }
