from __future__ import annotations

from pathlib import Path
from time import perf_counter
from typing import Literal

from ocrkitx.classifier import DocumentClassifier
from ocrkitx.config import (
    REQUIRED_BANK_FIELDS,
    REQUIRED_INVOICE_FIELDS,
    SUPPORTED_DOCUMENT_TYPES,
    SUPPORTED_OUTPUT_FORMATS,
)
from ocrkitx.engines.easyocr_engine import EasyOCREngine
from ocrkitx.engines.hybrid_engine import HybridEngine
from ocrkitx.engines.paddle_engine import PaddleEngine
from ocrkitx.engines.tesseract_engine import TesseractEngine
from ocrkitx.extractors.bank_statement import BankStatementExtractor
from ocrkitx.extractors.generic import GenericExtractor
from ocrkitx.extractors.invoice import InvoiceExtractor
from ocrkitx.extractors.key_value import KeyValueExtractor
from ocrkitx.extractors.targeted import TargetedFieldExtractor
from ocrkitx.fields.registry import resolve_requested_fields
from ocrkitx.formatters.csv_formatter import CsvFormatter
from ocrkitx.formatters.json_formatter import JsonFormatter
from ocrkitx.formatters.markdown_formatter import MarkdownFormatter
from ocrkitx.formatters.text_formatter import TextFormatter
from ocrkitx.formatters.toon_formatter import ToonFormatter
from ocrkitx.layout import LayoutBuilder
from ocrkitx.models import OCRResult
from ocrkitx.merge.field_merge import FieldMerger
from ocrkitx.preprocess.image_cleaner import ImageCleaner
from ocrkitx.preprocess.pdf_converter import PDFConverter
from ocrkitx.router import FileRouter

EngineName = Literal["tesseract", "paddle", "easyocr", "hybrid"]
ModeName = Literal["auto", "fast", "fallback", "hybrid", "accurate"]
OutputFormat = Literal["json", "text", "markdown", "toon", "csv"]
DocumentType = Literal["invoice", "bank_statement", "generic", "auto"]


