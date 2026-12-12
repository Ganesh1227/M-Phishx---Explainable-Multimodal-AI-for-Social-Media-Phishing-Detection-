"""
Modality 1 — User Profile feature extraction (Section 8).

Extracts numeric/derived features from raw profile fields. Does NOT make
any deterministic phishing/legitimate decision here — that is the trained
model's job (see app/models/profile_model.py). This module only computes
features.
"""
import re
from datetime import datetime

USERNAME_DIGIT_RE = re.compile(r"\d")

FEATURE_ORDER = [
    "account_age_days",
    "followers",
    "following",
    "posts",
    "followers_following_ratio",
    "profile_completeness",
    "bio_present",
    "verified",
    "username_length",
    "username_digit_ratio",
]


def extract_profile_features(payload: dict) -> dict:
    """payload keys expected (all optional except reasonable defaults):
    username, account_age_days, followers, following, posts,
    verified (bool), bio_present (bool), profile_completeness (0-1 float,
    or derived from provided fields), profile_url (unused for features,
    stored only for display)
    """
    username = (payload.get("username") or "").strip()
    account_age_days = float(payload.get("account_age_days") or 0)
    followers = float(payload.get("followers") or 0)
    following = float(payload.get("following") or 0)
    posts = float(payload.get("posts") or 0)
    verified = bool(payload.get("verified", False))
    bio_present = bool(payload.get("bio_present", False))

    followers_following_ratio = followers / max(following, 1.0)

    # profile_completeness: if not explicitly given, derive a simple
    # completeness proxy from available signals (bio, posts, verified).
    if payload.get("profile_completeness") is not None:
        profile_completeness = float(payload["profile_completeness"])
    else:
        signals = [bio_present, posts > 0, verified, len(username) > 0]
        profile_completeness = sum(1 for s in signals if s) / len(signals)

    username_length = len(username)
    digit_count = len(USERNAME_DIGIT_RE.findall(username))
    username_digit_ratio = digit_count / max(username_length, 1)

    features = {
        "account_age_days": account_age_days,
        "followers": followers,
        "following": following,
        "posts": posts,
        "followers_following_ratio": round(followers_following_ratio, 4),
        "profile_completeness": round(profile_completeness, 4),
        "bio_present": int(bio_present),
        "verified": int(verified),
        "username_length": username_length,
        "username_digit_ratio": round(username_digit_ratio, 4),
    }
    return features


def features_to_vector(features: dict):
    return [features[k] for k in FEATURE_ORDER]
