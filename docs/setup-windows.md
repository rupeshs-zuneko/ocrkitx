# Windows Setup

## Basic install

```powershell
python -m pip install ocrkitx
```

For local development:

```powershell
python -m pip install -e ".[dev,pdf,image]"
```

## Tesseract

Install Tesseract OCR for Windows, then pass the executable path:

```python
from ocrkitx import OCRKit

ocr = OCRKit(
    mode="auto",
    tesseract_cmd=r"C:\Program Files\Tesseract-OCR\tesseract.exe",
)
```

## PaddleOCR

PaddleOCR is optional:

```powershell
python -m pip install -e ".[paddle]"
```

Recommended Windows dependency pins for PaddleOCR 2.x:

```powershell
python -m pip install "protobuf==3.20.2" "numpy<2" "opencv-python==4.6.0.66" "opencv-contrib-python==4.6.0.66"
```

## Poppler for scanned PDFs

`pdf2image` needs Poppler available on `PATH` for scanned PDF conversion.
