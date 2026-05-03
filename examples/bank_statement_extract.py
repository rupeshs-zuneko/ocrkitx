from ocrkitx import OCRKit


ocr = OCRKit(mode="auto", tesseract_cmd=r"C:\Program Files\Tesseract-OCR\tesseract.exe")
result = ocr.extract("statement.pdf", document_type="bank_statement", output_format="json")
print(result)
