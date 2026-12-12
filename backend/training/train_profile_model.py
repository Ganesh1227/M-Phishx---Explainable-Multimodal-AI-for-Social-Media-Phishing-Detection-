"""
Trains the User Profile classifier (Section 23).

DATA SOURCE: backend/data/synthetic_demo/profile_synthetic.csv
This is SYNTHETIC DEMONSTRATION DATA (see that file's generator script for
the full rationale). The resulting model is flagged is_demo=True in its
metadata and every API consumer surfaces that flag. It exists so the
end-to-end pipeline (feature extraction -> model -> fusion -> explainability
-> DB) is genuinely functional, not so its accuracy can be cited as a
research finding.

Swap-in path for real research data: replace the CSV loaded below with a
real labeled profile dataset (columns matching
app/services/profile_service.FEATURE_ORDER plus a "label" column, label=1
for phishing/inauthentic), then flip is_demo below to False.
"""
import os
import sys
import json
import datetime
import numpy as np
import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score, roc_auc_score,
    confusion_matrix, roc_curve,
)

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from app.services.profile_service import FEATURE_ORDER  # noqa: E402

RANDOM_SEED = 42
IS_DEMO = True
DATASET_NAME = "synthetic_demo_profile_v1 (SYNTHETIC — see generator docstring)"
DATASET_PATH = os.path.join("backend", "data", "synthetic_demo", "profile_synthetic.csv")
MODELS_DIR = os.path.join("backend", "models", "saved")


def main():
    if not os.path.exists(DATASET_PATH):
        print(f"[FAIL] Dataset not found at {DATASET_PATH}. Run generate_profile_synthetic.py first.")
        sys.exit(1)

    df = pd.read_csv(DATASET_PATH)
    missing_cols = [c for c in FEATURE_ORDER if c not in df.columns]
    if missing_cols:
        print(f"[FAIL] Dataset missing required columns: {missing_cols}")
        sys.exit(1)

    X = df[FEATURE_ORDER].values
    y = df["label"].values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_SEED, stratify=y
    )

    model = RandomForestClassifier(
        n_estimators=200, max_depth=10, random_state=RANDOM_SEED, class_weight="balanced"
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, list(model.classes_).index(1)]

    fpr, tpr, _ = roc_curve(y_test, y_proba)
    # Subsample the curve to at most 25 points for compact storage/display
    # while preserving shape (endpoints always kept).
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
        "roc_curve": {"fpr": [round(float(fpr[i]), 4) for i in idx], "tpr": [round(float(tpr[i]), 4) for i in idx]},
        "feature_importances": dict(sorted(
            {f: round(float(w), 4) for f, w in zip(FEATURE_ORDER, model.feature_importances_)}.items(),
            key=lambda kv: kv[1], reverse=True,
        )),
    }

    os.makedirs(MODELS_DIR, exist_ok=True)
    joblib.dump(model, os.path.join(MODELS_DIR, "profile_model.joblib"))

    metadata = {
        "model_name": "profile_model",
        "version": "1.0.0-demo",
        "trained_at": datetime.datetime.utcnow().isoformat(),
        "dataset_name": DATASET_NAME,
        "is_demo": IS_DEMO,
        "metrics": metrics,
        "feature_order": FEATURE_ORDER,
        "algorithm": "RandomForestClassifier",
    }
    joblib.dump(metadata, os.path.join(MODELS_DIR, "profile_model_meta.joblib"))

    with open(os.path.join(MODELS_DIR, "profile_model_meta.json"), "w") as f:
        json.dump(metadata, f, indent=2)

    print("[PASS] profile_model trained.")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
