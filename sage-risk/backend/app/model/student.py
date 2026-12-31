"""Student data after an upload.

Identity (NRP, name, programme) and AcademicRecord (the numbers the model sees) are kept apart.
Only the random UUID links them, so the model and the LLM never receive who a student is.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .risk import RiskAssessment

BASE_FEATURES = ("tahun_studi", "sks_lulus", "sks_tertunda", "ipk", "mk_gagal", "aktivitas")


@dataclass(frozen=True)
class Identity:
    nrp: str
    name: str
    program: str


@dataclass(frozen=True)
class SemesterRecord:
    semester: int
    sks: float
    ip: float


@dataclass(frozen=True)
class AcademicRecord:
    uuid: str
    tahun_studi: int
    sks_lulus: float
    sks_tertunda: float
    ipk: float
    mk_gagal: int
    aktivitas: float
    semesters: tuple[SemesterRecord, ...] = ()

    def features(self) -> dict[str, float]:
        return {name: float(getattr(self, name)) for name in BASE_FEATURES}


@dataclass
class Cohort:
    """All students from one upload, kept for one browser session."""

    identities: dict[str, Identity]
    records: dict[str, AcademicRecord]
    assessments: dict[str, RiskAssessment] = field(default_factory=dict)

    @property
    def predicted(self) -> bool:
        return bool(self.assessments) and len(self.assessments) == len(self.records)
