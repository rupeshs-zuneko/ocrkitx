from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from statistics import mean
from typing import List

from ocrkitx.preprocess.image_cleaner import ImageCleaner


@dataclass(frozen=True)
class EngineOCRResult:
    raw_text: str
    clean_text: str
    confidence: float
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


class TesseractEngine:
    supported_image_extensions = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}

    def __init__(
        self,
        language: str = "eng",
        tesseract_cmd: str | None = None,
        image_cleaner: ImageCleaner | None = None,
    ) -> None:
        self.language = language
        self.tesseract_cmd = tesseract_cmd
        self.image_cleaner = image_cleaner or ImageCleaner()

    def extract(self, file_path: str | Path) -> EngineOCRResult:
        path = Path(file_path)
        if path.suffix.lower() not in self.supported_image_extensions:
            return EngineOCRResult(
                raw_text="",
                clean_text="",
                confidence=0.0,
                errors=[
                    "Tesseract milestone currently supports image files only. "
                    "PDF support will be added through the PDF converter module."
                ],
            )

        try:
            import pytesseract
            from pytesseract import Output
        except ImportError as exc:
            return EngineOCRResult(
                raw_text="",
                clean_text="",
                confidence=0.0,
                errors=[f"Missing dependency for Tesseract OCR: {exc}"],
            )

        if self.tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = self.tesseract_cmd

        try:
            image = self.image_cleaner.clean(path)
            raw_text = pytesseract.image_to_string(image, lang=self.language)
            data = pytesseract.image_to_data(image, lang=self.language, output_type=Output.DICT)
        except Exception as exc:
            return EngineOCRResult(
                raw_text="",
                clean_text="",
                confidence=0.0,
                errors=[f"Tesseract OCR failed: {exc}"],
            )

        clean_text = self._clean_text(raw_text)
        return EngineOCRResult(
            raw_text=raw_text,
            clean_text=clean_text,
            confidence=self._average_confidence(data.get("conf", [])),
            errors=[],
        )

    def extract_many(self, file_paths: list[str | Path]) -> EngineOCRResult:
        results = [self.extract(path) for path in file_paths]
        raw_text = "\n\n".join(result.raw_text for result in results if result.raw_text)
        clean_text = self._clean_text("\n\n".join(result.clean_text for result in results if result.clean_text))
        confidences = [result.confidence for result in results if result.confidence > 0]
        errors = [error for result in results for error in result.errors]
        warnings = [warning for result in results for warning in result.warnings]
        return EngineOCRResult(
            raw_text=raw_text,
            clean_text=clean_text,
            confidence=round(mean(confidences), 4) if confidences else 0.0,
            errors=errors,
            warnings=warnings,
        )

    def _clean_text(self, text: str) -> str:
        lines = [" ".join(line.split()) for line in text.splitlines()]
        return "\n".join(line for line in lines if line)

    def _average_confidence(self, values: List[str | int | float]) -> float:
        scores = []
        for value in values:
            try:
                score = float(value)
            except (TypeError, ValueError):
                continue
            if score >= 0:
                scores.append(score / 100)
        return round(mean(scores), 4) if scores else 0.0
