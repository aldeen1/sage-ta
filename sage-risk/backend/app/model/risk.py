"""Risk levels, model output and the thresholds that turn a probability into a level."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class RiskLevel(str, Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


@dataclass(frozen=True)
class Contribution:
    """SHAP value of one feature, in log-odds. A positive value raises the risk."""

    feature: str
    value: float


@dataclass(frozen=True)
class RawPrediction:
    uuid: str
    probability: float
    contributions: tuple[Contribution, ...]


@dataclass(frozen=True)
class RiskAssessment:
    uuid: str
    probability: float
    level: RiskLevel
    contributions: tuple[Contribution, ...]


@dataclass(frozen=True)
class RiskPolicy:
    high: float = 0.60
    medium: float = 0.30

    def classify(self, probability: float) -> RiskLevel:
        if probability >= self.high:
            return RiskLevel.HIGH
        if probability >= self.medium:
            return RiskLevel.MEDIUM
        return RiskLevel.LOW
