"""Test helpers: fake model, fake repositories and RawWorkbook builders."""
from __future__ import annotations

import itertools

from app.model.risk import Contribution, RawPrediction
from app.model.student import BASE_FEATURES, AcademicRecord, Cohort
from app.model.upload_rules import SEMESTER_FIELDS, STUDENT_FIELDS
from app.model.workbook import RawSheet, RawWorkbook

S_HEADERS = [f.header for f in STUDENT_FIELDS]
H_HEADERS = [f.header for f in SEMESTER_FIELDS]


def student_row(i: int = 1, **over) -> dict:
    row = {"NRP": f"5025{i:04d}", "Nama": f"Mahasiswa {i}", "Program Studi": "Teknik Informatika" if i % 2 else "Manajemen",
           "Tahun": 2, "SKS Lulus": 60, "SKS Tertunda": 100, "Rata-rata Nilai": 3.0, "Mata Kuliah Gagal": 1, "Aktivitas Bulanan": 80}
    row.update(over)
    return row


def workbook(rows: list[dict], history: list[dict] | None = None) -> RawWorkbook:
    sheet = RawSheet(list(S_HEADERS), [(i + 2, r) for i, r in enumerate(rows)])
    semesters = RawSheet(list(H_HEADERS), [(i + 2, r) for i, r in enumerate(history)]) if history else None
    return RawWorkbook(sheet, semesters)


class FakeModel:
    """Probability goes up 0.1 for each failed course. Remembers the records it received."""

    feature_names = BASE_FEATURES

    def __init__(self):
        self.seen: list[AcademicRecord] = []

    def predict(self, records):
        self.seen = list(records)
        return [
            RawPrediction(r.uuid, min(0.99, 0.05 + 0.1 * r.mk_gagal), tuple(Contribution(n, 0.1 * (i - 2)) for i, n in enumerate(BASE_FEATURES)))
            for r in records
        ]


class DictRepo:
    def __init__(self):
        self.data: dict[str, Cohort] = {}

    def get(self, sid):
        return self.data.get(sid)

    def save(self, sid, cohort):
        self.data[sid] = cohort

    def delete(self, sid):
        self.data.pop(sid, None)


class FixedExcel:
    """Stands in for ExcelRepository: read() always returns the given workbook."""

    def __init__(self, wb):
        self.wb = wb

    def read(self, content):
        return self.wb


class FixedSample:
    def __init__(self, wb):
        self.wb = wb

    def workbook(self):
        return self.wb


def counter_uuid():
    c = itertools.count(1)
    return lambda: f"uuid-{next(c):04d}"
