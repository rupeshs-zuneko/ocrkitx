from __future__ import annotations

from ocrkitx.models import FieldResult


class FieldMerger:
    def merge(self, primary: dict[str, FieldResult], secondary: dict[str, FieldResult]) -> dict[str, FieldResult]:
        merged = dict(primary)
        for name, secondary_field in secondary.items():
            primary_field = merged.get(name)
            if primary_field is None:
                merged[name] = FieldResult(
                    value=secondary_field.value,
                    confidence=round(secondary_field.confidence * 0.92, 4),
                    source=secondary_field.source,
                    valid=secondary_field.valid,
                    error=secondary_field.error,
                )
                continue
            if self._same_value(primary_field.value, secondary_field.value):
                merged[name] = FieldResult(
                    value=primary_field.value,
                    confidence=min(0.99, round(max(primary_field.confidence, secondary_field.confidence) + 0.07, 4)),
                    source="both",
                    valid=primary_field.valid and secondary_field.valid,
                    error=primary_field.error or secondary_field.error,
                )
                continue
            if secondary_field.valid and secondary_field.confidence > primary_field.confidence:
                merged[name] = secondary_field
        return merged

    def _same_value(self, left, right) -> bool:
        return str(left).strip().lower() == str(right).strip().lower()
