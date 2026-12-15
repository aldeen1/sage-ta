from __future__ import annotations

from ..repository.excel_repository import ExcelRepository


class TemplateService:
    """UC-01: download the xlsx template."""

    def __init__(self, excel_repository: ExcelRepository):
        self._excel = excel_repository

    def build_template(self) -> bytes:
        return self._excel.build_template()
