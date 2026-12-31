from fastapi import APIRouter, Depends, File, Response, UploadFile
from starlette.concurrency import run_in_threadpool

from ...core.dependencies import get_cohort_service, get_max_upload_bytes, get_session_id
from ...core.exceptions import FileTooLarge, UnsupportedFileType
from ...schema.cohort_schema import UploadResult
from ...services.cohort_service import CohortService

router = APIRouter(tags=["cohort"])


@router.post("/upload", response_model=UploadResult)
async def upload_file(
    file: UploadFile = File(...),
    session_id: str = Depends(get_session_id),
    max_bytes: int = Depends(get_max_upload_bytes),
    service: CohortService = Depends(get_cohort_service),
):
    if not (file.filename or "").lower().endswith(".xlsx"):
        raise UnsupportedFileType("Berkas harus berekstensi .xlsx")
    content = await file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise FileTooLarge(f"Ukuran berkas melebihi {max_bytes // (1024 * 1024)} MB")
    return await run_in_threadpool(service.upload, session_id, content)


@router.post("/sample", response_model=UploadResult)
def use_sample_data(session_id: str = Depends(get_session_id), service: CohortService = Depends(get_cohort_service)):
    return service.use_sample(session_id)


@router.delete("/session", status_code=204)
def clear_data(session_id: str = Depends(get_session_id), service: CohortService = Depends(get_cohort_service)):
    service.clear(session_id)
    return Response(status_code=204)
