from __future__ import annotations

from ocrkitx.models import OCRResult


class MarkdownFormatter:
    def format(self, result: OCRResult) -> str:
        lines = [
            f"# OCR Result ({result.document_type})",
            "",
            f"- Success: {result.success}",
            f"- Engine: {result.engine}",
            f"- Source type: {result.source_type}",
            f"- Overall confidence: {result.confidence.get('overall', 0.0):.2f}",
            f"- Review required: {result.review_required}",
            "",
        ]

        if result.document_type == "bank_statement":
            lines.extend(self._field_table("Account", result.account))
            lines.extend(self._transactions_table(result.transactions))
        else:
            lines.extend(self._field_table("Fields", result.fields))

        if result.key_values:
            lines.extend(self._key_value_table(result.key_values))

        lines.extend(
            [
                "",
            "## Extracted Text",
            "",
            result.clean_text or "_No text extracted._",
            ]
        )
        return "\n".join(lines)

    def _field_table(self, title: str, fields: dict) -> list[str]:
        lines = [
            f"## {title}",
            "",
            "| Field | Value | Confidence | Source | Valid |",
            "| --- | --- | ---: | --- | --- |",
        ]
        if fields:
            for name, field in fields.items():
                value = "" if field.value is None else str(field.value)
                lines.append(
                    f"| {name} | {value} | {field.confidence:.2f} | {field.source} | {field.valid} |"
                )
        else:
            lines.append("| _None_ |  | 0.00 |  | False |")
        return lines

    def _key_value_table(self, key_values: dict) -> list[str]:
        lines = [
            "",
            "## Key Values",
            "",
            "| Key | Value | Confidence | Source |",
            "| --- | --- | ---: | --- |",
        ]
        for key, item in key_values.items():
            lines.append(
                f"| {key} | {item.get('value', '')} | {float(item.get('confidence', 0.0)):.2f} | {item.get('source', '')} |"
            )
        return lines

    def _transactions_table(self, transactions: list[dict]) -> list[str]:
        lines = [
            "",
            "## Transactions",
            "",
            "| Post Date | Description | Debit | Credit | Balance |",
            "| --- | --- | ---: | ---: | ---: |",
        ]
        if not transactions:
            lines.append("| _None_ |  |  |  |  |")
            return lines
        for row in transactions:
            lines.append(
                f"| {row.get('post_date', '')} | {row.get('description', '')} | "
                f"{row.get('debit') or ''} | {row.get('credit') or ''} | {row.get('balance') or ''} |"
            )
        return lines
