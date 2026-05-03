from ocrkitx.extractors.key_value import KeyValueExtractor


def test_key_value_extractor_finds_generic_inline_pairs():
    text = """
    Truck No: WB3981727
    Mode of Transport: DUMPER
    Bank Name: ICICI Bank
    """

    pairs = KeyValueExtractor().extract(text, source="paddle")

    assert pairs["Truck No"]["value"] == "WB3981727"
    assert pairs["Truck No"]["raw_value"] == "WB3981727"
    assert pairs["Truck No"]["normalized_value"] == "WB3981727"
    assert pairs["Truck No"]["evidence"][0]["text"] == "Truck No: WB3981727"
    assert pairs["Mode of Transport"]["value"] == "DUMPER"
    assert pairs["Bank Name"]["source"] == "paddle"


def test_key_value_extractor_finds_label_next_line_pairs():
    text = """
    Invoice No.
    DS1925081950
    Total Value in INR
    10,72,030.00
    """

    pairs = KeyValueExtractor().extract(text, source="ocr")

    assert pairs["Invoice No."]["value"] == "DS1925081950"
    assert pairs["Total Value in INR"]["value"] == "10,72,030.00"


def test_key_value_extractor_avoids_title_to_sentence_noise():
    text = """
    METALICS
    Wholly Owned Subsidiary of Example Limited
    Invoice No.
    A12345
    """

    pairs = KeyValueExtractor().extract(text)

    assert "METALICS" not in pairs
    assert pairs["Invoice No."]["value"] == "A12345"


def test_key_value_extractor_rejects_address_like_labels():
    text = """
    West Bengal, India: GSTIN: 19AACCD1133E1Z6
    Durgapur - 713215
    Raturia Industrial Area: Bardhaman
    GSTIN: 19AACCD1133E1Z6
    """

    pairs = KeyValueExtractor().extract(text)

    assert "West Bengal, India" not in pairs
    assert "Durgapur - 713215" not in pairs
    assert "Raturia Industrial Area" not in pairs
    assert pairs["GSTIN"]["value"] == "19AACCD1133E1Z6"


def test_key_value_extractor_splits_multiple_pairs_on_one_line():
    text = "Tax Invoice # : HK/2025-26/1785 Place Of Supply : West Bengal (19)"

    pairs = KeyValueExtractor().extract(text)

    assert pairs["Tax Invoice #"]["value"] == "HK/2025-26/1785"
    assert pairs["Place Of Supply"]["value"] == "West Bengal (19)"


def test_key_value_extractor_reads_simple_pipe_pair():
    text = "IFSC Code | HDFC0000835"

    pairs = KeyValueExtractor().extract(text)

    assert pairs["IFSC Code"]["value"] == "HDFC0000835"


def test_key_value_extractor_keeps_unknown_field_like_labels():
    text = """
    Delivery Terms: Ex-Works
    Vehicle Type: Truck
    Contact Person: Rahul Sharma
    """

    pairs = KeyValueExtractor().extract(text)

    assert pairs["Delivery Terms"]["value"] == "Ex-Works"
    assert pairs["Delivery Terms"]["confidence_level"] in {"medium", "high"}
    assert pairs["Vehicle Type"]["value"] == "Truck"
    assert pairs["Contact Person"]["value"] == "Rahul Sharma"


def test_key_value_extractor_excludes_low_candidates_by_default():
    text = "before 15th of the current month.: Please make payments by NEFT/RTGS"

    pairs = KeyValueExtractor().extract(text)
    debug_pairs = KeyValueExtractor().extract(text, include_low=True, min_confidence="low")

    assert "before 15th of the current month." not in pairs
    assert "before 15th of the current month." in debug_pairs
    assert debug_pairs["before 15th of the current month."]["confidence_level"] == "low"


def test_key_value_extractor_rejects_notes_and_paragraph_lines():
    text = """
    before 15th of the current month.
    Please make payments by NEFT/RTGS and send
    Notes Balance Due Rs.14,750.00
    """

    pairs = KeyValueExtractor().extract(text)

    assert "before 15th of the current month." not in pairs
    assert "Please make payments by NEFT/RTGS and send" not in pairs
    assert "Notes Balance Due Rs.14,750.00" not in pairs


def test_key_value_extractor_accepts_business_labels_only():
    text = """
    Tax Invoice # : HK/2025-26/1785 Place Of Supply : West Bengal (19)
    Balance Due: Rs.14,750.00
    IFSC Code HDFC0000835 Authorised Signature: Sub Total 12,500.00
    """

    pairs = KeyValueExtractor().extract(text)

    assert pairs["Tax Invoice #"]["value"] == "HK/2025-26/1785"
    assert pairs["Place Of Supply"]["value"] == "West Bengal (19)"
    assert pairs["Balance Due"]["value"] == "Rs.14,750.00"
    assert "IFSC Code HDFC0000835 Authorised Signature" not in pairs


def test_key_value_extractor_uses_visual_lines_without_pairing_address_to_gstin():
    lines = [
        {"text": "West Bengal, India", "page": 1, "bbox": [10, 10, 100, 20]},
        {"text": "GSTIN: 19AACCD1133E1Z6", "page": 1, "bbox": [10, 25, 150, 35]},
    ]

    pairs = KeyValueExtractor().extract("", source="pdfplumber", lines=lines)

    assert "West Bengal, India" not in pairs
    assert pairs["GSTIN"]["value"] == "19AACCD1133E1Z6"
    assert pairs["GSTIN"]["evidence"][0]["bbox"] == [10, 25, 150, 35]
