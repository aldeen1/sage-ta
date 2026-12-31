"""Membangun model saat aplikasi mulai: muat dari cache jika data latih tidak berubah, jika tidak latih dan simpan."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

from ...application.ports import FeatureSuggester
from ...domain.derived_features import FeatureDescription
from ...domain.entities import BASE_FEATURES
from .catboost_model import CatBoostRiskModel
from .training import PARAMS, TARGET, fit, select_derived

CATALOG = (
    FeatureDescription("tahun_studi", "tahun studi saat ini", 1, 14),
    FeatureDescription("sks_lulus", "total kredit yang sudah lulus", 0, 400),
    FeatureDescription("sks_tertunda", "total kredit yang belum lulus untuk menyelesaikan gelar", 0, 400),
    FeatureDescription("ipk", "indeks prestasi kumulatif skala 0 sampai 4", 0, 4),
    FeatureDescription("mk_gagal", "jumlah mata kuliah yang tidak lulus", 0, 60),
    FeatureDescription("aktivitas", "rata-rata aktivitas bulanan pada sistem pembelajaran daring", 0, 100000),
)
CACHE_VERSION = "1"


def _fingerprint(csv_path: Path) -> str:
    h = hashlib.sha256(csv_path.read_bytes())
    h.update(json.dumps([CACHE_VERSION, PARAMS, list(BASE_FEATURES)]).encode())
    return h.hexdigest()


def build_model(training_csv: Path, cache_dir: Path, suggester: FeatureSuggester, *, force: bool = False) -> CatBoostRiskModel:
    fingerprint = _fingerprint(training_csv)
    meta_path = cache_dir / "meta.json"
    if not force and meta_path.exists() and (cache_dir / "model.cbm").exists():
        if json.loads(meta_path.read_text(encoding="utf-8")).get("fingerprint") == fingerprint:
            return CatBoostRiskModel.load(cache_dir)
    df = pd.read_csv(training_csv)
    candidates = suggester.suggest(CATALOG)
    derived = select_derived(df, candidates) if getattr(suggester, "needs_selection", False) else list(candidates)
    clf, medians = fit(df, derived)
    model = CatBoostRiskModel(clf, medians, derived, report={"rows": int(len(df)), "dropout_rate": float(df[TARGET].mean())})
    model.save(cache_dir, extra={"fingerprint": fingerprint})
    return model
