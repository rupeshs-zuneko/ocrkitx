from __future__ import annotations

import csv
from io import StringIO

from ocrkitx.models import OCRResult


class CsvFormatter:
    """Formats structured extraction results as CSV text."""

    def format(self, result: OCRResult) -> str:
        rows = self._rows(result)
        output = StringIO()
        writer = csv.DictWriter(output, fieldnames=self._fieldnames(rows))
        writer.writeheader()
        writer.writerows(rows)
        return output.getvalue()

    def _rows(self, result: OCRResult) -> list[dict]:
        if result.document_type == "bank_statement" and result.transactions:
            return [
                {
                    "type": "transaction",
                    "name": "",
                    "value": "",
                    "post_date": row.get("post_date", ""),
                    "description": row.get("description", ""),
                    "debit": row.get("debit", ""),
                    "credit": row.get("credit", ""),
                    "balance": row.get("balance", ""),
                    "confidence": row.get("confidence", ""),
                    "source": result.engine,
                }
                for row in result.transactions
            ]
        if result.items:
            return [
                {
                    "type": "item",
                    "name": row.get("description", ""),
                    "value": row.get("amount", ""),
                    "post_date": "",
                    "description": row.get("description", ""),
                    "debit": "",
                    "credit": "",
                    "balance": "",
                    "confidence": row.get("confidence", ""),
                    "source": result.engine,
                }
                for row in result.items
            ]
        fields = result.account if result.document_type == "bank_statement" else result.fields
        return [
            {
                "type": "field",
                "name": name,
                "value": field.value if field.value is not None else "",
                "post_date": "",
                "description": "",
                "debit": "",
                "credit": "",
                "balance": "",
                "confidence": field.confidence,
                "source": field.source,
            }
            for name, field in fields.items()
        ]

    def _fieldnames(self, rows: list[dict]) -> list[str]:
        if not rows:
            return ["type", "name", "value", "post_date", "description", "debit", "credit", "balance", "confidence", "source"]
        return list(rows[0].keys())
