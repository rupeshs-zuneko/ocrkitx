from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Any

from ocrkitx.validators.amount import normalize_amount
from ocrkitx.validators.gst import is_valid_gst
from ocrkitx.validators.ifsc import is_valid_ifsc


@dataclass
class KeyValueCandidate:
    label: str
    value: str
    confidence: float
    confidence_level: str
    method: str
    source: str
    page: int = 1
    bbox: list[float] | None = None
    evidence_text: str = ""
    signals: dict[str, float] = field(default_factory=dict)
    review_required: bool = False

    @property
    def normalized_label(self) -> str:
        return normalize_label(self.label)

    @property
    def normalized_value(self) -> str:
        return self.value

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["key"] = self.label
        data["raw_value"] = self.value
        data["normalized_label"] = self.normalized_label
        data["normalized_value"] = self.normalized_value
        data["valid"] = True
        data["error"] = None
        data["null_reason"] = None
        data["evidence"] = [
            {
                "page": self.page,
                "bbox": self.bbox,
                "text": self.evidence_text,
                "engine": self.source,
                "score": self.confidence,
            }
        ]
        return data


class GenericFieldExtractor:
    """Discovers generic key-value fields using scoring instead of fixed schemas."""

    KNOWN_LABELS = {
        "ack date",
        "ack no",
        "ack number",
        "account no",
        "account number",
        "balance due",
        "bank name",
        "bill no",
        "bill to",
        "contact person",
        "customer",
        "date",
        "delivery terms",
        "eway bill",
        "eway bill no",
        "gstin",
        "hsn",
        "hsn sac",
        "ifsc",
        "ifsc code",
        "invoice #",
        "invoice date",
        "invoice no",
        "invoice number",
        "irn",
        "lr no",
        "mode of transport",
        "pan",
        "payment terms",
        "place of supply",
        "po no",
        "po number",
        "sales team",
        "statement date",
        "statement from",
        "statement to",
        "sub total",
        "subtotal",
        "tax invoice #",
        "total",
        "total amount",
        "total rs",
        "total value in inr",
        "transporter",
        "truck no",
        "vehicle no",
        "vehicle type",
    }
    NOISE_WORDS = {
        "authorised",
        "damage",
        "inspection",
        "notes",
        "please",
        "signature",
        "terms",
    }
    PARAGRAPH_WORDS = {
        "before",
        "payment",
        "payments",
        "advices",
        "following",
        "current",
        "month",
    }
    LOCATION_WORDS = {
        "area",
        "bardhaman",
        "bengal",
        "durgapur",
        "india",
        "industrial",
        "kolkata",
        "mumbai",
        "pune",
        "raturia",
        "road",
        "sarani",
        "west",
    }
    TABLE_HEADER_WORDS = {
        "amount",
        "description",
        "hsn",
        "item",
        "qty",
        "quantity",
        "rate",
        "sac",
        "sr",
        "unit",
    }

    def extract(
        self,
        text: str,
        source: str = "unknown",
        lines: list[dict] | None = None,
        min_confidence: str = "medium",
        include_low: bool = False,
    ) -> dict[str, dict[str, Any]]:
        line_items = lines or self._text_lines(text, source)
        candidates = self.discover(text, source, line_items)
        threshold = 0.0 if include_low else self._threshold(min_confidence)
        selected = [candidate for candidate in candidates if candidate.confidence >= threshold]
        return self._dedupe(selected)

    def discover(self, text: str, source: str, lines: list[dict] | None = None) -> list[KeyValueCandidate]:
        line_items = lines or self._text_lines(text, source)
        candidates: list[KeyValueCandidate] = []
        for index, line in enumerate(line_items):
            candidates.extend(self.find_separator_pairs(line, source))
            candidates.extend(self.find_pipe_pairs(line, source))
            candidates.extend(self.find_prefix_pairs(line, source))
            candidates.extend(self.find_stacked_pairs(line_items, index, source))
        return sorted(candidates, key=lambda candidate: candidate.confidence, reverse=True)

    def find_separator_pairs(self, line: dict[str, Any], source: str) -> list[KeyValueCandidate]:
        text = self._clean(line.get("text", ""))
        if not text:
            return []
        matches = list(
            re.finditer(
                r"([A-Za-z][A-Za-z0-9 #()./&_-]{1,55})\s*(:|=|\s-\s)\s*",
                text,
            )
        )
        matches = [self._prepared_separator_match(text, match) for match in matches]
        pairs = []
        for index, match in enumerate(matches):
            label = self._clean_label(match["label"])
            value_start = match["value_start"]
            value_end = matches[index + 1]["label_start"] if index + 1 < len(matches) else len(text)
            value = self._clean_value(text[value_start:value_end])
            if not value:
                continue
            pairs.append(self._candidate(label, value, "separator_pair", source, line, f"{label}: {value}"))
        return pairs

    def find_pipe_pairs(self, line: dict[str, Any], source: str) -> list[KeyValueCandidate]:
        text = self._clean(line.get("text", ""))
        cells = [self._clean(cell) for cell in text.split("|")]
        cells = [cell for cell in cells if cell]
        if len(cells) != 2:
            return []
        label, value = cells
        return [self._candidate(label, value, "two_column_pair", source, line, f"{label}: {value}")]

    def find_prefix_pairs(self, line: dict[str, Any], source: str) -> list[KeyValueCandidate]:
        text = self._clean(line.get("text", ""))
        text_key = self._label_key(text)
        for known in sorted(self.KNOWN_LABELS, key=len, reverse=True):
            if not text_key.startswith(f"{known} "):
                continue
            label_pattern = re.compile(re.escape(known).replace(r"\ ", r"\s+"), re.IGNORECASE)
            match = label_pattern.match(text)
            if not match:
                continue
            label = self._clean_label(match.group(0))
            value = self._clean_value(text[match.end() :])
            if value and self._word_count(value) <= 8:
                return [self._candidate(label, value, "inline_label_value", source, line, f"{label}: {value}")]
        return []

    def find_stacked_pairs(
        self,
        lines: list[dict[str, Any]],
        index: int,
        source: str,
    ) -> list[KeyValueCandidate]:
        if index + 1 >= len(lines):
            return []
        label_line = lines[index]
        value_line = lines[index + 1]
        label = self._clean_label(label_line.get("text", ""))
        value = self._clean_value(value_line.get("text", ""))
        if not label or not value or ":" in label or "|" in label:
            return []
        if self._word_count(label) > 4:
            return []
        if not self._label_key(label) in self.KNOWN_LABELS and label.isupper():
            return []
        if not self._label_key(label) in self.KNOWN_LABELS and not self._looks_like_field_label(label):
            return []
        if self._has_known_label_prefix(label):
            return []
        if not self._is_near_below(label_line, value_line):
            return []
        candidate = self._candidate(
            label,
            value,
            "stacked_pair",
            source,
            value_line,
            f"{label}: {value}",
        )
        candidate.signals["layout_score"] = max(candidate.signals.get("layout_score", 0.0), 0.65)
        candidate.confidence = self._score(candidate.signals)
        candidate.confidence_level = self._level(candidate.confidence)
        candidate.review_required = candidate.confidence < 0.75
        return [candidate]

    def _candidate(
        self,
        label: str,
        value: str,
        method: str,
        source: str,
        line: dict[str, Any],
        evidence_text: str,
    ) -> KeyValueCandidate:
        signals = self.score_signals(label, value, method, line)
        confidence = self._score(signals)
        return KeyValueCandidate(
            label=label,
            value=value,
            confidence=confidence,
            confidence_level=self._level(confidence),
            method=method,
            source=source,
            page=int(line.get("page", 1) or 1),
            bbox=line.get("bbox"),
            evidence_text=evidence_text,
            signals=signals,
            review_required=confidence < 0.75,
        )

    def score_signals(self, label: str, value: str, method: str, line: dict[str, Any]) -> dict[str, float]:
        label_quality = self._label_quality(label)
        value_quality = self._value_quality(value)
        validator_score = self._validator_score(label, value)
        known_label_boost = 0.18 if self._label_key(label) in self.KNOWN_LABELS else 0.0
        separator_score = (
            1.0
            if method == "separator_pair"
            else 0.72
            if method == "inline_label_value"
            else 0.65
            if method == "two_column_pair"
            else 0.35
        )
        layout_score = self._layout_score(method, line)
        noise_penalty = self._noise_penalty(label, value)
        return {
            "layout_score": layout_score,
            "label_quality": label_quality,
            "value_quality": value_quality,
            "separator_score": separator_score,
            "validator_score": validator_score,
            "known_label_boost": known_label_boost,
            "noise_penalty": noise_penalty,
        }

    def _score(self, signals: dict[str, float]) -> float:
        score = (
            signals.get("layout_score", 0.0) * 0.18
            + signals.get("label_quality", 0.0) * 0.24
            + signals.get("value_quality", 0.0) * 0.20
            + signals.get("separator_score", 0.0) * 0.16
            + signals.get("validator_score", 0.0) * 0.14
            + signals.get("known_label_boost", 0.0)
            - signals.get("noise_penalty", 0.0)
        )
        return round(max(0.0, min(0.99, score)), 4)

    def _level(self, score: float) -> str:
        if score >= 0.75:
            return "high"
        if score >= 0.45:
            return "medium"
        return "low"

    def _threshold(self, level: str) -> float:
        return {"high": 0.75, "medium": 0.45, "low": 0.0}.get(level, 0.45)

    def _dedupe(self, candidates: list[KeyValueCandidate]) -> dict[str, dict[str, Any]]:
        pairs: dict[str, dict[str, Any]] = {}
        for candidate in candidates:
            key = candidate.label
            existing = pairs.get(key)
            if existing and existing.get("confidence", 0.0) >= candidate.confidence:
                continue
            pairs[key] = candidate.to_dict()
        return pairs

    def _label_quality(self, label: str) -> float:
        if not label:
            return 0.0
        words = self._word_count(label)
        if words == 0:
            return 0.0
        score = 0.78 if 1 <= words <= 4 else 0.58 if words <= 6 else 0.2
        if self._label_key(label) in self.KNOWN_LABELS:
            score += 0.12
        if re.search(r"[A-Z][a-z]+", label) or label.isupper():
            score += 0.07
        if label.endswith("."):
            score -= 0.45
        if self._mostly_numeric(label):
            score -= 0.45
        if self._looks_like_address(label):
            score -= 0.55
        if self._looks_like_table_header(label):
            score -= 0.2
        return max(0.0, min(1.0, score))

    def _value_quality(self, value: str) -> float:
        if not value:
            return 0.0
        words = self._word_count(value)
        score = 0.74
        if words > 12 or value.endswith("."):
            score -= 0.45
        if len(value) > 140:
            score -= 0.6
        if re.search(r"[A-Za-z0-9]", value):
            score += 0.08
        if self._looks_like_table_header(value):
            score -= 0.2
        return max(0.0, min(1.0, score))

    def _validator_score(self, label: str, value: str) -> float:
        label_key = self._label_key(label)
        upper_value = value.upper().strip()
        if "gstin" in label_key and is_valid_gst(upper_value):
            return 1.0
        if "ifsc" in label_key and is_valid_ifsc(upper_value):
            return 1.0
        if any(token in label_key for token in ("amount", "balance", "subtotal", "total")):
            amount_value = re.sub(r"(?i)\b(rs\.?|inr)\b|\u20b9", "", value).strip()
            return 0.9 if normalize_amount(amount_value) is not None else 0.0
        if "date" in label_key and re.search(r"\d{1,4}[./:-]\d{1,2}[./:-]\d{1,4}", value):
            return 0.85
        if any(token in label_key for token in ("invoice", "ack", "account", "irn", "pan", "po", "vehicle")):
            return 0.6 if re.search(r"[A-Za-z0-9]", value) else 0.0
        return 0.0

    def _layout_score(self, method: str, line: dict[str, Any]) -> float:
        base = {
            "separator_pair": 0.85,
            "inline_label_value": 0.76,
            "two_column_pair": 0.72,
            "stacked_pair": 0.55,
        }.get(method, 0.4)
        if line.get("bbox"):
            base += 0.08
        return min(1.0, base)

    def _noise_penalty(self, label: str, value: str) -> float:
        label_key = self._label_key(label)
        value_key = self._label_key(value)
        penalty = 0.0
        if self._contains_any(label_key, self.NOISE_WORDS) or self._contains_any(value_key, self.NOISE_WORDS):
            penalty += 0.25
        if self._contains_any(label_key, self.PARAGRAPH_WORDS):
            penalty += 0.45
        if self._contains_any(value_key, self.PARAGRAPH_WORDS) and self._word_count(value) > 5:
            penalty += 0.25
        if self._looks_like_address(label):
            penalty += 0.45
        if self._word_count(label) > 8 or self._word_count(value) > 18:
            penalty += 0.35
        return min(1.0, penalty)

    def _is_near_below(self, label_line: dict[str, Any], value_line: dict[str, Any]) -> bool:
        label_bbox = label_line.get("bbox")
        value_bbox = value_line.get("bbox")
        if not label_bbox or not value_bbox:
            return True
        vertical_gap = float(value_bbox[1]) - float(label_bbox[3])
        horizontal_gap = abs(float(value_bbox[0]) - float(label_bbox[0]))
        return 0 <= vertical_gap <= 24 and horizontal_gap <= 80

    def _text_lines(self, text: str, source: str) -> list[dict[str, Any]]:
        return [
            {"text": line.strip(), "page": 1, "bbox": None, "source": source}
            for line in (text or "").splitlines()
            if line.strip()
        ]

    def _prepared_separator_match(self, text: str, match) -> dict[str, Any]:
        label = match.group(1)
        label_start = match.start(1)
        trimmed_label, prefix_length = self._trim_leading_value_from_label(label)
        return {
            "label": trimmed_label,
            "label_start": label_start + prefix_length,
            "value_start": match.end(),
        }

    def _trim_leading_value_from_label(self, label: str) -> tuple[str, int]:
        label_key = self._label_key(label)
        best_start: int | None = None
        best_label = label
        for known in self.KNOWN_LABELS:
            if label_key == known:
                return label, 0
            if label_key.endswith(f" {known}"):
                pattern = re.compile(re.escape(known).replace(r"\ ", r"\s+"), re.IGNORECASE)
                matches = list(pattern.finditer(label))
                if matches:
                    start = matches[-1].start()
                    if best_start is None or start > best_start:
                        best_start = start
                        best_label = label[start:]
        return best_label, best_start or 0

    def _clean_label(self, value: str) -> str:
        value = re.sub(r"\([^)]*\)", "", value or "")
        return self._clean(value).strip(" :-=|")

    def _clean_value(self, value: str) -> str:
        return self._clean(value).strip(" :-=|")

    def _clean(self, value: str) -> str:
        return re.sub(r"\s+", " ", value or "").strip()

    def _label_key(self, value: str) -> str:
        return re.sub(r"[^a-z0-9#]+", " ", (value or "").lower()).strip()

    def _word_count(self, value: str) -> int:
        return len(re.findall(r"[A-Za-z0-9#]+", value or ""))

    def _mostly_numeric(self, value: str) -> bool:
        compact = re.sub(r"\s+", "", value or "")
        if not compact:
            return False
        digits = len(re.findall(r"\d", compact))
        return digits > len(compact) * 0.45

    def _looks_like_address(self, value: str) -> bool:
        key = self._label_key(value)
        tokens = set(key.split())
        return bool(tokens & self.LOCATION_WORDS) and not {"place", "supply"} <= tokens

    def _looks_like_table_header(self, value: str) -> bool:
        tokens = set(self._label_key(value).split())
        return len(tokens & self.TABLE_HEADER_WORDS) >= 3

    def _looks_like_field_label(self, value: str) -> bool:
        tokens = set(self._label_key(value).split())
        field_words = {"code", "date", "id", "name", "no", "number", "person", "terms", "type"}
        return bool(tokens & field_words)

    def _has_known_label_prefix(self, value: str) -> bool:
        key = self._label_key(value)
        if key in self.KNOWN_LABELS:
            return False
        return any(key.startswith(f"{known} ") for known in self.KNOWN_LABELS)

    def _contains_any(self, value: str, words: set[str]) -> bool:
        return bool(set(value.split()) & words)


def normalize_label(label: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "_", (label or "").lower()).strip("_")
    return normalized or "field"
