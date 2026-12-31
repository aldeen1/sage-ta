"""Errors raised by the app and the handler that turns them into JSON responses.

Every error answers with the same shape: {"error": {"code": ..., "message": ...}}.
"""
from __future__ import annotations

from dataclasses import dataclass

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


@dataclass(frozen=True)
class ValidationIssue:
    row: int | None
    column: str | None
    message: str


class SageRiskError(Exception):
    code = "error"
    status_code = 400


class UnreadableFile(SageRiskError):
    code = "unreadable_file"
    status_code = 400


class UnsupportedFileType(SageRiskError):
    code = "unsupported_type"
    status_code = 415


class FileTooLarge(SageRiskError):
    code = "too_large"
    status_code = 413


class InvalidUpload(SageRiskError):
    code = "invalid_upload"
    status_code = 422

    def __init__(self, issues: list[ValidationIssue], total: int | None = None):
        self.issues = issues
        self.total = total if total is not None else len(issues)
        super().__init__(f"{self.total} masalah ditemukan pada berkas")


class NoCohort(SageRiskError):
    code = "no_cohort"
    status_code = 409


class NotPredicted(SageRiskError):
    code = "not_predicted"
    status_code = 409


class StudentNotFound(SageRiskError):
    code = "student_not_found"
    status_code = 404

    def __init__(self, uuid: str):
        self.uuid = uuid
        super().__init__("Mahasiswa tidak ditemukan")


class UnsafeExpression(SageRiskError):
    code = "unsafe_expression"
    status_code = 400


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(SageRiskError)
    async def handle_sage_risk_error(_: Request, exc: SageRiskError) -> JSONResponse:
        error = {"code": exc.code, "message": str(exc)}
        if isinstance(exc, InvalidUpload):
            error["total"] = exc.total
            error["issues"] = [
                {"row": issue.row, "column": issue.column, "message": issue.message}
                for issue in exc.issues
            ]
        return JSONResponse(status_code=exc.status_code, content={"error": error})
