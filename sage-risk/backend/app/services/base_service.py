"""Shared helpers for the services that read a session's cohort."""
from __future__ import annotations

from ..core.exceptions import NoCohort, NotPredicted
from ..model.risk import RiskLevel
from ..model.student import Cohort
from ..repository.cohort_repository import CohortRepository
from ..schema.risk_schema import RiskSummary
from ..schema.student_schema import StudentRow


class BaseService:
    def __init__(self, cohort_repository: CohortRepository):
        self._cohorts = cohort_repository

    def _get_cohort(self, session_id: str) -> Cohort:
        cohort = self._cohorts.get(session_id)
        if cohort is None:
            raise NoCohort("belum ada data yang diunggah")
        return cohort

    def _get_predicted_cohort(self, session_id: str) -> Cohort:
        cohort = self._get_cohort(session_id)
        if not cohort.predicted:
            raise NotPredicted("prediksi belum dijalankan")
        return cohort

    @staticmethod
    def _summary(cohort: Cohort) -> RiskSummary:
        levels = [a.level for a in cohort.assessments.values()]
        return RiskSummary(
            total=len(cohort.records),
            high=levels.count(RiskLevel.HIGH),
            medium=levels.count(RiskLevel.MEDIUM),
            low=levels.count(RiskLevel.LOW),
        )

    @staticmethod
    def _student_row(cohort: Cohort, uuid: str) -> StudentRow:
        """Join the identity back to the record and the result. This is the only place they meet."""
        identity = cohort.identities[uuid]
        record = cohort.records[uuid]
        assessment = cohort.assessments[uuid]
        return StudentRow(
            uuid=uuid,
            nrp=identity.nrp,
            name=identity.name,
            program=identity.program,
            tahun_studi=record.tahun_studi,
            sks_lulus=record.sks_lulus,
            sks_tertunda=record.sks_tertunda,
            ipk=record.ipk,
            probability=assessment.probability,
            level=assessment.level,
        )
