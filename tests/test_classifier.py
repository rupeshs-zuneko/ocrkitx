from ocrkitx.classifier import DocumentClassifier


def test_document_classifier_detects_invoice():
    assert DocumentClassifier().classify("Tax Invoice\nInvoice No: INV-1") == "invoice"


def test_document_classifier_detects_bank_statement():
    assert DocumentClassifier().classify("Statement of Account\nTransaction Summary") == "bank_statement"


def test_document_classifier_defaults_to_generic():
    assert DocumentClassifier().classify("Some ordinary letter") == "generic"
