"""Standalone smoke test for the predictive risk module — no DB, no Moodle, no Gemini.

Usage (from sage-ta/backend/):
    ./.venv/Scripts/python.exe scripts/test_risk_module.py --train
    ./.venv/Scripts/python.exe scripts/test_risk_module.py
    ./.venv/Scripts/python.exe scripts/test_risk_module.py --features-json path/to/features.json
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.services.risk.features import FEATURE_ORDER

# A student with a rough first semester: only 2 of 6 enrolled units approved, low grade.
SAMPLE_FEATURES = {
    "Previous qualification": 1,
    "Previous qualification (grade)": 130.0,
    "Admission grade": 120.0,
    "Curricular units 1st sem (credited)": 0,
    "Curricular units 1st sem (enrolled)": 6,
    "Curricular units 1st sem (evaluations)": 6,
    "Curricular units 1st sem (approved)": 2,
    "Curricular units 1st sem (grade)": 9.5,
    "Curricular units 1st sem (without evaluations)": 0,
}

# Reference numbers from penelitian/experiments/02_tree_ensembles/results/
# academic_running_dropout_grad/metrics.json (CatBoost row) — see train.py's docstring.
REFERENCE_METRICS = {"accuracy": 0.8844, "macro_f1": 0.8752, "roc_auc": 0.9385}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", action="store_true", help="Train and save the model, then exit.")
    parser.add_argument("--features-json", type=Path, default=None, help="Path to a JSON feature dict to predict on.")
    args = parser.parse_args()

    if args.train:
        from src.services.risk.train import train_and_save_model

        metrics = train_and_save_model()
        print("Trained model, metrics:")
        print(json.dumps(metrics, indent=2))
        print(f"\nReference (penelitian/experiments, same config): {REFERENCE_METRICS}")
        return

    from src.services.risk.model import RiskPredictor

    features = json.loads(args.features_json.read_text()) if args.features_json else SAMPLE_FEATURES
    missing = [c for c in FEATURE_ORDER if c not in features]
    if missing:
        raise SystemExit(f"features JSON is missing required columns: {missing}")

    predictor = RiskPredictor()
    prediction = predictor.predict(features)
    print(f"Input features: {json.dumps(features, indent=2)}")
    print(f"\nPrediction: {prediction}")


if __name__ == "__main__":
    main()
