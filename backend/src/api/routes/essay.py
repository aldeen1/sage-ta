import fastapi

from src.api.dependencies.repository import get_repository
from src.models.schemas.aes import EssayScoreInResponse, EssaySubmissionInCreate, EssaySubmissionInResponse
from src.repository.crud.essay import EssayCRUDRepository
from src.services.aes.scorer import AESParsingError, score_essay
from src.utilities.exceptions.database import EntityDoesNotExist
from src.utilities.exceptions.http.exc_404 import http_404_exc_id_not_found_request

router = fastapi.APIRouter(prefix="/essays", tags=["essays"])


@router.post(
    path="",
    name="essays:create-and-score-essay",
    response_model=EssayScoreInResponse,
    status_code=fastapi.status.HTTP_201_CREATED,
)
async def create_essay(
    submission_create: EssaySubmissionInCreate,
    essay_repo: EssayCRUDRepository = fastapi.Depends(get_repository(repo_type=EssayCRUDRepository)),
) -> EssayScoreInResponse:
    submission = await essay_repo.create_submission(submission_create=submission_create, source="manual")

    try:
        score_result = score_essay(
            essay_text=submission_create.essay_text,
            assignment_context=submission_create.assignment_context,
        )
    except AESParsingError as e:
        await essay_repo.mark_submission_failed(submission_id=submission.id)
        raise fastapi.HTTPException(
            status_code=fastapi.status.HTTP_502_BAD_GATEWAY,
            detail=f"AES scoring failed to produce a parseable result: {e}",
        )

    db_score = await essay_repo.create_score(submission_id=submission.id, score=score_result)

    return EssayScoreInResponse(
        id=db_score.id,
        submission_id=db_score.submission_id,
        trait_grammar=db_score.trait_grammar,
        trait_organization=db_score.trait_organization,
        trait_coherence=db_score.trait_coherence,
        trait_vocabulary=db_score.trait_vocabulary,
        trait_syntactic_complexity=db_score.trait_syntactic_complexity,
        holistic_score=db_score.holistic_score,
        max_score=db_score.max_score,
        feedback_text=db_score.feedback_text,
        rubric_version=db_score.rubric_version,
        gemini_model=db_score.gemini_model,
        pushed_to_moodle=db_score.pushed_to_moodle,
        created_at=db_score.created_at,
    )


@router.get(
    path="/{id}/score",
    name="essays:read-score-by-submission-id",
    response_model=EssayScoreInResponse,
    status_code=fastapi.status.HTTP_200_OK,
)
async def get_essay_score(
    id: int,
    essay_repo: EssayCRUDRepository = fastapi.Depends(get_repository(repo_type=EssayCRUDRepository)),
) -> EssayScoreInResponse:
    try:
        db_score = await essay_repo.read_score_by_submission_id(submission_id=id)
    except EntityDoesNotExist:
        raise await http_404_exc_id_not_found_request(id=id)

    return EssayScoreInResponse(
        id=db_score.id,
        submission_id=db_score.submission_id,
        trait_grammar=db_score.trait_grammar,
        trait_organization=db_score.trait_organization,
        trait_coherence=db_score.trait_coherence,
        trait_vocabulary=db_score.trait_vocabulary,
        trait_syntactic_complexity=db_score.trait_syntactic_complexity,
        holistic_score=db_score.holistic_score,
        max_score=db_score.max_score,
        feedback_text=db_score.feedback_text,
        rubric_version=db_score.rubric_version,
        gemini_model=db_score.gemini_model,
        pushed_to_moodle=db_score.pushed_to_moodle,
        created_at=db_score.created_at,
    )
