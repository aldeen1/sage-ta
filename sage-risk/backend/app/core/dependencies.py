"""FastAPI dependencies: the browser session id and the services from the container."""
from __future__ import annotations

import re
import uuid

from fastapi import Depends, Request, Response

from ..services.cohort_service import CohortService
from ..services.prediction_service import PredictionService
from ..services.student_service import StudentService
from ..services.template_service import TemplateService
from .container import Container

SESSION_COOKIE = "sage_sid"
SESSION_ID_PATTERN = re.compile(r"^[0-9a-f]{32}$")


def get_session_id(request: Request, response: Response) -> str:
    """Read the session cookie. A missing or malformed one is replaced by a new random id."""
    session_id = request.cookies.get(SESSION_COOKIE, "")
    if not SESSION_ID_PATTERN.match(session_id):
        session_id = uuid.uuid4().hex
        response.set_cookie(SESSION_COOKIE, session_id, httponly=True, samesite="lax")
    return session_id


def get_container(request: Request) -> Container:
    return request.app.state.container


def get_template_service(container: Container = Depends(get_container)) -> TemplateService:
    return container.template_service


def get_cohort_service(container: Container = Depends(get_container)) -> CohortService:
    return container.cohort_service


def get_prediction_service(container: Container = Depends(get_container)) -> PredictionService:
    return container.prediction_service


def get_student_service(container: Container = Depends(get_container)) -> StudentService:
    return container.student_service


def get_max_upload_bytes(container: Container = Depends(get_container)) -> int:
    return container.settings.max_upload_mb * 1024 * 1024
