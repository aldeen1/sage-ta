import numpy as np
import pandas as pd
import pytest

from app.ml.feature_suggester import ChainedSuggester, CreditRatioSuggester
from app.ml.model_factory import build_model
from app.ml.training import fit, predict_frame, select_derived, with_derived
from app.model.derived_feature import CREDIT_RATIO, DerivedFeature
from app.model.student import AcademicRecord


@pytest.fixture(scope="module")
def frame():
    rng = np.random.default_rng(0)
    n = 3000
    df = pd.DataFrame({
        "tahun_studi": rng.integers(1, 6, n), "sks_lulus": rng.uniform(0, 250, n), "sks_tertunda": rng.uniform(0, 250, n),
        "ipk": rng.uniform(1, 4, n), "mk_gagal": rng.integers(0, 10, n), "aktivitas": rng.uniform(0, 300, n),
    })
    risk = 1 / (1 + np.exp(-(2.5 - 1.2 * df.ipk + 0.2 * df.mk_gagal - 0.01 * df.aktivitas)))
    df["dropout"] = (rng.uniform(size=n) < risk * 0.5).astype(int)
    df.loc[::17, "ipk"] = np.nan  # nilai hilang harus ditangani
    return df


def test_with_derived_adds_column_and_handles_zero(frame):
    d = frame.copy()
    d.loc[0, ["sks_lulus", "sks_tertunda"]] = 0
    out = with_derived(d, [CREDIT_RATIO])
    assert "rasio_kemajuan_kredit" in out and np.isnan(out.loc[0, "rasio_kemajuan_kredit"])


def test_fit_handles_nan_and_predicts_in_range(frame):
    clf, med = fit(frame, [CREDIT_RATIO], iterations=40)
    p = predict_frame(clf, med, with_derived(frame, [CREDIT_RATIO]))
    assert p.between(0, 1).all() and set(med) >= {"ipk", "rasio_kemajuan_kredit"} and not any(np.isnan(v) for v in med.values())


def test_select_derived_keeps_useful_and_drops_noise(frame):
    useful = DerivedFeature("ipk_dikali_gagal", "ipk * mk_gagal")
    noise = DerivedFeature("konstanta_satu", "1 + 0")
    kept = select_derived(frame, [noise, useful])
    assert noise not in kept


def test_build_model_trains_caches_and_reloads(frame, tmp_path):
    csv, cache = tmp_path / "train.csv", tmp_path / "cache"
    frame.to_csv(csv, index=False)
    chain = ChainedSuggester(None, CreditRatioSuggester())
    m1 = build_model(csv, cache, chain)
    assert (cache / "model.cbm").exists() and (cache / "meta.json").exists()
    stamp = (cache / "model.cbm").stat().st_mtime_ns
    m2 = build_model(csv, cache, chain)  # cache dipakai
    assert (cache / "model.cbm").stat().st_mtime_ns == stamp
    rec = AcademicRecord("u", 2, 60.0, 100.0, 3.0, 1, 80.0)
    assert m1.predict([rec])[0].probability == pytest.approx(m2.predict([rec])[0].probability)
    frame.iloc[:2900].to_csv(csv, index=False)  # data berubah, cache tidak berlaku
    build_model(csv, cache, chain)
    assert (cache / "model.cbm").stat().st_mtime_ns != stamp
    build_model(csv, cache, chain, force=True)
