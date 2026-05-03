from __future__ import annotations

import re
from typing import Callable

from ocrkitx.models import FieldResult
from ocrkitx.validators.amount import is_valid_amount, normalize_amount
from ocrkitx.validators.date import is_valid_date, normalize_date
from ocrkitx.validators.gst import is_valid_gst
from ocrkitx.validators.hsn import is_valid_hsn_sac


class InvoiceExtractor:
    """Extracts v0.1 invoice fields with regex and simple heuristics."""

    FIELD_NAMES = (
        "invoice_number",
        "invoice_date",
        "vendor_name",
        "amount",
        "gst_number",
        "vehicle_number",
    )

    def __init__(self, source: str = "tesseract") -> None:
        self.source = source

    def extract(self, text: str) -> dict[str, FieldResult]:
        text = text or ""
        fields = {
            "invoice_number": self._extract_invoice_number(text),
            "invoice_date": self._extract_date(text),
            "seller_name": self._extract_vendor_name(text),
            "buyer_name": self._extract_buyer_name(text),
            "total_amount": self._extract_amount(text),
            "subtotal": self._extract_subtotal(text),
            "tax_amount": self._extract_tax_amount(text),
            "seller_gstin": self._extract_gst(text),
            "buyer_gstin": self._extract_buyer_gst(text),
            "vehicle_number": self._extract_vehicle_number(text),
            "po_number": self._extract_po_number(text),
            "eway_bill_number": self._extract_eway_bill_number(text),
            "irn": self._extract_irn(text),
            "ack_number": self._extract_ack_number(text),
            "currency": self._extract_currency(text),
        }
        fields["vendor_name"] = fields["seller_name"]
        fields["amount"] = fields["total_amount"]
        fields["gst_number"] = fields["seller_gstin"]
        return {name: result for name, result in fields.items() if result.value is not None}

    def extract_items(self, text: str) -> list[dict]:
        items = []
        item_pattern = re.compile(
            r"(?P<description>[A-Za-z][A-Za-z0-9 /().,-]{3,}?)\s+"
            r"(?:(?P<hsn>\d{4,8})\s+)?"
            r"(?P<quantity>\d+(?:\.\d+)?)\s+"
            r"(?P<unit>PCS|NOS|KG|MT|LTR|MTR|EA|UNIT|UNITS)\s+"
            r"(?:(?P<rate>\d[\d,]*(?:\.\d{1,2})?)\s+)?"
            r"(?P<amount>\d[\d,]*(?:\.\d{1,2})?)",
            re.IGNORECASE,
        )
        for line in (text or "").splitlines():
            lowered = line.lower()
            if any(token in lowered for token in ("invoice amount", "total amount", "gross weight", "net weight")):
                continue
            match = item_pattern.search(line.strip())
            if not match:
                continue
            hsn = match.group("hsn")
            items.append(
                {
                    "description": match.group("description").strip(),
                    "hsn_sac": hsn,
                    "quantity": normalize_amount(match.group("quantity")),
                    "unit": match.group("unit").upper(),
                    "rate": normalize_amount(match.group("rate")),
                    "amount": normalize_amount(match.group("amount")),
                    "confidence": 0.55,
                    "valid": is_valid_hsn_sac(hsn),
                }
            )
        return items

    def _extract_invoice_number(self, text: str) -> FieldResult:
        patterns = [
            r"\b(?:invoice|invaice|inv)\s*(?:no|number|ma|na|#)\s*[:;#-]?\s*([A-Z0-9][A-Z0-9/-]{4,})\b",
            r"\b(?:ref\s*no\.?|reference\s*no\.?)\s*[:;#-]?\s*([A-Z0-9][A-Z0-9/-]{4,})\b",
            r"\b([A-Z]{1,4}[0-9]{6,})\s+(?:date|invoice\s*no\.?)\b",
            r"\binv\s*[:#-]\s*([A-Z0-9][A-Z0-9/-]{4,})\b",
            r"\bbill\s*(?:no|number)?\s*[:#-]?\s*([A-Z0-9][A-Z0-9/-]{2,})\b",
        ]
        value = self._first_match(text, patterns)
        return self._field(value, 0.82, self._valid_invoice_number, "Invalid invoice number", raw_value=value)

    def _extract_date(self, text: str) -> FieldResult:
        patterns = [
            r"\b(?:invoice\s*date|invaice\s*date|document\s*date|doc\s*date|date|dated|bate)\s*[:#-]?\s*([0-9]{1,2}[./-][0-9]{1,2}[./-][0-9]{2,4})\b",
            r"\b(?:invoice\s*date|invaice\s*date|document\s*date|doc\s*date|date|dated|bate)\s*[:#-]?\s*([0-9]{4}[./-][0-9]{1,2}[./-][0-9]{1,2})\b",
            r"\b(?:invoice\s*date|invaice\s*date|document\s*date|doc\s*date|date|dated|bate)\s*[:#-]?\s*([0-9]{1,2}\s+[A-Za-z]{3,9}\s+[0-9]{2,4})\b",
            r"\b([0-9]{1,2}[./-][0-9]{1,2}[./-][0-9]{2,4})\b",
            r"\b([0-9]{4}[./-][0-9]{1,2}[./-][0-9]{1,2})\b",
        ]
        value = self._first_match(text, patterns)
        normalized = normalize_date(value) if value else None
        return self._field(normalized, 0.78, is_valid_date, "Invalid invoice date", raw_value=value)

    def _extract_vendor_name(self, text: str) -> FieldResult:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        ignored = re.compile(
            r"\b(invoice|tax invoice|bill|date|amount|total|gst|hsn|qty|rate)\b",
            re.IGNORECASE,
        )
        for line in lines[:8]:
            if ignored.search(line):
                continue
            if len(line) >= 3 and re.search(r"[A-Za-z]", line):
                value = re.sub(r"^\s*(vendor|supplier|seller)\s*[:#-]\s*", "", line, flags=re.IGNORECASE)
                return FieldResult(
                    value=value,
                    confidence=0.6,
                    source=self.source,
                    raw_value=line,
                    normalized_value=value,
                    evidence=[self._evidence(line, 0.6)],
                )
        return self._missing()

    def _extract_buyer_name(self, text: str) -> FieldResult:
        value = self._extract_name_after_label(
            text,
            labels=("invoice to", "bill to", "ship to", "buyer", "customer"),
            stop_labels=("address of delivery", "gstin", "pan", "state", "po ", "do no"),
        )
        return self._field(value, 0.6, lambda item: isinstance(item, str) and len(item) >= 3, "Invalid buyer name", raw_value=value)

    def _extract_amount(self, text: str) -> FieldResult:
        patterns = [
            r"\b(?:balance\s*due|grand\s*total|total\s*amount|amount\s*payable|invoice\s*total|total\s*rs\.?)\s*[:;#-]?\s*(?:rs\.?|inr|₹)?\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)",
            r"\b(?:total)\s+(?:rs\.?|inr|₹)\s*\.?\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)",
            r"\b(?:total\s*value\s*in\s*in[a-z]?|total\s*amount|grand\s*total)[\s\S]{0,80}?\b(?:value\s*)?\(?inr\)?\s*[:;#-]?\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)",
            r"\b(?:value)\s*\(?inr\)?\s*(?:\r?\n|\s)+([0-9][0-9,]*(?:\.[0-9]{1,2})?)",
            r"\b([0-9][0-9,]*(?:\.[0-9]{1,2})?)\s*(?:\r?\n|\s)+total\s*value\s*in\s*inr\b",
            r"\b([0-9][0-9,]*(?:\.[0-9]{1,2})?)\s*(?:\r?\n|\s)+(?:value)\s*\(?inr\)?\b",
            r"\b(?:value)\s*\(?inr\)?\s*[:;#-]?\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)",
            r"\b(?:invoice\s*amount|net\s*amount)\s*[:;#-]?\s*(?:rs\.?|inr|₹)?\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)",
            r"\b(?:total)\s*[:;#-]?\s*(?:rs\.?|inr|₹)?\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)",
        ]
        value = self._first_match(text, patterns)
        normalized = normalize_amount(value) if value else None
        return self._field(normalized, 0.8, is_valid_amount, "Invalid amount", raw_value=value)

    def _extract_subtotal(self, text: str) -> FieldResult:
        value = self._first_match(
            text,
            [r"\b(?:subtotal|sub\s*total|taxable\s*value|basic\s*amount)\s*[:;#-]?\s*(?:rs\.?|inr|₹)?\s*([0-9][0-9,.]*)"],
        )
        return self._field(normalize_amount(value) if value else None, 0.72, is_valid_amount, "Invalid subtotal", raw_value=value)

    def _extract_tax_amount(self, text: str) -> FieldResult:
        split_tax = self._extract_split_tax_amount(text)
        if split_tax is not None:
            value, raw_value = split_tax
            return self._field(value, 0.72, is_valid_amount, "Invalid tax amount", raw_value=raw_value)

        igst_tax = re.search(
            r"\bigst\s*\d{0,2}\s*\(?\s*\d{1,2}(?:\.\d+)?%\s*\)?\s*([0-9][0-9,.]*)",
            text,
            flags=re.IGNORECASE,
        )
        if igst_tax:
            value = normalize_amount(igst_tax.group(1))
            if value is not None:
                return self._field(value, 0.72, is_valid_amount, "Invalid tax amount", raw_value=igst_tax.group(1))

        paired_tax = re.search(
            r"\bcgst\b[^\d]{0,20}([0-9][0-9,.]*)[\s\S]{0,80}?\bsgst\b[^\d]{0,20}([0-9][0-9,.]*)",
            text,
            flags=re.IGNORECASE,
        )
        if paired_tax:
            first = normalize_amount(paired_tax.group(1))
            second = normalize_amount(paired_tax.group(2))
            if first is not None and second is not None:
                raw_value = f"{paired_tax.group(1)} + {paired_tax.group(2)}"
                return self._field(round(first + second, 2), 0.72, is_valid_amount, "Invalid tax amount", raw_value=raw_value)

        value = self._first_match(
            text,
            [
                r"\b(?:total\s*tax|tax\s*amount|gst\s*\([^)]+\)|igst|cgst\s*\+?\s*sgst)\s*[:;#-]?\s*(?:rs\.?|inr|₹)?\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)",
            ],
        )
        return self._field(normalize_amount(value) if value else None, 0.72, is_valid_amount, "Invalid tax amount", raw_value=value)

    def _extract_split_tax_amount(self, text: str) -> tuple[float, str] | None:
        lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
        amounts_by_tax: dict[str, float] = {}
        raw_by_tax: dict[str, str] = {}
        labels_seen: set[str] = set()
        for index, line in enumerate(lines):
            label_match = re.match(r"^\s*(igst|cgst|sgst)\b(?:\s*\d{0,2}(?:\.\d+)?%?)?\s*[:;#-]?", line, flags=re.IGNORECASE)
            if not label_match:
                continue
            tax_label = label_match.group(1).lower()
            labels_seen.add(tax_label)
            window_lines = [line]
            for next_line in lines[index + 1 : index + 5]:
                if re.match(r"^\s*(igst|cgst|sgst)\b", next_line, flags=re.IGNORECASE):
                    break
                window_lines.append(next_line)
            window = " ".join(window_lines)
            amount = self._last_amount_in_tax_window(window)
            if amount is None:
                continue
            raw_amount, normalized = amount
            amounts_by_tax[tax_label] = normalized
            raw_by_tax[tax_label] = raw_amount

        if "igst" in amounts_by_tax:
            return amounts_by_tax["igst"], raw_by_tax["igst"]
        if "cgst" in amounts_by_tax and "sgst" in amounts_by_tax:
            raw_value = f"{raw_by_tax['cgst']} + {raw_by_tax['sgst']}"
            return round(amounts_by_tax["cgst"] + amounts_by_tax["sgst"], 2), raw_value
        if {"cgst", "sgst"} <= labels_seen:
            one_side = amounts_by_tax.get("cgst") or amounts_by_tax.get("sgst")
            raw_side = raw_by_tax.get("cgst") or raw_by_tax.get("sgst")
            if one_side is not None and raw_side:
                return round(one_side * 2, 2), f"{raw_side} x 2"
        return None

    def _last_amount_in_tax_window(self, text: str) -> tuple[str, float] | None:
        pattern = re.compile(r"\b[0-9]{1,3}(?:,[0-9]{2,3})+(?:\.[0-9]{1,2})?|\b[0-9]{3,}(?:\.[0-9]{1,2})?")
        valid_amounts = []
        for match in pattern.finditer(text):
            candidate = match.group(0)
            before = text[match.start() - 1] if match.start() > 0 else ""
            after = text[match.end()] if match.end() < len(text) else ""
            if after == "%" or (before == "." and after == "%"):
                continue
            if re.fullmatch(r"\d{1,2}(?:\.\d+)?", candidate):
                continue
            normalized = normalize_amount(candidate)
            if normalized is not None:
                valid_amounts.append((candidate, normalized))
        return valid_amounts[-1] if valid_amounts else None

    def _extract_gst(self, text: str) -> FieldResult:
        value = self._first_match(
            text,
            [
                r"\b(?:gstin|gst\s*no|gst\s*number)\s*[:#-]?\s*([0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z])\b",
                r"\b([0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z])\b",
            ],
        )
        return self._field(value.upper() if value else None, 0.9, is_valid_gst, "Invalid GST number", raw_value=value)

    def _extract_buyer_gst(self, text: str) -> FieldResult:
        value = self._first_match(
            text,
            [
                r"\b(?:buyer|customer|recipient)\s*gst(?:in| no| number)?\s*[:#-]?\s*([0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z])\b",
            ],
        )
        return self._field(value.upper() if value else None, 0.82, is_valid_gst, "Invalid buyer GST number", raw_value=value)

    def _extract_po_number(self, text: str) -> FieldResult:
        value = self._first_match(
            text,
            [r"\b(?:po\s*number|po\s*no|purchase\s*order)\s*[:#-]?\s*([A-Z0-9][A-Z0-9/-]{2,})\b"],
        )
        return self._field(value, 0.75, lambda item: isinstance(item, str) and len(item) >= 3, "Invalid PO number", raw_value=value)

    def _extract_eway_bill_number(self, text: str) -> FieldResult:
        value = self._first_match(
            text,
            [r"\b(?:e[-\s]?way\s*bill\s*(?:no|number)?)\s*[:#-]?\s*([A-Z0-9-]{6,})\b"],
        )
        return self._field(value, 0.75, lambda item: isinstance(item, str) and len(item) >= 6, "Invalid e-way bill number", raw_value=value)

    def _extract_irn(self, text: str) -> FieldResult:
        value = self._first_match(text, [r"\b(?:irn)\s*[:#-]?\s*([A-Z0-9]{12,})\b"])
        return self._field(value, 0.72, lambda item: isinstance(item, str) and len(item) >= 12, "Invalid IRN", raw_value=value)

    def _extract_ack_number(self, text: str) -> FieldResult:
        value = self._first_match(text, [r"\b(?:ack\s*no|ack\s*number|acknowledgement\s*number)\s*[:#-]?\s*([0-9]{6,})\b"])
        return self._field(value, 0.72, lambda item: isinstance(item, str) and len(item) >= 6, "Invalid ack number", raw_value=value)

    def _extract_currency(self, text: str) -> FieldResult:
        value = self._first_match(
            text,
            [
                r"\b(?:currency)\s*[:#-]?\s*([A-Z]{3})\b",
                r"\b(?:total|amount|value|tax|invoice\s*amount)\b[^\n]{0,30}\b(INR)\b",
                r"\b(INR)\s+[0-9][0-9,]*(?:\.[0-9]{1,2})?\b",
            ],
        )
        return self._field(value.upper() if value else None, 0.7, lambda item: isinstance(item, str) and len(item) == 3, "Invalid currency", raw_value=value)

    def _extract_vehicle_number(self, text: str) -> FieldResult:
        value = self._first_match(
            text,
            [
                r"\b(?:vehicle|veh|truck|lorry)\s*(?:no|number)?\s*[:#-]?\s*([A-Z]{2}[ -]?[0-9]{1,2}[ -]?[A-Z]{1,3}[ -]?[0-9]{3,4})\b",
                r"\b([A-Z]{2}[ -]?[0-9]{1,2}[ -]?[A-Z]{1,3}[ -]?[0-9]{3,4})\b",
            ],
        )
        normalized = re.sub(r"\s+", "", value.upper()) if value else None
        return self._field(normalized, 0.68, self._valid_vehicle_number, "Invalid vehicle number", raw_value=value)

    def _first_match(self, text: str, patterns: list[str]) -> str | None:
        for pattern in patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return None

    def _extract_name_after_label(
        self,
        text: str,
        labels: tuple[str, ...],
        stop_labels: tuple[str, ...],
    ) -> str | None:
        lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
        label_pattern = re.compile(
            rf"^(?:{'|'.join(re.escape(label) for label in labels)})\b\s*(?:[:#-]|\([^)]*\))?\s*(.*)$",
            re.IGNORECASE,
        )
        stop_pattern = re.compile(rf"^(?:{'|'.join(re.escape(label) for label in stop_labels)})\b", re.IGNORECASE)

        for index, line in enumerate(lines):
            match = label_pattern.match(line)
            if not match:
                continue
            inline_value = self._clean_party_candidate(match.group(1))
            if inline_value and self._looks_like_party_name(inline_value):
                return inline_value
            for candidate in lines[index + 1 : index + 6]:
                cleaned = self._clean_party_candidate(candidate)
                if not cleaned:
                    continue
                if stop_pattern.match(cleaned):
                    continue
                if self._looks_like_party_name(cleaned):
                    return cleaned
        return None

    def _clean_party_candidate(self, value: str) -> str | None:
        value = re.sub(r"\([^)]*\)", "", value or "").strip(" :-|")
        if not value:
            return None
        return " ".join(value.split())

    def _looks_like_party_name(self, value: str) -> bool:
        if len(value) < 3 or not re.search(r"[A-Za-z]", value):
            return False
        lowered = value.lower()
        blocked = (
            "address",
            "state",
            "gstin",
            "pan",
            "date",
            "invoice",
            "terms",
            "obtained",
            "consideration",
            "description",
        )
        return not any(lowered.startswith(token) for token in blocked)

    def _field(
        self,
        value,
        confidence: float,
        validator: Callable[[object], bool],
        error_message: str,
        raw_value=None,
    ) -> FieldResult:
        if value is None:
            return self._missing()
        valid = validator(value)
        return FieldResult(
            value=value,
            confidence=confidence if valid else 0.35,
            source=self.source,
            valid=valid,
            error=None if valid else error_message,
            raw_value=raw_value if raw_value is not None else value,
            normalized_value=value,
            evidence=[self._evidence(raw_value if raw_value is not None else value, confidence if valid else 0.35)],
            null_reason=None if valid else "validation_failed",
        )

    def _missing(self) -> FieldResult:
        return FieldResult(
            value=None,
            confidence=0.0,
            source=self.source,
            valid=False,
            error="Not found",
            raw_value=None,
            normalized_value=None,
            evidence=[],
            null_reason="no_reliable_evidence",
        )

    def _evidence(self, text, score: float) -> dict:
        return {
            "page": 1,
            "bbox": None,
            "text": "" if text is None else str(text),
            "engine": self.source,
            "score": score,
        }

    def _valid_invoice_number(self, value: object) -> bool:
        if not isinstance(value, str):
            return False
        candidate = value.upper()
        blocked = {"REMARK", "DATE", "REMOVAL", "TIME", "INVOICE", "TOTAL"}
        return bool(
            candidate not in blocked
            and re.fullmatch(r"[A-Z0-9][A-Z0-9/-]{4,}", candidate)
            and re.search(r"\d", candidate)
        )

    def _valid_vehicle_number(self, value: object) -> bool:
        return bool(isinstance(value, str) and re.fullmatch(r"[A-Z]{2}[0-9]{1,2}[A-Z]{1,3}[0-9]{3,4}", value))
