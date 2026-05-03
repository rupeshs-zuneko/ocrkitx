from __future__ import annotations

import re
from typing import Any

from ocrkitx.models import FieldResult
from ocrkitx.normalizers.transaction import normalize_transactions
from ocrkitx.validators.amount import normalize_amount
from ocrkitx.validators.date import normalize_date
from ocrkitx.validators.ifsc import is_valid_ifsc


class BankStatementExtractor:
    def __init__(self, source: str = "unknown") -> None:
        self.source = source

    def extract(self, text: str) -> dict[str, Any]:
        account = {
            "account_holder": self._field(self._first(text, [r"(?:account\s*holder|name)\s*[:#-]?\s*([A-Za-z .]+)"]), 0.7),
            "account_number": self._field(self._first(text, [r"(?:account\s*no|account\s*number|a/c\s*no)\s*[:#-]?\s*([Xx0-9 -]{6,})"]), 0.85),
            "bank_name": self._field(self._first(text, [r"((?:[A-Za-z]+\s+){0,4}Bank(?:\s+[A-Za-z]+){0,4})"]), 0.65),
            "branch_name": self._field(self._first(text, [r"(?:branch)\s*[:#-]?\s*([A-Za-z0-9 .,-]+)"]), 0.7),
            "ifsc_code": self._field(self._first(text, [r"(?:ifsc)\s*[:#-]?\s*([A-Z]{4}0[A-Z0-9]{6})", r"\b([A-Z]{4}0[A-Z0-9]{6})\b"]), 0.9, is_valid_ifsc, "Invalid IFSC"),
            "statement_from": self._date_field(self._first(text, [r"(?:from)\s*[:#-]?\s*([0-9]{1,2}[/-][0-9]{1,2}[/-][0-9]{2,4})"])),
            "statement_to": self._date_field(self._first(text, [r"(?:to)\s*[:#-]?\s*([0-9]{1,2}[/-][0-9]{1,2}[/-][0-9]{2,4})"])),
        }
        account = {key: value for key, value in account.items() if value.value is not None}
        transactions, summary, warnings = normalize_transactions(self._extract_transactions(text))
        return {
            "account": account,
            "transactions": transactions,
            "summary": summary,
            "warnings": warnings,
        }

    def _extract_transactions(self, text: str) -> list[dict[str, Any]]:
        transactions = []
        row_pattern = re.compile(
            r"(?P<post>\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\s+"
            r"(?:(?P<value>\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\s+)?"
            r"(?P<desc>.+?)\s+"
            r"(?P<amount>[0-9][0-9,]*(?:\.\d{1,2})?)\s+"
            r"(?P<balance>[0-9][0-9,]*(?:\.\d{1,2})?)\s*(?P<type>Dr|Cr)?$",
            re.IGNORECASE,
        )
        for line in text.splitlines():
            lowered = line.lower()
            if any(header in lowered for header in ("date description", "opening balance", "closing balance")):
                continue
            match = row_pattern.search(line.strip())
            if not match:
                continue
            amount = normalize_amount(match.group("amount"))
            description = match.group("desc").strip()
            is_debit = re.search(r"\b(dr|debit|withdrawal)\b", description, re.IGNORECASE)
            transactions.append(
                {
                    "post_date": normalize_date(match.group("post")),
                    "value_date": normalize_date(match.group("value")) if match.group("value") else normalize_date(match.group("post")),
                    "description": description,
                    "cheque_number": None,
                    "debit": amount if is_debit else None,
                    "credit": None if is_debit else amount,
                    "balance": normalize_amount(match.group("balance")),
                    "balance_type": (match.group("type") or "Cr").title(),
                    "confidence": 0.55,
                }
            )
        return transactions

    def _summary(self, transactions: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "total_debit": sum(row["debit"] or 0 for row in transactions),
            "total_credit": sum(row["credit"] or 0 for row in transactions),
            "transaction_count": len(transactions),
        }

    def _first(self, text: str, patterns: list[str]) -> str | None:
        for pattern in patterns:
            match = re.search(pattern, text or "", flags=re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return None

    def _date_field(self, value: str | None) -> FieldResult:
        return self._field(normalize_date(value) if value else None, 0.8)

    def _field(self, value, confidence: float, validator=None, error_message: str = "Invalid value") -> FieldResult:
        if value is None:
            return FieldResult(value=None, confidence=0.0, source=self.source, valid=False, error="Not found")
        valid = validator(value) if validator else True
        return FieldResult(value=value, confidence=confidence if valid else 0.35, source=self.source, valid=valid, error=None if valid else error_message)
