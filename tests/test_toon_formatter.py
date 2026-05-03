from ocrkitx.formatters.toon_formatter import ToonFormatter
from ocrkitx.models import FieldResult, OCRResult


def test_toon_formatter_outputs_compact_nested_text():
    result = OCRResult(
        success=True,
        document_type="invoice",
        source_type="image",
        engine="easyocr",
        fields={"total_amount": FieldResult(1072030.0, 0.8, "easyocr")},
        confidence={"overall": 0.52},
        warnings=["manual_review"],
        review_required=True,
    )

    toon = ToonFormatter().format(result)

    assert "success: true" in toon
    assert "fields:" in toon
    assert "total_amount:" in toon
    assert "value: 1072030.0" in toon
    assert "- manual_review" in toon
