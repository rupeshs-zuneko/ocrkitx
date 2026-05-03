from __future__ import annotations

import re
from typing import Any

from ocrkitx.fields.registry import FieldSpec
from ocrkitx.models import FieldResult
from ocrkitx.validators.amount import is_valid_amount, normalize_amount
from ocrkitx.validators.date import is_valid_date, normalize_date
from ocrkitx.validators.gst import is_valid_gst
from ocrkitx.validators.ifsc import is_valid_ifsc


class TargetedFieldExtractor:
    """Extracts only fields requested by the developer."""

    def extract_requested_fields(
        self,
        clean_text: str,
        document_type: str,
        requested_fields: dict[str, FieldSpec],
        source: str,
        normalized_fields: dict[str, FieldResult] | None = None,
        lines: list[dict] | None = None,
        debug: bool = False,
    ) -> dict[str, FieldResult]:
        del document_type, debug
        normalized_fields = normalized_fields or {}
        line_items = lines or self._text_lines(clean_text, source)
        results: dict[str, FieldResult] = {}

        for name, spec in requested_fields.items():
            normalized = normalized_fields.get(name)
            if normalized and normalized.value is not None:
                results[name] = self._from_normalized(normalized)
                continue

            found = self._find_by_alias(spec, line_items, clean_text, source)
            results[name] = found if found else self._missing(spec, source)
        return results

    def _from_normalized(self, field: FieldResult) -> FieldResult:
        level = self._level(field.confidence)
        return FieldResult(
            value=field.value,
            raw_value=field.raw_value,
            normalized_value=field.normalized_value,
            confidence=field.confidence,
            confidence_level=level,
            source=field.source,
            valid=field.valid,
            error=field.error,
            null_reason=field.null_reason,
            evidence=field.evidence,
            method=field.method or "normalized_field_reuse",
            review_required=field.confidence < 0.65 or not field.valid,
        )

    def _find_by_alias(
        self,
        spec: FieldSpec,
        lines: list[dict],
        text: str,
        source: str,
    ) -> FieldResult | None:
        for alias in spec.aliases:
            for line in lines:
                field = self._extract_from_line_alias(spec, alias, line, source)
                if field:
                    return field
        for alias in spec.aliases:
            field = self._extract_from_text_alias(spec, alias, text, source)
            if field:
                return field
        return None

    def _extract_from_line_alias(
        self,
        spec: FieldSpec,
        alias: str,
        line: dict[str, Any],
        source: str,
    ) -> FieldResult | None:
        text = " ".join(str(line.get("text", "")).split())
        if not text:
            return None
        alias_pattern = self._alias_pattern(alias)
        inline = re.search(rf"\b{alias_pattern}\b\s*(?::|=|-)?\s*(?P<value>.+)$", text, flags=re.IGNORECASE)
        if not inline:
            return None
        value = self._clean_value(inline.group("value"))
        if not value or self._looks_noisy_value(value):
            return None
        normalized, valid = self._normalize_and_validate(spec.type, value)
        if not valid:
            return None
        confidence = self._confidence(spec.type, alias, value, line)
        return FieldResult(
            value=normalized,
            raw_value=value,
            normalized_value=normalized,
            confidence=confidence,
            confidence_level=self._level(confidence),
            source=source,
            valid=True,
            error=None,
            null_reason=None,
            evidence=[self._evidence(line, f"{alias}: {value}", source, confidence)],
            method="targeted_alias_layout_pairing",
            review_required=confidence < 0.65,
        )

    def _extract_from_text_alias(self, spec: FieldSpec, alias: str, text: str, source: str) -> FieldResult | None:
        alias_pattern = self._alias_pattern(alias)
        pattern = re.compile(rf"\b{alias_pattern}\b\s*(?::|=|-)?\s*(?P<value>[^\n\r]{{1,120}})", re.IGNORECASE)
        match = pattern.search(text or "")
        if not match:
            return None
        value = self._clean_value(match.group("value"))
        if not value or self._looks_noisy_value(value):
            return None
        normalized, valid = self._normalize_and_validate(spec.type, value)
        if not valid:
            return None
        confidence = 0.68
        return FieldResult(
            value=normalized,
            raw_value=value,
            normalized_value=normalized,
            confidence=confidence,
            confidence_level=self._level(confidence),
            source=source,
            valid=True,
            evidence=[{"page": 1, "bbox": None, "text": f"{alias}: {value}", "engine": source, "source": source, "score": confidence}],
            method="targeted_alias_text_fallback",
            review_required=False,
        )

    def _normalize_and_validate(self, field_type: str, value: str) -> tuple[Any, bool]:
        if field_type == "amount":
            amount_value = re.sub(r"(?i)\b(rs\.?|inr)\b|\u20b9", "", value).strip()
            normalized = normalize_amount(amount_value)
            return normalized, is_valid_amount(normalized)
        if field_type == "date":
            date_match = re.search(r"\d{1,4}[./-]\d{1,2}[./-]\d{1,4}|\d{1,2}\s+[A-Za-z]{3,9}\s+\d{2,4}", value)
            raw_date = date_match.group(0) if date_match else value
            normalized = normalize_date(raw_date)
            return normalized, is_valid_date(normalized)
        if field_type == "gstin":
            match = re.search(r"\b[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b", value.upper())
            normalized = match.group(0) if match else value.upper()
            return normalized, is_valid_gst(normalized)
        if field_type == "ifsc":
            match = re.search(r"\b[A-Z]{4}0[A-Z0-9]{6}\b", value.upper())
            normalized = match.group(0) if match else value.upper()
            return normalized, is_valid_ifsc(normalized)
        text_value = self._trim_trailing_joined_label(value)
        return text_value, bool(text_value and re.search(r"[A-Za-z0-9]", text_value))

    def _missing(self, spec: FieldSpec, source: str) -> FieldResult:
        return FieldResult(
            value=None,
            raw_value=None,
            normalized_value=None,
            confidence=0.0,
            confidence_level="missing",
            source=source,
            valid=False,
            error=None,
            null_reason="not_found",
            evidence=[],
            method="targeted_alias_layout_pairing",
            review_required=spec.required,
        )

    def _confidence(self, field_type: str, alias: str, value: str, line: dict[str, Any]) -> float:
        confidence = 0.78
        if line.get("bbox"):
            confidence += 0.06
        if field_type in {"amount", "date", "gstin", "ifsc"}:
            confidence += 0.1
        if len(alias.split()) <= 4 and len(value.split()) <= 8:
            confidence += 0.04
        return round(min(0.95, confidence), 4)

    def _level(self, confidence: float) -> str:
        if confidence >= 0.75:
            return "high"
        if confidence >= 0.45:
            return "medium"
        if confidence > 0:
            return "low"
        return "missing"

    def _evidence(self, line: dict[str, Any], text: str, source: str, confidence: float) -> dict[str, Any]:
        return {
            "page": line.get("page", 1),
            "bbox": line.get("bbox"),
            "text": text,
            "engine": source,
            "source": source,
            "score": confidence,
        }

    def _text_lines(self, text: str, source: str) -> list[dict[str, Any]]:
        return [
            {"text": line.strip(), "page": 1, "bbox": None, "source": source}
            for line in (text or "").splitlines()
            if line.strip()
        ]

    def _alias_pattern(self, alias: str) -> str:
        return r"\s*".join(re.escape(part) for part in alias.split())

    def _clean_value(self, value: str) -> str:
        return re.sub(r"\s+", " ", value or "").strip(" :-=|")

    def _looks_noisy_value(self, value: str) -> bool:
        lowered = value.lower()
        return len(value.split()) > 18 or lowered.startswith(("please ", "before "))

    def _trim_trailing_joined_label(self, value: str) -> str:
        return re.split(
            r"\s+(?:Place Of Supply|Sales Team|Invoice Date|Tax Invoice Date|Date|GSTIN|PAN|IRN|Ack No)\b",
            value,
            maxsplit=1,
            flags=re.IGNORECASE,
        )[0].strip()
