"""Validation / edge-case tests against the live API (Section 27)."""


def test_empty_message_rejected(client):
    r = client.post("/api/analyze/message", json={"message": ""})
    assert r.status_code == 422


def test_invalid_url_missing_field_rejected(client):
    r = client.post("/api/analyze/url", json={})
    assert r.status_code == 422


def test_extremely_long_url_rejected(client):
    long_url = "http://a.com/" + "x" * 3000
    r = client.post("/api/analyze/url", json={"url": long_url})
    assert r.status_code == 422


def test_extremely_long_message_rejected(client):
    r = client.post("/api/analyze/message", json={"message": "a" * 10000})
    assert r.status_code == 422


def test_missing_profile_values_use_defaults(client):
    # Profile fields are optional with sane defaults, should not 422.
    r = client.post("/api/analyze/profile", json={"profile": {}})
    assert r.status_code == 200


def test_invalid_numeric_profile_value_rejected(client):
    r = client.post("/api/analyze/profile", json={"profile": {"followers": "not-a-number"}})
    assert r.status_code == 422


def test_malformed_request_body_rejected(client):
    r = client.post(
        "/api/analyze/message",
        data="not json at all",
        headers={"Content-Type": "application/json"},
    )
    assert r.status_code == 422


def test_negative_followers_rejected(client):
    r = client.post("/api/analyze/profile", json={"profile": {"followers": -10}})
    assert r.status_code == 422
