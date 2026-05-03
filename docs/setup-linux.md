# Linux Setup

## Basic install

```bash
python -m pip install ocrkitx
```

For local development:

```bash
python -m pip install -e ".[dev,pdf,image]"
```

## System packages

For Tesseract and scanned PDF conversion on Debian/Ubuntu:

```bash
sudo apt-get update
sudo apt-get install -y tesseract-ocr poppler-utils
```

## Optional OCR engines

```bash
python -m pip install -e ".[paddle]"
python -m pip install -e ".[easyocr]"
```
