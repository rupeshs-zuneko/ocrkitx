from __future__ import annotations

from pathlib import Path
import tempfile


class PDFConverter:
    """Converts PDF pages to temporary PNG images for OCR."""

    def __init__(self, dpi: int = 300) -> None:
        self.dpi = dpi

    def convert(self, file_path: str | Path) -> tuple[list[Path], list[str], list[str]]:
        paths, warnings, errors = self._convert_with_pypdfium2(file_path)
        if paths or errors:
            return paths, warnings, errors
        return self._convert_with_pdf2image(file_path)

    def _convert_with_pypdfium2(self, file_path: str | Path) -> tuple[list[Path], list[str], list[str]]:
        try:
            import pypdfium2 as pdfium
        except ImportError:
            return [], ["pypdfium2_not_installed"], []

        output_dir = Path(tempfile.mkdtemp(prefix="ocrkitx_pdf_"))
        try:
            pdf = pdfium.PdfDocument(str(file_path))
            scale = self.dpi / 72
            paths = []
            for index in range(len(pdf)):
                page = pdf[index]
                bitmap = page.render(scale=scale)
                image = bitmap.to_pil()
                image_path = output_dir / f"page_{index + 1}.png"
                image.save(image_path, "PNG")
                paths.append(image_path)
            return paths, [], []
        except Exception as exc:
            return [], ["pdfium_conversion_failed"], [f"PDF conversion failed with pypdfium2: {exc}"]

    def _convert_with_pdf2image(self, file_path: str | Path) -> tuple[list[Path], list[str], list[str]]:
        try:
            from pdf2image import convert_from_path
        except ImportError:
            return [], ["pdf2image_not_installed"], ["Install PDF support with: pip install -e .[pdf]"]

        output_dir = Path(tempfile.mkdtemp(prefix="ocrkitx_pdf_"))
        try:
            pages = convert_from_path(str(file_path), dpi=self.dpi)
        except Exception as exc:
            return [], ["pdf_to_image_conversion_failed"], [f"PDF conversion failed: {exc}"]

        paths = []
        for index, page in enumerate(pages, start=1):
            image_path = output_dir / f"page_{index}.png"
            page.save(image_path, "PNG")
            paths.append(image_path)
        return paths, [], []
