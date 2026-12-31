"""Konfigurasi dari variabel lingkungan dan berkas .env."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    llm_base_url: str = ""
    llm_model: str = ""
    llm_api_key: str = ""
    feature_rounds: int = 3
    max_upload_mb: int = 5
    training_csv: Path = ROOT / "data" / "upv_train.csv"
    model_cache: Path = ROOT / "model_cache"
    frontend_dir: Path = ROOT / "frontend"
    retrain: bool = False

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv(ROOT / ".env")
        env = os.environ.get
        return cls(
            llm_base_url=env("LLM_BASE_URL", "").strip(),
            llm_model=env("LLM_MODEL", "").strip(),
            llm_api_key=env("LLM_API_KEY", "").strip(),
            feature_rounds=int(env("FEATURE_ROUNDS", "3")),
            max_upload_mb=int(env("MAX_UPLOAD_MB", "5")),
            training_csv=Path(env("TRAINING_CSV", str(ROOT / "data" / "upv_train.csv"))),
            model_cache=Path(env("MODEL_CACHE", str(ROOT / "model_cache"))),
            retrain=env("RETRAIN", "0") == "1",
        )
