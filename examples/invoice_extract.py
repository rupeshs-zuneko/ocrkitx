from ocrkitx import OCRKit


ocr = OCRKit(mode="auto", tesseract_cmd=r"C:\Program Files\Tesseract-OCR\tesseract.exe")
result = ocr.extract("invoice.pdf", document_type="invoice", output_format="json")
print(result)
