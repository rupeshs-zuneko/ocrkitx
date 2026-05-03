from ocrkitx import OCRKit


ocr = OCRKit(mode="hybrid", tesseract_cmd=r"C:\Program Files\Tesseract-OCR\tesseract.exe")
result = ocr.extract("invoice.png", document_type="invoice", output_format="json")
print(result)
