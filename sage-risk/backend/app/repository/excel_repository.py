"""Reads an uploaded xlsx file and writes the xlsx template, empty or filled with the sample data (openpyxl)."""
from __future__ import annotations

import io
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

from ..core.exceptions import UnreadableFile
from ..model.upload_rules import SEMESTER_FIELDS, SHEET_GUIDE, SHEET_SEMESTERS, SHEET_STUDENTS, STUDENT_FIELDS
from ..model.workbook import RawSheet, RawWorkbook

HEADER_FILL = PatternFill("solid", fgColor="DCE9FF")
KIND_NAMES = {"text": "teks", "int": "bilangan bulat", "float": "angka"}


class ExcelRepository:
    def read(self, content: bytes) -> RawWorkbook:
        if not content.startswith(b"PK"):  # every xlsx file is a zip file
            raise UnreadableFile("Berkas bukan xlsx yang sah")
        try:
            workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        except Exception as exc:
            raise UnreadableFile("Berkas xlsx tidak dapat dibuka") from exc

        try:
            names = workbook.sheetnames
            students_sheet = workbook[SHEET_STUDENTS] if SHEET_STUDENTS in names else workbook[names[0]]
            students = self._read_sheet(students_sheet)
            semesters = self._read_sheet(workbook[SHEET_SEMESTERS]) if SHEET_SEMESTERS in names else None
        finally:
            workbook.close()
        return RawWorkbook(students=students, semesters=semesters)

    def build_template(self, data: RawWorkbook | None = None) -> bytes:
        workbook = Workbook()

        students = workbook.active
        students.title = SHEET_STUDENTS
        self._write_headers(students, [f.header for f in STUDENT_FIELDS])
        if data is not None:
            self._write_rows(students, data.students)

        semesters = workbook.create_sheet(SHEET_SEMESTERS)
        self._write_headers(semesters, [f.header for f in SEMESTER_FIELDS])
        if data is not None and data.semesters is not None:
            self._write_rows(semesters, data.semesters)

        guide = workbook.create_sheet(SHEET_GUIDE)
        self._write_headers(guide, ["Lembar", "Kolom", "Tipe", "Rentang", "Penjelasan"])
        for sheet_name, fields in ((SHEET_STUDENTS, STUDENT_FIELDS), (SHEET_SEMESTERS, SEMESTER_FIELDS)):
            for f in fields:
                value_range = "" if f.minimum is None else f"{f.minimum:g} sampai {f.maximum:g}"
                guide.append([sheet_name, f.header, KIND_NAMES[f.kind], value_range, f.description])
        guide.append([])
        guide.append(["Catatan", "", "", "", "Lembar Riwayat Semester bersifat opsional dan hanya dipakai untuk grafik tren pada halaman detail."])
        guide.append(["Catatan", "", "", "", "Satu baris pada lembar Mahasiswa adalah satu mahasiswa. NRP tidak boleh sama."])
        for column, width in zip("ABCDE", (18, 22, 16, 16, 90)):
            guide.column_dimensions[column].width = width

        buffer = io.BytesIO()
        workbook.save(buffer)
        return buffer.getvalue()

    @staticmethod
    def _read_sheet(sheet: Any) -> RawSheet:
        rows = sheet.iter_rows(values_only=True)
        header_row = next(rows, None)
        if header_row is None:
            return RawSheet(headers=[])

        headers = ["" if h is None else str(h).strip() for h in header_row]
        data = []
        for row_number, values in enumerate(rows, start=2):
            if _is_blank(values):
                continue
            data.append((row_number, {h: v for h, v in zip(headers, values) if h}))
        return RawSheet(headers=[h for h in headers if h], rows=data)

    @staticmethod
    def _write_headers(sheet: Any, headers: list[str]) -> None:
        sheet.append(headers)
        for cell in sheet[1]:
            cell.font = Font(bold=True)
            cell.fill = HEADER_FILL
            cell.alignment = Alignment(horizontal="center")
        for i, header in enumerate(headers, start=1):
            letter = sheet.cell(row=1, column=i).column_letter
            sheet.column_dimensions[letter].width = max(14, len(header) + 4)
        sheet.freeze_panes = "A2"

    @staticmethod
    def _write_rows(sheet: Any, data: RawSheet) -> None:
        for _, row in data.rows:
            sheet.append([row[header] for header in data.headers])


def _is_blank(values: tuple | None) -> bool:
    if values is None:
        return True
    return all(v is None or (isinstance(v, str) and not v.strip()) for v in values)
