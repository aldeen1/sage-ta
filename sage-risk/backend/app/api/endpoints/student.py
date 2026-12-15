from fastapi import APIRouter, Depends

from ...core.dependencies import get_session_id, get_student_service
from ...schema.student_schema import StudentDetail, StudentList
from ...services.student_service import StudentService

router = APIRouter(prefix="/students", tags=["student"])


@router.get("", response_model=StudentList)
def list_students(
    q: str = "",
    risk: str = "",
    program: str = "",
    sort: str = "probability",
    dir: str = "desc",
    session_id: str = Depends(get_session_id),
    service: StudentService = Depends(get_student_service),
):
    return service.list_students(session_id, q=q, risk=risk, program=program, sort=sort, direction=dir)


@router.get("/{student_uuid}", response_model=StudentDetail)
def get_student(student_uuid: str, session_id: str = Depends(get_session_id), service: StudentService = Depends(get_student_service)):
    return service.get_detail(session_id, student_uuid)
