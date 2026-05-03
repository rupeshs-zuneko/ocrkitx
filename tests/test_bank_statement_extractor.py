from ocrkitx.extractors.bank_statement import BankStatementExtractor


def test_bank_statement_extractor_finds_account_and_transaction():
    text = """
    Example Bank
    Account Holder: Rupesh Shinde
    Account Number: 1234567890
    IFSC: HDFC0001234
    From: 01/01/2025 To: 31/01/2025
    01/01/2025 01/01/2025 Salary Credit 100000.00 150000.00 Cr
    """

    data = BankStatementExtractor(source="pdfplumber").extract(text)

    assert data["account"]["account_holder"].value == "Rupesh Shinde"
    assert data["account"]["account_number"].value == "1234567890"
    assert data["account"]["ifsc_code"].valid is True
    assert data["account"]["statement_from"].value == "2025-01-01"
    assert data["transactions"][0]["credit"] == 100000.00
    assert data["summary"]["transaction_count"] == 1
