"""Checks an uploaded workbook and splits each student into an Identity and an AcademicRecord linked by a UUID."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Callable

from ..core.exceptions import InvalidUpload, ValidationIssue
from ..model.student import AcademicRecord, Identity, SemesterRecord
from ..model.upload_rules import MAX_ROWS, SEMESTER_FIELDS, STUDENT_FIELDS, FieldRule
from ..model.workbook import RawSheet, RawWorkbook

MAX_REPORTED_ISSUES = 50


@dataclass
class ValidatedUpload:
    identities: dict[str, Identity]
    records: dict[str, AcademicRecord]
    has_history: bool


class IssueList:
    """Counts every problem but keeps only the first 50, so the error message stays readable."""

    def __init__(self) -> None:
        self.items: list[ValidationIssue] = []
        self.total = 0

    def add(self, row: int | None, column: str | None, message: str) -> None:
        self.total += 1
        if len(self.items) < MAX_REPORTED_ISSUES:
            self.items.append(ValidationIssue(row, column, message))


def validate_workbook(workbook: RawWorkbook, new_uuid: Callable[[], str]) -> ValidatedUpload:
    issues = IssueList()

    # 1. sheet level checks
    if not workbook.students.rows:
        issues.add(None, None, "Lembar Mahasiswa tidak berisi baris data")
    if len(workbook.students.rows) > MAX_ROWS:
        issues.add(None, None, f"Jumlah baris melebihi batas {MAX_ROWS}")
    student_columns = _match_headers(workbook.students, STUDENT_FIELDS, issues, "Mahasiswa")

    semester_rows: list[tuple[int, dict[str, Any]]] = []
    if workbook.semesters is not None and workbook.semesters.rows:
        semester_columns = _match_headers(workbook.semesters, SEMESTER_FIELDS, issues, "Riwayat Semester")
        if semester_columns:
            semester_rows = _parse_rows(workbook.semesters, SEMESTER_FIELDS, semester_columns, issues)

    if student_columns is None or not workbook.students.rows:
        raise InvalidUpload(issues.items, issues.total)

    # 2. cell level checks
    student_rows = _parse_rows(workbook.students, STUDENT_FIELDS, student_columns, issues)

    first_row_of_nrp: dict[str, int] = {}
    for row_number, values in student_rows:
        nrp = values["nrp"]
        if nrp in first_row_of_nrp:
            issues.add(row_number, "NRP", f"NRP {nrp} sudah ada pada baris {first_row_of_nrp[nrp]}")
        else:
            first_row_of_nrp[nrp] = row_number

    history: dict[str, list[SemesterRecord]] = {}
    for row_number, values in semester_rows:
        nrp = values["nrp"]
        if nrp not in first_row_of_nrp:
            issues.add(row_number, "NRP", f"NRP {nrp} tidak ada pada lembar Mahasiswa")
        else:
            history.setdefault(nrp, []).append(SemesterRecord(values["semester"], float(values["sks"]), float(values["ip"])))

    if issues.total:
        raise InvalidUpload(issues.items, issues.total)

    # 3. split identity from academic record
    identities: dict[str, Identity] = {}
    records: dict[str, AcademicRecord] = {}
    for _, values in student_rows:
        uuid = new_uuid()
        identities[uuid] = Identity(nrp=values["nrp"], name=values["nama"], program=values["program"])
        semesters = tuple(sorted(history.get(values["nrp"], []), key=lambda s: s.semester))
        records[uuid] = AcademicRecord(
            uuid=uuid,
            tahun_studi=values["tahun_studi"],
            sks_lulus=float(values["sks_lulus"]),
            sks_tertunda=float(values["sks_tertunda"]),
            ipk=float(values["ipk"]),
            mk_gagal=values["mk_gagal"],
            aktivitas=float(values["aktivitas"]),
            semesters=semesters,
        )
    return ValidatedUpload(identities, records, has_history=bool(history))


def _match_headers(sheet: RawSheet, fields: tuple[FieldRule, ...], issues: IssueList, sheet_label: str) -> dict[str, str] | None:
    """Map each field key to the header used in the file. Headers are matched ignoring case and spaces."""
    present = {_normalize(h): h for h in sheet.headers}
    columns, missing = {}, []
    for f in fields:
        original = present.get(f.header.lower())
        if original is None:
            missing.append(f.header)
        else:
            columns[f.key] = original
    if missing:
        issues.add(None, None, f"Lembar {sheet_label} tidak memiliki kolom: {', '.join(missing)}")
        return None
    return columns


def _parse_rows(sheet: RawSheet, fields: tuple[FieldRule, ...], columns: dict[str, str], issues: IssueList) -> list[tuple[int, dict[str, Any]]]:
    """Return the rows where every cell is valid. Every bad cell is added to issues."""
    good_rows = []
    for row_number, raw in sheet.rows:
        values, row_ok = {}, True
        for f in fields:
            value, error = _parse_cell(raw.get(columns[f.key]), f)
            if error:
                issues.add(row_number, f.header, error)
                row_ok = False
            values[f.key] = value
        if row_ok:
            good_rows.append((row_number, values))
    return good_rows


def _parse_cell(value: Any, rule: FieldRule) -> tuple[Any, str | None]:
    """Return (parsed value, None) or (None, error message)."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None, "kosong"
    if rule.kind == "text":
        return str(value).strip(), None

    try:
        if isinstance(value, str):
            value = value.strip().replace(",", ".")  # accept a decimal comma
        number = float(value)
    except (TypeError, ValueError):
        return None, f"bukan angka ({value!r})"
    if math.isnan(number) or math.isinf(number):
        return None, "bukan angka yang sah"

    if rule.kind == "int":
        if number != int(number):
            return None, f"harus bilangan bulat ({value!r})"
        number = int(number)

    too_small = rule.minimum is not None and number < rule.minimum
    too_large = rule.maximum is not None and number > rule.maximum
    if too_small or too_large:
        return None, f"di luar rentang {rule.minimum:g} sampai {rule.maximum:g} ({number:g})"
    return number, None


def _normalize(header: Any) -> str:
    return str(header).strip().lower() if header is not None else ""
