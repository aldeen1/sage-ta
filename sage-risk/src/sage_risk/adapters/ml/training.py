"""Pelatihan CatBoost dengan SMOTE pada data latih UPV dan seleksi fitur turunan."""
from __future__ import annotations

import pandas as pd
from catboost import CatBoostClassifier
from imblearn.over_sampling import SMOTE
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

from ...domain.derived_features import DerivedFeature, evaluate
from ...domain.entities import BASE_FEATURES

TARGET = "dropout"
PARAMS = dict(iterations=300, depth=6, learning_rate=0.08)


def with_derived(df: pd.DataFrame, derived: list[DerivedFeature] | tuple[DerivedFeature, ...]) -> pd.DataFrame:
    out = df.copy()
    base = out[list(BASE_FEATURES)].to_dict("records")
    for d in derived:
        out[d.name] = [evaluate(d.expression, row) for row in base]
    return out


def fit(df: pd.DataFrame, derived, *, seed: int = 42, smote: bool = True, **params) -> tuple[CatBoostClassifier, dict[str, float]]:
    feats = list(BASE_FEATURES) + [d.name for d in derived]
    x = with_derived(df, derived)[feats].astype(float)
    medians = {c: float(x[c].median()) for c in feats}
    x = x.fillna(medians)
    y = df[TARGET].astype(int)
    if smote:
        x, y = SMOTE(random_state=seed).fit_resample(x, y)
    cfg = {**PARAMS, **params}
    clf = CatBoostClassifier(**cfg, random_seed=seed, verbose=False, allow_writing_files=False)
    clf.fit(x, y)
    return clf, medians


def predict_frame(clf: CatBoostClassifier, medians: dict[str, float], frame: pd.DataFrame) -> pd.Series:
    x = frame[list(medians)].astype(float).fillna(medians)
    return pd.Series(clf.predict_proba(x)[:, 1], index=frame.index)


def select_derived(df: pd.DataFrame, candidates: list[DerivedFeature], seed: int = 42) -> list[DerivedFeature]:
    """Pertahankan fitur turunan yang menaikkan ROC-AUC validasi dibanding model tanpa fitur itu."""
    train, val = train_test_split(df, test_size=0.25, stratify=df[TARGET], random_state=seed)
    quick = dict(iterations=120)

    def score(derived: list[DerivedFeature]) -> float:
        clf, med = fit(train, derived, seed=seed, **quick)
        return roc_auc_score(val[TARGET], predict_frame(clf, med, with_derived(val, derived)))

    kept: list[DerivedFeature] = []
    best = score(kept)
    for cand in candidates:
        s = score(kept + [cand])
        if s > best + 0.001:
            kept.append(cand)
            best = s
    return kept
