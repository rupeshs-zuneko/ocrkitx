from ocrkitx.validators.ifsc import is_valid_ifsc


def test_ifsc_validation():
    assert is_valid_ifsc("HDFC0001234") is True
    assert is_valid_ifsc("BAD123") is False
