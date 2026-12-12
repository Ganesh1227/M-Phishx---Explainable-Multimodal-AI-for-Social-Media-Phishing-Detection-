"""
Trains the Message Content classifier (Section 9, 23).

DATA SOURCE (REAL RESEARCH DATA):
SMS Spam Collection v.1 — Almeida, T.A., Gomez Hidalgo, J.M., Yamakami, A.
"Contributions to the Study of SMS Spam Filtering: New Collection and
Results." ACM DOCENG'11. Donated to the UCI Machine Learning Repository,
6/21/2012. 5,574 English SMS messages labeled ham/spam.
Mirror used: https://raw.githubusercontent.com/mohitgupta-1O1/Kaggle-SMS-Spam-Collection-Dataset-/master/spam.csv
Local copy: backend/data/raw/sms_spam_raw.csv

DOCUMENTED LIMITATION: this is a general SMS spam corpus, not a
phishing-specific corpus. It is used as a proxy for "message content"
phishing/social-engineering signals (urgency, credential/financial
requests) because a substantial share of "spam" in this corpus is
scam/phishing-style content, but not every "spam" message is a phishing
attempt and not every phishing message resembles SMS spam. See
docs/dataset_documentation.md for full discussion. Because this is a real,
verifiably-sourced labeled dataset, metrics from this model ARE reported
as real evaluation results (is_demo=False) — labeled here as "message
modality (spam-corpus proxy)" throughout the app, never as pure
'phishing' ground truth.
"""
import os
import sys
import json
import datetime
import numpy as np
import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score, roc_auc_score,
    confusion_matrix, roc_curve,
)

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from app.services.message_service import normalize_message, handle_urls  # noqa: E402

RANDOM_SEED = 42
IS_DEMO = False
DATASET_NAME = ("SMS Spam Collection v.1 (Almeida/Gomez Hidalgo/Yamakami, UCI ML "
                 "Repository, donated 2012) — spam/ham proxy for message-modality "
                 "phishing signal, see dataset_documentation.md")
RAW_PATH = os.path.join("backend", "data", "raw", "sms_spam_raw.csv")
PROCESSED_PATH = os.path.join("backend", "data", "processed", "message_dataset.csv")
MODELS_DIR = os.path.join("backend", "models", "saved")


def load_and_clean():
    df = pd.read_csv(RAW_PATH, encoding="latin-1")
    df = df[[df.columns[0], df.columns[1]]]
    df.columns = ["label_raw", "text"]
    df = df.dropna(subset=["text"])
    df = df.drop_duplicates(subset=["text"])  # duplicate handling (Section 24)
    df["label"] = df["label_raw"].map({"ham": 0, "spam": 1})
    df = df.dropna(subset=["label"])
    df["label"] = df["label"].astype(int)

    def preprocess_text(t):
        t = normalize_message(str(t))
        t = handle_urls(t)["text_no_urls"]
        return t

    df["text_processed"] = df["text"].apply(preprocess_text)
    return df[["text", "text_processed", "label"]]


def main():
    if not os.path.exists(RAW_PATH):
        print(f"[FAIL] Dataset not found at {RAW_PATH}.")
        sys.exit(1)

    df = load_and_clean()
    os.makedirs(os.path.dirname(PROCESSED_PATH), exist_ok=True)
    df.to_csv(PROCESSED_PATH, index=False)

    X_train_text, X_test_text, y_train, y_test = train_test_split(
        df["text_processed"], df["label"], test_size=0.2,
        random_state=RANDOM_SEED, stratify=df["label"],
    )

    # Vectorizer fit ONLY on training data (Section 24 — no leakage)
    vectorizer = TfidfVectorizer(max_features=5000, ngram_range=(1, 2), min_df=2)
    X_train = vectorizer.fit_transform(X_train_text)
    X_test = vectorizer.transform(X_test_text)

    model = LogisticRegression(max_iter=1000, class_weight="balanced", random_state=RANDOM_SEED)
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, list(model.classes_).index(1)]

    fpr, tpr, _ = roc_curve(y_test, y_proba)
    idx = np.linspace(0, len(fpr) - 1, min(25, len(fpr))).astype(int)

    # Model-level (global) top terms by |coefficient| — distinct from the
    # per-prediction term contributions computed live in
    # app/models/message_model.py (coefficient * TF-IDF weight for terms
    # actually present in one message). This is "what the model leans on
    # overall," useful for the Research page.
    feature_names = np.array(vectorizer.get_feature_names_out())
    coefs = model.coef_[0]
    top_idx = np.argsort(np.abs(coefs))[::-1][:15]
    top_terms = dict(sorted(
        {feature_names[i]: round(float(coefs[i]), 4) for i in top_idx}.items(),
        key=lambda kv: abs(kv[1]), reverse=True,
    ))

    metrics = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_proba)), 4),
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
        "class_distribution": {str(k): int(v) for k, v in zip(*np.unique(df["label"], return_counts=True))},
        "train_size": int(X_train.shape[0]),
        "test_size": int(X_test.shape[0]),
        "roc_curve": {"fpr": [round(float(fpr[i]), 4) for i in idx], "tpr": [round(float(tpr[i]), 4) for i in idx]},
        "feature_importances": top_terms,
    }

    os.makedirs(MODELS_DIR, exist_ok=True)
    joblib.dump(model, os.path.join(MODELS_DIR, "message_model.joblib"))
    joblib.dump(vectorizer, os.path.join(MODELS_DIR, "message_vectorizer.joblib"))

    metadata = {
        "model_name": "message_model",
        "version": "1.0.0",
        "trained_at": datetime.datetime.utcnow().isoformat(),
        "dataset_name": DATASET_NAME,
        "is_demo": IS_DEMO,
        "metrics": metrics,
        "algorithm": "TF-IDF + LogisticRegression",
    }
    joblib.dump(metadata, os.path.join(MODELS_DIR, "message_model_meta.joblib"))
    with open(os.path.join(MODELS_DIR, "message_model_meta.json"), "w") as f:
        json.dump(metadata, f, indent=2)

    print("[PASS] message_model trained.")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
