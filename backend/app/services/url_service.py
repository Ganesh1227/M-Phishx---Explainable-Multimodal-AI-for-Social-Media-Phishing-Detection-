"""
Modality 3 — URL feature extraction (Section 10).

CRITICAL: this module treats the URL purely as a string. It NEVER makes a
network request, never resolves DNS, never follows redirects, never visits
the page. All features are computed via string parsing only.
"""
import re
import math
from urllib.parse import urlparse

SUSPICIOUS_KEYWORDS = [
    "login", "verify", "secure", "account", "update", "confirm", "signin",
    "banking", "password", "credential", "suspend", "unlock", "reset",
    "billing", "support", "webscr", "ebayisapi", "wp-admin", "paypal",
]

SUSPICIOUS_TLDS = {
    "zip", "xyz", "top", "club", "click", "gq", "cf", "tk", "ml", "ga",
    "work", "support", "loan", "date", "racing", "men", "party",
}

IP_HOST_RE = re.compile(r"^(\d{1,3}\.){3}\d{1,3}$")


def _shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq = {}
    for c in s:
        freq[c] = freq.get(c, 0) + 1
    entropy = 0.0
    length = len(s)
    for count in freq.values():
        p = count / length
        entropy -= p * math.log2(p)
    return entropy


def extract_url_features(raw_url: str) -> dict:
    url = raw_url.strip()
    # Normalize so urlparse behaves even without an explicit scheme.
    parse_target = url if "://" in url else "http://" + url

    # Real-world (especially malicious) URLs are frequently malformed —
    # stray brackets, bad encoding, etc. We only ever parse the string, so
    # a parse failure just means "hostname unknown", not an error.
    try:
        parsed = urlparse(parse_target)
        hostname = parsed.hostname or ""
        path = parsed.path or ""
        query = parsed.query or ""
        scheme = parsed.scheme
    except (ValueError, UnicodeError):
        hostname = ""
        path = url
        query = ""
        scheme = "https" if url.lower().startswith("https") else ""

    domain_parts = hostname.split(".") if hostname else []
    tld = domain_parts[-1].lower() if len(domain_parts) > 1 else ""
    subdomain_count = max(len(domain_parts) - 2, 0)

    features = {
        "url_length": len(url),
        "domain_length": len(hostname),
        "path_length": len(path),
        "num_dots": url.count("."),
        "num_hyphens": url.count("-"),
        "num_digits": sum(c.isdigit() for c in url),
        "num_subdomains": subdomain_count,
        "num_query_params": len(query.split("&")) if query else 0,
        "num_special_chars": len(re.findall(r"[^A-Za-z0-9./:\-_]", url)),
        "has_https": int(scheme == "https"),
        "is_ip_hostname": int(bool(IP_HOST_RE.match(hostname))),
        "has_at_symbol": int("@" in url),
        "has_percent_encoding": int("%" in url),
        "has_punycode": int("xn--" in hostname.lower()),
        "url_entropy": round(_shannon_entropy(url), 4),
        "has_double_slash_redirect": int("//" in path),
        "suspicious_keyword_count": sum(1 for kw in SUSPICIOUS_KEYWORDS if kw in url.lower()),
        "suspicious_tld": int(tld in SUSPICIOUS_TLDS),
    }
    return features


FEATURE_ORDER = [
    "url_length", "domain_length", "path_length", "num_dots", "num_hyphens",
    "num_digits", "num_subdomains", "num_query_params", "num_special_chars",
    "has_https", "is_ip_hostname", "has_at_symbol", "has_percent_encoding",
    "has_punycode", "url_entropy", "has_double_slash_redirect",
    "suspicious_keyword_count", "suspicious_tld",
]


def features_to_vector(features: dict):
    return [features[k] for k in FEATURE_ORDER]
