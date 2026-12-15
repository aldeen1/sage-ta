"""Training CatBoost with SMOTE on the UPV training data, and choosing which derived features to keep."""
from __future__ import annotations

from typing import Sequence

import pandas as pd
from catboost import CatBoostClassifier
from imblearn.over_sampling import SMOTE
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

from ..model.derived_feature import DerivedFeature, evaluate
from ..model.student import BASE_FEATURES

TARGET = "dropout"
PARAMS = dict(iterations=300, depth=6, learning_rate=0.08)


def with_derived(df: pd.DataFrame, derived: Sequence[DerivedFeature]) -> pd.DataFrame:
    """Return a copy of df with one extra column per derived feature."""
    out = df.copy()
    base_rows = out[list(BASE_FEATURES)].to_dict("records")
    for feature in derived:
        out[feature.name] = [evaluate(feature.expression, row) for row in base_rows]
    return out


def fit(df: pd.DataFrame, derived: Sequence[DerivedFeature], *, seed: int = 42, smote: bool = True, **params) -> tuple[CatBoostClassifier, dict[str, float]]:
    """Train CatBoost. Returns the model and the median of each feature, used to fill missing values."""
    columns = list(BASE_FEATURES) + [d.name for d in derived]
    x = with_derived(df, derived)[columns].astype(float)
    medians = {c: float(x[c].median()) for c in columns}
    x = x.fillna(medians)
    y = df[TARGET].astype(int)
    if smote:
        x, y = SMOTE(random_state=seed).fit_resample(x, y)

    model = CatBoostClassifier(**{**PARAMS, **params}, random_seed=seed, verbose=False, allow_writing_files=False)
    model.fit(x, y)
    return model, medians


def predict_frame(model: CatBoostClassifier, medians: dict[str, float], frame: pd.DataFrame) -> pd.Series:
    x = frame[list(medians)].astype(float).fillna(medians)
    return pd.Series(model.predict_proba(x)[:, 1], index=frame.index)


def select_derived(df: pd.DataFrame, candidates: Sequence[DerivedFeature], seed: int = 42) -> list[DerivedFeature]:
    """Keep a derived feature only if it raises the validation ROC-AUC compared with the model without it."""
    train, validation = train_test_split(df, test_size=0.25, stratify=df[TARGET], random_state=seed)

    def score(derived: list[DerivedFeature]) -> float:
        model, medians = fit(train, derived, seed=seed, iterations=120)
        probabilities = predict_frame(model, medians, with_derived(validation, derived))
        return roc_auc_score(validation[TARGET], probabilities)

    kept: list[DerivedFeature] = []
    best = score(kept)
    for candidate in candidates:
        candidate_score = score(kept + [candidate])
        if candidate_score > best + 0.001:
            kept.append(candidate)
            best = candidate_score
    return kept
