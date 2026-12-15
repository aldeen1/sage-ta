"""App settings, read from environment variables and the backend/.env file."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent


@dataclass(frozen=True)
class Settings:
    llm_base_url: str = ""
    llm_model: str = ""
    llm_api_key: str = ""
    feature_rounds: int = 3
    max_upload_mb: int = 5
    training_csv: Path = BACKEND_DIR / "data" / "upv_train.csv"
    model_cache: Path = BACKEND_DIR / "model_cache"
    frontend_dist: Path = PROJECT_DIR / "frontend" / "dist"
    retrain: bool = False

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv(BACKEND_DIR / ".env")
        env = os.environ.get
        return cls(
            llm_base_url=env("LLM_BASE_URL", "").strip(),
            llm_model=env("LLM_MODEL", "").strip(),
            llm_api_key=env("LLM_API_KEY", "").strip(),
            feature_rounds=int(env("FEATURE_ROUNDS", "3")),
            max_upload_mb=int(env("MAX_UPLOAD_MB", "5")),
            training_csv=Path(env("TRAINING_CSV", str(cls.training_csv))),
            model_cache=Path(env("MODEL_CACHE", str(cls.model_cache))),
            retrain=env("RETRAIN", "0") == "1",
        )
