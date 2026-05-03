from __future__ import annotations

import re


IFSC_PATTERN = re.compile(r"^[A-Z]{4}0[A-Z0-9]{6}$")


def is_valid_ifsc(value: object) -> bool:
    return bool(isinstance(value, str) and IFSC_PATTERN.fullmatch(value.strip().upper()))
