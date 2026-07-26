"""Loads the trained CatBoost dropout-risk model and predicts on a feature row.
See train.py for how the model is produced.
"""
import dataclasses
import pathlib

from catboost import CatBoostClassifier

from src.config.manager import settings
from src.config.settings.base import ROOT_DIR
from src.services.risk.features import features_to_row

# Tunable — not derived from any calibration study, just a reasonable 3-way split
# of predicted probability for advisor-facing triage.
RISK_TIER_THRESHOLDS = (0.33, 0.66)

MODEL_VERSION = "catboost_academic_running_dropout_grad_v1"


@dataclasses.dataclass
class RiskPrediction:
    predicted_label: str
    dropout_probability: float
    risk_tier: str
    model_version: str


def _risk_tier(dropout_probability: float) -> str:
    low, high = RISK_TIER_THRESHOLDS
    if dropout_probability < low:
        return "low"
    if dropout_probability < high:
        return "medium"
    return "high"


class RiskPredictor:
    def __init__(self, model_path: pathlib.Path | None = None):
        self.model_path = model_path or (ROOT_DIR / settings.RISK_MODEL_PATH).resolve()
        if not self.model_path.exists():
            raise FileNotFoundError(
                f"No trained risk model at {self.model_path}. Run "
                "`python scripts/test_risk_module.py --train` (or "
                "`services.risk.train.train_and_save_model()`) first."
            )
        self.model = CatBoostClassifier()
        self.model.load_model(str(self.model_path))

    def predict(self, features: dict) -> RiskPrediction:
        row = features_to_row(features)
        dropout_probability = float(self.model.predict_proba(row)[0, 1])
        predicted_label = "Dropout" if dropout_probability >= 0.5 else "Graduate"
        return RiskPrediction(
            predicted_label=predicted_label,
            dropout_probability=dropout_probability,
            risk_tier=_risk_tier(dropout_probability),
            model_version=MODEL_VERSION,
        )
