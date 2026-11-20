"""Galat domain dan aplikasi. Adaptor web menerjemahkannya menjadi kode status HTTP."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ValidationIssue:
    row: int | None
    column: str | None
    message: str


class SageRiskError(Exception):
    code = "error"


class UnreadableFile(SageRiskError):
    code = "unreadable_file"


class InvalidUpload(SageRiskError):
    code = "invalid_upload"

    def __init__(self, issues: list[ValidationIssue], total: int | None = None):
        self.issues = issues
        self.total = total if total is not None else len(issues)
        super().__init__(f"{self.total} masalah ditemukan pada berkas")


class NoCohort(SageRiskError):
    code = "no_cohort"


class NotPredicted(SageRiskError):
    code = "not_predicted"


class StudentNotFound(SageRiskError):
    code = "student_not_found"


class UnsafeExpression(SageRiskError):
    code = "unsafe_expression"
