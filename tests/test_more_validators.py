from ocrkitx.validators import is_valid_hsn_sac, is_valid_pan


def test_pan_validator():
    assert is_valid_pan("AACCD1133E")
    assert not is_valid_pan("AACCD113")


def test_hsn_sac_validator():
    assert is_valid_hsn_sac("72031000")
    assert not is_valid_hsn_sac("HSN7203")
