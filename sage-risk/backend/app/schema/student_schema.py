from pydantic import BaseModel

from ..model.risk import RiskLevel
from .risk_schema import RiskSummary


class StudentRow(BaseModel):
    uuid: str
    nrp: str
    name: str
    program: str
    tahun_studi: int
    sks_lulus: float
    sks_tertunda: float
    ipk: float
    probability: float
    level: RiskLevel


class StudentList(BaseModel):
    summary: RiskSummary
    shown: int
    programs: list[str]
    students: list[StudentRow]


class SemesterOut(BaseModel):
    semester: int
    sks: float
    ip: float


class ContributionOut(BaseModel):
    feature: str
    value: float


class StudentDetail(BaseModel):
    student: StudentRow
    mk_gagal: int
    aktivitas: float
    semesters: list[SemesterOut]
    contributions: list[ContributionOut]
