import datetime

from src.models.schemas.base import BaseSchemaModel


class EssaySubmissionInCreate(BaseSchemaModel):
    essay_text: str
    moodle_assignment_id: int | None = None
    moodle_submission_id: int | None = None
    moodle_user_id: int | None = None
    assignment_context: str | None = None


class EssaySubmissionInResponse(BaseSchemaModel):
    id: int
    status: str
    source: str
    created_at: datetime.datetime


class EssayScoreInResponse(BaseSchemaModel):
    id: int
    submission_id: int
    trait_grammar: float
    trait_organization: float
    trait_coherence: float
    trait_vocabulary: float
    trait_syntactic_complexity: float
    holistic_score: float
    max_score: float
    feedback_text: str | None
    rubric_version: str
    gemini_model: str
    pushed_to_moodle: bool
    created_at: datetime.datetime
