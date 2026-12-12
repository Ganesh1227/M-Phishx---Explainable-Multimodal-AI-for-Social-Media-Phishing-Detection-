"""
Trains the URL classifier (Section 10, 23).

DATA SOURCE (REAL RESEARCH DATA):
"Using Machine Learning to Detect Malicious URLs" dataset, Faizan Ahmad
(faizann24), https://github.com/faizann24/Using-machine-learning-to-detect-malicious-URLs
(data/data.csv). ~420,000 raw URL strings labeled "good"/"bad", collected
from a mix of public malicious-URL sources and clean-URL lists (author's
write-up: fsecurify.com, kdnuggets.com/2016/10/machine-learning-detect-malicious-urls.html).
Local copy: backend/data/raw/url_dataset_raw.csv

DOCUMENTED LIMITATION: this dataset labels URLs as "malicious" broadly
(spam/malware/phishing mixed), not phishing-specifically. It is used as a
proxy for the URL modality because it is large, real, and lets the model
learn genuinely predictive lexical/structural URL patterns rather than
memorizing a small curated phishing list. Never fetched or executed — we
only ever parse the URL string (see app/services/url_service.py).

We NEVER visit these URLs. We only parse the string.

Because of dataset size (420k rows), we take a stratified random subsample
for computational tractability in this prototype environment — this is
documented, not silent, and the sample size is reported in the metrics.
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
from app.services.url_service import extract_url_features, FEATURE_ORDER  # noqa: E402

RANDOM_SEED = 42
IS_DEMO = False
SAMPLE_SIZE_PER_CLASS = 20000
DATASET_NAME = ("Malicious URLs dataset (faizann24/Using-machine-learning-to-detect-"
                 "malicious-URLs, ~420K raw URLs, good/bad labels) — general malicious-URL "
                 "proxy for URL-modality phishing signal, stratified subsample used, see "
                 "dataset_documentation.md")
RAW_PATH = os.path.join("backend", "data", "raw", "url_dataset_raw.csv")
PROCESSED_PATH = os.path.join("backend", "data", "processed", "url_dataset.csv")
MODELS_DIR = os.path.join("backend", "models", "saved")


def main():
    if not os.path.exists(RAW_PATH):
        print(f"[FAIL] Dataset not found at {RAW_PATH}.")
        sys.exit(1)

    df = pd.read_csv(RAW_PATH)
    df = df.dropna(subset=["url", "label"])
    df = df.drop_duplicates(subset=["url"])  # duplicate handling (Section 24)
    df = df[df["label"].isin(["good", "bad"])]
    df["label"] = df["label"].map({"good": 0, "bad": 1})

    # Stratified subsample for tractability, reproducible seed.
    bad_df = df[df["label"] == 1].sample(
        n=min(SAMPLE_SIZE_PER_CLASS, (df["label"] == 1).sum()), random_state=RANDOM_SEED
    )
    good_df = df[df["label"] == 0].sample(
        n=min(SAMPLE_SIZE_PER_CLASS, (df["label"] == 0).sum()), random_state=RANDOM_SEED
    )
    sample_df = pd.concat([bad_df, good_df], ignore_index=True).sample(frac=1, random_state=RANDOM_SEED)

    print(f"Extracting string-based features for {len(sample_df)} URLs (no network access) ...")
    feature_rows = [extract_url_features(u) for u in sample_df["url"].astype(str)]
    features_df = pd.DataFrame(feature_rows)
    features_df["label"] = sample_df["label"].values

    os.makedirs(os.path.dirname(PROCESSED_PATH), exist_ok=True)
    features_df.to_csv(PROCESSED_PATH, index=False)

    X = features_df[FEATURE_ORDER].values
    y = features_df["label"].values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_SEED, stratify=y
    )

    model = RandomForestClassifier(
        n_estimators=300, max_depth=16, random_state=RANDOM_SEED, class_weight="balanced", n_jobs=-1
    )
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
        "sampled_from_total_rows": int(len(df)),
        "roc_curve": {"fpr": [round(float(fpr[i]), 4) for i in idx], "tpr": [round(float(tpr[i]), 4) for i in idx]},
        "feature_importances": dict(sorted(
            {f: round(float(w), 4) for f, w in zip(FEATURE_ORDER, model.feature_importances_)}.items(),
            key=lambda kv: kv[1], reverse=True,
        )),
    }

    os.makedirs(MODELS_DIR, exist_ok=True)
    joblib.dump(model, os.path.join(MODELS_DIR, "url_model.joblib"))

    metadata = {
        "model_name": "url_model",
        "version": "1.0.0",
        "trained_at": datetime.datetime.utcnow().isoformat(),
        "dataset_name": DATASET_NAME,
        "is_demo": IS_DEMO,
        "metrics": metrics,
        "feature_order": FEATURE_ORDER,
        "algorithm": "RandomForestClassifier",
    }
    joblib.dump(metadata, os.path.join(MODELS_DIR, "url_model_meta.joblib"))
    with open(os.path.join(MODELS_DIR, "url_model_meta.json"), "w") as f:
        json.dump(metadata, f, indent=2)

    print("[PASS] url_model trained.")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
