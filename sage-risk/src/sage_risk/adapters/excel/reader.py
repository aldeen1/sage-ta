"""Adaptor pembaca xlsx (openpyxl) untuk port RecordReader."""
from __future__ import annotations

import io
from typing import Any

from openpyxl import load_workbook

from ...application.ports import RawSheet, RawWorkbook, RecordReader
from ...domain.errors import UnreadableFile
from ...domain.rules import SHEET_SEMESTERS, SHEET_STUDENTS


class OpenpyxlRecordReader(RecordReader):
    def read(self, content: bytes) -> RawWorkbook:
        if not content.startswith(b"PK"):
            raise UnreadableFile("Berkas bukan xlsx yang sah")
        try:
            wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        except Exception as exc:
            raise UnreadableFile("Berkas xlsx tidak dapat dibuka") from exc
        try:
            students_ws = wb[SHEET_STUDENTS] if SHEET_STUDENTS in wb.sheetnames else wb[wb.sheetnames[0]]
            students = self._sheet(students_ws)
            semesters = self._sheet(wb[SHEET_SEMESTERS]) if SHEET_SEMESTERS in wb.sheetnames else None
        finally:
            wb.close()
        return RawWorkbook(students=students, semesters=semesters)

    @staticmethod
    def _sheet(ws: Any) -> RawSheet:
        rows_iter = ws.iter_rows(values_only=True)
        header_row = next(rows_iter, None)
        if header_row is None:
            return RawSheet(headers=[])
        headers = ["" if h is None else str(h).strip() for h in header_row]
        rows = []
        for idx, values in enumerate(rows_iter, start=2):
            if values is None or all(v is None or (isinstance(v, str) and not v.strip()) for v in values):
                continue
            rows.append((idx, {h: v for h, v in zip(headers, values) if h}))
        return RawSheet(headers=[h for h in headers if h], rows=rows)
