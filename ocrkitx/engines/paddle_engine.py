from __future__ import annotations

import os
import inspect
from pathlib import Path
from statistics import mean

from ocrkitx.engines.tesseract_engine import EngineOCRResult


class PaddleEngine:
    supported_image_extensions = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}

    def __init__(self, language: str = "en") -> None:
        self.language = language
        self._ocr = None

    def extract(self, file_path: str | Path) -> EngineOCRResult:
        path = Path(file_path)
        if path.suffix.lower() not in self.supported_image_extensions:
            return EngineOCRResult(
                raw_text="",
                clean_text="",
                confidence=0.0,
                errors=["PaddleOCR supports image files only. Convert PDFs to images first."],
            )

        try:
            ocr = self._get_ocr()
        except ImportError as exc:
            return EngineOCRResult(
                raw_text="",
                clean_text="",
                confidence=0.0,
                errors=[f"Missing PaddleOCR dependency: {exc}"],
                warnings=["paddle_not_installed_falling_back_to_tesseract"],
            )
        except Exception as exc:
            return EngineOCRResult(
                raw_text="",
                clean_text="",
                confidence=0.0,
                errors=[f"PaddleOCR initialization failed: {exc}"],
            )

        try:
            output = self._run_ocr(ocr, path)
        except Exception as exc:
            return EngineOCRResult(
                raw_text="",
                clean_text="",
                confidence=0.0,
                errors=[f"PaddleOCR failed: {exc}"],
            )

        lines, confidences = self._parse_output(output)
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

    def _get_ocr(self):
        if self._ocr is None:
            cache_dir = Path.cwd() / ".ocrkitx_paddlex_cache"
            cache_dir.mkdir(parents=True, exist_ok=True)
            os.environ.setdefault("PADDLE_PDX_CACHE_HOME", str(cache_dir))
            os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
            os.environ.setdefault("FLAGS_use_onednn", "0")
            os.environ.setdefault("FLAGS_use_mkldnn", "0")
            os.environ.setdefault("FLAGS_enable_pir_api", "0")
            os.environ.setdefault("FLAGS_enable_pir_in_executor", "0")

            from paddleocr import PaddleOCR

            self._ocr = self._create_ocr(PaddleOCR)
        return self._ocr

    def _create_ocr(self, paddle_ocr_class):
        parameters = inspect.signature(paddle_ocr_class).parameters
        supports_v2 = "use_angle_cls" in parameters or any(
            parameter.kind == inspect.Parameter.VAR_KEYWORD for parameter in parameters.values()
        )
        if supports_v2:
            try:
                return paddle_ocr_class(use_angle_cls=True, lang=self.language, show_log=False)
            except TypeError:
                pass
        return paddle_ocr_class(
            lang=self.language,
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
        )

    def _run_ocr(self, ocr, path: Path):
        if hasattr(ocr, "predict"):
            try:
                return ocr.predict(str(path))
            except TypeError:
                pass
        try:
            return ocr.ocr(str(path), cls=True)
        except TypeError:
            return ocr.ocr(str(path))

    def _parse_output(self, output) -> tuple[list[str], list[float]]:
        lines = []
        confidences = []
        for page in output or []:
            if isinstance(page, dict):
                texts = page.get("rec_texts") or []
                scores = page.get("rec_scores") or []
                for text, confidence in zip(texts, scores):
                    if text:
                        lines.append(str(text))
                    try:
                        confidences.append(float(confidence))
                    except (TypeError, ValueError):
                        continue
                continue
            if hasattr(page, "json"):
                try:
                    data = page.json
                    if callable(data):
                        data = data()
                    if isinstance(data, dict):
                        result = data.get("res", data)
                        texts = result.get("rec_texts") or []
                        scores = result.get("rec_scores") or []
                        for text, confidence in zip(texts, scores):
                            if text:
                                lines.append(str(text))
                            try:
                                confidences.append(float(confidence))
                            except (TypeError, ValueError):
                                continue
                        continue
                except Exception:
                    pass
            for item in page or []:
                if not item or len(item) < 2:
                    continue
                text_info = item[1]
                if not text_info or len(text_info) < 2:
                    continue
                text, confidence = text_info[0], text_info[1]
                if text:
                    lines.append(str(text))
                try:
                    confidences.append(float(confidence))
                except (TypeError, ValueError):
                    continue
        return lines, confidences

    def _clean_text(self, text: str) -> str:
        lines = [" ".join(line.split()) for line in text.splitlines()]
        return "\n".join(line for line in lines if line)