class OCRKit:
    """Main public SDK entry point."""

    def __init__(
        self,
        engine: EngineName | None = None,
        mode: ModeName = "auto",
        language: str = "eng",
        tesseract_cmd: str | None = None,
    ) -> None:
        self.engine = engine
        self.mode = mode
        self.language = language
        self.image_cleaner = ImageCleaner()
        self.router = FileRouter()
        self.pdf_converter = PDFConverter()
        self.field_merger = FieldMerger()
        self.classifier = DocumentClassifier()
        self.layout_builder = LayoutBuilder()
        self.key_value_extractor = KeyValueExtractor()
        self.targeted_extractor = TargetedFieldExtractor()

        self._validate_engine()
        self._validate_mode()
        self._tesseract = TesseractEngine(
            language=language,
            tesseract_cmd=tesseract_cmd,
            image_cleaner=self.image_cleaner,
        )
        self._paddle = PaddleEngine(language="en")
        self._easyocr = EasyOCREngine(languages=["en"], gpu=False)
        self._hybrid = HybridEngine(self._paddle, self._tesseract)

    def extract(
        self,
        file: str | Path,
        document_type: DocumentType = "invoice",
        output_format: OutputFormat = "json",
        debug: bool = False,
        fields: list[str] | tuple[str, ...] | dict | None = None,
        preset: str | None = None,
        all_fields: bool | None = None,
        all_fields_min_confidence: Literal["high", "medium", "low"] = "medium",
        include_low_confidence: bool = False,
    ):
        started_at = perf_counter()
        self._validate_document_type(document_type)
        self._validate_output_format(output_format)

        file_path = Path(file)
        if not file_path.exists():
            raise FileNotFoundError(f"Input file does not exist: {file_path}")

        route = self.router.analyze(file_path, mode=self.mode, engine=self.engine)
        requested_document_type = document_type
        targeted_mode = fields is not None or preset is not None
        include_all_fields = (not targeted_mode) if all_fields is None else all_fields

        if route.engine == "pdfplumber":
            document_type = self._resolve_document_type(document_type, route.text)
            result = self._extract_from_text(
                text=route.text,
                document_type=document_type,
                source_type=route.source_type,
                engine="pdfplumber",
                confidence=0.95 if route.text else 0.0,
                metadata={"page_count": route.page_count},
                pages=route.pages or [],
                tables=route.tables or [],
                blocks=route.blocks or [],
                errors=route.errors or [],
                warnings=route.warnings or [],
                all_fields=include_all_fields,
                all_fields_min_confidence=all_fields_min_confidence,
                include_low_confidence=include_low_confidence,
                requested_fields=fields,
                preset=preset,
            )
        elif route.engine == "tesseract":
            result = self._extract_with_engine(
                file_path,
                document_type=document_type,
                source_type=route.source_type,
                engine="tesseract",
                page_count=route.page_count,
                warnings=route.warnings or [],
                errors=route.errors or [],
                all_fields=include_all_fields,
                all_fields_min_confidence=all_fields_min_confidence,
                include_low_confidence=include_low_confidence,
                requested_fields=fields,
                preset=preset,
            )
        elif route.engine == "paddle":
            result = self._extract_with_engine(
                file_path,
                document_type=document_type,
                source_type=route.source_type,
                engine="paddle",
                page_count=route.page_count,
                warnings=route.warnings or [],
                errors=route.errors or [],
                all_fields=include_all_fields,
                all_fields_min_confidence=all_fields_min_confidence,
                include_low_confidence=include_low_confidence,
                requested_fields=fields,
                preset=preset,
            )
        elif route.engine == "easyocr":
            result = self._extract_with_engine(
                file_path,
                document_type=document_type,
                source_type=route.source_type,
                engine="easyocr",
                page_count=route.page_count,
                warnings=route.warnings or [],
                errors=route.errors or [],
                all_fields=include_all_fields,
                all_fields_min_confidence=all_fields_min_confidence,
                include_low_confidence=include_low_confidence,
                requested_fields=fields,
                preset=preset,
            )
        elif route.engine == "hybrid":
            result = self._extract_hybrid(
                file_path,
                document_type=document_type,
                source_type=route.source_type,
                page_count=route.page_count,
                warnings=route.warnings or [],
                errors=route.errors or [],
                all_fields=include_all_fields,
                all_fields_min_confidence=all_fields_min_confidence,
                include_low_confidence=include_low_confidence,
                requested_fields=fields,
                preset=preset,
            )
        else:
            result = OCRResult(
                success=False,
                document_type=document_type,
                source_type=route.source_type,
                engine=route.engine,
                errors=route.errors or [f"Unsupported engine: {route.engine}"],
                warnings=route.warnings or [],
                review_required=True,
            )
        if requested_document_type == "auto" and result.document_type == "auto":
            result.document_type = self._resolve_document_type("auto", result.clean_text)
        if debug:
            result.debug = self._build_debug(
                route=route,
                result=result,
                elapsed=perf_counter() - started_at,
                requested_document_type=requested_document_type,
            )
        return self._format(result, output_format)

    def _extract_with_engine(
        self,
        file_path: Path,
        document_type: str,
        source_type: str,
        engine: str,
        page_count: int = 0,
        warnings: list[str] | None = None,
        errors: list[str] | None = None,
        all_fields: bool = True,
        all_fields_min_confidence: str = "medium",
        include_low_confidence: bool = False,
        requested_fields: list[str] | tuple[str, ...] | dict | None = None,
        preset: str | None = None,
    ) -> OCRResult:
        input_paths, conversion_warnings, conversion_errors = self._ocr_input_paths(file_path, source_type)
        warnings = (warnings or []) + conversion_warnings
        errors = (errors or []) + conversion_errors
        if errors:
            return self._extract_from_text(
                text="",
                document_type=document_type,
                source_type=source_type,
                engine=engine,
                confidence=0.0,
                metadata={"page_count": page_count},
                errors=errors,
                warnings=warnings,
                all_fields=all_fields,
                all_fields_min_confidence=all_fields_min_confidence,
                include_low_confidence=include_low_confidence,
                requested_fields=requested_fields,
                preset=preset,
            )

        if engine == "paddle":
            ocr_output, engine, fallback_warnings = self._best_fallback_output(input_paths)
            warnings = warnings + fallback_warnings
        elif engine == "easyocr":
            ocr_output = self._easyocr.extract_many(input_paths)
        else:
            ocr_output = self._tesseract.extract_many(input_paths)

        return self._extract_from_text(
            text=ocr_output.clean_text,
            document_type=document_type,
            source_type=source_type,
            engine=engine,
            confidence=ocr_output.confidence,
            raw_text=ocr_output.raw_text,
            metadata={"page_count": page_count or len(input_paths)},
            errors=(errors or []) + ocr_output.errors,
            warnings=(warnings or []) + ocr_output.warnings,
            all_fields=all_fields,
            all_fields_min_confidence=all_fields_min_confidence,
            include_low_confidence=include_low_confidence,
            requested_fields=requested_fields,
            preset=preset,
        )

    def _extract_hybrid(
        self,
        file_path: Path,
        document_type: str,
        source_type: str,
        page_count: int = 0,
        warnings: list[str] | None = None,
        errors: list[str] | None = None,
        all_fields: bool = True,
        all_fields_min_confidence: str = "medium",
        include_low_confidence: bool = False,
        requested_fields: list[str] | tuple[str, ...] | dict | None = None,
        preset: str | None = None,
    ) -> OCRResult:
        input_paths, conversion_warnings, conversion_errors = self._ocr_input_paths(file_path, source_type)
        warnings = (warnings or []) + conversion_warnings
        errors = (errors or []) + conversion_errors
        if errors:
            return self._extract_from_text(
                text="",
                document_type=document_type,
                source_type=source_type,
                engine="hybrid",
                confidence=0.0,
                metadata={"page_count": page_count},
                errors=errors,
                warnings=warnings,
                all_fields=all_fields,
                all_fields_min_confidence=all_fields_min_confidence,
                include_low_confidence=include_low_confidence,
                requested_fields=requested_fields,
                preset=preset,
            )

        combined, paddle_output, tesseract_output = self._hybrid.extract_many(input_paths)
        result = self._extract_from_text(
            text=combined.clean_text,
            document_type=document_type,
            source_type=source_type,
            engine="hybrid",
            confidence=combined.confidence,
            raw_text=combined.raw_text,
            metadata={"page_count": page_count or len(input_paths)},
            errors=(errors or []) + combined.errors,
            warnings=(warnings or []) + combined.warnings,
            all_fields=all_fields,
            all_fields_min_confidence=all_fields_min_confidence,
            include_low_confidence=include_low_confidence,
            requested_fields=requested_fields,
            preset=preset,
        )
        if document_type == "invoice" and requested_fields is None and preset is None:
            paddle_fields = InvoiceExtractor(source="paddle").extract(paddle_output.clean_text)
            tesseract_fields = InvoiceExtractor(source="tesseract").extract(tesseract_output.clean_text)
            result.fields.clear()
            result.fields.update(self.field_merger.merge(paddle_fields, tesseract_fields))
        return result

    def _best_fallback_output(self, input_paths: list[Path]):
        warnings = []
        paddle_output = self._paddle.extract_many(input_paths)
        best_output = paddle_output
        best_engine = "paddle"

        if paddle_output.errors or paddle_output.confidence < 0.5:
            warnings.append("paddle_low_confidence_or_failed_trying_tesseract")
            tesseract_output = self._tesseract.extract_many(input_paths)
            if tesseract_output.confidence > best_output.confidence or not best_output.clean_text:
                best_output = tesseract_output
                best_engine = "tesseract"

            if tesseract_output.errors or tesseract_output.confidence < 0.65:
                warnings.append("tesseract_low_confidence_trying_easyocr")
                easyocr_output = self._easyocr.extract_many(input_paths)
                if easyocr_output.confidence > best_output.confidence or not best_output.clean_text:
                    best_output = easyocr_output
                    best_engine = "easyocr"

        return best_output, best_engine, warnings

    def _extract_from_text(
        self,
        text: str,
        document_type: str,
        source_type: str,
        engine: str,
        confidence: float,
        raw_text: str | None = None,
        metadata: dict | None = None,
        pages: list[dict] | None = None,
        tables: list[dict] | None = None,
        blocks: list[dict] | None = None,
        errors: list[str] | None = None,
        warnings: list[str] | None = None,
        all_fields: bool = True,
        all_fields_min_confidence: str = "medium",
        include_low_confidence: bool = False,
        requested_fields: list[str] | tuple[str, ...] | dict | None = None,
        preset: str | None = None,
    ) -> OCRResult:
        document_type = self._resolve_document_type(document_type, text)
        fields = {}
        account = {}
        items = []
        transactions = []
        summary = {}
        extractor_source = engine
        discovered_fields = {}
        key_values = {}
        if all_fields:
            discovered_fields = self.key_value_extractor.extract(
                text,
                source=engine,
                lines=self._key_value_lines_from_pages(pages or [], tables or []),
                min_confidence=all_fields_min_confidence,
                include_low=include_low_confidence,
            )
            key_values = discovered_fields

        if document_type == "invoice":
            invoice_extractor = InvoiceExtractor(source=extractor_source)
            fields = invoice_extractor.extract(text)
            items = invoice_extractor.extract_items(text)
            if requested_fields is None and preset is None:
                warnings = self._invoice_consistency_warnings(warnings or [], fields, items)
                warnings = self._with_missing_field_warnings(warnings or [], fields, REQUIRED_INVOICE_FIELDS)
        elif document_type == "bank_statement":
            bank_data = BankStatementExtractor(source=extractor_source).extract(text)
            account = bank_data["account"]
            transactions = bank_data["transactions"]
            summary = bank_data["summary"]
            warnings = (warnings or []) + bank_data.get("warnings", [])
            if requested_fields is None and preset is None:
                warnings = self._with_missing_field_warnings(warnings or [], account, REQUIRED_BANK_FIELDS)
            if not transactions and requested_fields is None and preset is None:
                warnings.append("bank_transactions_partially_extracted")
        else:
            GenericExtractor().extract(text)
            metadata = dict(metadata or {})
            metadata["page_count"] = metadata.get("page_count", 1 if text else 0)
            metadata["source_type"] = source_type

        if requested_fields is not None or preset is not None:
            specs = resolve_requested_fields(requested_fields, document_type, preset=preset)
            source_fields = fields if document_type != "bank_statement" else account
            targeted = self.targeted_extractor.extract_requested_fields(
                clean_text=text,
                document_type=document_type,
                requested_fields=specs,
                source=engine,
                normalized_fields=source_fields,
                lines=self._key_value_lines_from_pages(pages or [], tables or []),
            )
            fields = targeted if document_type != "bank_statement" else {}
            account = targeted if document_type == "bank_statement" else account
            key_values = self._requested_key_values(targeted)
            warnings = self._requested_field_warnings(warnings or [], targeted, specs)

        review_required = bool(errors or self._needs_review(confidence, warnings or []))
        return OCRResult(
            success=not bool(errors),
            document_type=document_type,
            source_type=source_type,
            engine=engine,
            fields=fields,
            account=account,
            items=items,
            transactions=transactions,
            summary=summary,
            key_values=key_values,
            discovered_fields=discovered_fields,
            include_all_fields=all_fields,
            metadata=metadata or {},
            pages=pages or self._default_pages(text, raw_text, metadata, confidence),
            blocks=blocks or self._default_blocks(text),
            tables=tables or [],
            confidence={"overall": confidence},
            raw_text=raw_text if raw_text is not None else text,
            clean_text=self._clean_text(text),
            errors=errors or [],
            warnings=warnings or [],
            review_required=review_required,
        )

    def _ocr_input_paths(self, file_path: Path, source_type: str) -> tuple[list[Path], list[str], list[str]]:
        if source_type == "scanned_pdf":
            return self.pdf_converter.convert(file_path)
        return [file_path], [], []

    def _format(self, result: OCRResult, output_format: OutputFormat):
        if output_format == "json":
            return JsonFormatter().format(result)
        if output_format == "text":
            return TextFormatter().format(result)
        if output_format == "markdown":
            return MarkdownFormatter().format(result)
        if output_format == "toon":
            return ToonFormatter().format(result)
        if output_format == "csv":
            return CsvFormatter().format(result)
        raise ValueError("output_format must be one of: 'json', 'text', 'markdown', 'toon', 'csv'.")

    def _validate_engine(self) -> None:
        if self.engine is None:
            return
        allowed = {"tesseract", "paddle", "easyocr", "hybrid"}
        if self.engine not in allowed:
            raise ValueError(f"engine must be one of {sorted(allowed)}.")

    def _validate_mode(self) -> None:
        allowed = {"auto", "fast", "fallback", "hybrid", "accurate"}
        if self.mode not in allowed:
            raise ValueError(f"mode must be one of {sorted(allowed)}.")

    def _validate_document_type(self, document_type: str) -> None:
        if document_type not in SUPPORTED_DOCUMENT_TYPES:
            raise ValueError(f"document_type must be one of {sorted(SUPPORTED_DOCUMENT_TYPES)}.")

    def _resolve_document_type(self, document_type: str, text: str) -> str:
        if document_type != "auto":
            return document_type
        return self.classifier.classify(text)

    def _validate_output_format(self, output_format: str) -> None:
        if output_format not in SUPPORTED_OUTPUT_FORMATS:
            raise ValueError(f"output_format must be one of {sorted(SUPPORTED_OUTPUT_FORMATS)}.")

    def _clean_text(self, text: str) -> str:
        lines = [" ".join(line.split()) for line in (text or "").splitlines()]
        return "\n".join(line for line in lines if line)

    def _with_missing_field_warnings(
        self,
        warnings: list[str],
        fields: dict,
        required_fields: set[str],
    ) -> list[str]:
        for field_name in sorted(required_fields):
            if field_name not in fields or fields[field_name].value is None:
                warnings.append(f"{field_name}_missing")
        return warnings

    def _needs_review(self, confidence: float, warnings: list[str]) -> bool:
        return confidence < 0.65 or any(
            warning.endswith("_missing") or warning.endswith("_low_confidence") for warning in warnings
        )

    def _invoice_consistency_warnings(self, warnings: list[str], fields: dict, items: list[dict] | None = None) -> list[str]:
        subtotal = fields.get("subtotal")
        tax = fields.get("tax_amount")
        total = fields.get("total_amount")
        if subtotal and tax and total and all(field.valid for field in [subtotal, tax, total]):
            expected = round(float(subtotal.value) + float(tax.value), 2)
            actual = round(float(total.value), 2)
            if abs(expected - actual) > 1:
                warnings.append("invoice_total_mismatch")
        if items and subtotal and subtotal.valid:
            item_total = round(sum(float(item.get("amount") or 0) for item in items), 2)
            if item_total and abs(item_total - round(float(subtotal.value), 2)) > 1:
                warnings.append("invoice_item_total_mismatch")
        return warnings

    def _default_pages(
        self,
        text: str,
        raw_text: str | None,
        metadata: dict | None,
        confidence: float,
    ) -> list[dict]:
        page_count = (metadata or {}).get("page_count", 1 if text else 0)
        if page_count <= 0:
            return []
        return [
            {
                "page_number": 1,
                "raw_text": raw_text if raw_text is not None else text,
                "clean_text": self._clean_text(text),
                "tables": [],
                "confidence": confidence,
            }
        ]

    def _key_value_lines_from_pages(self, pages: list[dict], tables: list[dict]) -> list[dict] | None:
        visual_lines = []
        for page in pages:
            for line in page.get("visual_lines", []) or []:
                if line.get("text"):
                    visual_lines.append(line)
        for table in tables:
            for row in table.get("rows", []) or []:
                cells = [str(cell).strip() for cell in row if cell is not None and str(cell).strip()]
                if len(cells) == 2:
                    visual_lines.append(
                        {
                            "text": f"{cells[0]} | {cells[1]}",
                            "page": table.get("page", 1),
                            "bbox": table.get("bbox"),
                            "source": table.get("source", "pdfplumber"),
                        }
                    )
        return visual_lines or None

    def _requested_key_values(self, fields: dict) -> dict:
        key_values = {}
        for name, field in fields.items():
            if field.value is None:
                continue
            key_values[name] = {
                "key": name,
                "label": name,
                "value": field.value,
                "raw_value": field.raw_value,
                "normalized_value": field.normalized_value,
                "normalized_label": name,
                "confidence": field.confidence,
                "confidence_level": field.confidence_level,
                "method": field.method,
                "source": field.source,
                "valid": field.valid,
                "error": field.error,
                "null_reason": field.null_reason,
                "evidence": field.evidence,
                "review_required": field.review_required,
            }
        return key_values

    def _requested_field_warnings(self, warnings: list[str], fields: dict, specs: dict) -> list[str]:
        for name, spec in specs.items():
            field = fields.get(name)
            if not field or field.value is None:
                if spec.required:
                    warnings.append(f"{name}_missing")
            elif field.review_required and spec.required:
                warnings.append(f"{name}_low_confidence")
        return warnings

    def _default_blocks(self, text: str) -> list[dict]:
        return self.layout_builder.build_blocks(text, page=1)

    def _build_debug(self, route, result: OCRResult, elapsed: float, requested_document_type: str) -> dict:
        low_confidence_fields = [
            name for name, field in result.fields.items() if field.confidence < 0.7 or not field.valid
        ]
        low_confidence_fields.extend(
            name for name, field in result.account.items() if field.confidence < 0.7 or not field.valid
        )
        return {
            "source_type": result.source_type,
            "route_used": route.engine,
            "engine_used": result.engine,
            "requested_document_type": requested_document_type,
            "resolved_document_type": result.document_type,
            "ocr_time_seconds": round(elapsed, 4),
            "pages_processed": result.metadata.get("page_count", len(result.pages)),
            "low_confidence_fields": sorted(set(low_confidence_fields)),
            "warnings": result.warnings,
        }
