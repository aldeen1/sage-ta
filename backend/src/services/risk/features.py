"""Feature schema for the dropout-risk model. This is the exact 9-column,
academic-only, mid-term ("running") feature set the trained CatBoost model
expects — see `train.py` and `penelitian/experiments/_common/data.py`'s
`academic_running_dropout_grad` RUN_CONFIG, which this mirrors without
importing it (sage-ta stays self-contained at runtime).
"""
import pandas as pd

FEATURE_ORDER: tuple[str, ...] = (
    "Previous qualification",
    "Previous qualification (grade)",
    "Admission grade",
    "Curricular units 1st sem (credited)",
    "Curricular units 1st sem (enrolled)",
    "Curricular units 1st sem (evaluations)",
    "Curricular units 1st sem (approved)",
    "Curricular units 1st sem (grade)",
    "Curricular units 1st sem (without evaluations)",
)


def features_to_row(features: dict) -> pd.DataFrame:
    """Turns a {column_name: value} mapping into the single-row DataFrame the
    model expects, in FEATURE_ORDER. Raises KeyError if any feature is missing —
    callers must resolve every feature (see services/moodle/feature_bridge.py for
    which ones need an explicit override) rather than silently defaulting.
    """
    return pd.DataFrame([[features[col] for col in FEATURE_ORDER]], columns=list(FEATURE_ORDER))
