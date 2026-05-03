from pathlib import Path

from ocrkitx.router import FileRouter


class FakePDFTextExtractor:
    def __init__(self, text):
        self.text = text

    def extract(self, path):
        class Result:
            text = self.text
            warnings = []
            errors = []

        return Result()


def test_router_detects_image():
    route = FileRouter().analyze(Path("invoice.png"), mode="auto", engine="tesseract")

    assert route.source_type == "image"
    assert route.engine == "tesseract"


def test_router_detects_digital_pdf_when_text_exists():
    route = FileRouter(FakePDFTextExtractor("Selectable text")).analyze(
        Path("statement.pdf"),
        mode="auto",
        engine=None,
    )

    assert route.source_type == "digital_pdf"
    assert route.engine == "pdfplumber"
