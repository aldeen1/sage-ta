"""Objek data yang dikembalikan use case ke lapisan presentasi."""
from __future__ import annotations

from dataclasses import dataclass, field

from ..domain.entities import Contribution, RiskLevel, SemesterRecord


@dataclass(frozen=True)
class UploadResult:
    rows: int
    programs: list[str]
    has_history: bool


@dataclass(frozen=True)
class RiskSummary:
    total: int
    high: int
    medium: int
    low: int


@dataclass(frozen=True)
class StudentRow:
    uuid: str
    nrp: str
    name: str
    program: str
    tahun_studi: int
    sks_lulus: float
    sks_tertunda: float
    ipk: float
    probability: float
    level: RiskLevel


@dataclass(frozen=True)
class StudentList:
    summary: RiskSummary
    shown: int
    programs: list[str]
    students: list[StudentRow]


@dataclass(frozen=True)
class StudentDetail:
    row: StudentRow
    mk_gagal: int
    aktivitas: float
    semesters: list[SemesterRecord] = field(default_factory=list)
    contributions: list[Contribution] = field(default_factory=list)
