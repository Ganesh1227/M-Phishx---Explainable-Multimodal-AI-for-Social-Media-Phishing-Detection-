import os
import joblib
import numpy as np
from app.config import settings

_model = None
_vectorizer = None
_metadata = None

MODEL_PATH = os.path.join(settings.models_dir, "message_model.joblib")
VEC_PATH = os.path.join(settings.models_dir, "message_vectorizer.joblib")
META_PATH = os.path.join(settings.models_dir, "message_model_meta.joblib")


def load():
    global _model, _vectorizer, _metadata
    if os.path.exists(MODEL_PATH) and os.path.exists(VEC_PATH):
        _model = joblib.load(MODEL_PATH)
        _vectorizer = joblib.load(VEC_PATH)
        _metadata = joblib.load(META_PATH) if os.path.exists(META_PATH) else {}
    else:
        _model = None
        _vectorizer = None
        _metadata = {}
    return _model


def is_loaded() -> bool:
    return _model is not None and _vectorizer is not None


def get_metadata() -> dict:
    return _metadata or {}


def predict(text_for_vectorizer: str):
    """Returns (probability_of_phishing/spam, label, top_contributing_terms)
    or (None, None, None) if not trained."""
    if _model is None or _vectorizer is None:
        return None, None, None

    X = _vectorizer.transform([text_for_vectorizer])
    proba = _model.predict_proba(X)[0]
    classes = list(_model.classes_)
    phishing_idx = classes.index(1) if 1 in classes else classes.index(max(classes))
    phishing_proba = float(proba[phishing_idx])
    label = "phishing" if phishing_proba >= 0.5 else "legitimate"

    # Explainability via logistic-regression coefficients on the terms
    # actually present in this message (fallback per Section 13).
    top_terms = {}
    if hasattr(_model, "coef_"):
        coefs = _model.coef_[0]
        feature_names = np.array(_vectorizer.get_feature_names_out())
        nonzero_idx = X.nonzero()[1]
        if len(nonzero_idx) > 0:
            contributions = [(feature_names[i], float(coefs[i] * X[0, i])) for i in nonzero_idx]
            contributions.sort(key=lambda x: abs(x[1]), reverse=True)
            top_terms = dict(contributions[:8])

    return phishing_proba, label, top_terms
