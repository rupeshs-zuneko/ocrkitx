from __future__ import annotations

from pathlib import Path

from ocrkitx.engines.paddle_engine import PaddleEngine
from ocrkitx.engines.tesseract_engine import EngineOCRResult, TesseractEngine


class HybridEngine:
    def __init__(self, paddle_engine: PaddleEngine, tesseract_engine: TesseractEngine) -> None:
        self.paddle_engine = paddle_engine
        self.tesseract_engine = tesseract_engine

    def extract(self, file_path: str | Path) -> tuple[EngineOCRResult, EngineOCRResult, EngineOCRResult]:
        paddle_result = self.paddle_engine.extract(file_path)
        tesseract_result = self.tesseract_engine.extract(file_path)
        return self._combine(paddle_result, tesseract_result), paddle_result, tesseract_result

    def extract_many(self, file_paths: list[str | Path]) -> tuple[EngineOCRResult, EngineOCRResult, EngineOCRResult]:
        paddle_result = self.paddle_engine.extract_many(file_paths)
        tesseract_result = self.tesseract_engine.extract_many(file_paths)
        return self._combine(paddle_result, tesseract_result), paddle_result, tesseract_result

    def _combine(self, paddle_result: EngineOCRResult, tesseract_result: EngineOCRResult) -> EngineOCRResult:
        chosen_text = paddle_result.clean_text or tesseract_result.clean_text
        raw_text = "\n\n".join(
            item for item in [paddle_result.raw_text, tesseract_result.raw_text] if item
        )
        confidence = max(paddle_result.confidence, tesseract_result.confidence)
        if paddle_result.clean_text and tesseract_result.clean_text:
            confidence = min(0.99, round(confidence + 0.05, 4))
        errors = []
        warnings = paddle_result.warnings + tesseract_result.warnings
        if paddle_result.errors and tesseract_result.clean_text:
            warnings.extend(paddle_result.errors)
        else:
            errors.extend(paddle_result.errors)
        if tesseract_result.errors and paddle_result.clean_text:
            warnings.extend(tesseract_result.errors)
        else:
            errors.extend(tesseract_result.errors)
        return EngineOCRResult(
            raw_text=raw_text,
            clean_text=chosen_text,
            confidence=confidence,
            errors=errors,
            warnings=warnings,
        )
