from ocrkitx.models import FieldResult, OCRResult


def test_invoice_result_schema_includes_new_metadata():
    result = OCRResult(
        success=True,
        document_type="invoice",
        source_type="image",
        engine="tesseract",
        fields={"total_amount": FieldResult(100.0, 0.9, "tesseract")},
        warnings=["invoice_number_missing"],
        review_required=True,
    )

    data = result.to_dict()

    assert data["source_type"] == "image"
    assert data["fields"]["total_amount"]["value"] == 100.0
    assert data["fields"]["total_amount"]["raw_value"] == 100.0
    assert data["fields"]["total_amount"]["normalized_value"] == 100.0
    assert data["fields"]["total_amount"]["null_reason"] is None
    assert data["items"] == []
    assert data["warnings"] == ["invoice_number_missing"]
    assert data["review_required"] is True


def test_bank_result_schema_includes_account_transactions_and_summary():
    result = OCRResult(
        success=True,
        document_type="bank_statement",
        source_type="digital_pdf",
        engine="pdfplumber",
        account={"account_number": FieldResult("123", 0.9, "pdfplumber")},
        transactions=[{"description": "Salary", "credit": 100.0}],
        summary={"transaction_count": 1},
    )

    data = result.to_dict()

    assert data["account"]["account_number"]["value"] == "123"
    assert data["transactions"][0]["description"] == "Salary"
    assert data["summary"]["transaction_count"] == 1


def test_result_schema_includes_pages_blocks_tables_and_debug():
    result = OCRResult(
        success=True,
        document_type="generic",
        source_type="digital_pdf",
        engine="pdfplumber",
        key_values={"Invoice No": {"value": "A1", "confidence": 0.8, "source": "pdfplumber"}},
        pages=[{"page_number": 1, "clean_text": "Hello"}],
        blocks=[{"type": "text", "text": "Hello", "page": 1}],
        tables=[{"page": 1, "rows": [["A"]]}],
        debug={"route_used": "pdfplumber"},
    )

    data = result.to_dict()

    assert data["pages"][0]["page_number"] == 1
    assert data["all_fields"][0]["key"] == "Invoice No"
    assert data["all_fields"][0]["raw_value"] == "A1"
    assert data["all_fields"][0]["normalized_value"] == "A1"
    assert data["key_values"]["Invoice No"]["value"] == "A1"
    assert data["blocks"][0]["type"] == "text"
    assert data["tables"][0]["rows"] == [["A"]]
    assert data["debug"]["route_used"] == "pdfplumber"
