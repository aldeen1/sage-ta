"""Adaptor model risiko berbasis CatBoost untuk port RiskModel, dengan penjelasan SHAP bawaan CatBoost."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Sequence

import pandas as pd
from catboost import CatBoostClassifier, Pool

from ...application.ports import RiskModel
from ...domain.derived_features import DerivedFeature
from ...domain.entities import AcademicRecord, Contribution, RawPrediction
from .training import with_derived


class CatBoostRiskModel(RiskModel):
    def __init__(self, clf: CatBoostClassifier, medians: dict[str, float], derived: Sequence[DerivedFeature], report: dict | None = None):
        self._clf, self._medians, self._derived = clf, dict(medians), tuple(derived)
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
        proba = self._clf.predict_proba(x)[:, 1]
        shap = self._clf.get_feature_importance(Pool(x), type="ShapValues")
        names = self.feature_names
        return [
            RawPrediction(
                uuid=rec.uuid,
                probability=float(p),
                contributions=tuple(Contribution(n, float(v)) for n, v in zip(names, row[:-1])),
            )
            for rec, p, row in zip(records, proba, shap)
        ]

    def save(self, directory: Path, extra: dict | None = None) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        self._clf.save_model(str(directory / "model.cbm"))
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
        clf = CatBoostClassifier()
        clf.load_model(str(directory / "model.cbm"))
        derived = [DerivedFeature(d["name"], d["expression"]) for d in meta["derived"]]
        return cls(clf, meta["medians"], derived, meta.get("report"))
