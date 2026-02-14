"""Helper functions for Developer Copilot Tool."""

import re
from pathlib import Path


def get_template_path(name: str) -> Path:
    """Get path to a template file in templates/."""
    return Path(__file__).resolve().parent.parent / "templates" / name


def sanitize_header_key(key: str) -> str:
    """Sanitize HTTP header key - allow only safe characters."""
    if not key or not key.strip():
        return ""
    # Allow letters, digits, hyphen; strip leading/trailing whitespace
    sanitized = re.sub(r"[^\w\-]", "", key.strip())
    return sanitized


def sanitize_header_value(value: str) -> str:
    """Sanitize HTTP header value - remove newlines and control chars."""
    if not value:
        return ""
    return re.sub(r"[\r\n\x00-\x1f]", "", str(value).strip())
