"""
PredictMaint FastAPI Application Main Entrypoint.
Initializes database tables on startup, mounts CORS middleware,
registers API routers (Phases 1-4), healthcheck, and production static serving.
"""

import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.database import init_db
from app.api.v1.api import router as api_v1_router
from app.api.v1.copilot_api import rag_router
from app.api.v1.agent_api import agent_router
from app.api.v1.advanced_api import router as advanced_router
from app.api.v1.streaming_api import streaming_router
from app.api.v1.auth_api import auth_router

STATIC_DIR = os.getenv("STATIC_DIR", "/app/static")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables
    await init_db()
    yield


app = FastAPI(
    title="PredictMaint Industrial Predictive Maintenance API",
    description="Industrial AI/ML platform for Turbofan Engine Remaining Useful Life (RUL) estimation, RAG Copilot, LangGraph Multi-Agent Orchestration, and Deep Learning.",
    version="5.0.0",
    lifespan=lifespan,
)

# CORS setup for React frontend access
allowed_origins_env = os.getenv("ALLOWED_ORIGINS", "*")
allowed_origins = (
    [o.strip() for o in allowed_origins_env.split(",") if o.strip()]
    if allowed_origins_env != "*"
    else ["*"]
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API Routers
app.include_router(api_v1_router, prefix="/api/v1")
app.include_router(rag_router, prefix="/api/v1")
app.include_router(agent_router, prefix="/api/v1")
app.include_router(advanced_router)
app.include_router(streaming_router)
app.include_router(auth_router)


@app.get("/api/v1/health")
def api_health_check():
    """Healthcheck endpoint for Docker/Kubernetes liveness probes."""
    return {
        "status": "healthy",
        "service": "PredictMaint Core Predictive Maintenance Engine",
        "version": "5.0.0",
    }


# Serve compiled React frontend in containerized production mode
_static_index = os.path.join(STATIC_DIR, "index.html")
_static_assets = os.path.join(STATIC_DIR, "assets")
_serve_static = (
    os.getenv("ENVIRONMENT") == "production" and os.path.isfile(_static_index)
)

if _serve_static and os.path.isdir(_static_assets):
    app.mount("/assets", StaticFiles(directory=_static_assets), name="assets")


@app.get("/")
def health_check():
    if _serve_static:
        return FileResponse(_static_index)
    return {
        "status": "online",
        "service": "PredictMaint Core Predictive Maintenance Engine",
        "phase": 1,
        "version": "5.0.0",
        "docs_url": "/docs",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
