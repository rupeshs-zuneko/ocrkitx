from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ocrkitx.config import SUPPORTED_IMAGE_EXTENSIONS, SUPPORTED_PDF_EXTENSIONS
from ocrkitx.sources.pdf_text import PDFTextExtractor


@dataclass(frozen=True)
class RouteDecision:
    source_type: str
    engine: str
    text: str = ""
    page_count: int = 0
    pages: list[dict] | None = None
    tables: list[dict] | None = None
    blocks: list[dict] | None = None
    warnings: list[str] | None = None
    errors: list[str] | None = None


class FileRouter:
    def __init__(self, pdf_text_extractor: PDFTextExtractor | None = None) -> None:
        self.pdf_text_extractor = pdf_text_extractor or PDFTextExtractor()

    def analyze(self, file_path: str | Path, mode: str, engine: str | None) -> RouteDecision:
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix in SUPPORTED_IMAGE_EXTENSIONS:
            return RouteDecision(source_type="image", engine=engine or self._ocr_engine_for_mode(mode))

        if suffix in SUPPORTED_PDF_EXTENSIONS:
            pdf_result = self.pdf_text_extractor.extract(path)
            if pdf_result.text.strip():
                return RouteDecision(
                    source_type="digital_pdf",
                    engine="pdfplumber",
                    text=pdf_result.text,
                    page_count=getattr(pdf_result, "page_count", 0),
                    pages=getattr(pdf_result, "pages", []),
                    tables=getattr(pdf_result, "tables", []),
                    blocks=getattr(pdf_result, "blocks", []),
                    warnings=pdf_result.warnings,
                    errors=pdf_result.errors,
                )
            return RouteDecision(
                source_type="scanned_pdf",
                engine=engine or self._ocr_engine_for_mode(mode),
                page_count=getattr(pdf_result, "page_count", 0),
                warnings=pdf_result.warnings or [],
                errors=pdf_result.errors,
            )

        return RouteDecision(
            source_type="unknown",
            engine=engine or self._ocr_engine_for_mode(mode),
            errors=[f"Unsupported file type: {suffix or 'no extension'}"],
        )

    def _ocr_engine_for_mode(self, mode: str) -> str:
        if mode == "hybrid":
            return "hybrid"
        if mode in {"auto", "fast", "fallback"}:
            return "paddle"
        return "tesseract"
