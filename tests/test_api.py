"""API tests (Section 27): /health, /analyze, unimodal endpoints, history, model status."""


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["models_loaded"]["profile"] is True
    assert body["models_loaded"]["message"] is True
    assert body["models_loaded"]["url"] is True
    assert body["models_loaded"]["fusion"] is True


def test_model_status(client):
    r = client.get("/api/model/status")
    assert r.status_code == 200
    body = r.json()
    for key in ["profile_model", "message_model", "url_model", "fusion_model"]:
        assert key in body
        assert body[key]["trained"] is True


def test_analyze_message_endpoint(client):
    r = client.post("/api/analyze/message", json={"message": "URGENT verify your password now"})
    assert r.status_code == 200
    body = r.json()
    assert body["available"] is True
    assert 0 <= body["risk_score"] <= 100
    assert body["classification"] in ("LOW_RISK", "MEDIUM_RISK", "HIGH_RISK")


def test_analyze_url_endpoint(client):
    r = client.post("/api/analyze/url", json={"url": "http://192.168.0.1@evil-login.tk/verify"})
    assert r.status_code == 200
    body = r.json()
    assert body["available"] is True
    assert "features" in body


def test_analyze_profile_endpoint(client):
    r = client.post("/api/analyze/profile", json={"profile": {"username": "a1", "followers": 2, "following": 900, "posts": 0}})
    assert r.status_code == 200
    body = r.json()
    assert body["available"] is True


def test_full_analyze_pipeline(client):
    payload = {
        "profile": {"username": "test_user", "account_age_days": 400, "followers": 300, "following": 200, "posts": 50, "verified": False, "bio_present": True},
        "message": "Hey, are we still meeting tomorrow?",
        "url": "https://www.example.com/about",
    }
    r = client.post("/api/analyze", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert "analysis_id" in body
    assert body["fusion"]["available"] is True
    assert set(["profile", "message", "url", "fusion", "explanations"]).issubset(body.keys())


def test_analysis_history_endpoint(client):
    r = client.get("/api/analysis/history?limit=10")
    assert r.status_code == 200
    body = r.json()
    assert "items" in body
    assert "total" in body


def test_get_analysis_by_id_after_creation(client):
    payload = {
        "profile": {"username": "x", "followers": 1, "following": 1, "posts": 1},
        "message": "hello there",
        "url": "https://example.org",
    }
    created = client.post("/api/analyze", json=payload).json()
    analysis_id = created["analysis_id"]
    r = client.get(f"/api/analysis/{analysis_id}")
    assert r.status_code == 200
    assert r.json()["id"] == analysis_id


def test_get_analysis_not_found(client):
    r = client.get("/api/analysis/999999")
    assert r.status_code == 404


def test_dashboard_summary(client):
    r = client.get("/api/dashboard/summary")
    assert r.status_code == 200
    body = r.json()
    assert "total_analyses" in body


def test_research_evaluate(client):
    r = client.get("/api/research/evaluate")
    assert r.status_code == 200
    body = r.json()
    assert body["available"] is True
    assert "experiments" in body
    # Integrity check: unimodal message/url experiments must be flagged real,
    # multimodal joint experiments must be flagged unavailable/synthetic —
    # never silently presented as validated real research results.
    assert body["experiments"]["B_message_only"]["status"] == "REAL_RESEARCH_DATA"
    assert body["experiments"]["C_url_only"]["status"] == "REAL_RESEARCH_DATA"
    assert body["experiments"]["D_profile_message"]["status"] == "UNAVAILABLE"
    assert body["experiments"]["G_profile_message_url"]["status"] == "SYNTHETIC_DEMO_ONLY"


def test_model_versions_registry(client):
    r = client.get("/api/model/versions")
    assert r.status_code == 200
    body = r.json()
    # This test's own conftest DB is fresh/empty, so the registry table
    # legitimately has no rows here — verify the honest "unavailable"
    # path rather than assuming data exists.
    if body["available"]:
        names = {v["model_name"] for v in body["versions"]}
        assert names.issubset({"profile_model", "message_model", "url_model", "fusion_model"})
    else:
        assert "message" in body
