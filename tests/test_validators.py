from ocrkitx.validators.amount import is_valid_amount, normalize_amount
from ocrkitx.validators.date import is_valid_date, normalize_date
from ocrkitx.validators.gst import is_valid_gst


def test_date_validation_and_normalization():
    assert normalize_date("29/04/2026") == "2026-04-29"
    assert is_valid_date("2026-04-29") is True
    assert is_valid_date("99/99/2026") is False


def test_amount_validation_and_normalization():
    assert normalize_amount("12,450.50") == 12450.50
    assert normalize_amount("10,72,030.00") == 1072030.0
    assert normalize_amount("81765,2") == 81765.2
    assert is_valid_amount("0") is True
    assert is_valid_amount("abc") is False


def test_gst_validation():
    assert is_valid_gst("27ABCDE1234F1Z5") is True
    assert is_valid_gst("27BAD") is False
