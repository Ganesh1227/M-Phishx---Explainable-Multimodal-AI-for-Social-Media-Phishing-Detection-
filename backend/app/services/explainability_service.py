"""
Section 13 — Explainable AI.

Builds human-readable explanation records strictly from the actual model
outputs (feature_importances_ / coefficients) produced during this
request. Never fabricates or hand-writes an explanation that could
contradict the model.
"""

FRIENDLY_NAMES = {
    # profile
    "account_age_days": "Account age",
    "followers_following_ratio": "Follower/following ratio",
    "posts": "Post count",
    "profile_completeness": "Profile completeness",
    "bio_present": "Bio presence",
    "verified": "Verification status",
    "username_digit_ratio": "Digits in username",
    "followers": "Follower count",
    "following": "Following count",
    "username_length": "Username length",
    # url
    "url_length": "URL length",
    "domain_length": "Domain length",
    "num_dots": "Number of dots",
    "num_hyphens": "Number of hyphens",
    "num_digits": "Number of digits in URL",
    "num_subdomains": "Number of subdomains",
    "has_https": "HTTPS usage",
    "is_ip_hostname": "IP-address hostname",
    "has_at_symbol": "'@' symbol present",
    "has_punycode": "Punycode domain",
    "url_entropy": "URL entropy",
    "suspicious_keyword_count": "Suspicious keywords in URL",
    "suspicious_tld": "Suspicious top-level domain",
    "num_special_chars": "Special characters in URL",
    "has_percent_encoding": "Percent-encoding present",
    "has_double_slash_redirect": "Double-slash redirect pattern",
    "num_query_params": "Number of query parameters",
    "path_length": "Path length",
}


def build_explanations(modality: str, importance_or_terms: dict, top_n: int = 5) -> list:
    """importance_or_terms: dict of feature/term -> importance/coefficient.
    Returns a list of {feature, contribution, explanation_text} sorted by
    magnitude, using only what the model actually reported."""
    if not importance_or_terms:
        return []

    items = sorted(importance_or_terms.items(), key=lambda kv: abs(kv[1]), reverse=True)[:top_n]
    explanations = []
    for feature, contribution in items:
        display_name = FRIENDLY_NAMES.get(feature, feature)
        direction = "increased" if contribution > 0 else "decreased"
        explanations.append({
            "feature": feature,
            "contribution": round(float(contribution), 6),
            "explanation_text": f"{display_name} {direction} the model's phishing-risk estimate for this {modality}.",
        })
    return explanations
