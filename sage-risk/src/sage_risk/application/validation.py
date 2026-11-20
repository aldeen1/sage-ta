"""Validasi unggahan dan pemisahan identitas. Menghasilkan identitas dan catatan akademik yang hanya terhubung lewat UUID."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Callable

from ..domain.entities import AcademicRecord, Identity, SemesterRecord
from ..domain.errors import InvalidUpload, ValidationIssue
from ..domain.rules import MAX_ROWS, SEMESTER_FIELDS, STUDENT_FIELDS, FieldRule
from .ports import RawSheet, RawWorkbook

MAX_REPORTED_ISSUES = 50


@dataclass
class ValidatedUpload:
    identities: dict[str, Identity]
    records: dict[str, AcademicRecord]
    has_history: bool


class _Issues:
    def __init__(self) -> None:
        self.items: list[ValidationIssue] = []
        self.total = 0

    def add(self, row: int | None, column: str | None, message: str) -> None:
        self.total += 1
        if len(self.items) < MAX_REPORTED_ISSUES:
            self.items.append(ValidationIssue(row, column, message))


def _norm(header: Any) -> str:
    return str(header).strip().lower() if header is not None else ""


def _map_headers(sheet: RawSheet, fields: tuple[FieldRule, ...], issues: _Issues, label: str) -> dict[str, str] | None:
    present = {_norm(h): h for h in sheet.headers}
    mapping, missing = {}, []
    for f in fields:
        original = present.get(f.header.lower())
        if original is None:
            missing.append(f.header)
        else:
            mapping[f.key] = original
    if missing:
        issues.add(None, None, f"Lembar {label} tidak memiliki kolom: {', '.join(missing)}")
        return None
    return mapping


def _parse(value: Any, rule: FieldRule) -> tuple[Any, str | None]:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None, "kosong"
    if rule.kind == "text":
        return str(value).strip(), None
    try:
        if isinstance(value, str):
            value = value.strip().replace(",", ".")
        number = float(value)
    except (TypeError, ValueError):
        return None, f"bukan angka ({value!r})"
    if math.isnan(number) or math.isinf(number):
        return None, "bukan angka yang sah"
    if rule.kind == "int":
        if number != int(number):
            return None, f"harus bilangan bulat ({value!r})"
        number = int(number)
    if rule.minimum is not None and number < rule.minimum or rule.maximum is not None and number > rule.maximum:
        return None, f"di luar rentang {rule.minimum:g} sampai {rule.maximum:g} ({number:g})"
    return number, None


def _read_rows(sheet: RawSheet, fields: tuple[FieldRule, ...], mapping: dict[str, str], issues: _Issues) -> list[tuple[int, dict[str, Any]]]:
    out = []
    for row_no, raw in sheet.rows:
        values, ok = {}, True
        for f in fields:
            val, err = _parse(raw.get(mapping[f.key]), f)
            if err:
                issues.add(row_no, f.header, err)
                ok = False
            values[f.key] = val
        if ok:
            out.append((row_no, values))
    return out


def validate_workbook(wb: RawWorkbook, new_uuid: Callable[[], str]) -> ValidatedUpload:
    issues = _Issues()
    if not wb.students.rows:
        issues.add(None, None, "Lembar Mahasiswa tidak berisi baris data")
    if len(wb.students.rows) > MAX_ROWS:
        issues.add(None, None, f"Jumlah baris melebihi batas {MAX_ROWS}")
    s_map = _map_headers(wb.students, STUDENT_FIELDS, issues, "Mahasiswa")
    h_rows: list[tuple[int, dict[str, Any]]] = []
    if wb.semesters is not None and wb.semesters.rows:
        h_map = _map_headers(wb.semesters, SEMESTER_FIELDS, issues, "Riwayat Semester")
        if h_map:
            h_rows = _read_rows(wb.semesters, SEMESTER_FIELDS, h_map, issues)
    if s_map is None or not wb.students.rows:
        raise InvalidUpload(issues.items, issues.total)

    students = _read_rows(wb.students, STUDENT_FIELDS, s_map, issues)
    seen: dict[str, int] = {}
    for row_no, v in students:
        if v["nrp"] in seen:
            issues.add(row_no, "NRP", f"NRP {v['nrp']} sudah ada pada baris {seen[v['nrp']]}")
        else:
            seen[v["nrp"]] = row_no
    history: dict[str, list[SemesterRecord]] = {}
    for row_no, v in h_rows:
        if v["nrp"] not in seen:
            issues.add(row_no, "NRP", f"NRP {v['nrp']} tidak ada pada lembar Mahasiswa")
        else:
            history.setdefault(v["nrp"], []).append(SemesterRecord(v["semester"], float(v["sks"]), float(v["ip"])))
    if issues.total:
        raise InvalidUpload(issues.items, issues.total)

    identities: dict[str, Identity] = {}
    records: dict[str, AcademicRecord] = {}
    for _, v in students:
        uid = new_uuid()
        identities[uid] = Identity(nrp=v["nrp"], name=v["nama"], program=v["program"])
        sems = tuple(sorted(history.get(v["nrp"], []), key=lambda s: s.semester))
        records[uid] = AcademicRecord(
            uuid=uid, tahun_studi=v["tahun_studi"], sks_lulus=float(v["sks_lulus"]), sks_tertunda=float(v["sks_tertunda"]),
            ipk=float(v["ipk"]), mk_gagal=v["mk_gagal"], aktivitas=float(v["aktivitas"]), semesters=sems,
        )
    return ValidatedUpload(identities, records, has_history=bool(history))
