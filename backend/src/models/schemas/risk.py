import datetime

from src.models.schemas.base import BaseSchemaModel


class AcademicFeaturesInCreate(BaseSchemaModel):
    """The 9 features RiskPredictor expects, in services/risk/features.py's FEATURE_ORDER."""

    previous_qualification: float
    previous_qualification_grade: float
    admission_grade: float
    curricular_units_1st_sem_credited: float
    curricular_units_1st_sem_enrolled: float
    curricular_units_1st_sem_evaluations: float
    curricular_units_1st_sem_approved: float
    curricular_units_1st_sem_grade: float
    curricular_units_1st_sem_without_evaluations: float

    def to_feature_dict(self) -> dict:
        """Maps this schema's snake_case fields onto the exact UCI column names
        services.risk.features.FEATURE_ORDER expects.
        """
        return {
            "Previous qualification": self.previous_qualification,
            "Previous qualification (grade)": self.previous_qualification_grade,
            "Admission grade": self.admission_grade,
            "Curricular units 1st sem (credited)": self.curricular_units_1st_sem_credited,
            "Curricular units 1st sem (enrolled)": self.curricular_units_1st_sem_enrolled,
            "Curricular units 1st sem (evaluations)": self.curricular_units_1st_sem_evaluations,
            "Curricular units 1st sem (approved)": self.curricular_units_1st_sem_approved,
            "Curricular units 1st sem (grade)": self.curricular_units_1st_sem_grade,
            "Curricular units 1st sem (without evaluations)": self.curricular_units_1st_sem_without_evaluations,
        }


class RiskAssessmentInCreate(AcademicFeaturesInCreate):
    moodle_user_id: int | None = None
    course_id: int | None = None


class RiskAssessmentInResponse(BaseSchemaModel):
    id: int
    predicted_label: str
    dropout_probability: float
    risk_tier: str
    model_version: str
    feature_source: str
    created_at: datetime.datetime
