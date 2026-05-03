from __future__ import annotations

from pathlib import Path
from statistics import mean

from ocrkitx.engines.tesseract_engine import EngineOCRResult


class EasyOCREngine:
    supported_image_extensions = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}

    def __init__(self, languages: list[str] | None = None, gpu: bool = False) -> None:
        self.languages = languages or ["en"]
        self.gpu = gpu
        self._reader = None

    def extract(self, file_path: str | Path) -> EngineOCRResult:
        path = Path(file_path)
        if path.suffix.lower() not in self.supported_image_extensions:
            return EngineOCRResult(
                raw_text="",
                clean_text="",
                confidence=0.0,
                errors=["EasyOCR supports image files only. Convert PDFs to images first."],
            )

        try:
            reader = self._get_reader()
        except ImportError as exc:
            return EngineOCRResult(
                raw_text="",
                clean_text="",
                confidence=0.0,
                errors=[f"Missing EasyOCR dependency: {exc}"],
                warnings=["easyocr_not_installed"],
            )
        except Exception as exc:
            return EngineOCRResult(
                raw_text="",
                clean_text="",
                confidence=0.0,
                errors=[f"EasyOCR initialization failed: {exc}"],
            )

        try:
            output = reader.readtext(str(path), detail=1, paragraph=False)
        except Exception as exc:
            return EngineOCRResult(
                raw_text="",
                clean_text="",
                confidence=0.0,
                errors=[f"EasyOCR failed: {exc}"],
            )

        lines = []
        confidences = []
        for item in output or []:
            if len(item) < 3:
                continue
            text = item[1]
            confidence = item[2]
            if text:
                lines.append(str(text))
            try:
                confidences.append(float(confidence))
            except (TypeError, ValueError):
                continue

        text = "\n".join(lines)
        return EngineOCRResult(
            raw_text=text,
            clean_text=self._clean_text(text),
            confidence=round(mean(confidences), 4) if confidences else 0.0,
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

    def _get_reader(self):
        if self._reader is None:
            import easyocr

            self._reader = easyocr.Reader(self.languages, gpu=self.gpu)
        return self._reader

    def _clean_text(self, text: str) -> str:
        lines = [" ".join(line.split()) for line in text.splitlines()]
        return "\n".join(line for line in lines if line)
