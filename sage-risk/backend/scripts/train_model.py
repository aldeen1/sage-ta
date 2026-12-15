"""Melatih model aplikasi dan menulis model_cache/ beserta model_report.json.

Evaluasi temporal: latih pada tahun 2018 dan 2021, uji pada tahun 2022. Model akhir dilatih pada ketiga tahun.
Pemakaian: python scripts/train_model.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score, roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.ml.feature_suggester import ChainedSuggester, CreditRatioSuggester  # noqa: E402
from app.ml.model_factory import build_model  # noqa: E402
from app.ml.training import TARGET, fit, predict_frame, with_derived  # noqa: E402
from app.core.config import Settings  # noqa: E402
from app.model.risk import RiskPolicy  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    cfg = Settings.from_env()
    df = pd.read_csv(cfg.training_csv)
    suggester = ChainedSuggester(None, CreditRatioSuggester())
    derived = suggester.suggest([])
    train, test = df[df.year != 2022], df[df.year == 2022]
    clf, med = fit(train, derived)
    p = predict_frame(clf, med, with_derived(test, derived))
    y = test[TARGET]
    policy = RiskPolicy()
    report = {
        "train_years": [2018, 2021], "test_year": 2022, "train_rows": int(len(train)), "test_rows": int(len(test)),
        "test_dropout_rate": round(float(y.mean()), 4),
        "roc_auc": round(float(roc_auc_score(y, p)), 4),
        "pr_auc": round(float(average_precision_score(y, p)), 4),
        "thresholds": {},
        "derived_features": [d.name for d in derived],
    }
    for name, thr in (("medium_or_higher", policy.medium), ("high", policy.high)):
        pred = (p >= thr).astype(int)
        report["thresholds"][name] = {
            "threshold": thr, "flagged": int(pred.sum()),
            "precision": round(float(precision_score(y, pred, zero_division=0)), 4),
            "recall": round(float(recall_score(y, pred, zero_division=0)), 4),
            "f1": round(float(f1_score(y, pred, zero_division=0)), 4),
        }
    (ROOT / "model_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    build_model(cfg.training_csv, cfg.model_cache, suggester, force=True)
    print("model akhir disimpan di", cfg.model_cache)


if __name__ == "__main__":
    main()
