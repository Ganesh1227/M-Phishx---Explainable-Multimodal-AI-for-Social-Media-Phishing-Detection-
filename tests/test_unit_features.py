"""Unit tests: feature extraction (Section 27)."""
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from app.services.profile_service import extract_profile_features, FEATURE_ORDER as PROFILE_FEATURES
from app.services.message_service import normalize_message, handle_urls, extract_auxiliary_features, preprocess
from app.services.url_service import extract_url_features, FEATURE_ORDER as URL_FEATURES
from app.utils.risk_score import probability_to_risk_score, classify_risk


def test_profile_feature_extraction_basic():
    payload = {"username": "abc123", "account_age_days": 10, "followers": 5, "following": 500, "posts": 0}
    feats = extract_profile_features(payload)
    assert set(feats.keys()) == set(PROFILE_FEATURES)
    assert feats["followers_following_ratio"] == round(5 / 500, 4)
    assert feats["username_digit_ratio"] == round(3 / 6, 4)


def test_profile_feature_extraction_zero_following():
    payload = {"followers": 10, "following": 0}
    feats = extract_profile_features(payload)
    # divide-by-zero must be guarded (max(following, 1))
    assert feats["followers_following_ratio"] == 10.0


def test_message_normalize_collapses_whitespace():
    assert normalize_message("hello   \n\n world  ") == "hello world"


def test_message_url_handling_strips_urls():
    info = handle_urls("Click http://bad.com/x now")
    assert info["url_count"] == 1
    assert "http://bad.com" not in info["text_no_urls"]


def test_message_auxiliary_features_detect_urgency():
    feats = extract_auxiliary_features("URGENT! verify your password immediately")
    assert feats["urgency_hits"] >= 1
    assert feats["credential_hits"] >= 1


def test_message_preprocess_pipeline():
    out = preprocess("  URGENT!! verify now  ")
    assert "text_for_vectorizer" in out
    assert out["urgency_hits"] >= 1


def test_url_feature_extraction_basic():
    feats = extract_url_features("https://example.com/path?a=1&b=2")
    assert set(feats.keys()) == set(URL_FEATURES)
    assert feats["has_https"] == 1
    assert feats["num_query_params"] == 2


def test_url_feature_ip_hostname_detected():
    feats = extract_url_features("http://192.168.0.1/login")
    assert feats["is_ip_hostname"] == 1


def test_url_feature_at_symbol_detected():
    feats = extract_url_features("http://192.168.0.1@evil.com/login")
    assert feats["has_at_symbol"] == 1


def test_url_feature_never_raises_on_malformed_input():
    # Must not raise even on garbage / malformed URL strings.
    extract_url_features("http://[not-a-valid-ipv6/x")
    extract_url_features("not a url at all !! ///")
    extract_url_features("")


def test_risk_score_mapping():
    assert probability_to_risk_score(0.0) == 0
    assert probability_to_risk_score(1.0) == 100
    assert probability_to_risk_score(0.5) == 50


def test_risk_classification_thresholds():
    assert classify_risk(0) == "LOW_RISK"
    assert classify_risk(30) == "LOW_RISK"
    assert classify_risk(31) == "MEDIUM_RISK"
    assert classify_risk(60) == "MEDIUM_RISK"
    assert classify_risk(61) == "HIGH_RISK"
    assert classify_risk(100) == "HIGH_RISK"
