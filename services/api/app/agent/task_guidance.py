"""Bounded task guidance agent for helping users progress individual tasks."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from app.config import settings


class TaskGuidance(BaseModel):
    overview: str = Field(min_length=10, max_length=500)
    action_steps: list[str] = Field(min_length=3, max_length=6)
    prepare_items: list[str] = Field(max_length=6)
    questions_to_ask: list[str] = Field(max_length=5)
    cautions: list[str] = Field(max_length=4)


def _fallback(task: dict[str, Any], dependency_status: list[str]) -> TaskGuidance:
    category = task.get("category", "")
    title = task.get("title", "this task")
    description = task.get("description", "")
    common = [
        "Confirm the exact requirement with the relevant provider, building office or official source before committing.",
        "Compare at least two suitable options where a choice is involved; check what is included and any extra charges.",
        "Record the confirmed contact, quote or reference number and the date you verified it.",
        "Update this task only after the work or required confirmation is actually complete.",
    ]
    specific = {
        "internet": [
            "Check which internet providers serve your exact building and whether the connection is wired or wireless.",
            "Ask about installation lead time, router charges, deposit, plan validity and cancellation terms.",
        ],
        "society_move_in": [
            "Contact the society or building manager to confirm move-in permissions, documents, deposits and applicable time slots.",
            "Ask whether lift protection, vehicle entry or a refundable move-in deposit is required.",
        ],
        "home_cleaning": [
            "Confirm the property size, rooms, bathrooms and whether deep cleaning or basic cleaning is needed.",
            "Ask for a written scope covering materials, exclusions, arrival window and final price.",
        ],
        "utilities": [
            "Identify which utilities are individually metered and which are managed by the landlord or society.",
            "Confirm the account-transfer or activation process, required documents and any refundable deposit.",
        ],
        "furniture_appliances": [
            "List essential items needed on day one and separate them from items that can wait.",
            "Check delivery, installation, warranty, return and service coverage for the exact locality.",
        ],
        "local_essentials": [
            "Identify the nearest options for the essential services you will need in the first week.",
            "Verify current hours, distance and access directly before relying on a listing.",
        ],
        "documents": [
            "Make a checklist of the address or identity records requested by the relevant institution.",
            "Use the official institution or government source to verify acceptable documents and current procedures.",
        ],
    }
    steps = specific.get(category, []) + common
    if dependency_status:
        overview = f"Before starting {title.lower()}, complete or confirm these prerequisite tasks: {', '.join(dependency_status)}. Then follow the steps below."
    else:
        overview = f"Here is a practical way to move '{title}' forward. {description}".strip()
    return TaskGuidance(
        overview=overview[:500],
        action_steps=steps[:6],
        prepare_items=[
            "Your exact address or building/locality details.",
            "Relevant move-in date and preferred completion window.",
            "Any documents, permissions or previous provider correspondence related to this task.",
        ],
        questions_to_ask=[
            "What exactly is included, and what is excluded?",
            "What is the total cost, including deposits, taxes and one-time charges?",
            "What is the earliest confirmed completion or service date?",
        ],
        cautions=[
            "Do not rely on unverified prices, availability or service claims.",
            "Do not share identity documents or make payments until the provider and request have been independently verified.",
        ],
    )


async def generate_task_guidance(
    task: dict[str, Any], dependency_status: list[str]
) -> dict[str, Any]:
    fallback = _fallback(task, dependency_status)
    api_key = settings.openai_api_key
    if not api_key or not api_key.get_secret_value().strip():
        return {**fallback.model_dump(), "mode": "curated guidance"}

    try:
        from langchain_core.messages import HumanMessage, SystemMessage
        from langchain_openai import ChatOpenAI

        model = ChatOpenAI(
            model=settings.openai_model,
            api_key=api_key.get_secret_value(),
            temperature=0,
            timeout=20,
            max_retries=1,
        ).with_structured_output(TaskGuidance)
        result = await model.ainvoke([
            SystemMessage(content=(
                "You are SettleIn AI's relocation task coach. Give concise, practical steps for the supplied task. "
                "Use only the supplied task and dependency context. Never invent providers, phone numbers, prices, "
                "availability, legal rules or official requirements. Tell the user what to verify with the relevant "
                "provider or official source. Do not recommend payment or sharing sensitive documents before verification. "
                "Return 3-6 actionable steps, preparation items, useful questions and cautions."
            )),
            HumanMessage(content=f"Task context: {task}\nUnfinished prerequisites: {dependency_status}"),
        ])
        return {**result.model_dump(), "mode": "AI-assisted guidance"}
    except Exception:
        return {**fallback.model_dump(), "mode": "curated guidance (AI unavailable)"}
