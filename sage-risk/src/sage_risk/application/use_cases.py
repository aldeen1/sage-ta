"""Use case SAGE-Risk. Setiap kelas sesuai satu use case pada perancangan (UC-01 sampai UC-06)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from ..domain.entities import Cohort, RiskAssessment, RiskLevel
from ..domain.errors import NoCohort, NotPredicted, StudentNotFound
from ..domain.risk_policy import RiskPolicy
from .dto import RiskSummary, StudentDetail, StudentList, StudentRow, UploadResult
from .ports import CohortRepository, RecordReader, RiskModel, SampleDataProvider, TemplateWriter
from .validation import validate_workbook

SORT_KEYS = {"nrp", "name", "program", "tahun_studi", "sks_lulus", "sks_tertunda", "ipk", "probability", "level"}


class DownloadTemplate:
    """UC-01: mengunduh templat xlsx."""

    def __init__(self, writer: TemplateWriter):
        self._writer = writer

    def execute(self) -> bytes:
        return self._writer.build()


class UploadRecords:
    """UC-02: membaca, memvalidasi, memisahkan identitas (UUID), dan menyimpan di memori."""

    def __init__(self, reader: RecordReader, cohorts: CohortRepository, new_uuid: Callable[[], str]):
        self._reader, self._cohorts, self._new_uuid = reader, cohorts, new_uuid

    def execute(self, session_id: str, content: bytes) -> UploadResult:
        workbook = self._reader.read(content)
        validated = validate_workbook(workbook, self._new_uuid)
        self._cohorts.save(session_id, Cohort(validated.identities, validated.records, {}))
        programs = sorted({i.program for i in validated.identities.values()})
        return UploadResult(rows=len(validated.records), programs=programs, has_history=validated.has_history)


class UseSampleData:
    """UC-02, alur alternatif: memakai data contoh sintetis sebagai pengganti berkas."""

    def __init__(self, provider: SampleDataProvider, cohorts: CohortRepository, new_uuid: Callable[[], str]):
        self._provider, self._cohorts, self._new_uuid = provider, cohorts, new_uuid

    def execute(self, session_id: str) -> UploadResult:
        validated = validate_workbook(self._provider.workbook(), self._new_uuid)
        self._cohorts.save(session_id, Cohort(validated.identities, validated.records, {}))
        programs = sorted({i.program for i in validated.identities.values()})
        return UploadResult(rows=len(validated.records), programs=programs, has_history=validated.has_history)


class PredictRisk:
    """UC-03: menghitung probabilitas putus studi. Model hanya menerima catatan tanpa identitas."""

    def __init__(self, model: RiskModel, cohorts: CohortRepository, policy: RiskPolicy):
        self._model, self._cohorts, self._policy = model, cohorts, policy

    def execute(self, session_id: str) -> RiskSummary:
        cohort = _require(self._cohorts, session_id)
        records = list(cohort.records.values())
        raw = self._model.predict(records)
        cohort.assessments = {
            r.uuid: RiskAssessment(r.uuid, r.probability, self._policy.classify(r.probability), r.contributions) for r in raw
        }
        self._cohorts.save(session_id, cohort)
        return _summary(cohort)


class ListStudents:
    """UC-04: ringkasan dan daftar mahasiswa dengan pencarian, penyaringan, dan pengurutan. Identitas digabung di sini."""

    def __init__(self, cohorts: CohortRepository):
        self._cohorts = cohorts

    def execute(self, session_id: str, q: str = "", risk: str = "", program: str = "", sort: str = "probability", direction: str = "desc") -> StudentList:
        cohort = _require_predicted(self._cohorts, session_id)
        rows = [_row(cohort, uid) for uid in cohort.records]
        needle = q.strip().lower()
        shown = [
            r for r in rows
            if (not needle or needle in r.nrp.lower() or needle in r.name.lower())
            and (not risk or r.level.value == risk)
            and (not program or r.program == program)
        ]
        key = sort if sort in SORT_KEYS else "probability"
        key_fn = (lambda r: r.probability) if key == "level" else (lambda r: getattr(r, key).lower() if isinstance(getattr(r, key), str) else getattr(r, key))
        shown.sort(key=key_fn, reverse=(direction != "asc"))
        programs = sorted({r.program for r in rows})
        return StudentList(summary=_summary(cohort), shown=len(shown), programs=programs, students=shown)


class GetStudentDetail:
    """UC-05: profil, riwayat semester, dan faktor SHAP satu mahasiswa."""

    def __init__(self, cohorts: CohortRepository):
        self._cohorts = cohorts

    def execute(self, session_id: str, uuid: str) -> StudentDetail:
        cohort = _require_predicted(self._cohorts, session_id)
        if uuid not in cohort.records:
            raise StudentNotFound(uuid)
        record, assessment = cohort.records[uuid], cohort.assessments[uuid]
        return StudentDetail(
            row=_row(cohort, uuid), mk_gagal=record.mk_gagal, aktivitas=record.aktivitas,
            semesters=list(record.semesters), contributions=list(assessment.contributions),
        )


class ClearData:
    """UC-06: menghapus unggahan, identitas, dan hasil dari memori."""

    def __init__(self, cohorts: CohortRepository):
        self._cohorts = cohorts

    def execute(self, session_id: str) -> None:
        self._cohorts.delete(session_id)


@dataclass(frozen=True)
class UseCases:
    """Kumpulan use case yang diberikan titik komposisi kepada adaptor web."""

    template: DownloadTemplate
    upload: UploadRecords
    sample: UseSampleData
    predict: PredictRisk
    students: ListStudents
    detail: GetStudentDetail
    clear: ClearData


def _require(cohorts: CohortRepository, session_id: str) -> Cohort:
    cohort = cohorts.get(session_id)
    if cohort is None:
        raise NoCohort("belum ada data yang diunggah")
    return cohort


def _require_predicted(cohorts: CohortRepository, session_id: str) -> Cohort:
    cohort = _require(cohorts, session_id)
    if not cohort.predicted:
        raise NotPredicted("prediksi belum dijalankan")
    return cohort


def _row(cohort: Cohort, uid: str) -> StudentRow:
    ident, rec, a = cohort.identities[uid], cohort.records[uid], cohort.assessments[uid]
    return StudentRow(
        uuid=uid, nrp=ident.nrp, name=ident.name, program=ident.program, tahun_studi=rec.tahun_studi,
        sks_lulus=rec.sks_lulus, sks_tertunda=rec.sks_tertunda, ipk=rec.ipk, probability=a.probability, level=a.level,
    )


def _summary(cohort: Cohort) -> RiskSummary:
    levels = [a.level for a in cohort.assessments.values()]
    return RiskSummary(
        total=len(cohort.records), high=levels.count(RiskLevel.HIGH), medium=levels.count(RiskLevel.MEDIUM), low=levels.count(RiskLevel.LOW)
    )
