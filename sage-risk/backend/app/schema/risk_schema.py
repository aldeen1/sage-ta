from pydantic import BaseModel


class RiskSummary(BaseModel):
    total: int
    high: int
    medium: int
    low: int
