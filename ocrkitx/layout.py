from __future__ import annotations


class LayoutBuilder:
    def build_blocks(self, text: str, page: int = 1) -> list[dict]:
        lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
        blocks = []
        current_type = None
        current_lines = []

        for line in lines:
            block_type = self._line_type(line)
            if current_type and block_type != current_type and current_lines:
                blocks.append(self._block(current_type, current_lines, page))
                current_lines = []
            current_type = block_type
            current_lines.append(line)

        if current_lines:
            blocks.append(self._block(current_type or "text", current_lines, page))
        return blocks

    def _line_type(self, line: str) -> str:
        lowered = line.lower()
        if any(token in lowered for token in ("tax invoice", "invoice no", "gstin", "irn")):
            return "header"
        if any(token in lowered for token in ("invoice to", "bill to", "ship to", "address of delivery")):
            return "party"
        if any(token in lowered for token in ("description of goods", "hsn", "quantity", "rate per")):
            return "table"
        if any(token in lowered for token in ("total value", "grand total", "cgst", "sgst", "igst", "amount")):
            return "totals"
        if any(token in lowered for token in ("terms", "remarks", "authorised signatory")):
            return "footer"
        return "text"

    def _block(self, block_type: str, lines: list[str], page: int) -> dict:
        return {
            "type": block_type,
            "text": "\n".join(lines),
            "page": page,
            "bbox": None,
        }
