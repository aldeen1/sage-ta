"""Builds every repository and service once and connects them. The endpoints get them from here."""
from __future__ import annotations

import uuid

from ..ml.model_factory import load_or_train_model
from ..ml.risk_model import RiskModel
from ..model.risk import RiskPolicy
from ..repository.cohort_repository import CohortRepository
from ..repository.excel_repository import ExcelRepository
from ..repository.sample_repository import SampleRepository
from ..services.cohort_service import CohortService
from ..services.prediction_service import PredictionService
from ..services.student_service import StudentService
from ..services.template_service import TemplateService
from .config import Settings


def new_uuid() -> str:
    return str(uuid.uuid4())


class Container:
    def __init__(self, settings: Settings, risk_model: RiskModel | None = None):
        self.settings = settings

        # repositories
        self.cohort_repository = CohortRepository()
        self.excel_repository = ExcelRepository()
        self.sample_repository = SampleRepository()
        self.risk_model = risk_model if risk_model is not None else load_or_train_model(settings)

        # services
        self.template_service = TemplateService(self.excel_repository)
        self.cohort_service = CohortService(self.excel_repository, self.sample_repository, self.cohort_repository, new_uuid)
        self.prediction_service = PredictionService(self.risk_model, self.cohort_repository, RiskPolicy())
        self.student_service = StudentService(self.cohort_repository)
