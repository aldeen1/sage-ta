"""Gets the model ready at startup: load it from the cache if the training data did not change, otherwise train and save."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

from ..core.config import Settings
from ..model.derived_feature import FeatureDescription
from ..model.student import BASE_FEATURES
from .feature_suggester import ChainedSuggester, CreditRatioSuggester, LLMFeatureSuggester
from .risk_model import CatBoostRiskModel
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


def make_suggester(settings: Settings) -> ChainedSuggester:
    llm = None
    if settings.llm_base_url and settings.llm_model:
        llm = LLMFeatureSuggester(settings.llm_base_url, settings.llm_model, settings.llm_api_key, settings.feature_rounds)
    return ChainedSuggester(llm, CreditRatioSuggester())


def load_or_train_model(settings: Settings) -> CatBoostRiskModel:
    return build_model(settings.training_csv, settings.model_cache, make_suggester(settings), force=settings.retrain)


def build_model(training_csv: Path, cache_dir: Path, suggester: ChainedSuggester, *, force: bool = False) -> CatBoostRiskModel:
    fingerprint = _fingerprint(training_csv)
    if not force and _cache_matches(cache_dir, fingerprint):
        return CatBoostRiskModel.load(cache_dir)

    df = pd.read_csv(training_csv)
    candidates = suggester.suggest(CATALOG)
    derived = select_derived(df, candidates) if suggester.needs_selection else list(candidates)
    classifier, medians = fit(df, derived)
    report = {"rows": int(len(df)), "dropout_rate": float(df[TARGET].mean())}
    model = CatBoostRiskModel(classifier, medians, derived, report=report)
    model.save(cache_dir, extra={"fingerprint": fingerprint})
    return model


def _fingerprint(csv_path: Path) -> str:
    """Hash of the training data and the training settings. A different hash means the cache is out of date."""
    digest = hashlib.sha256(csv_path.read_bytes())
    digest.update(json.dumps([CACHE_VERSION, PARAMS, list(BASE_FEATURES)]).encode())
    return digest.hexdigest()


def _cache_matches(cache_dir: Path, fingerprint: str) -> bool:
    meta_path = cache_dir / "meta.json"
    if not meta_path.exists() or not (cache_dir / "model.cbm").exists():
        return False
    return json.loads(meta_path.read_text(encoding="utf-8")).get("fingerprint") == fingerprint
