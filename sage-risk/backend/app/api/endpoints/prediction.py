from fastapi import APIRouter, Depends

from ...core.dependencies import get_prediction_service, get_session_id
from ...schema.risk_schema import RiskSummary
from ...services.prediction_service import PredictionService

router = APIRouter(tags=["prediction"])


@router.post("/predict", response_model=RiskSummary)
def predict(session_id: str = Depends(get_session_id), service: PredictionService = Depends(get_prediction_service)):
    return service.predict(session_id)
