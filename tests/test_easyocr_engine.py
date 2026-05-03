from pathlib import Path

from ocrkitx.engines.easyocr_engine import EasyOCREngine


def test_easyocr_engine_reports_unsupported_non_image():
    result = EasyOCREngine().extract(Path("sample.pdf"))

    assert result.confidence == 0.0
    assert result.errors
