import re
from app.config import settings

USERNAME_RE = re.compile(r"^[A-Za-z0-9_.\-]{1,64}$")


class ValidationError(Exception):
    pass


def validate_message(text: str) -> str:
    if text is None:
        raise ValidationError("Message text is required.")
    text = text.strip()
    if len(text) == 0:
        raise ValidationError("Message text cannot be empty.")
    if len(text) > settings.max_message_length:
        raise ValidationError(
            f"Message text exceeds maximum length of {settings.max_message_length} characters."
        )
    return text


def validate_url(url: str) -> str:
    if url is None:
        raise ValidationError("URL is required.")
    url = url.strip()
    if len(url) == 0:
        raise ValidationError("URL cannot be empty.")
    if len(url) > settings.max_url_length:
        raise ValidationError(
            f"URL exceeds maximum length of {settings.max_url_length} characters."
        )
    # Basic sanity check only — we never fetch the URL, only parse the string.
    if " " in url and "%20" not in url:
        raise ValidationError("URL contains unescaped whitespace.")
    return url


def validate_profile(payload: dict) -> dict:
    errors = []
    username = payload.get("username", "")
    if username and not USERNAME_RE.match(username):
        errors.append("Username contains invalid characters.")

    numeric_fields = ["account_age_days", "followers", "following", "posts"]
    for f in numeric_fields:
        val = payload.get(f, 0)
        try:
            val = float(val)
            if val < 0:
                errors.append(f"{f} cannot be negative.")
        except (TypeError, ValueError):
            errors.append(f"{f} must be a valid number.")

    if errors:
        raise ValidationError(" ".join(errors))
    return payload
