from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class WordToken:
    text: str
    page: int = 1
    bbox: Optional[List[float]] = None
    confidence: Optional[float] = None
    source: str = "unknown"


@dataclass(frozen=True)
class VisualLine:
    text: str
    page: int = 1
    bbox: Optional[List[float]] = None
    confidence: Optional[float] = None
    source: str = "unknown"


@dataclass(frozen=True)
class LayoutBlock:
    type: str
    text: str = ""
    page: int = 1
    bbox: Optional[List[float]] = None
    rows: Optional[List[List[Any]]] = None


@dataclass(frozen=True)
class TableRegion:
    rows: List[List[Any]]
    page: int = 1
    bbox: Optional[List[float]] = None
    source: str = "unknown"


@dataclass(frozen=True)
class FieldEvidence:
    page: int = 1
    bbox: Optional[List[float]] = None
    text: str = ""
    engine: str = "unknown"
    score: float = 0.0


@dataclass(frozen=True)
class FieldResult:
    value: Any
    confidence: float
    source: str
    valid: bool = True
    error: Optional[str] = None
    raw_value: Any = None
    normalized_value: Any = None
    evidence: List[Dict[str, Any]] = field(default_factory=list)
    null_reason: Optional[str] = None
    confidence_level: Optional[str] = None
    method: Optional[str] = None
    review_required: bool = False

    def __post_init__(self) -> None:
        if self.raw_value is None:
            object.__setattr__(self, "raw_value", self.value)
        if self.normalized_value is None:
            object.__setattr__(self, "normalized_value", self.value)


@dataclass
class OCRResult:
    success: bool
    document_type: str
    engine: str
    source_type: str = "unknown"
    fields: Dict[str, FieldResult] = field(default_factory=dict)
    account: Dict[str, FieldResult] = field(default_factory=dict)
    items: List[Dict[str, Any]] = field(default_factory=list)
    transactions: List[Dict[str, Any]] = field(default_factory=list)
    summary: Dict[str, Any] = field(default_factory=dict)
    key_values: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    discovered_fields: Optional[Dict[str, Dict[str, Any]]] = None
    include_all_fields: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)
    pages: List[Dict[str, Any]] = field(default_factory=list)
    blocks: List[Dict[str, Any]] = field(default_factory=list)
    tables: List[Dict[str, Any]] = field(default_factory=list)
    debug: Optional[Dict[str, Any]] = None
    confidence: Dict[str, float] = field(default_factory=lambda: {"overall": 0.0})
    raw_text: str = ""
    clean_text: str = ""
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    review_required: bool = False

    def to_dict(self) -> Dict[str, Any]:
        data = {
            "success": self.success,
            "document_type": self.document_type,
            "source_type": self.source_type,
            "engine": self.engine,
            "all_fields": self._all_fields(),
            "fields": {
                name: self._field_to_dict(result)
                for name, result in self.fields.items()
            },
            "items": self.items,
            "key_values": self.key_values,
            "metadata": self.metadata,
            "pages": self.pages,
            "blocks": self.blocks,
            "tables": self.tables,
            "confidence": self.confidence,
            "raw_text": self.raw_text,
            "clean_text": self.clean_text,
            "errors": self.errors,
            "warnings": self.warnings,
            "review_required": self.review_required,
        }
        if self.debug is not None:
            data["debug"] = self.debug
        if self.document_type == "bank_statement":
            data["account"] = {
                name: self._field_to_dict(result)
                for name, result in self.account.items()
            }
            data["transactions"] = self.transactions
            data["summary"] = self.summary
        return data

    def _all_fields(self) -> List[Dict[str, Any]]:
        if not self.include_all_fields:
            return []
        discovered_source = self.discovered_fields if self.discovered_fields is not None else self.key_values
        discovered = [
            {
                "key": value.get("key", key),
                "label": value.get("label", key),
                "value": value.get("value"),
                "raw_value": value.get("raw_value", value.get("value")),
                "normalized_value": value.get("normalized_value", value.get("value")),
                "normalized_label": value.get("normalized_label"),
                "confidence": value.get("confidence", 0.0),
                "confidence_level": value.get("confidence_level"),
                "method": value.get("method"),
                "source": value.get("source", self.engine),
                "kind": "discovered",
                "valid": True,
                "error": None,
                "null_reason": None,
                "evidence": value.get("evidence", []),
                "bbox": value.get("bbox"),
                "page": value.get("page"),
                "evidence_text": value.get("evidence_text"),
                "signals": value.get("signals"),
                "review_required": value.get("review_required", False),
            }
            for key, value in discovered_source.items()
        ]

        normalized = [
            {
                "key": key,
                "value": field.value,
                "raw_value": field.raw_value,
                "normalized_value": field.normalized_value,
                "confidence": field.confidence,
                "source": field.source,
                "kind": "normalized",
                "valid": field.valid,
                "error": field.error,
                "null_reason": field.null_reason,
                "evidence": field.evidence,
            }
            for key, field in {**self.fields, **self.account}.items()
        ]

        return discovered + normalized

    def _field_to_dict(self, result: FieldResult) -> Dict[str, Any]:
        return {
            "value": result.value,
            "raw_value": result.raw_value,
            "normalized_value": result.normalized_value,
            "confidence": result.confidence,
            "source": result.source,
            "valid": result.valid,
            "error": result.error,
            "null_reason": result.null_reason,
            "evidence": result.evidence,
            "confidence_level": result.confidence_level,
            "method": result.method,
            "review_required": result.review_required,
        }
