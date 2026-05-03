from __future__ import annotations


class TableMerger:
    def merge(self, primary: list[dict], secondary: list[dict]) -> list[dict]:
        merged = list(primary)
        seen = {self._key(row) for row in merged}
        for row in secondary:
            key = self._key(row)
            if key not in seen:
                merged.append(row)
                seen.add(key)
        return merged

    def _key(self, row: dict) -> tuple:
        return (
            str(row.get("description", "")).lower(),
            row.get("quantity"),
            row.get("amount"),
        )
