from __future__ import annotations

from ..ml.risk_model import RiskModel
from ..model.risk import RiskAssessment, RiskPolicy
from ..repository.cohort_repository import CohortRepository
from ..schema.risk_schema import RiskSummary
from .base_service import BaseService


class PredictionService(BaseService):
    """UC-03: compute the dropout probability. The model only receives records without identity."""

    def __init__(self, risk_model: RiskModel, cohort_repository: CohortRepository, policy: RiskPolicy):
        super().__init__(cohort_repository)
        self._model = risk_model
        self._policy = policy

    def predict(self, session_id: str) -> RiskSummary:
        cohort = self._get_cohort(session_id)
        predictions = self._model.predict(list(cohort.records.values()))
        cohort.assessments = {
            p.uuid: RiskAssessment(p.uuid, p.probability, self._policy.classify(p.probability), p.contributions)
            for p in predictions
        }
        self._cohorts.save(session_id, cohort)
        return self._summary(cohort)
