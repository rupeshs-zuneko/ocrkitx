from __future__ import annotations


SUPPORTED_DOCUMENT_TYPES = {"invoice", "bank_statement", "generic", "auto"}
SUPPORTED_OUTPUT_FORMATS = {"json", "markdown", "text", "toon", "csv"}
SUPPORTED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}
SUPPORTED_PDF_EXTENSIONS = {".pdf"}

REQUIRED_INVOICE_FIELDS = {"invoice_number", "invoice_date", "total_amount"}
REQUIRED_BANK_FIELDS = {"account_number", "statement_from", "statement_to"}
