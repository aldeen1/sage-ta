"""The risk model: CatBoost probabilities plus CatBoost's built-in SHAP values."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Protocol, Sequence

import pandas as pd
from catboost import CatBoostClassifier, Pool

from ..model.derived_feature import DerivedFeature
from ..model.risk import Contribution, RawPrediction
from ..model.student import AcademicRecord
from .training import with_derived


class RiskModel(Protocol):
    """What the prediction service needs from any model. Tests pass a fake model with the same methods."""

    @property
    def feature_names(self) -> tuple[str, ...]: ...

    def predict(self, records: Sequence[AcademicRecord]) -> list[RawPrediction]: ...


class CatBoostRiskModel:
    def __init__(self, classifier: CatBoostClassifier, medians: dict[str, float], derived: Sequence[DerivedFeature], report: dict | None = None):
        self._classifier = classifier
        self._medians = dict(medians)
        self._derived = tuple(derived)
        self.report = report or {}

    @property
    def feature_names(self) -> tuple[str, ...]:
        return tuple(self._medians)

    @property
    def derived(self) -> tuple[DerivedFeature, ...]:
        return self._derived

    def predict(self, records: Sequence[AcademicRecord]) -> list[RawPrediction]:
        if not records:
            return []
        frame = with_derived(pd.DataFrame([r.features() for r in records]), self._derived)
        x = frame[list(self._medians)].astype(float).fillna(self._medians)

        probabilities = self._classifier.predict_proba(x)[:, 1]
        shap_rows = self._classifier.get_feature_importance(Pool(x), type="ShapValues")  # last column is the base value

        predictions = []
        for record, probability, shap in zip(records, probabilities, shap_rows):
            contributions = tuple(Contribution(name, float(value)) for name, value in zip(self.feature_names, shap[:-1]))
            predictions.append(RawPrediction(uuid=record.uuid, probability=float(probability), contributions=contributions))
        return predictions

    def save(self, directory: Path, extra: dict | None = None) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        self._classifier.save_model(str(directory / "model.cbm"))
        meta = {
            "medians": self._medians,
            "derived": [{"name": d.name, "expression": d.expression} for d in self._derived],
            "report": self.report,
            **(extra or {}),
        }
        (directory / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load(cls, directory: Path) -> "CatBoostRiskModel":
        meta = json.loads((directory / "meta.json").read_text(encoding="utf-8"))
        classifier = CatBoostClassifier()
        classifier.load_model(str(directory / "model.cbm"))
        derived = [DerivedFeature(d["name"], d["expression"]) for d in meta["derived"]]
        return cls(classifier, meta["medians"], derived, meta.get("report"))
