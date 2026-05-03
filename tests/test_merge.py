from ocrkitx.merge.field_merge import FieldMerger
from ocrkitx.merge.table_merge import TableMerger
from ocrkitx.models import FieldResult


def test_field_merger_marks_matching_values_as_both():
    merged = FieldMerger().merge(
        {"invoice_number": FieldResult("INV-1", 0.8, "paddle")},
        {"invoice_number": FieldResult("INV-1", 0.7, "tesseract")},
    )

    assert merged["invoice_number"].source == "both"
    assert merged["invoice_number"].confidence > 0.8


def test_table_merger_deduplicates_rows():
    row = {"description": "Steel", "quantity": 1, "amount": 100}

    merged = TableMerger().merge([row], [dict(row)])

    assert merged == [row]
