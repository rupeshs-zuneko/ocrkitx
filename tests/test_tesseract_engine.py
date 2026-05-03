from pathlib import Path

from ocrkitx.engines.tesseract_engine import TesseractEngine


def test_tesseract_engine_reports_pdf_as_not_yet_supported():
    result = TesseractEngine().extract(Path("invoice.pdf"))

    assert result.confidence == 0.0
    assert result.raw_text == ""
    assert result.errors


def test_tesseract_confidence_ignores_invalid_and_negative_scores():
    engine = TesseractEngine()

    confidence = engine._average_confidence(["95", "-1", "bad", 85])

    assert confidence == 0.9
