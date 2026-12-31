from pydantic import BaseModel


class UploadResult(BaseModel):
    rows: int
    programs: list[str]
    has_history: bool
