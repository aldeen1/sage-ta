from fastapi import APIRouter

from .endpoints import cohort, health, prediction, student, template

routers = APIRouter()
for endpoint in (health, template, cohort, prediction, student):
    routers.include_router(endpoint.router)
