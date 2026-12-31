"""Port: antarmuka yang dibutuhkan use case dan diimplementasikan oleh adaptor di lapisan luar."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Sequence

from ..domain.derived_features import DerivedFeature, FeatureDescription
from ..domain.entities import AcademicRecord, Cohort, RawPrediction


@dataclass
class RawSheet:
    headers: list[str]
    rows: list[tuple[int, dict[str, Any]]] = field(default_factory=list)  # (nomor baris di berkas, nilai per kolom)


@dataclass
class RawWorkbook:
    students: RawSheet
    semesters: RawSheet | None = None


class RecordReader(ABC):
    @abstractmethod
    def read(self, content: bytes) -> RawWorkbook:
        """Baca berkas unggahan. Melempar UnreadableFile jika berkas bukan xlsx yang dapat dibaca."""


class TemplateWriter(ABC):
    @abstractmethod
    def build(self) -> bytes: ...


class SampleDataProvider(ABC):
    @abstractmethod
    def workbook(self) -> RawWorkbook: ...


class RiskModel(ABC):
    @abstractmethod
    def predict(self, records: Sequence[AcademicRecord]) -> list[RawPrediction]:
        """Hitung probabilitas putus studi dan kontribusi SHAP. Menerima catatan tanpa identitas saja."""

    @property
    @abstractmethod
    def feature_names(self) -> tuple[str, ...]: ...

    @property
    @abstractmethod
    def derived(self) -> tuple[DerivedFeature, ...]: ...


class FeatureSuggester(ABC):
    @abstractmethod
    def suggest(self, catalog: Sequence[FeatureDescription]) -> list[DerivedFeature]:
        """Usulkan fitur turunan dari deskripsi fitur. Tidak pernah menerima baris mahasiswa."""


class CohortRepository(ABC):
    @abstractmethod
    def get(self, session_id: str) -> Cohort | None: ...

    @abstractmethod
    def save(self, session_id: str, cohort: Cohort) -> None: ...

    @abstractmethod
    def delete(self, session_id: str) -> None: ...
