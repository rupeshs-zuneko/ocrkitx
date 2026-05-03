from __future__ import annotations

import re


HSN_SAC_PATTERN = re.compile(r"^[0-9]{4,8}$")


def is_valid_hsn_sac(value: object) -> bool:
    return bool(value is None or (isinstance(value, str) and HSN_SAC_PATTERN.fullmatch(value.strip())))
