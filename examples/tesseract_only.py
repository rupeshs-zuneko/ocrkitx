from ocrkitx import OCRKit


ocr = OCRKit(engine="tesseract", tesseract_cmd=r"C:\Program Files\Tesseract-OCR\tesseract.exe")
result = ocr.extract("1.png", output_format="json")
print(result)
