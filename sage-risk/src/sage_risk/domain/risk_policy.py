"""Kebijakan tingkat risiko: ambang probabilitas putus studi yang sama dengan prototipe."""
from __future__ import annotations

from dataclasses import dataclass

from .entities import RiskLevel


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
