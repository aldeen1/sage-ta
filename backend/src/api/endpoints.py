import fastapi

from src.api.routes.account import router as account_router
from src.api.routes.authentication import router as auth_router
from src.api.routes.essay import router as essay_router
from src.api.routes.risk import router as risk_router

router = fastapi.APIRouter()

router.include_router(router=account_router)
router.include_router(router=auth_router)
router.include_router(router=essay_router)
router.include_router(router=risk_router)
