from ocrkitx.normalizers.transaction import normalize_transactions


def test_transaction_normalizer_merges_multiline_description_and_summary():
    rows = [
        {
            "post_date": "01/01/2025",
            "value_date": "01/01/2025",
            "description": "NEFT CREDIT",
            "credit": "1,000.00",
            "balance": "5,000.00",
            "balance_type": "Cr",
        },
        {"description": "Salary January"},
    ]

    transactions, summary, warnings = normalize_transactions(rows)

    assert transactions[0]["description"] == "NEFT CREDIT Salary January"
    assert summary["total_credit"] == 1000.0
    assert summary["transaction_count"] == 1
    assert warnings == []
