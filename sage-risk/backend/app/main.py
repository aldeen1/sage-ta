"""Creates the FastAPI app.

Run from the backend folder:  uvicorn app.main:create_app --factory --port 8000
"""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .api.routes import routers as api_routers
from .core.config import Settings
from .core.container import Container
from .core.exceptions import register_exception_handlers
from .ml.risk_model import RiskModel

API_PREFIX = "/api"


def create_app(settings: Settings | None = None, risk_model: RiskModel | None = None) -> FastAPI:
    settings = settings or Settings.from_env()

    app = FastAPI(title="SAGE-Risk", version="2.0.0")
    app.state.container = Container(settings, risk_model)
    register_exception_handlers(app)
    app.include_router(api_routers, prefix=API_PREFIX)

    # the built React app (frontend/dist), so one server is enough after "npm run build"
    if settings.frontend_dist.exists():
        app.mount("/", StaticFiles(directory=settings.frontend_dist, html=True), name="frontend")
    return app
