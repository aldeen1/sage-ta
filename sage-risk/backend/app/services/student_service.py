from __future__ import annotations

from ..core.exceptions import StudentNotFound
from ..schema.student_schema import ContributionOut, SemesterOut, StudentDetail, StudentList, StudentRow
from .base_service import BaseService

SORT_KEYS = {"nrp", "name", "program", "tahun_studi", "sks_lulus", "sks_tertunda", "ipk", "probability", "level"}


class StudentService(BaseService):
    """UC-04 (list with search, filter and sort) and UC-05 (one student's detail)."""

    def list_students(self, session_id: str, q: str = "", risk: str = "", program: str = "",
                      sort: str = "probability", direction: str = "desc") -> StudentList:
        cohort = self._get_predicted_cohort(session_id)
        all_rows = [self._student_row(cohort, uuid) for uuid in cohort.records]

        search = q.strip().lower()
        shown = [
            row for row in all_rows
            if (not search or search in row.nrp.lower() or search in row.name.lower())
            and (not risk or row.level.value == risk)
            and (not program or row.program == program)
        ]
        shown.sort(key=_sort_key(sort), reverse=(direction != "asc"))

        return StudentList(
            summary=self._summary(cohort),
            shown=len(shown),
            programs=sorted({row.program for row in all_rows}),
            students=shown,
        )

    def get_detail(self, session_id: str, uuid: str) -> StudentDetail:
        cohort = self._get_predicted_cohort(session_id)
        if uuid not in cohort.records:
            raise StudentNotFound(uuid)

        record = cohort.records[uuid]
        assessment = cohort.assessments[uuid]
        return StudentDetail(
            student=self._student_row(cohort, uuid),
            mk_gagal=record.mk_gagal,
            aktivitas=record.aktivitas,
            semesters=[SemesterOut(semester=s.semester, sks=s.sks, ip=s.ip) for s in record.semesters],
            contributions=[ContributionOut(feature=c.feature, value=c.value) for c in assessment.contributions],
        )


def _sort_key(sort: str):
    """Sorting by risk level means sorting by probability. Text is sorted without case. Unknown keys fall back to probability."""
    key = sort if sort in SORT_KEYS else "probability"
    if key == "level":
        key = "probability"

    def value(row: StudentRow):
        v = getattr(row, key)
        return v.lower() if isinstance(v, str) else v

    return value
