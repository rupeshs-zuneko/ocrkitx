from __future__ import annotations

from pathlib import Path
from typing import Any


class PDFTableExtractor:
    def extract(self, file_path: str | Path) -> tuple[list[list[list[Any]]], list[str], list[str]]:
        tables, camelot_warnings = self._extract_with_camelot(file_path)
        if tables:
            return tables, camelot_warnings, []

        try:
            import pdfplumber
        except ImportError:
            warnings = camelot_warnings + ["pdfplumber_not_installed"]
            return [], warnings, ["Install PDF support with: pip install -e .[pdf]"]

        tables = []
        try:
            with pdfplumber.open(str(file_path)) as pdf:
                for page in pdf.pages:
                    tables.extend(page.extract_tables() or [])
        except Exception as exc:
            return [], camelot_warnings + ["pdf_table_extraction_failed"], [f"PDF table extraction failed: {exc}"]
        return tables, camelot_warnings, []

    def _extract_with_camelot(self, file_path: str | Path) -> tuple[list[list[list[Any]]], list[str]]:
        try:
            import camelot
        except ImportError:
            return [], ["camelot_not_installed_using_pdfplumber"]

        try:
            extracted = camelot.read_pdf(str(file_path), pages="all")
        except Exception:
            return [], ["camelot_failed_using_pdfplumber"]

        tables: list[list[list[Any]]] = []
        for table in extracted:
            try:
                tables.append(table.df.values.tolist())
            except Exception:
                continue
        return tables, []
