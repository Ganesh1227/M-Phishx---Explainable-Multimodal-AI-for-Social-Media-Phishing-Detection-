"""
Modality 2 — Message Content preprocessing (Section 9).

Pipeline: Raw Message -> Validation -> Normalization -> URL handling ->
TF-IDF (in app/models/message_model.py) -> Classifier -> Prediction.

Keyword detection here is auxiliary/interpretable only — it is NEVER used
as the actual classifier (per spec). The real classifier is
TF-IDF + Logistic Regression, trained in training/train_message_model.py.
"""
import re

URL_RE = re.compile(r"(https?://\S+|www\.\S+|\b\S+\.(?:com|net|org|xyz|top|club|info|ru|cn)\b\S*)", re.IGNORECASE)

URGENCY_WORDS = ["urgent", "immediately", "now", "asap", "action required", "warning", "alert", "limited time", "expire", "expires", "expiring"]
CREDENTIAL_WORDS = ["password", "otp", "verify your account", "login", "log in", "sign in", "pin", "ssn", "social security", "credentials", "username"]
FINANCIAL_WORDS = ["free", "win", "won", "prize", "cash", "reward", "claim", "gift card", "refund", "bank", "invoice", "payment"]
VERIFICATION_WORDS = ["verify", "confirm your", "update your", "account suspended", "unusual activity", "reactivate", "unlock your account"]


def normalize_message(text: str) -> str:
    text = text.strip()
    text = re.sub(r"\s+", " ", text)
    return text


def handle_urls(text: str) -> dict:
    urls_found = URL_RE.findall(text)
    text_no_urls = URL_RE.sub(" URLTOKEN ", text)
    return {"url_count": len(urls_found), "text_no_urls": text_no_urls}


def extract_auxiliary_features(text: str) -> dict:
    """Interpretable auxiliary features — used for explainability display,
    NOT as the classifier itself."""
    lower = text.lower()
    exclaim_count = text.count("!")
    upper_ratio = (sum(1 for c in text if c.isupper()) / max(len(text), 1))

    def count_hits(words):
        return sum(1 for w in words if w in lower)

    return {
        "urgency_hits": count_hits(URGENCY_WORDS),
        "credential_hits": count_hits(CREDENTIAL_WORDS),
        "financial_hits": count_hits(FINANCIAL_WORDS),
        "verification_hits": count_hits(VERIFICATION_WORDS),
        "exclamation_count": exclaim_count,
        "uppercase_ratio": round(upper_ratio, 4),
        "length": len(text),
    }


def preprocess(text: str) -> dict:
    normalized = normalize_message(text)
    url_info = handle_urls(normalized)
    aux = extract_auxiliary_features(normalized)
    return {
        "normalized_text": normalized,
        "text_for_vectorizer": url_info["text_no_urls"],
        "url_count": url_info["url_count"],
        **aux,
    }
