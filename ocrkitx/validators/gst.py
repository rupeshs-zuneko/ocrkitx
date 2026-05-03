from __future__ import annotations

import re


GST_PATTERN = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")


def is_valid_gst(value: object) -> bool:
    return bool(isinstance(value, str) and GST_PATTERN.fullmatch(value.strip().upper()))
