"""
Late-fusion model (Section 11).

Takes [profile_probability, message_probability, url_probability] and
produces a fused phishing probability. Trained in
training/train_fusion_model.py on a JOINT dataset.

IMPORTANT — documented limitation (see docs/dataset_documentation.md):
No public dataset pairs profile + message + URL from the same real
social-media event, and per spec Section 4 we will not artificially stitch
unrelated records together and call it real research evidence. The fusion
model shipped here is therefore trained on a clearly-labeled SYNTHETIC
demonstration dataset (backend/data/synthetic_demo/fusion_synthetic.csv)
so the end-to-end pipeline is fully functional, but its outputs are always
flagged is_demo=True and must never be presented as validated research
metrics. Swap in a real joint dataset (see dataset_documentation.md) and
retrain to lift this flag.
"""
import os
import joblib
from app.config import settings

_model = None
_metadata = None
MODEL_PATH = os.path.join(settings.models_dir, "fusion_model.joblib")
META_PATH = os.path.join(settings.models_dir, "fusion_model_meta.joblib")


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


def predict(profile_proba, message_proba, url_proba):
    """Any missing modality is imputed with 0.5 (neutral) rather than
    silently dropped, and the caller is responsible for flagging which
    modalities were actually available."""
    if _model is None:
        return None, None

    p = 0.5 if profile_proba is None else profile_proba
    m = 0.5 if message_proba is None else message_proba
    u = 0.5 if url_proba is None else url_proba

    vector = [[p, m, u]]
    proba = _model.predict_proba(vector)[0]
    classes = list(_model.classes_)
    phishing_idx = classes.index(1) if 1 in classes else classes.index(max(classes))
    fused_proba = float(proba[phishing_idx])
    label = "phishing" if fused_proba >= 0.5 else "legitimate"
    return fused_proba, label
