"""Adaptor penulis templat xlsx untuk port TemplateWriter."""
from __future__ import annotations

import io

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from ...application.ports import TemplateWriter
from ...domain.rules import SEMESTER_FIELDS, SHEET_GUIDE, SHEET_SEMESTERS, SHEET_STUDENTS, STUDENT_FIELDS

_HEAD_FILL = PatternFill("solid", fgColor="DCE9FF")


class OpenpyxlTemplateWriter(TemplateWriter):
    def build(self) -> bytes:
        wb = Workbook()
        ws = wb.active
        ws.title = SHEET_STUDENTS
        self._headers(ws, [f.header for f in STUDENT_FIELDS])
        ws2 = wb.create_sheet(SHEET_SEMESTERS)
        self._headers(ws2, [f.header for f in SEMESTER_FIELDS])
        guide = wb.create_sheet(SHEET_GUIDE)
        self._headers(guide, ["Lembar", "Kolom", "Tipe", "Rentang", "Penjelasan"])
        for sheet, fields in ((SHEET_STUDENTS, STUDENT_FIELDS), (SHEET_SEMESTERS, SEMESTER_FIELDS)):
            for f in fields:
                rng = "" if f.minimum is None else f"{f.minimum:g} sampai {f.maximum:g}"
                kind = {"text": "teks", "int": "bilangan bulat", "float": "angka"}[f.kind]
                guide.append([sheet, f.header, kind, rng, f.description])
        guide.append([])
        guide.append(["Catatan", "", "", "", "Lembar Riwayat Semester bersifat opsional dan hanya dipakai untuk grafik tren pada halaman detail."])
        guide.append(["Catatan", "", "", "", "Satu baris pada lembar Mahasiswa adalah satu mahasiswa. NRP tidak boleh sama."])
        for col, width in zip("ABCDE", (18, 22, 16, 16, 90)):
            guide.column_dimensions[col].width = width
        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()

    @staticmethod
    def _headers(ws, headers: list[str]) -> None:
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.fill = _HEAD_FILL
            cell.alignment = Alignment(horizontal="center")
        for i, h in enumerate(headers, start=1):
            ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = max(14, len(h) + 4)
        ws.freeze_panes = "A2"
