from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import agent, health, relocations, replanning

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Agentic relocation planning API for SettleIn AI.",
    openapi_url="/api/v1/openapi.json",
    docs_url="/api/v1/docs",
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.web_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
)

app.include_router(health.router)
app.include_router(agent.router, prefix="/api/v1")
app.include_router(relocations.router, prefix="/api/v1")
app.include_router(replanning.router, prefix="/api/v1")
