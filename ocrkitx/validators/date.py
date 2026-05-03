from __future__ import annotations

from datetime import datetime


DATE_FORMATS = (
    "%d/%m/%Y",
    "%d-%m-%Y",
    "%d/%m/%y",
    "%d-%m-%y",
    "%Y/%m/%d",
    "%Y-%m-%d",
    "%d %b %Y",
    "%d %B %Y",
    "%d %b %y",
    "%d %B %y",
)


def normalize_date(value: str | None) -> str | None:
    if not value:
        return None

    cleaned = " ".join(value.strip().split()).replace(".", "-")
    for date_format in DATE_FORMATS:
        try:
            return datetime.strptime(cleaned, date_format).date().isoformat()
        except ValueError:
            continue
    return cleaned


def is_valid_date(value: object) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False

    normalized = normalize_date(value)
    if not normalized:
        return False

    try:
        datetime.strptime(normalized, "%Y-%m-%d")
    except ValueError:
        return False
    return True
