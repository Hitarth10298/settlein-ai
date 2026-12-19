"""Curated, versioned relocation task templates used to ground the planner."""

from datetime import timedelta
from typing import Any

from app.schemas import Priority, RelocationIntake, RequirementLevel, ServiceCategory

TEMPLATE_CATALOGUE: dict[str, dict[str, Any]] = {
    "confirm_move_in_access": {
        "category": ServiceCategory.SOCIETY_MOVE_IN,
        "title": "Confirm apartment move-in requirements",
        "description": "Check society move-in permissions, access timings, lift booking and any documents required by the property manager.",
        "offset": -5, "priority": Priority.HIGH, "requirement": RequirementLevel.RECOMMENDED,
        "duration": 30, "dependencies": [],
        "rationale": "Move-in rules can affect cleaning, delivery and installation appointments.",
    },
    "arrange_internet": {
        "category": ServiceCategory.INTERNET,
        "title": "Arrange home internet installation",
        "description": "Compare address-level service availability, review plans and request an installation slot.",
        "offset": -4, "priority": Priority.HIGH, "requirement": RequirementLevel.RECOMMENDED,
        "duration": 45, "dependencies": ["confirm_move_in_access"],
        "rationale": "Scheduling early can reduce time without internet after arrival.",
    },
    "book_move_in_cleaning": {
        "category": ServiceCategory.HOME_CLEANING,
        "title": "Arrange move-in cleaning",
        "description": "Compare local cleaning providers and plan cleaning after confirming apartment access.",
        "offset": -1, "priority": Priority.NORMAL, "requirement": RequirementLevel.RECOMMENDED,
        "duration": 60, "dependencies": ["confirm_move_in_access"],
        "rationale": "Cleaning is easier before furniture and belongings arrive.",
    },
    "verify_utilities": {
        "category": ServiceCategory.UTILITIES,
        "title": "Verify electricity, water and gas arrangements",
        "description": "Confirm which utilities are active and whether any transfer or activation is needed.",
        "offset": -2, "priority": Priority.HIGH, "requirement": RequirementLevel.RECOMMENDED,
        "duration": 30, "dependencies": ["confirm_move_in_access"],
        "rationale": "Some utilities may already be managed by the owner or society.",
    },
    "plan_furniture_setup": {
        "category": ServiceCategory.FURNITURE_APPLIANCES,
        "title": "Plan essential furniture and appliance setup",
        "description": "List essential items, compare rental or purchase options and coordinate delivery after access is confirmed.",
        "offset": 2, "priority": Priority.NORMAL, "requirement": RequirementLevel.OPTIONAL,
        "duration": 60, "dependencies": ["confirm_move_in_access"],
        "rationale": "Separating essentials from later purchases helps control setup costs.",
    },
    "map_local_essentials": {
        "category": ServiceCategory.LOCAL_ESSENTIALS,
        "title": "Build a nearby essentials shortlist",
        "description": "Identify nearby grocery stores, pharmacies, clinics and public transport options.",
        "offset": 3, "priority": Priority.NORMAL, "requirement": RequirementLevel.RECOMMENDED,
        "duration": 30, "dependencies": [],
        "rationale": "A small local shortlist makes the first days in a new neighbourhood easier.",
    },
    "organize_address_updates": {
        "category": ServiceCategory.DOCUMENTS,
        "title": "Review address updates you may need",
        "description": "List banks, employer records, subscriptions and service accounts where you may need to update your address.",
        "offset": 7, "priority": Priority.LOW, "requirement": RequirementLevel.OPTIONAL,
        "duration": 30, "dependencies": [],
        "rationale": "A reminder to review relevant accounts, not legal or government-process advice.",
    },
}

CATEGORY_TO_TEMPLATE = {
    ServiceCategory.SOCIETY_MOVE_IN: "confirm_move_in_access",
    ServiceCategory.INTERNET: "arrange_internet",
    ServiceCategory.HOME_CLEANING: "book_move_in_cleaning",
    ServiceCategory.UTILITIES: "verify_utilities",
    ServiceCategory.FURNITURE_APPLIANCES: "plan_furniture_setup",
    ServiceCategory.LOCAL_ESSENTIALS: "map_local_essentials",
    ServiceCategory.DOCUMENTS: "organize_address_updates",
}

DEFAULT_TEMPLATE_KEYS = [
    "confirm_move_in_access", "arrange_internet", "book_move_in_cleaning",
    "verify_utilities", "map_local_essentials",
]


def choose_fallback_templates(intake: RelocationIntake) -> list[str]:
    selected = set(DEFAULT_TEMPLATE_KEYS)
    for category in intake.service_needs:
        selected.add(CATEGORY_TO_TEMPLATE[category])
    if intake.accommodation_status.value != "secured":
        selected.discard("confirm_move_in_access")
        selected.discard("arrange_internet")
        selected.add("organize_address_updates")
    return [key for key in TEMPLATE_CATALOGUE if key in selected]


def compose_tasks(intake: RelocationIntake, template_keys: list[str]) -> list[dict[str, Any]]:
    selected = set(template_keys)
    if intake.accommodation_status.value == "secured" and selected.intersection({
        "arrange_internet", "book_move_in_cleaning", "verify_utilities", "plan_furniture_setup"
    }):
        selected.add("confirm_move_in_access")

    tasks: list[dict[str, Any]] = []
    for key, template in TEMPLATE_CATALOGUE.items():
        if key not in selected:
            continue
        offset = int(template["offset"])
        tasks.append({
            "key": key,
            "category": template["category"].value,
            "title": template["title"],
            "description": template["description"],
            "priority": template["priority"].value,
            "requirement_level": template["requirement"].value,
            "due_date": intake.move_date + timedelta(days=offset),
            "offset_from_move_days": offset,
            "estimated_duration_minutes": template["duration"],
            "dependencies": [dep for dep in template["dependencies"] if dep in selected],
            "rationale": template["rationale"],
            "origin": "template",
        })
    return tasks
