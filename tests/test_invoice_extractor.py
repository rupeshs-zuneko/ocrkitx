from ocrkitx.extractors.invoice import InvoiceExtractor


def test_invoice_extractor_finds_core_fields():
    text = """
    Shinde Logistics Pvt Ltd
    Tax Invoice
    Invoice No: INV-2026/014
    Invoice Date: 29/04/2026
    GSTIN: 27ABCDE1234F1Z5
    Vehicle No: MH 12 AB 1234
    Grand Total: INR 12,450.50
    """

    fields = InvoiceExtractor(source="tesseract").extract(text)

    assert fields["vendor_name"].value == "Shinde Logistics Pvt Ltd"
    assert fields["seller_name"].value == "Shinde Logistics Pvt Ltd"
    assert fields["invoice_number"].value == "INV-2026/014"
    assert fields["invoice_date"].value == "2026-04-29"
    assert fields["gst_number"].value == "27ABCDE1234F1Z5"
    assert fields["seller_gstin"].value == "27ABCDE1234F1Z5"
    assert fields["vehicle_number"].value == "MH12AB1234"
    assert fields["amount"].value == 12450.50
    assert fields["total_amount"].value == 12450.50


def test_invoice_extractor_flags_invalid_gst():
    text = "Invoice No: A123\nGSTIN: 27BAD\nTotal: 100"

    fields = InvoiceExtractor().extract(text)

    assert "gst_number" not in fields
    assert fields["amount"].valid is True


def test_invoice_extractor_handles_real_sample_labels():
    text = """
    INVOICE
    Vendor: ABC Metals Pvt Ltd
    Invoice No: INV-2026-001
    Document Date: 2026-03-24
    Invoice Amount: 145000
    Currency: INR
    Vehicle No: MH12AB1234
    """

    fields = InvoiceExtractor().extract(text)

    assert fields["vendor_name"].value == "ABC Metals Pvt Ltd"
    assert fields["invoice_date"].value == "2026-03-24"
    assert fields["amount"].value == 145000.0


def test_invoice_extractor_prefers_final_total_amount():
    text = """
    TAX INVOICE
    Vendor: ABC Metals Pvt Ltd
    Invoice No: INV-2026-001
    Document Date: 2026-03-24
    Invoice Amount: INR 145000
    GST (18%): INR 26100
    Total Amount; INR 171100
    """

    fields = InvoiceExtractor().extract(text)

    assert fields["amount"].value == 171100.0


def test_invoice_extractor_extracts_item_rows():
    text = "Hot Rolled Steel Coil 7208 25.5 MT 5000 127500"

    items = InvoiceExtractor().extract_items(text)

    assert items[0]["description"] == "Hot Rolled Steel Coil"
    assert items[0]["hsn_sac"] == "7208"
    assert items[0]["quantity"] == 25.5
    assert items[0]["unit"] == "MT"
    assert items[0]["amount"] == 127500.0


def test_invoice_extractor_handles_easyocr_split_total_and_rejects_remark_invoice():
    text = """
    Invoice Na;
    0S1925081950
    Remark:
    Total Value in INA
    Value (INR)
    10,72,030.00
    """

    fields = InvoiceExtractor().extract(text)

    assert fields["invoice_number"].value == "0S1925081950"
    assert fields["total_amount"].value == 1072030.0


def test_invoice_extractor_handles_paddle_ref_no_and_total_before_label():
    text = """
    Ref No.
    DS1925081950 Date
    31.12.2025
    Invoice No.
    10,72,030.00
    Total Value in INR Ten lakh seventy two thousand thirty Only
    Value (INR)
    """

    fields = InvoiceExtractor().extract(text)

    assert fields["invoice_number"].value == "DS1925081950"
    assert fields["invoice_date"].value == "2025-12-31"
    assert fields["total_amount"].value == 1072030.0


def test_invoice_extractor_gets_buyer_from_invoice_to_not_footer_buyer_word():
    text = """
    Invoice To (13130)
    Address of Delivery (13130)
    AMIT METALIKS LIMITED
    AMIT METALIKS LIMITED
    consideration directly or indirectly from the buyer
    obtained weight recorded at our weighbridge is final
    """

    fields = InvoiceExtractor().extract(text)

    assert fields["buyer_name"].value == "AMIT METALIKS LIMITED"


def test_invoice_extractor_handles_ocr_amount_dots_and_tax_sum():
    text = """
    Basic Amount
    904.550.00
    CGST: 81,765.00 SGST: 81,765.00
    Value (INR)
    10,72,030.00
    """

    fields = InvoiceExtractor().extract(text)

    assert fields["subtotal"].value == 904550.0
    assert fields["tax_amount"].value == 163530.0
    assert fields["total_amount"].value == 1072030.0


def test_invoice_extractor_sums_split_cgst_sgst_lines():
    text = """
    CGST
    Rs EIGHTY ONE THOUSAND SEVEN HUNDRED SIXTY FIVE Only
    81,765.00
    SGST
    9.000%
    81,765.00
    """

    fields = InvoiceExtractor(source="paddle").extract(text)

    assert fields["tax_amount"].value == 163530.0
    assert fields["tax_amount"].raw_value == "81,765.00 + 81,765.00"


def test_invoice_extractor_infers_equal_cgst_sgst_when_one_numeric_side_is_visible():
    text = """
    CGST
    Rs EIGHTY ONE THOUSAND SEVEN HUNDRED SIXTY FIVE Only
    SGST
    9.000%
    81,765.00
    """

    fields = InvoiceExtractor(source="paddle").extract(text)

    assert fields["tax_amount"].value == 163530.0
    assert fields["tax_amount"].raw_value == "81,765.00 x 2"


def test_invoice_extractor_prefers_total_rs_over_subtotal_and_item_amount():
    text = """
    1 Thermex Royalty 997336 1.00 12,500.00 18% 2,250.00 12,500.00
    Sub Total 12,500.00
    IGST18 (18%) 2,250.00
    Total Rs.14,750.00
    Balance Due Rs.14,750.00
    """

    fields = InvoiceExtractor().extract(text)

    assert fields["subtotal"].value == 12500.0
    assert fields["tax_amount"].value == 2250.0
    assert fields["total_amount"].value == 14750.0


def test_invoice_fields_include_raw_normalized_and_evidence():
    text = "Tax Invoice Date : 01/02/2026\nTotal Rs.14,750.00"

    fields = InvoiceExtractor(source="pdfplumber").extract(text)

    assert fields["invoice_date"].raw_value == "01/02/2026"
    assert fields["invoice_date"].normalized_value == "2026-02-01"
    assert fields["invoice_date"].evidence[0]["text"] == "01/02/2026"
    assert fields["total_amount"].raw_value == "14,750.00"
    assert fields["total_amount"].normalized_value == 14750.0
    assert fields["total_amount"].evidence[0]["engine"] == "pdfplumber"
