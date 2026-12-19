"""FastAPI entry point for FoodRescue AI."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import management, matching, impact, prediction, routing, whatif, assistant, optimisation, demo, plan, map
import seed as seed_module

app = FastAPI(title="FoodRescue AI", version="0.1.0")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)

app.include_router(management.router)
app.include_router(matching.router)
app.include_router(impact.router)
app.include_router(prediction.router)
app.include_router(routing.router)
app.include_router(whatif.router)
app.include_router(assistant.router)
app.include_router(optimisation.router)
app.include_router(demo.router)
app.include_router(plan.router)
app.include_router(map.router)


@app.on_event("startup")
def startup() -> None:
    seed_module.seed()


@app.get("/api/health")
def health():
    return {"ok": True, "service": "FoodRescue AI", "data": "synthetic (Fairview demo dataset)"}
