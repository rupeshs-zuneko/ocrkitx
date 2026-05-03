from ocrkitx.layout import LayoutBuilder


def test_layout_builder_classifies_invoice_sections():
    blocks = LayoutBuilder().build_blocks(
        "\n".join(
            [
                "TAX INVOICE",
                "Invoice To AMIT METALIKS LIMITED",
                "Description Quantity Rate Amount",
                "Total Value in INR 10,72,030.00",
                "Authorised Signatory",
            ]
        )
    )

    types = [block["type"] for block in blocks]
    assert "header" in types
    assert "party" in types
    assert "table" in types
    assert "totals" in types
    assert "footer" in types
