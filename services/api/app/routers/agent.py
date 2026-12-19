from fastapi import APIRouter, HTTPException

from app.agent.planner import generate_plan_preview
from app.schemas import PlanPreviewRequest, PlanPreviewResponse

router = APIRouter(prefix="/agent", tags=["agent"])


@router.post("/plan-preview", response_model=PlanPreviewResponse)
async def create_plan_preview(payload: PlanPreviewRequest) -> PlanPreviewResponse:
    """Run the LangGraph planner and return an editable, non-persisted draft plan."""
    try:
        return await generate_plan_preview(payload.relocation)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
