from __future__ import annotations

from typing import Any

from ocrkitx.extractors.generic_fields import GenericFieldExtractor


class KeyValueExtractor:
    """Backward-compatible wrapper around generic confidence-based field discovery."""

    def __init__(self) -> None:
        self.generic_extractor = GenericFieldExtractor()

    def extract(
        self,
        text: str,
        source: str = "unknown",
        lines: list[dict] | None = None,
        min_confidence: str = "medium",
        include_low: bool = False,
    ) -> dict[str, dict[str, Any]]:
        return self.generic_extractor.extract(
            text=text,
            source=source,
            lines=lines,
            min_confidence=min_confidence,
            include_low=include_low,
        )
