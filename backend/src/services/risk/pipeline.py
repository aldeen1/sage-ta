"""Ties the Moodle feature bridge to the risk model + persistence — the
"read from the LMS's database, feed the predictive algorithm" half of the
architecture (see run_full_pipeline.py for the full AES + risk orchestration).
"""
import typing

from src.repository.crud.risk import RiskAssessmentCRUDRepository
from src.services.moodle.client import MoodleDBClient
from src.services.moodle.feature_bridge import build_academic_features
from src.services.risk.model import RiskPredictor


async def run_risk_pipeline_for_student(
    moodle_client: MoodleDBClient,
    moodle_user_id: int,
    course_ids: typing.Sequence[int],
    risk_repo: RiskAssessmentCRUDRepository,
    predictor: RiskPredictor,
    *,
    previous_qualification: float,
    previous_qualification_grade: float,
    admission_grade: float,
):
    grade_rows = await moodle_client.fetch_grade_records(user_id=moodle_user_id, course_ids=course_ids)
    features = build_academic_features(
        grade_rows,
        previous_qualification=previous_qualification,
        previous_qualification_grade=previous_qualification_grade,
        admission_grade=admission_grade,
    )
    prediction = predictor.predict(features)
    return await risk_repo.create_assessment(
        features=features,
        prediction=prediction,
        moodle_user_id=moodle_user_id,
        course_id=course_ids[0] if course_ids else None,
        feature_source="moodle",
    )
