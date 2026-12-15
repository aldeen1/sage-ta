from __future__ import annotations

from typing import Callable

from ..model.student import Cohort
from ..model.workbook import RawWorkbook
from ..repository.cohort_repository import CohortRepository
from ..repository.excel_repository import ExcelRepository
from ..repository.sample_repository import SampleRepository
from ..schema.cohort_schema import UploadResult
from .base_service import BaseService
from .validation_service import validate_workbook


class CohortService(BaseService):
    """UC-02 (upload a file or use the sample data) and UC-06 (clear the data)."""

    def __init__(self, excel_repository: ExcelRepository, sample_repository: SampleRepository,
                 cohort_repository: CohortRepository, new_uuid: Callable[[], str]):
        super().__init__(cohort_repository)
        self._excel = excel_repository
        self._sample = sample_repository
        self._new_uuid = new_uuid

    def upload(self, session_id: str, content: bytes) -> UploadResult:
        return self._store(session_id, self._excel.read(content))

    def use_sample(self, session_id: str) -> UploadResult:
        return self._store(session_id, self._sample.workbook())

    def clear(self, session_id: str) -> None:
        self._cohorts.delete(session_id)

    def _store(self, session_id: str, workbook: RawWorkbook) -> UploadResult:
        validated = validate_workbook(workbook, self._new_uuid)
        self._cohorts.save(session_id, Cohort(validated.identities, validated.records))  # replaces any old results
        programs = sorted({identity.program for identity in validated.identities.values()})
        return UploadResult(rows=len(validated.records), programs=programs, has_history=validated.has_history)
