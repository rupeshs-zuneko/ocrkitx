from ocrkitx import OCRKit


ocr = OCRKit(mode="auto", tesseract_cmd=r"C:\Program Files\Tesseract-OCR\tesseract.exe")
result = ocr.extract("document.pdf", document_type="generic", output_format="text")
print(result)
