"""Unit tests: validation (Section 27)."""
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))
import pytest
from app.utils.validators import validate_message, validate_url, validate_profile, ValidationError


def test_validate_message_empty_raises():
    with pytest.raises(ValidationError):
        validate_message("")


def test_validate_message_none_raises():
    with pytest.raises(ValidationError):
        validate_message(None)


def test_validate_message_too_long_raises():
    with pytest.raises(ValidationError):
        validate_message("a" * 6000)


def test_validate_message_trims_whitespace():
    assert validate_message("  hello  ") == "hello"


def test_validate_url_empty_raises():
    with pytest.raises(ValidationError):
        validate_url("")


def test_validate_url_too_long_raises():
    with pytest.raises(ValidationError):
        validate_url("http://a.com/" + "x" * 3000)


def test_validate_url_ok():
    assert validate_url("http://example.com") == "http://example.com"


def test_validate_profile_negative_numeric_raises():
    with pytest.raises(ValidationError):
        validate_profile({"followers": -5, "following": 1, "posts": 1, "account_age_days": 1})


def test_validate_profile_invalid_numeric_raises():
    with pytest.raises(ValidationError):
        validate_profile({"followers": "not-a-number", "following": 1, "posts": 1, "account_age_days": 1})


def test_validate_profile_ok():
    payload = {"username": "valid_user1", "followers": 1, "following": 1, "posts": 1, "account_age_days": 1}
    assert validate_profile(payload) == payload
