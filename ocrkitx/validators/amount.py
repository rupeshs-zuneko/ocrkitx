from __future__ import annotations


def normalize_amount(value: str | int | float | None) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    cleaned = str(value).strip()
    if cleaned.count(".") > 1 and "," not in cleaned:
        head, tail = cleaned.rsplit(".", 1)
        if tail.isdigit() and len(tail) == 2:
            cleaned = head.replace(".", "") + "." + tail
        else:
            cleaned = cleaned.replace(".", "")
    if "," in cleaned and "." in cleaned:
        cleaned = cleaned.replace(",", "")
    elif "," in cleaned:
        parts = cleaned.split(",")
        if len(parts[-1]) in {1, 2} and all(part.isdigit() for part in parts):
            cleaned = "".join(parts[:-1]) + "." + parts[-1]
        else:
            cleaned = "".join(parts)
    try:
        return float(cleaned)
    except ValueError:
        return None


def is_valid_amount(value: object) -> bool:
    amount = normalize_amount(value)
    if amount is None:
        return False
    return amount >= 0
