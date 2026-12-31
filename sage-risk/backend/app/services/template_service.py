from __future__ import annotations

from ..repository.excel_repository import ExcelRepository
from ..repository.sample_repository import SampleRepository


class TemplateService:
    """UC-01: download the xlsx template, empty or filled with the sample data."""

    def __init__(self, excel_repository: ExcelRepository, sample_repository: SampleRepository):
        self._excel = excel_repository
        self._sample = sample_repository

    def build_template(self) -> bytes:
        return self._excel.build_template()

    def build_sample(self) -> bytes:
        return self._excel.build_template(self._sample.workbook())
