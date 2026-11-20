"""Adaptor web FastAPI. Hanya menerjemahkan HTTP ke use case dan sebaliknya, tanpa logika bisnis."""
from __future__ import annotations

import re
import uuid
from pathlib import Path

from fastapi import Depends, FastAPI, File, Request, Response, UploadFile
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from ...application.dto import StudentDetail, StudentRow
from ...application.use_cases import UseCases
from ...domain.errors import InvalidUpload, NoCohort, NotPredicted, SageRiskError, StudentNotFound, UnreadableFile

COOKIE = "sage_sid"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
_SID_RE = re.compile(r"^[0-9a-f]{32}$")


def _error(status: int, code: str, message: str, **extra) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message, **extra}})


def _row(r: StudentRow) -> dict:
    return {
        "uuid": r.uuid, "nrp": r.nrp, "name": r.name, "program": r.program, "tahun_studi": r.tahun_studi,
        "sks_lulus": r.sks_lulus, "sks_tertunda": r.sks_tertunda, "ipk": r.ipk, "probability": r.probability, "level": r.level.value,
    }


def _detail(d: StudentDetail) -> dict:
    return {
        "student": _row(d.row), "mk_gagal": d.mk_gagal, "aktivitas": d.aktivitas,
        "semesters": [{"semester": s.semester, "sks": s.sks, "ip": s.ip} for s in d.semesters],
        "contributions": [{"feature": c.feature, "value": c.value} for c in d.contributions],
    }


def create_app(uc: UseCases, *, frontend_dir: Path | None = None, max_upload_mb: int = 5) -> FastAPI:
    app = FastAPI(title="SAGE-Risk", version="1.0.0")

    def session_id(request: Request, response: Response) -> str:
        sid = request.cookies.get(COOKIE, "")
        if not _SID_RE.match(sid):
            sid = uuid.uuid4().hex
            response.set_cookie(COOKIE, sid, httponly=True, samesite="lax")
        return sid

    @app.exception_handler(InvalidUpload)
    async def _invalid(_: Request, exc: InvalidUpload):
        issues = [{"row": i.row, "column": i.column, "message": i.message} for i in exc.issues]
        return _error(422, exc.code, str(exc), total=exc.total, issues=issues)

    @app.exception_handler(UnreadableFile)
    async def _unreadable(_: Request, exc: UnreadableFile):
        return _error(400, exc.code, str(exc))

    @app.exception_handler(NoCohort)
    async def _no_cohort(_: Request, exc: NoCohort):
        return _error(409, exc.code, str(exc))

    @app.exception_handler(NotPredicted)
    async def _not_predicted(_: Request, exc: NotPredicted):
        return _error(409, exc.code, str(exc))

    @app.exception_handler(StudentNotFound)
    async def _not_found(_: Request, exc: StudentNotFound):
        return _error(404, exc.code, "Mahasiswa tidak ditemukan")

    @app.exception_handler(SageRiskError)
    async def _generic(_: Request, exc: SageRiskError):
        return _error(400, exc.code, str(exc))

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/template.xlsx")
    def template():
        return Response(
            uc.template.execute(), media_type=XLSX,
            headers={"Content-Disposition": 'attachment; filename="templat_sage_risk.xlsx"'},
        )

    @app.post("/api/upload")
    async def upload(file: UploadFile = File(...), sid: str = Depends(session_id)):
        if not (file.filename or "").lower().endswith(".xlsx"):
            return _error(415, "unsupported_type", "Berkas harus berekstensi .xlsx")
        content = await file.read(max_upload_mb * 1024 * 1024 + 1)
        if len(content) > max_upload_mb * 1024 * 1024:
            return _error(413, "too_large", f"Ukuran berkas melebihi {max_upload_mb} MB")
        result = await run_in_threadpool(uc.upload.execute, sid, content)
        return {"rows": result.rows, "programs": result.programs, "has_history": result.has_history}

    @app.post("/api/sample")
    def sample(sid: str = Depends(session_id)):
        result = uc.sample.execute(sid)
        return {"rows": result.rows, "programs": result.programs, "has_history": result.has_history}

    @app.post("/api/predict")
    def predict(sid: str = Depends(session_id)):
        s = uc.predict.execute(sid)
        return {"total": s.total, "high": s.high, "medium": s.medium, "low": s.low}

    @app.get("/api/students")
    def students(q: str = "", risk: str = "", program: str = "", sort: str = "probability", dir: str = "desc", sid: str = Depends(session_id)):
        r = uc.students.execute(sid, q=q, risk=risk, program=program, sort=sort, direction=dir)
        s = r.summary
        return {
            "summary": {"total": s.total, "high": s.high, "medium": s.medium, "low": s.low},
            "shown": r.shown, "programs": r.programs, "students": [_row(x) for x in r.students],
        }

    @app.get("/api/students/{student_uuid}")
    def student(student_uuid: str, sid: str = Depends(session_id)):
        return _detail(uc.detail.execute(sid, student_uuid))

    @app.delete("/api/session", status_code=204)
    def clear(sid: str = Depends(session_id)):
        uc.clear.execute(sid)
        return Response(status_code=204)

    if frontend_dir is not None and frontend_dir.exists():
        app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="ui")
    return app
