from datetime import date, timedelta

import pytest

from app.agent.planner import generate_plan_preview, validate_tasks
from app.schemas import RelocationIntake


@pytest.mark.asyncio
async def test_fallback_planner_creates_bounded_tasks(monkeypatch):
    from app.agent import planner

    monkeypatch.setattr(planner.settings, "openai_api_key", None)
    intake = RelocationIntake(
        origin_city="Ahmedabad",
        destination_city="Bengaluru",
        destination_locality="Whitefield",
        move_date=date.today() + timedelta(days=10),
        accommodation_status="secured",
        employer_support="none",
        service_needs=["internet", "home_cleaning"],
    )

    result = await generate_plan_preview(intake)

    assert result.destination == "Whitefield, Bengaluru"
    assert result.llm_enhanced is False
    assert result.tasks
    assert all(
        result.planning_start_date <= task.due_date <= result.planning_end_date
        for task in result.tasks
    )
    keys = {task.key for task in result.tasks}
    assert all(set(task.dependencies).issubset(keys) for task in result.tasks)
    assert {"understand_context", "select_templates", "compose_plan", "validate_plan"}.issubset(
        {step.step for step in result.agent_trace}
    )


@pytest.mark.asyncio
async def test_plan_includes_explicitly_requested_categories(monkeypatch):
    from app.agent import planner

    monkeypatch.setattr(planner.settings, "openai_api_key", None)
    intake = RelocationIntake(
        destination_city="Bengaluru",
        destination_locality="Whitefield",
        move_date=date.today() + timedelta(days=7),
        accommodation_status="secured",
        service_needs=["furniture_appliances", "documents"],
    )
    result = await generate_plan_preview(intake)
    categories = {task.category.value for task in result.tasks}
    assert "furniture_appliances" in categories
    assert "documents" in categories


def test_validator_rejects_dependency_cycles():
    intake = RelocationIntake(
        destination_city="Bengaluru",
        destination_locality="Whitefield",
        move_date=date.today() + timedelta(days=4),
    )
    tasks = [
        {"key": "a", "dependencies": ["b"], "due_date": intake.move_date},
        {"key": "b", "dependencies": ["a"], "due_date": intake.move_date},
    ]
    assert any("cycle" in error for error in validate_tasks(tasks, intake))
