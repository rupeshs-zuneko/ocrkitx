from __future__ import annotations

import re


PAN_PATTERN = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")


def is_valid_pan(value: object) -> bool:
    return bool(isinstance(value, str) and PAN_PATTERN.fullmatch(value.strip().upper()))
