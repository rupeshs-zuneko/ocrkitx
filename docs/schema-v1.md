# OCRKitX Result Schema v1

`ocrkitx` returns one standard result object for JSON output.

## Top-level keys

- `success`: extraction completed without fatal errors.
- `document_type`: `invoice`, `bank_statement`, `generic`, or classifier result from `auto`.
- `source_type`: `digital_pdf`, `scanned_pdf`, `image`, or `unknown`.
- `engine`: extraction engine used, such as `pdfplumber`, `paddle`, `tesseract`, `easyocr`, or `hybrid`.
- `fields`: trusted targeted or document-specific fields.
- `all_fields`: optional discovered fields when discovery mode is enabled.
- `key_values`: simplified map of targeted fields or discovered key-values.
- `items`: invoice line items when available.
- `account`: bank statement account fields.
- `transactions`: bank statement transactions.
- `tables`: extracted table regions.
- `pages`: page-wise text/table/confidence metadata.
- `blocks`: layout blocks.
- `confidence`: overall confidence summary.
- `warnings`: recoverable extraction issues.
- `errors`: fatal extraction issues.
- `review_required`: true when missing or low-confidence required data needs human review.
- `debug`: optional trace details when `debug=True`.

## Field object

```json
{
  "value": "INV-100",
  "raw_value": "INV-100",
  "normalized_value": "INV-100",
  "confidence": 0.82,
  "confidence_level": "high",
  "source": "pdfplumber",
  "method": "normalized_field_reuse",
  "valid": true,
  "error": null,
  "null_reason": null,
  "review_required": false,
  "evidence": [
    {
      "page": 1,
      "bbox": null,
      "text": "Invoice No: INV-100",
      "engine": "pdfplumber",
      "score": 0.82
    }
  ]
}
```

## Production vs discovery

Use `fields=[...]` or `preset=...` for production. This keeps `fields` and `key_values` limited to requested data.

Use `all_fields=True` for discovery and debugging of unfamiliar document formats.
