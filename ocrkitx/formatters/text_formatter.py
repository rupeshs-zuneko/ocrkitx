from __future__ import annotations

from ocrkitx.models import OCRResult


class TextFormatter:
    def format(self, result: OCRResult) -> str:
        if result.document_type == "bank_statement" and result.transactions:
            lines = [result.clean_text, "", "Transactions:"]
            for row in result.transactions:
                amount = row.get("debit") if row.get("debit") is not None else row.get("credit")
                lines.append(f"{row.get('post_date')} {row.get('description')} {amount}")
            return "\n".join(line for line in lines if line is not None)
        return result.clean_text
