"""Entitas domain SAGE-Risk. Lapisan ini tidak mengimpor apa pun dari lapisan lain atau dari kerangka kerja."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class RiskLevel(str, Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


BASE_FEATURES = ("tahun_studi", "sks_lulus", "sks_tertunda", "ipk", "mk_gagal", "aktivitas")


@dataclass(frozen=True)
class Identity:
    """Identitas langsung mahasiswa. Hanya disimpan di brankas identitas, tidak pernah dikirim ke model atau LLM."""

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
    """Catatan akademik yang sudah dipisah dari identitas. Hanya UUID yang menghubungkannya dengan mahasiswa."""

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


@dataclass(frozen=True)
class Contribution:
    """Kontribusi satu fitur terhadap skor, dalam log-odds (nilai SHAP). Positif menaikkan risiko."""

    feature: str
    value: float


@dataclass(frozen=True)
class RawPrediction:
    uuid: str
    probability: float
    contributions: tuple[Contribution, ...]


@dataclass(frozen=True)
class RiskAssessment:
    uuid: str
    probability: float
    level: RiskLevel
    contributions: tuple[Contribution, ...]


@dataclass
class Cohort:
    """Kumpulan mahasiswa dari satu unggahan. identities adalah brankas UUID ke identitas."""

    identities: dict[str, Identity]
    records: dict[str, AcademicRecord]
    assessments: dict[str, RiskAssessment]

    @property
    def predicted(self) -> bool:
        return bool(self.assessments) and len(self.assessments) == len(self.records)
