"""Agentic relocation planning graph.

The LLM selects from a bounded task catalogue. Deterministic nodes compose and
validate the plan so the model cannot invent providers, prices or availability.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from langgraph.graph import END, START, StateGraph

from app.agent.state import RelocationPlanState
from app.agent.templates import (
    CATEGORY_TO_TEMPLATE,
    TEMPLATE_CATALOGUE,
    choose_fallback_templates,
    compose_tasks,
)
from app.config import settings
from app.schemas import AgentTraceStep, PlanPreviewResponse, RelocationIntake, TemplateSelection


def _trace(state: RelocationPlanState, step: str, detail: str) -> list[dict[str, str]]:
    trace = list(state.get("agent_trace", []))
    trace.append({"step": step, "status": "completed", "detail": detail})
    return trace


async def understand_context(state: RelocationPlanState) -> dict[str, Any]:
    intake = RelocationIntake.model_validate(state["intake"])
    return {
        "intake": intake.model_dump(mode="json"),
        "agent_trace": _trace(
            state, "understand_context",
            f"Validated destination, locality, move date and {len(intake.service_needs)} selected needs.",
        ),
    }


async def select_templates(state: RelocationPlanState) -> dict[str, Any]:
    """Use an LLM to select relevant tools/templates, falling back deterministically."""
    intake = RelocationIntake.model_validate(state["intake"])
    fallback = choose_fallback_templates(intake)
    selected = fallback
    warnings = list(state.get("warnings", []))
    llm_enhanced = False
    summary = (
        f"A practical setup plan for {intake.destination_locality}, {intake.destination_city}, "
        "prioritized around your move date and selected services."
    )
    considerations: list[str] = []

    api_key = settings.openai_api_key
    if state.get("allow_llm", True) and api_key and api_key.get_secret_value().strip():
        try:
            from langchain_core.messages import HumanMessage, SystemMessage
            from langchain_openai import ChatOpenAI

            catalogue = [
                {
                    "key": key,
                    "category": item["category"].value,
                    "title": item["title"],
                    "description": item["description"],
                }
                for key, item in TEMPLATE_CATALOGUE.items()
            ]
            model = ChatOpenAI(
                model=settings.openai_model,
                api_key=api_key.get_secret_value(),
                temperature=0,
                timeout=25,
                max_retries=1,
            ).with_structured_output(TemplateSelection)
            result = await model.ainvoke([
                SystemMessage(content=(
                    "You are the planning agent for SettleIn AI. Select only relevant template keys "
                    "from the supplied catalogue. Do not invent providers, prices, opening hours, "
                    "availability, rules or legal requirements. Include all explicitly requested "
                    "service categories. Avoid redundant tasks. Return a concise user-facing summary."
                )),
                HumanMessage(content=(
                    f"Relocation context: {intake.model_dump(mode='json')}\n"
                    f"Allowed task templates: {catalogue}\n"
                    "Select appropriate task templates and explain the plan briefly."
                )),
            ])
            allowed = set(TEMPLATE_CATALOGUE)
            model_selected = [key for key in result.selected_template_keys if key in allowed]
            selected = list(dict.fromkeys(model_selected or fallback))
            # Model reasoning may prioritize, but may not discard requested needs.
            required = [CATEGORY_TO_TEMPLATE[item] for item in intake.service_needs]
            selected = list(dict.fromkeys(selected + required))
            if intake.accommodation_status.value == "secured" and any(
                key in selected for key in (
                    "arrange_internet", "book_move_in_cleaning", "verify_utilities", "plan_furniture_setup"
                )
            ):
                selected.append("confirm_move_in_access")
            selected = list(dict.fromkeys(selected))
            summary = result.planning_summary
            considerations = result.additional_considerations
            llm_enhanced = True
        except Exception as exc:  # safe fallback: planning must remain available
            warnings.append(
                f"AI template selection was unavailable; curated planning rules were used ({type(exc).__name__})."
            )

    return {
        "selected_template_keys": selected,
        "planning_summary": summary,
        "additional_considerations": considerations,
        "warnings": warnings,
        "llm_enhanced": llm_enhanced,
        "agent_trace": _trace(
            state, "select_templates",
            "Selected from a bounded task catalogue using "
            + ("the configured LLM." if llm_enhanced else "curated fallback rules."),
        ),
    }


async def compose_plan(state: RelocationPlanState) -> dict[str, Any]:
    intake = RelocationIntake.model_validate(state["intake"])
    tasks = compose_tasks(intake, state.get("selected_template_keys", []))
    return {
        "tasks": tasks,
        "agent_trace": _trace(
            state, "compose_plan",
            f"Composed {len(tasks)} tasks with priorities, target dates, dependencies and rationales.",
        ),
    }


def _has_cycle(tasks: list[dict[str, Any]]) -> bool:
    graph = {task["key"]: task["dependencies"] for task in tasks}
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node: str) -> bool:
        if node in visiting:
            return True
        if node in visited:
            return False
        visiting.add(node)
        for dependency in graph.get(node, []):
            if dependency in graph and visit(dependency):
                return True
        visiting.remove(node)
        visited.add(node)
        return False

    return any(visit(node) for node in graph)


def validate_tasks(tasks: list[dict[str, Any]], intake: RelocationIntake) -> list[str]:
    errors: list[str] = []
    keys = [task["key"] for task in tasks]
    if len(keys) != len(set(keys)):
        errors.append("Duplicate task keys were generated.")
    known = set(keys)
    start, end = intake.move_date - timedelta(days=14), intake.move_date + timedelta(days=14)
    for task in tasks:
        if task["due_date"] < start or task["due_date"] > end:
            errors.append(f"Task {task['key']} falls outside the planning window.")
        for dependency in task["dependencies"]:
            if dependency not in known:
                errors.append(f"Task {task['key']} references an unknown dependency.")
            if dependency == task["key"]:
                errors.append(f"Task {task['key']} cannot depend on itself.")
    if _has_cycle(tasks):
        errors.append("The task dependency graph contains a cycle.")
    return errors


async def validate_plan(state: RelocationPlanState) -> dict[str, Any]:
    intake = RelocationIntake.model_validate(state["intake"])
    errors = validate_tasks(state.get("tasks", []), intake)
    return {
        "validation_errors": errors,
        "agent_trace": _trace(
            state, "validate_plan",
            "Checked task schema, planning-window boundaries, dependency references and cycles.",
        ),
    }


async def repair_plan(state: RelocationPlanState) -> dict[str, Any]:
    """Perform bounded repairs; do not make assumptions about real-world facts."""
    tasks = [dict(task) for task in state.get("tasks", [])]
    keys = {task["key"] for task in tasks}
    for task in tasks:
        task["dependencies"] = [
            key for key in task["dependencies"] if key in keys and key != task["key"]
        ]
    intake = RelocationIntake.model_validate(state["intake"])
    errors = validate_tasks(tasks, intake)
    warnings = list(state.get("warnings", []))
    if errors:
        warnings.append("Some plan constraints need user review: " + "; ".join(errors))
    return {
        "tasks": tasks,
        "validation_errors": errors,
        "warnings": warnings,
        "agent_trace": _trace(
            state, "repair_plan",
            "Removed invalid dependency references and revalidated the plan; no external action was taken.",
        ),
    }


def build_planning_graph():
    graph = StateGraph(RelocationPlanState)
    graph.add_node("understand_context", understand_context)
    graph.add_node("select_templates", select_templates)
    graph.add_node("compose_plan", compose_plan)
    graph.add_node("validate_plan", validate_plan)
    graph.add_node("repair_plan", repair_plan)
    graph.add_edge(START, "understand_context")
    graph.add_edge("understand_context", "select_templates")
    graph.add_edge("select_templates", "compose_plan")
    graph.add_edge("compose_plan", "validate_plan")
    graph.add_conditional_edges(
        "validate_plan",
        lambda state: "repair_plan" if state.get("validation_errors") else END,
        {"repair_plan": "repair_plan", END: END},
    )
    graph.add_edge("repair_plan", END)
    return graph.compile()


_planning_graph = build_planning_graph()


async def generate_plan_preview(intake: RelocationIntake, allow_llm: bool = True) -> PlanPreviewResponse:
    result = await _planning_graph.ainvoke({
        "intake": intake.model_dump(mode="json"),
        "allow_llm": allow_llm,
        "selected_template_keys": [],
        "planning_summary": "",
        "additional_considerations": [],
        "tasks": [],
        "validation_errors": [],
        "warnings": [],
        "agent_trace": [],
        "llm_enhanced": False,
    })
    tasks = result.get("tasks", [])
    if not tasks:
        raise RuntimeError("The planner could not produce a valid task plan.")
    if result.get("validation_errors"):
        raise RuntimeError("The planner produced a task graph that needs manual review.")

    summary = result.get("planning_summary") or (
        f"A practical setup plan for {intake.destination_locality}, {intake.destination_city}."
    )
    if result.get("additional_considerations"):
        summary += " Consider: " + "; ".join(result["additional_considerations"])
    return PlanPreviewResponse(
        plan_title=f"Your move to {intake.destination_city}",
        summary=summary,
        destination=f"{intake.destination_locality}, {intake.destination_city}",
        move_date=intake.move_date,
        planning_start_date=intake.move_date - timedelta(days=14),
        planning_end_date=intake.move_date + timedelta(days=14),
        tasks=tasks,
        agent_trace=[AgentTraceStep.model_validate(step) for step in result.get("agent_trace", [])],
        llm_enhanced=bool(result.get("llm_enhanced", False)),
        warnings=result.get("warnings", []),
    )
