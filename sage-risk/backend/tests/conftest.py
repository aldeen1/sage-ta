from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1]
FRONTEND_DIST = BACKEND.parent / "frontend" / "dist"


@pytest.fixture(scope="session")
def real_model():
    """The real CatBoost model from model_cache. Run scripts/train_model.py first if it is missing."""
    from app.ml.risk_model import CatBoostRiskModel

    cache = BACKEND / "model_cache"
    if not (cache / "model.cbm").exists():
        pytest.skip("model_cache belum ada, jalankan scripts/train_model.py")
    return CatBoostRiskModel.load(cache)


def make_app(real_model, max_upload_mb: int):
    from app.core.config import Settings
    from app.main import create_app

    return create_app(Settings(max_upload_mb=max_upload_mb, frontend_dist=FRONTEND_DIST), risk_model=real_model)


@pytest.fixture
def app(real_model):
    return make_app(real_model, max_upload_mb=1)


@pytest.fixture
def client(app):
    from fastapi.testclient import TestClient

    with TestClient(app) as c:
        yield c
