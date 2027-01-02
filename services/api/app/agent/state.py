"""LangGraph state for the relocation planning workflow."""

from typing import Any, TypedDict


class RelocationPlanState(TypedDict, total=False):
    intake: dict[str, Any]
    selected_template_keys: list[str]
    planning_summary: str
    additional_considerations: list[str]
    tasks: list[dict[str, Any]]
    validation_errors: list[str]
    warnings: list[str]
    agent_trace: list[dict[str, str]]
    llm_enhanced: bool
    allow_llm: bool
