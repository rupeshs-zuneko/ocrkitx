from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class PDFTextResult:
    text: str
    page_count: int = 0
    pages: list[dict] = field(default_factory=list)
    tables: list[dict] = field(default_factory=list)
    blocks: list[dict] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


class PDFTextExtractor:
    def extract(self, file_path: str | Path) -> PDFTextResult:
        try:
            import pdfplumber
        except ImportError:
            return PDFTextResult(
                text="",
                warnings=["pdfplumber_not_installed"],
                errors=["Install PDF support with: pip install -e .[pdf]"],
            )

        try:
            text_parts = []
            pages = []
            tables = []
            blocks = []
            with pdfplumber.open(str(file_path)) as pdf:
                for page_number, page in enumerate(pdf.pages, start=1):
                    page_text = page.extract_text() or ""
                    page_tables = page.extract_tables() or []
                    visual_lines = self._extract_visual_lines(page, page_number)
                    text_parts.append(page_text)
                    pages.append(
                        {
                            "page_number": page_number,
                            "raw_text": page_text,
                            "clean_text": self._clean_text(page_text),
                            "tables": page_tables,
                            "visual_lines": visual_lines,
                            "confidence": 0.95 if page_text.strip() else 0.0,
                        }
                    )
                    if page_text.strip():
                        blocks.append(
                            {
                                "type": "text",
                                "text": page_text,
                                "page": page_number,
                                "bbox": None,
                            }
                        )
                    for table in page_tables:
                        tables.append({"page": page_number, "rows": table, "source": "pdfplumber"})
                        blocks.append({"type": "table", "rows": table, "page": page_number, "bbox": None})
                        for row in table:
                            text_parts.append(" | ".join("" if cell is None else str(cell) for cell in row))
                return PDFTextResult(
                    text="\n".join(text_parts).strip(),
                    page_count=len(pdf.pages),
                    pages=pages,
                    tables=tables,
                    blocks=blocks,
                )
        except Exception as exc:
            return PDFTextResult(
                text="",
                warnings=["pdf_text_extraction_failed_using_ocr"],
                errors=[f"PDF text extraction failed: {exc}"],
            )

    def _clean_text(self, text: str) -> str:
        lines = [" ".join(line.split()) for line in (text or "").splitlines()]
        return "\n".join(line for line in lines if line)

    def _extract_visual_lines(self, page, page_number: int) -> list[dict]:
        try:
            words = page.extract_words() or []
        except Exception:
            return []

        buckets: list[list[dict]] = []
        tolerance = 3.0
        for word in sorted(words, key=lambda item: (float(item.get("top", 0)), float(item.get("x0", 0)))):
            top = float(word.get("top", 0))
            for bucket in buckets:
                bucket_top = sum(float(item.get("top", 0)) for item in bucket) / len(bucket)
                if abs(bucket_top - top) <= tolerance:
                    bucket.append(word)
                    break
            else:
                buckets.append([word])

        lines = []
        for bucket in buckets:
            bucket = sorted(bucket, key=lambda item: float(item.get("x0", 0)))
            text = " ".join(str(item.get("text", "")).strip() for item in bucket if str(item.get("text", "")).strip())
            if not text:
                continue
            lines.append(
                {
                    "text": text,
                    "page": page_number,
                    "bbox": [
                        min(float(item.get("x0", 0)) for item in bucket),
                        min(float(item.get("top", 0)) for item in bucket),
                        max(float(item.get("x1", 0)) for item in bucket),
                        max(float(item.get("bottom", 0)) for item in bucket),
                    ],
                    "source": "pdfplumber",
                }
            )
        return lines
