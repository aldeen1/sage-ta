from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def real_model():
    """Model CatBoost sungguhan dari model_cache. Jalankan scripts/train_model.py dahulu jika belum ada."""
    from sage_risk.adapters.ml.catboost_model import CatBoostRiskModel

    cache = ROOT / "model_cache"
    if not (cache / "model.cbm").exists():
        pytest.skip("model_cache belum ada, jalankan scripts/train_model.py")
    return CatBoostRiskModel.load(cache)


@pytest.fixture
def app(real_model):
    from sage_risk.adapters.web.app import create_app
    from sage_risk.main import build_use_cases

    return create_app(build_use_cases(real_model), frontend_dir=ROOT / "frontend", max_upload_mb=1)


@pytest.fixture
def client(app):
    from fastapi.testclient import TestClient

    with TestClient(app) as c:
        yield c
