"""Context-aware, category-specific relocation task guidance."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from app.config import settings


class TaskGuidance(BaseModel):
    overview: str = Field(min_length=10, max_length=500)
    action_steps: list[str] = Field(min_length=3, max_length=6)
    prepare_items: list[str] = Field(min_length=3, max_length=6)
    questions_to_ask: list[str] = Field(min_length=3, max_length=5)
    cautions: list[str] = Field(max_length=4)


# The deterministic path is intentionally complete: the product remains useful
# without an API key, and each category receives genuinely different guidance.
CATEGORY_GUIDANCE: dict[str, dict[str, list[str]]] = {
    "home_cleaning": {
        "action_steps": [
            "Confirm whether the apartment will be empty and when you can hand over access to the cleaning team.",
            "Estimate the carpet area and count bedrooms, bathrooms, kitchen and balconies so providers quote on the same scope.",
            "Decide whether you need deep cleaning, post-construction cleaning or a standard move-in clean.",
            "Request an itemised quote and confirm whether equipment, chemicals, taxes and travel are included.",
            "Schedule the clean before furniture and cartons arrive, then inspect the rooms against the agreed scope.",
        ],
        "prepare_items": [
            "Approximate apartment area and number of bedrooms and bathrooms.",
            "Room list, including kitchen, balconies and any utility area to be cleaned.",
            "Preferred cleaning date and the time access to the apartment is available.",
            "Whether the property is furnished, vacant or recently renovated.",
            "Building entry instructions and a contact who can provide access.",
        ],
        "questions_to_ask": [
            "Does the quote include kitchen cabinets, appliances, bathrooms, windows and balconies?",
            "Is this deep cleaning or standard cleaning, and what tasks are excluded?",
            "Are cleaning materials, machines and staff travel included in the quoted price?",
            "How many cleaners will attend and how long should the job take?",
            "What happens if an agreed area is missed or needs to be re-cleaned?",
        ],
        "cautions": [
            "Confirm apartment access and building rules before fixing the appointment.",
            "Keep valuables and personal documents secured; inspect the work before final sign-off.",
        ],
    },
    "local_essentials": {
        "action_steps": [
            "Use the destination locality and exact society or landmark to define a practical search radius.",
            "Create separate shortlist groups for groceries, pharmacies, clinics and public transport rather than one mixed list.",
            "Prioritise options by distance, opening hours and the service you actually need.",
            "Verify each candidate's current address, hours and services directly before relying on it.",
            "Save the most useful options with directions and an alternative for time-sensitive needs.",
        ],
        "prepare_items": [
            "Exact residential address, society name or a nearby landmark.",
            "Preferred radius and whether walking, public transport or driving is practical.",
            "Which categories matter most during the first week: groceries, pharmacy, clinic or transit.",
            "Any timing constraints, such as late-night access or early-morning travel.",
            "Any specific accessibility, delivery or language needs relevant to the shortlist.",
        ],
        "questions_to_ask": [
            "Are you currently operating at this address, and what are today's opening hours?",
            "Does the pharmacy or grocery store offer delivery to this society or PIN code?",
            "Does the clinic accept walk-ins, and how can appointments be confirmed?",
            "Which bus, metro or other public transport stop is closest, and is the route currently operating?",
            "Are there access restrictions, service charges or timings residents should know about?",
        ],
        "cautions": [
            "Map listings and opening hours can be outdated; verify directly before travelling.",
            "For urgent medical needs, use local emergency services rather than relying on a shortlist.",
        ],
    },
    "internet": {
        "action_steps": [
            "Ask the building manager or landlord which internet providers are already wired into the building.",
            "Check serviceability for the exact flat or unit, not just the locality or PIN code.",
            "Compare speed, data limits, installation lead time, router terms and total first-bill cost.",
            "Book an installation window only after confirming apartment access and any society permissions.",
            "Test coverage and speed in the rooms where you work before considering the task complete.",
        ],
        "prepare_items": [
            "Full installation address, society name, tower and flat number.",
            "Move-in date and the earliest date the technician can access the apartment.",
            "Expected number of users and typical video-call, streaming or work requirements.",
            "Whether the apartment already has a router, ONT or active connection.",
            "A contact number for installation coordination (share it directly with the verified provider).",
        ],
        "questions_to_ask": [
            "Is the exact flat serviceable, and what technology is available there?",
            "What are the installation fee, router cost, deposit and recurring charges?",
            "What is the earliest confirmed installation slot?",
            "Are there data limits, speed restrictions, lock-in periods or cancellation fees?",
            "If the connection fails, what support channel and resolution commitment apply?",
        ],
        "cautions": [
            "Confirm provider identity and the total charges through an official channel before paying.",
            "Do not assume a provider serves the building based only on a nearby coverage map.",
        ],
    },
    "society_move_in": {
        "action_steps": [
            "Contact the landlord or society office to obtain the current move-in procedure for your building.",
            "Confirm the required resident details, vehicle information and any forms or identity checks.",
            "Reserve the service lift or move-in slot if the building requires one.",
            "Clarify deposits, refundable charges, working-hour restrictions and protection requirements.",
            "Share the confirmed instructions with movers and keep the society's written approval accessible.",
        ],
        "prepare_items": [
            "Society name, tower, flat number and confirmed possession or access date.",
            "Landlord or property manager contact details.",
            "Mover company name, vehicle registration and expected arrival window, if known.",
            "The resident details and documents specifically requested by the society office.",
            "A list of large items that may need lift or corridor protection.",
        ],
        "questions_to_ask": [
            "Which forms and resident or vehicle details must be submitted before move-in?",
            "How is the service lift or move-in time slot reserved?",
            "Are there move-in deposits or fees, and which amounts are refundable?",
            "What days and hours are permitted for moving goods?",
            "Are lift padding, floor protection or a society representative required?",
        ],
        "cautions": [
            "Confirm document requirements and payment instructions directly with the authorised society office.",
            "Do not send identity documents to an unverified individual or pay an unofficial account.",
        ],
    },
    "utilities": {
        "action_steps": [
            "List the utilities used at the property and identify which are billed to the owner, society or resident.",
            "Ask the landlord or building manager for the latest account or meter details and transfer process.",
            "Confirm whether activation, name change or a new connection is actually required.",
            "Collect the required documents and submit them only through the authorised provider or office.",
            "Record account references and verify that service and billing responsibility are clear.",
        ],
        "prepare_items": [
            "Full property address and possession date.",
            "List of utilities present, such as electricity, piped gas and water, plus the relevant meter or account numbers if available.",
            "Landlord or property manager contact and the agreed billing arrangement.",
            "Latest bill or account reference supplied by the owner, where applicable.",
            "Only the identity or tenancy documents requested by the verified utility provider.",
        ],
        "questions_to_ask": [
            "Is the account already active, and who is responsible for paying each utility?",
            "Does the account need a transfer, a new connection or no action from the tenant?",
            "Which documents and authorisations are required for this specific process?",
            "Are there deposits, connection fees, meter-reading charges or outstanding dues?",
            "How will the first bill be calculated and where can the account status be checked?",
        ],
        "cautions": [
            "Do not assume every utility is individually metered or transferable to a tenant.",
            "Verify outstanding dues and payment details with the official provider before paying.",
        ],
    },
    "furniture_appliances": {
        "action_steps": [
            "Make a day-one essentials list and separate urgent purchases from items that can wait.",
            "Measure doorways, lift dimensions and the intended placement area before ordering bulky items.",
            "Compare purchase, rental and existing-furniture options against your expected stay and budget.",
            "Confirm delivery access, installation, warranty, return terms and service coverage for the exact address.",
            "Schedule deliveries after move-in access is approved and keep invoices and warranty details.",
        ],
        "prepare_items": [
            "Room measurements and available floor or wall space.",
            "Doorway, staircase and lift dimensions for large deliveries.",
            "A prioritised list of essential items and approximate budget.",
            "Move-in date and building delivery or loading restrictions.",
            "Whether you prefer buying, renting or using existing furniture and appliances.",
        ],
        "questions_to_ask": [
            "What are the exact dimensions and power or installation requirements?",
            "Is delivery to this building and floor included in the quoted price?",
            "Are assembly, installation and packaging removal included?",
            "What is the warranty coverage and who provides after-sales service locally?",
            "What are the return, replacement and cancellation conditions?",
        ],
        "cautions": [
            "Measure access routes before ordering large furniture or appliances.",
            "Check the seller, invoice, warranty and return policy before making payment.",
        ],
    },
    "documents": {
        "action_steps": [
            "Identify the exact institution or service requesting the document and the purpose for which it is needed.",
            "Check the institution's official instructions for accepted proof and current submission method.",
            "Prepare only the documents explicitly required for that process.",
            "Submit through the official portal or verified office and retain the acknowledgement or reference number.",
            "Track the request using the official channel and update this task when the required confirmation arrives.",
        ],
        "prepare_items": [
            "Name of the institution or service requesting the document.",
            "The exact purpose and deadline for the document.",
            "The official checklist or instructions showing accepted document types.",
            "Relevant existing records, with originals kept secure.",
            "A secure way to store the submission acknowledgement or reference number.",
        ],
        "questions_to_ask": [
            "Which exact documents are accepted for this purpose?",
            "Are originals, self-attested copies or digitally issued records required?",
            "Can the process be completed online, or is an in-person visit necessary?",
            "What is the official fee, expected processing time and tracking method?",
            "How will corrections or missing-document requests be communicated?",
        ],
        "cautions": [
            "Requirements vary by institution and purpose; rely on the current official checklist.",
            "Do not share identity documents through unofficial links or with unverified agents.",
        ],
    },
}


def _fallback(task: dict[str, Any], dependency_status: list[str]) -> TaskGuidance:
    category = str(task.get("category", ""))
    title = str(task.get("title", "this task"))
    description = str(task.get("description", ""))
    profile = CATEGORY_GUIDANCE.get(category)
    if profile is None:
        profile = {
            "action_steps": [
                "Confirm the exact outcome this task is meant to achieve and who is responsible for it.",
                "Check the process and required information with the relevant verified provider or official source.",
                "Compare suitable options and clarify the scope, timing and total cost where applicable.",
                "Record the confirmed next step and any reference number.",
            ],
            "prepare_items": [
                "The exact destination address and locality.",
                "The target completion date and access constraints.",
                "Any task-specific instructions already supplied by the landlord or provider.",
            ],
            "questions_to_ask": [
                "What information or approval is required before this can start?",
                "What is included, excluded and the total cost, if any?",
                "What is the confirmed next step and expected completion date?",
            ],
            "cautions": ["Verify current requirements and provider details before committing."],
        }

    locality = task.get("destination_locality") or "your destination locality"
    city = task.get("destination_city") or "your destination city"
    move_date = task.get("move_date")
    accommodation = task.get("accommodation_status")
    household = task.get("household_type")
    context = f" for {locality}, {city}"
    if move_date:
        context += f", ahead of your move on {move_date}"
    if accommodation:
        context += f". Accommodation status: {accommodation}"
    if household:
        context += f". Household: {household}"
    if dependency_status:
        overview = (
            f"Before you start '{title}', resolve or confirm these prerequisites: "
            f"{', '.join(dependency_status)}. Then work through the task-specific steps{context}."
        )
    else:
        overview = f"Here is a task-specific way to move '{title}' forward{context}. {description}".strip()
    return TaskGuidance(
        overview=overview[:500],
        action_steps=profile["action_steps"][:6],
        prepare_items=profile["prepare_items"][:6],
        questions_to_ask=profile["questions_to_ask"][:5],
        cautions=profile["cautions"][:4],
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
                "You are SettleIn AI's relocation task coach. Tailor every field to the exact task category and "
                "provided relocation context. Preparation items must be concrete inputs or materials for this task, "
                "not generic address/date/document reminders unless genuinely needed. Questions must be specific to "
                "this task and must not repeat generic questions about price, inclusions or timing unless relevant. "
                "Use the supplied dependencies. Never invent providers, phone numbers, prices, availability, legal "
                "rules or official requirements. Ask the user to verify current facts with relevant providers or "
                "official sources. Do not recommend payment or sharing sensitive documents before verification. "
                "Return 3-6 actionable steps, 3-6 task-specific preparation items and 3-5 task-specific questions."
            )),
            HumanMessage(content=(
                f"Task context: {task}\nUnfinished prerequisites: {dependency_status}\n"
                f"Curated category reference: {fallback.model_dump()}"
            )),
        ])
        # Guard against generic model responses: use the category-specific curated
        # preparation/questions if the model repeats broad boilerplate.
        generic_phrases = ("your exact address", "what exactly is included", "total cost", "earliest confirmed")
        combined = " ".join(result.prepare_items + result.questions_to_ask).lower()
        if sum(phrase in combined for phrase in generic_phrases) >= 2:
            result.prepare_items = fallback.prepare_items
            result.questions_to_ask = fallback.questions_to_ask
        return {**result.model_dump(), "mode": "AI-assisted guidance"}
    except Exception:
        return {**fallback.model_dump(), "mode": "curated guidance (AI unavailable)"}
