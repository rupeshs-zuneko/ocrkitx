from ocrkitx import OCRKit


def test_fields_list_extracts_only_requested_fields():
    kit = OCRKit(engine="tesseract")
    result = kit._extract_from_text(
        text="Invoice No: INV-100\nPO Number: PO-55\nGrand Total: Rs.1,250.00\nGSTIN: 19AACCD1133E1Z6",
        document_type="invoice",
        source_type="digital_pdf",
        engine="pdfplumber",
        confidence=0.95,
        requested_fields=["invoice_number", "po_number"],
    )
    data = result.to_dict()

    assert set(data["fields"]) == {"invoice_number", "po_number"}
    assert data["fields"]["invoice_number"]["value"] == "INV-100"
    assert data["fields"]["po_number"]["value"] == "PO-55"
    assert set(data["key_values"]) == {"invoice_number", "po_number"}


def test_fields_list_can_disable_discovery_noise_by_default():
    kit = OCRKit(engine="tesseract")
    result = kit._extract_from_text(
        text="Invoice No: INV-100\nWest Bengal, India: GSTIN: 19AACCD1133E1Z6",
        document_type="invoice",
        source_type="digital_pdf",
        engine="pdfplumber",
        confidence=0.95,
        requested_fields=["invoice_number"],
        all_fields=False,
    )
    data = result.to_dict()

    assert set(data["fields"]) == {"invoice_number"}
    assert "West Bengal, India" not in data["key_values"]
    assert data["all_fields"] == []


def test_missing_required_requested_field_sets_review_required():
    kit = OCRKit(engine="tesseract")
    result = kit._extract_from_text(
        text="Invoice No: INV-100",
        document_type="invoice",
        source_type="digital_pdf",
        engine="pdfplumber",
        confidence=0.95,
        requested_fields=["invoice_number", "po_number"],
    )
    data = result.to_dict()

    assert data["fields"]["po_number"]["value"] is None
    assert "po_number_missing" in data["warnings"]
    assert data["review_required"] is True


def test_optional_missing_requested_field_does_not_force_review():
    kit = OCRKit(engine="tesseract")
    result = kit._extract_from_text(
        text="Invoice No: INV-100",
        document_type="invoice",
        source_type="digital_pdf",
        engine="pdfplumber",
        confidence=0.95,
        requested_fields={"po_number": {"required": False}},
    )
    data = result.to_dict()

    assert data["fields"]["po_number"]["value"] is None
    assert "po_number_missing" not in data["warnings"]
    assert data["review_required"] is False


def test_custom_alias_field_works_without_registry_entry():
    kit = OCRKit(engine="tesseract")
    result = kit._extract_from_text(
        text="Vehicle Type: Truck",
        document_type="invoice",
        source_type="digital_pdf",
        engine="pdfplumber",
        confidence=0.95,
        requested_fields={"vehicle_type": {"type": "text", "aliases": ["Vehicle Type", "Truck Type"]}},
    )
    data = result.to_dict()

    assert data["fields"]["vehicle_type"]["value"] == "Truck"
    assert data["fields"]["vehicle_type"]["method"] == "targeted_alias_layout_pairing"


def test_preset_invoice_basic_expands_fields():
    kit = OCRKit(engine="tesseract")
    result = kit._extract_from_text(
        text="Invoice No: INV-100\nInvoice Date: 01/02/2026\nGrand Total: Rs.1,250.00\nBill To: ACME LTD\nSeller: SUPPLIER LTD",
        document_type="invoice",
        source_type="digital_pdf",
        engine="pdfplumber",
        confidence=0.95,
        preset="invoice_basic",
    )
    data = result.to_dict()

    assert set(data["fields"]) == {"invoice_number", "invoice_date", "total_amount", "buyer_name", "seller_name"}
    assert data["fields"]["invoice_number"]["value"] == "INV-100"


def test_no_fields_behavior_remains_backward_compatible():
    kit = OCRKit(engine="tesseract")
    result = kit._extract_from_text(
        text="Invoice No: INV-100\nGrand Total: Rs.1,250.00",
        document_type="invoice",
        source_type="digital_pdf",
        engine="pdfplumber",
        confidence=0.95,
    )
    data = result.to_dict()

    assert "invoice_number" in data["fields"]
    assert data["key_values"]


def test_requested_fields_can_still_enable_discovery_all_fields():
    kit = OCRKit(engine="tesseract")
    result = kit._extract_from_text(
        text="Invoice No: INV-100\nDelivery Terms: Ex-Works",
        document_type="invoice",
        source_type="digital_pdf",
        engine="pdfplumber",
        confidence=0.95,
        requested_fields=["invoice_number"],
        all_fields=True,
    )
    data = result.to_dict()

    assert set(data["key_values"]) == {"invoice_number"}
    assert any(field["label"] == "Delivery Terms" for field in data["all_fields"])
