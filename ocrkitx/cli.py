from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from ocrkitx import OCRKit
from ocrkitx.config import SUPPORTED_IMAGE_EXTENSIONS, SUPPORTED_PDF_EXTENSIONS


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if args.command == "extract":
        return _extract(args)
    if args.command == "batch":
        return _batch(args)
    parser.print_help()
    return 2


def _extract(args: argparse.Namespace) -> int:
    kit = _kit(args)
    result = kit.extract(
        args.file,
        document_type=args.type,
        output_format=args.format,
        debug=args.debug,
        fields=_fields(args.fields, args.fields_json),
        preset=args.preset,
        all_fields=args.all_fields,
        all_fields_min_confidence=args.all_fields_min_confidence,
        include_low_confidence=args.include_low_confidence,
    )
    _write_result(result, args.out, args.format)
    return 0


def _batch(args: argparse.Namespace) -> int:
    input_dir = Path(args.input_dir)
    output_dir = Path(args.out_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    files = [
        path
        for path in sorted(input_dir.rglob("*"))
        if path.is_file() and path.suffix.lower() in (SUPPORTED_PDF_EXTENSIONS | SUPPORTED_IMAGE_EXTENSIONS)
    ]
    kit = _kit(args)
    report: list[dict[str, Any]] = []
    for file_path in files:
        try:
            result = kit.extract(
                file_path,
                document_type=args.type,
                output_format=args.format,
                debug=args.debug,
                fields=_fields(args.fields, args.fields_json),
                preset=args.preset,
                all_fields=args.all_fields,
                all_fields_min_confidence=args.all_fields_min_confidence,
                include_low_confidence=args.include_low_confidence,
            )
            out_path = output_dir / f"{file_path.stem}.{_extension(args.format)}"
            _write_result(result, out_path, args.format)
            report.append({"file": str(file_path), "output": str(out_path), "success": True, "error": None})
        except Exception as exc:
            report.append({"file": str(file_path), "output": None, "success": False, "error": str(exc)})
    _write_json(report, output_dir / "batch_report.json")
    return 0 if all(row["success"] for row in report) else 1


def _kit(args: argparse.Namespace) -> OCRKit:
    return OCRKit(engine=args.engine, mode=args.mode, language=args.language, tesseract_cmd=args.tesseract_cmd)


def _fields(fields: str | None, fields_json: str | None):
    if fields_json:
        return json.loads(Path(fields_json).read_text(encoding="utf-8"))
    if fields:
        return [field.strip() for field in fields.split(",") if field.strip()]
    return None


def _write_result(result, out: str | Path | None, output_format: str) -> None:
    if out is None:
        if output_format == "json":
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            print(result)
        return
    out_path = Path(out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if output_format == "json":
        _write_json(result, out_path)
    else:
        out_path.write_text(str(result), encoding="utf-8")


def _write_json(data, path: Path) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def _extension(output_format: str) -> str:
    return {"markdown": "md", "json": "json", "text": "txt", "toon": "toon", "csv": "csv"}[output_format]


def _add_common_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--type", default="auto", choices=["invoice", "bank_statement", "generic", "auto"])
    parser.add_argument("--format", default="json", choices=["json", "markdown", "text", "toon", "csv"])
    parser.add_argument("--engine", default=None, choices=["tesseract", "paddle", "easyocr", "hybrid"])
    parser.add_argument("--mode", default="auto", choices=["auto", "fast", "fallback", "hybrid", "accurate"])
    parser.add_argument("--language", default="eng")
    parser.add_argument("--tesseract-cmd", default=None)
    parser.add_argument("--fields", default=None, help="Comma-separated targeted field names.")
    parser.add_argument("--fields-json", default=None, help="Path to JSON custom field specs.")
    parser.add_argument("--preset", default=None)
    parser.add_argument("--all-fields", action="store_true", default=None)
    parser.add_argument("--all-fields-min-confidence", default="medium", choices=["high", "medium", "low"])
    parser.add_argument("--include-low-confidence", action="store_true")
    parser.add_argument("--debug", action="store_true")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ocrkitx", description="Local-first OCR and structured document extraction.")
    subparsers = parser.add_subparsers(dest="command")

    extract = subparsers.add_parser("extract", help="Extract one PDF/image.")
    extract.add_argument("file")
    extract.add_argument("--out", default=None)
    _add_common_args(extract)

    batch = subparsers.add_parser("batch", help="Extract all supported files in a folder.")
    batch.add_argument("input_dir")
    batch.add_argument("--out-dir", required=True)
    _add_common_args(batch)

    return parser


if __name__ == "__main__":
    raise SystemExit(main())
