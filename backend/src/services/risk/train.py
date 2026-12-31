"""Trains sage-ta's own copy of the dropout-risk model.

Reproduces the `academic_running_dropout_grad` framing from
`penelitian/experiments/_common/data.py` (case="running": no 2nd-semester
columns, i.e. features available while a term is still in progress;
academic_only=True: 9 academic-record columns, no demographics Moodle can't
supply; exclude_enrolled=True: still-enrolled rows dropped, so the target is a
clean Dropout-vs-Graduate binary call) — by reading the same processed CSVs
and re-deriving the filter here, not by importing penelitian/experiments code
at runtime. CatBoost is used because it's the best performer on this exact
config: accuracy 0.8844 / macro-F1 0.8752 / ROC-AUC 0.9385, see
`penelitian/experiments/02_tree_ensembles/results/academic_running_dropout_grad/metrics.json`.

This UCI-trained model is a cold-start/bootstrap prior, not a final model —
see claude/CLAUDE.md's "Relationship to sage-ta's AES pipeline" section and
the sage-ta integration section appended below it.
"""
import pathlib

import pandas as pd
from catboost import CatBoostClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score

from src.config.manager import settings
from src.config.settings.base import ROOT_DIR
from src.services.risk.features import FEATURE_ORDER

RANDOM_STATE = 42


def _load_split(data_dir: pathlib.Path, name: str) -> pd.DataFrame:
    df = pd.read_csv(data_dir / f"{name}.csv")
    df = df[df["Target"] != "Enrolled"].reset_index(drop=True)
    return df


def train_and_save_model(
    data_dir: pathlib.Path | None = None,
    model_out_path: pathlib.Path | None = None,
) -> dict:
    """Reads {data_dir}/{train,val,test}.csv, filters out Enrolled rows, trains
    a CatBoostClassifier on FEATURE_ORDER -> Target_binary, saves the model to
    model_out_path, and returns test-set metrics for comparison against the
    reference 0.8844/0.8752/0.9385 numbers documented above.
    """
    data_dir = data_dir or (ROOT_DIR / settings.RISK_TRAINING_DATA_DIR).resolve()
    model_out_path = model_out_path or (ROOT_DIR / settings.RISK_MODEL_PATH).resolve()
    model_out_path.parent.mkdir(parents=True, exist_ok=True)

    train = _load_split(data_dir, "train")
    test = _load_split(data_dir, "test")

    X_train, y_train = train[list(FEATURE_ORDER)], train["Target_binary"]
    X_test, y_test = test[list(FEATURE_ORDER)], test["Target_binary"]

    model = CatBoostClassifier(random_state=RANDOM_STATE, verbose=False)
    model.fit(X_train, y_train)
    model.save_model(str(model_out_path))

    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]

    return {
        "accuracy": accuracy_score(y_test, y_pred),
        "macro_f1": f1_score(y_test, y_pred, average="macro"),
        "roc_auc": roc_auc_score(y_test, y_proba),
        "model_path": str(model_out_path),
        "n_train": len(train),
        "n_test": len(test),
    }


if __name__ == "__main__":
    metrics = train_and_save_model()
    print(metrics)
