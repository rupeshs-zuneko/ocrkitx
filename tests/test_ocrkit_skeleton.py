from pathlib import Path

import pytest

from ocrkitx import OCRKit
from ocrkitx.models import OCRResult
from ocrkitx.formatters.json_formatter import JsonFormatter
from ocrkitx.formatters.markdown_formatter import MarkdownFormatter
from ocrkitx.formatters.text_formatter import TextFormatter
from ocrkitx.formatters.toon_formatter import ToonFormatter


def test_ocrkit_rejects_unknown_engine():
    with pytest.raises(ValueError):
        OCRKit(engine="unknown")


def test_extract_rejects_missing_file():
    kit = OCRKit(engine="tesseract")

    with pytest.raises(FileNotFoundError):
        kit.extract(Path("missing.png"))


def test_ocrkit_accepts_auto_document_type():
    OCRKit(engine="tesseract")._validate_document_type("auto")


def test_formatters_return_expected_shapes():
    result = OCRResult(
        success=True,
        document_type="invoice",
        engine="tesseract",
        confidence={"overall": 0.75},
        raw_text="Raw text",
        clean_text="Clean text",
    )

    assert JsonFormatter().format(result)["success"] is True
    assert TextFormatter().format(result) == "Clean text"
    assert "Overall confidence: 0.75" in MarkdownFormatter().format(result)
    assert "document_type: invoice" in ToonFormatter().format(result)
