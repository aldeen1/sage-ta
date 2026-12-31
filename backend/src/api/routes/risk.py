import fastapi

from src.api.dependencies.repository import get_repository
from src.models.schemas.risk import RiskAssessmentInCreate, RiskAssessmentInResponse
from src.repository.crud.risk import RiskAssessmentCRUDRepository
from src.services.risk.model import RiskPredictor
from src.utilities.exceptions.database import EntityDoesNotExist
from src.utilities.exceptions.http.exc_404 import http_404_exc_id_not_found_request

router = fastapi.APIRouter(prefix="/risk", tags=["risk"])

# Loaded once per process — RiskPredictor.__init__ raises a clear error if the model
# hasn't been trained yet (see scripts/test_risk_module.py --train).
_predictor: RiskPredictor | None = None


def _get_predictor() -> RiskPredictor:
    global _predictor
    if _predictor is None:
        _predictor = RiskPredictor()
    return _predictor


@router.post(
    path="/assess",
    name="risk:assess",
    response_model=RiskAssessmentInResponse,
    status_code=fastapi.status.HTTP_201_CREATED,
)
async def assess_risk(
    assessment_create: RiskAssessmentInCreate,
    risk_repo: RiskAssessmentCRUDRepository = fastapi.Depends(get_repository(repo_type=RiskAssessmentCRUDRepository)),
) -> RiskAssessmentInResponse:
    features = assessment_create.to_feature_dict()
    prediction = _get_predictor().predict(features)

    db_assessment = await risk_repo.create_assessment(
        features=features,
        prediction=prediction,
        moodle_user_id=assessment_create.moodle_user_id,
        course_id=assessment_create.course_id,
        feature_source="manual",
    )

    return RiskAssessmentInResponse(
        id=db_assessment.id,
        predicted_label=db_assessment.predicted_label,
        dropout_probability=db_assessment.dropout_probability,
        risk_tier=db_assessment.risk_tier,
        model_version=db_assessment.model_version,
        feature_source=db_assessment.feature_source,
        created_at=db_assessment.created_at,
    )


@router.get(
    path="/{id}",
    name="risk:read-assessment-by-id",
    response_model=RiskAssessmentInResponse,
    status_code=fastapi.status.HTTP_200_OK,
)
async def get_risk_assessment(
    id: int,
    risk_repo: RiskAssessmentCRUDRepository = fastapi.Depends(get_repository(repo_type=RiskAssessmentCRUDRepository)),
) -> RiskAssessmentInResponse:
    try:
        db_assessment = await risk_repo.read_assessment_by_id(id=id)
    except EntityDoesNotExist:
        raise await http_404_exc_id_not_found_request(id=id)

    return RiskAssessmentInResponse(
        id=db_assessment.id,
        predicted_label=db_assessment.predicted_label,
        dropout_probability=db_assessment.dropout_probability,
        risk_tier=db_assessment.risk_tier,
        model_version=db_assessment.model_version,
        feature_source=db_assessment.feature_source,
        created_at=db_assessment.created_at,
    )
