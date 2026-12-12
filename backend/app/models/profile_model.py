"""
Loads and serves the trained profile RandomForest classifier.

Per Section 2 (research integrity): if the model file is not present, this
module returns an explicit "not trained" state rather than fabricating a
prediction. Models are loaded once at import (called from main.py startup)
and never retrained per-request (Section 22).
"""
import os
import joblib
from app.config import settings
from app.services.profile_service import FEATURE_ORDER

_model = None
_metadata = None
MODEL_PATH = os.path.join(settings.models_dir, "profile_model.joblib")
META_PATH = os.path.join(settings.models_dir, "profile_model_meta.joblib")


def load():
    global _model, _metadata
    if os.path.exists(MODEL_PATH):
        _model = joblib.load(MODEL_PATH)
        _metadata = joblib.load(META_PATH) if os.path.exists(META_PATH) else {}
    else:
        _model = None
        _metadata = {}
    return _model


def is_loaded() -> bool:
    return _model is not None


def get_metadata() -> dict:
    return _metadata or {}


def predict(features: dict):
    """Returns (probability_of_phishing, prediction_label, feature_importances)
    or (None, None, None) if model not trained."""
    if _model is None:
        return None, None, None

    vector = [[features[k] for k in FEATURE_ORDER]]
    proba = _model.predict_proba(vector)[0]
    classes = list(_model.classes_)
    phishing_idx = classes.index(1) if 1 in classes else classes.index(max(classes))
    phishing_proba = float(proba[phishing_idx])
    label = "phishing" if phishing_proba >= 0.5 else "legitimate"

    importances = {}
    if hasattr(_model, "feature_importances_"):
        importances = dict(zip(FEATURE_ORDER, [float(x) for x in _model.feature_importances_]))

    return phishing_proba, label, importances
