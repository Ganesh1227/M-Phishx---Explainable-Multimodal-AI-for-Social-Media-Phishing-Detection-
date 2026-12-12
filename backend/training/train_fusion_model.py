"""
Trains the late-fusion model (Section 11, 23).

DATA SOURCE: backend/data/synthetic_demo/fusion_synthetic.csv — SYNTHETIC
DEMONSTRATION DATA at the probability level (profile_probability,
message_probability, url_probability -> label). See that file's generator
script and app/models/fusion_model.py module docstring for the full
rationale on why this is synthetic rather than a fabricated real-data
join. Flagged is_demo=True throughout.
"""
import os
import sys
import json
import datetime
import numpy as np
import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score, roc_auc_score,
    confusion_matrix, roc_curve,
)

RANDOM_SEED = 42
IS_DEMO = True
DATASET_NAME = "synthetic_demo_fusion_v1 (SYNTHETIC — probability-level, see generator docstring)"
DATASET_PATH = os.path.join("backend", "data", "synthetic_demo", "fusion_synthetic.csv")
MODELS_DIR = os.path.join("backend", "models", "saved")

FEATURE_COLS = ["profile_probability", "message_probability", "url_probability"]


def main():
    if not os.path.exists(DATASET_PATH):
        print(f"[FAIL] Dataset not found at {DATASET_PATH}. Run generate_fusion_synthetic.py first.")
        sys.exit(1)

    df = pd.read_csv(DATASET_PATH)
    X = df[FEATURE_COLS].values
    y = df["label"].values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_SEED, stratify=y
    )

    model = LogisticRegression(max_iter=1000, class_weight="balanced", random_state=RANDOM_SEED)
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, list(model.classes_).index(1)]

    fpr, tpr, _ = roc_curve(y_test, y_proba)
    idx = np.linspace(0, len(fpr) - 1, min(25, len(fpr))).astype(int)

    metrics = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_proba)), 4),
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
        "class_distribution": {str(k): int(v) for k, v in zip(*np.unique(y, return_counts=True))},
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "coefficients": {c: float(w) for c, w in zip(FEATURE_COLS, model.coef_[0])},
        "roc_curve": {"fpr": [round(float(fpr[i]), 4) for i in idx], "tpr": [round(float(tpr[i]), 4) for i in idx]},
        "feature_importances": {c: round(float(w), 4) for c, w in zip(FEATURE_COLS, model.coef_[0])},
    }

    os.makedirs(MODELS_DIR, exist_ok=True)
    joblib.dump(model, os.path.join(MODELS_DIR, "fusion_model.joblib"))

    metadata = {
        "model_name": "fusion_model",
        "version": "1.0.0-demo",
        "trained_at": datetime.datetime.utcnow().isoformat(),
        "dataset_name": DATASET_NAME,
        "is_demo": IS_DEMO,
        "metrics": metrics,
        "algorithm": "LogisticRegression (late fusion)",
        "feature_order": FEATURE_COLS,
    }
    joblib.dump(metadata, os.path.join(MODELS_DIR, "fusion_model_meta.joblib"))
    with open(os.path.join(MODELS_DIR, "fusion_model_meta.json"), "w") as f:
        json.dump(metadata, f, indent=2)

    print("[PASS] fusion_model trained.")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
