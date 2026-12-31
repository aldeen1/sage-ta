"""Titik komposisi: satu-satunya tempat adaptor konkret dipilih dan dihubungkan ke use case.

Jalankan: uvicorn sage_risk.main:create_default_app --factory --port 8000"""
from __future__ import annotations

import uuid

from fastapi import FastAPI

from .adapters.excel.reader import OpenpyxlRecordReader
from .adapters.excel.sample import SyntheticSampleProvider
from .adapters.excel.template import OpenpyxlTemplateWriter
from .adapters.llm.suggesters import ChainedSuggester, CreditRatioSuggester, OpenAICompatibleSuggester
from .adapters.memory.cohort_repository import InMemoryCohortRepository
from .adapters.ml.factory import build_model
from .adapters.web.app import create_app
from .application.ports import RiskModel
from .application.use_cases import ClearData, DownloadTemplate, GetStudentDetail, ListStudents, PredictRisk, UploadRecords, UseCases, UseSampleData
from .config import Settings
from .domain.risk_policy import RiskPolicy


def build_use_cases(model: RiskModel, policy: RiskPolicy | None = None) -> UseCases:
    cohorts = InMemoryCohortRepository()
    new_uuid = lambda: str(uuid.uuid4())  # noqa: E731
    return UseCases(
        template=DownloadTemplate(OpenpyxlTemplateWriter()),
        upload=UploadRecords(OpenpyxlRecordReader(), cohorts, new_uuid),
        sample=UseSampleData(SyntheticSampleProvider(), cohorts, new_uuid),
        predict=PredictRisk(model, cohorts, policy or RiskPolicy()),
        students=ListStudents(cohorts),
        detail=GetStudentDetail(cohorts),
        clear=ClearData(cohorts),
    )


def create_default_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or Settings.from_env()
    llm = (
        OpenAICompatibleSuggester(cfg.llm_base_url, cfg.llm_model, cfg.llm_api_key, cfg.feature_rounds)
        if cfg.llm_base_url and cfg.llm_model
        else None
    )
    model = build_model(cfg.training_csv, cfg.model_cache, ChainedSuggester(llm, CreditRatioSuggester()), force=cfg.retrain)
    return create_app(build_use_cases(model), frontend_dir=cfg.frontend_dir, max_upload_mb=cfg.max_upload_mb)
