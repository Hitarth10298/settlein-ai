"""LangGraph workflow that recommends the next safe relocation task."""
from __future__ import annotations

from datetime import date
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph


class NextActionState(TypedDict, total=False):
    tasks: list[dict[str, Any]]
    dependency_map: dict[str, list[str]]
    eligible: list[dict[str, Any]]
    blocked: list[dict[str, Any]]
    recommendation: dict[str, Any] | None
    explanation: str
    agent_trace: list[dict[str, str]]


def _trace(state: NextActionState, step: str, detail: str) -> list[dict[str, str]]:
    trace = list(state.get("agent_trace", []))
    trace.append({"step": step, "status": "completed", "detail": detail})
    return trace


def inspect_dependencies(state: NextActionState) -> dict[str, Any]:
    tasks = state.get("tasks", [])
    by_key = {task["key"]: task for task in tasks}
    dependency_map = {task["key"]: list(task.get("dependencies", [])) for task in tasks}
    eligible: list[dict[str, Any]] = []
    blocked: list[dict[str, Any]] = []
    for task in tasks:
        if task.get("status") in {"completed", "skipped"}:
            continue
        unmet = [
            key for key in dependency_map[task["key"]]
            if key in by_key and by_key[key].get("status") not in {"completed", "skipped"}
        ]
        if unmet:
            blocked.append({"task_key": task["key"], "title": task["title"], "blocked_by": unmet})
        else:
            eligible.append(task)
    return {
        "dependency_map": dependency_map,
        "eligible": eligible,
        "blocked": blocked,
        "agent_trace": _trace(
            state, "inspect_dependencies",
            f"Checked {len(tasks)} tasks and identified {len(eligible)} actionable tasks and {len(blocked)} dependency-blocked tasks.",
        ),
    }


def rank_actions(state: NextActionState) -> dict[str, Any]:
    today = date.today()
    priority_score = {"urgent": 40, "high": 30, "normal": 20, "low": 10}
    requirement_score = {"required": 12, "recommended": 6, "optional": 0}

    def score(task: dict[str, Any]) -> tuple[int, str]:
        due = task["due_date"]
        if isinstance(due, str):
            due = date.fromisoformat(due)
        days_until_due = (due - today).days
        urgency = 25 if days_until_due < 0 else 18 if days_until_due <= 2 else 12 if days_until_due <= 7 else 4
        status_bonus = 8 if task.get("status") == "in_progress" else 0
        duration_penalty = min(int(task.get("estimated_duration_minutes", 30)) // 60, 4)
        total = (
            priority_score.get(task.get("priority", "normal"), 20)
            + requirement_score.get(task.get("requirement_level", "recommended"), 6)
            + urgency + status_bonus - duration_penalty
        )
        return total, task["key"]

    eligible = sorted(state.get("eligible", []), key=score, reverse=True)
    return {
        "recommendation": eligible[0] if eligible else None,
        "agent_trace": _trace(
            state, "rank_actions",
            "Ranked actionable tasks by priority, requirement level, due-date urgency, in-progress continuity and estimated effort.",
        ),
    }


def explain_recommendation(state: NextActionState) -> dict[str, Any]:
    task = state.get("recommendation")
    if task is None:
        explanation = (
            "All tasks are complete or skipped. Your relocation plan has no remaining actionable tasks."
        )
    else:
        due = task["due_date"]
        if isinstance(due, str):
            due = date.fromisoformat(due)
        days = (due - date.today()).days
        if days < 0:
            timing = f"It is {abs(days)} day(s) past its target date."
        elif days == 0:
            timing = "Its target date is today."
        elif days <= 2:
            timing = f"It is due in {days} day(s)."
        else:
            timing = f"Its target date is {due.isoformat()}."
        explanation = (
            f"{task['title']} is the best next step because it is not blocked by unfinished "
            f"dependencies, has {task.get('priority', 'normal')} priority, and is "
            f"{timing} You remain in control; this recommendation does not change task status "
            "or contact any provider."
        )
    return {
        "explanation": explanation,
        "agent_trace": _trace(
            state, "explain_recommendation",
            "Generated a user-facing explanation from task metadata; no external action was taken.",
        ),
    }


def build_next_action_graph():
    graph = StateGraph(NextActionState)
    graph.add_node("inspect_dependencies", inspect_dependencies)
    graph.add_node("rank_actions", rank_actions)
    graph.add_node("explain_recommendation", explain_recommendation)
    graph.add_edge(START, "inspect_dependencies")
    graph.add_edge("inspect_dependencies", "rank_actions")
    graph.add_edge("rank_actions", "explain_recommendation")
    graph.add_edge("explain_recommendation", END)
    return graph.compile()


_next_action_graph = build_next_action_graph()


async def recommend_next_action(tasks: list[dict[str, Any]]) -> dict[str, Any]:
    result = await _next_action_graph.ainvoke({
        "tasks": tasks,
        "eligible": [],
        "blocked": [],
        "recommendation": None,
        "explanation": "",
        "agent_trace": [],
    })
    return {
        "recommended_task": result.get("recommendation"),
        "explanation": result.get("explanation", ""),
        "blocked_tasks": result.get("blocked", []),
        "agent_trace": result.get("agent_trace", []),
    }
