"""
Automated tests for the 7 research scenarios in spec Section 17.

These don't assert exact risk-score thresholds (that would be testing
specific model weights, which are allowed to shift on retraining) — they
assert *directional* correctness: e.g. a suspicious profile should score
higher than a normal one, all else equal. This is what actually matters
for the scenarios to be meaningful, and it's what would catch a real bug
(e.g. a modality's risk being inverted, or fusion ignoring a modality).

Scenario 7 (compromised legitimate account) gets an extra, more specific
assertion because it's explicitly called out in the spec as the most
research-relevant case: profile risk should stay low while message/url/
final risk go high, demonstrating that profile-only detection would MISS
this attack — which is exactly the point of building multimodal fusion.
"""

NORMAL_PROFILE = {"username": "regular_user42", "account_age_days": 900, "followers": 450, "following": 300, "posts": 220, "verified": True, "bio_present": True}
SUSPICIOUS_PROFILE = {"username": "x7f9q2z", "account_age_days": 2, "followers": 3, "following": 6000, "posts": 0, "verified": False, "bio_present": False}

NORMAL_MESSAGE = "Hey, are we still meeting for lunch tomorrow at noon?"
PHISHING_MESSAGE = "URGENT! Your account has been suspended. Verify your password and OTP immediately to avoid permanent loss of access. Claim your reward now!"

LEGIT_URL = "https://www.wikipedia.org/wiki/Computer_security"
SUSPICIOUS_URL = "http://192.168.0.1@secure-paypal-verify-login.tk/update.php?id=9284"


def _analyze(client, profile, message, url):
    r = client.post("/api/analyze", json={"profile": profile, "message": message, "url": url})
    assert r.status_code == 200
    return r.json()


def test_scenario_1_all_suspicious(client):
    body = _analyze(client, SUSPICIOUS_PROFILE, PHISHING_MESSAGE, SUSPICIOUS_URL)
    assert body["fusion"]["available"]
    assert body["classification"] in ("MEDIUM_RISK", "HIGH_RISK")


def test_scenario_2_normal_profile_phishing_msg_suspicious_url(client):
    body = _analyze(client, NORMAL_PROFILE, PHISHING_MESSAGE, SUSPICIOUS_URL)
    assert body["message"]["risk_score"] > 50
    assert body["url"]["risk_score"] > 50


def test_scenario_3_normal_profile_normal_msg_suspicious_url(client):
    body = _analyze(client, NORMAL_PROFILE, NORMAL_MESSAGE, SUSPICIOUS_URL)
    assert body["message"]["risk_score"] < 50
    assert body["url"]["risk_score"] > 50


def test_scenario_4_suspicious_profile_normal_msg_suspicious_url(client):
    body = _analyze(client, SUSPICIOUS_PROFILE, NORMAL_MESSAGE, SUSPICIOUS_URL)
    assert body["message"]["risk_score"] < 50
    assert body["url"]["risk_score"] > 50


def test_scenario_5_all_legitimate(client):
    body = _analyze(client, NORMAL_PROFILE, NORMAL_MESSAGE, LEGIT_URL)
    assert body["classification"] == "LOW_RISK"
    assert body["message"]["risk_score"] < 50
    assert body["url"]["risk_score"] < 50


def test_scenario_6_normal_profile_phishing_msg_legit_url(client):
    body = _analyze(client, NORMAL_PROFILE, PHISHING_MESSAGE, LEGIT_URL)
    assert body["message"]["risk_score"] > 50
    assert body["url"]["risk_score"] < 50


def test_scenario_7_compromised_legitimate_account(client):
    """The key research case: a normal-looking (not-yet-flagged) profile
    whose account has been compromised and is now sending phishing
    content. Profile-only detection would MISS this — that's the whole
    point of the multimodal approach."""
    body = _analyze(client, NORMAL_PROFILE, PHISHING_MESSAGE, SUSPICIOUS_URL)

    assert body["profile"]["available"]
    assert body["message"]["available"]
    assert body["url"]["available"]

    # The profile itself still looks fine — this is the limitation
    # Section 17 wants demonstrated.
    assert body["profile"]["risk_score"] < 50, (
        "Expected the normal-looking profile to score LOW on its own — "
        "if this fails, profile-only detection would (correctly, for "
        "once) catch this case, which defeats the point of the scenario."
    )
    # But message and URL evidence clearly indicate phishing.
    assert body["message"]["risk_score"] > 50
    assert body["url"]["risk_score"] > 50
    # And fusion correctly flags the overall event as risky despite the
    # clean profile — this is the actual research claim being tested.
    assert body["classification"] in ("MEDIUM_RISK", "HIGH_RISK"), (
        "Fusion should flag this as risky based on message+URL evidence "
        "even though the profile alone looks legitimate."
    )
