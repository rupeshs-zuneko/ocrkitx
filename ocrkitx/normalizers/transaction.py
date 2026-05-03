from __future__ import annotations

from typing import Any

from ocrkitx.validators.amount import normalize_amount
from ocrkitx.validators.date import normalize_date


def normalize_transactions(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any], list[str]]:
    normalized = []
    warnings = []
    pending_description = None

    for row in rows:
        if _is_footer_or_header(row):
            continue
        post_date = normalize_date(row.get("post_date"))
        value_date = normalize_date(row.get("value_date")) or post_date
        description = " ".join(str(row.get("description") or "").split())

        if not post_date and normalized and description:
            normalized[-1]["description"] = f"{normalized[-1]['description']} {description}".strip()
            continue
        if not post_date:
            pending_description = description
            warnings.append("bank_transaction_row_without_date")
            continue

        if pending_description:
            description = f"{pending_description} {description}".strip()
            pending_description = None

        debit = normalize_amount(row.get("debit"))
        credit = normalize_amount(row.get("credit"))
        balance = normalize_amount(row.get("balance"))
        balance_type = str(row.get("balance_type") or "").title()
        if balance_type not in {"Dr", "Cr"}:
            balance_type = None

        if debit is None and credit is None:
            warnings.append("bank_transaction_amount_missing")

        normalized.append(
            {
                "post_date": post_date,
                "value_date": value_date,
                "description": description,
                "cheque_number": row.get("cheque_number"),
                "debit": debit,
                "credit": credit,
                "balance": balance,
                "balance_type": balance_type,
                "confidence": row.get("confidence", 0.55),
            }
        )

    summary = {
        "total_debit": round(sum(row["debit"] or 0 for row in normalized), 2),
        "total_credit": round(sum(row["credit"] or 0 for row in normalized), 2),
        "transaction_count": len(normalized),
    }
    return normalized, summary, warnings


def _is_footer_or_header(row: dict[str, Any]) -> bool:
    haystack = " ".join(str(value or "") for value in row.values()).lower()
    return any(
        token in haystack
        for token in (
            "date description",
            "opening balance",
            "closing balance",
            "statement summary",
            "page total",
        )
    )
