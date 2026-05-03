from __future__ import annotations

import re


def normalize_party_name(value: str | None) -> str | None:
    if not value:
        return None
    cleaned = re.sub(r"^\s*(vendor|seller|buyer|customer|party)\s*[:#-]\s*", "", value, flags=re.IGNORECASE)
    return " ".join(cleaned.split())
