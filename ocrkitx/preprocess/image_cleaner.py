from __future__ import annotations

from pathlib import Path


class ImageCleaner:
    """Applies lightweight image preprocessing before OCR."""

    def __init__(self, resize_scale: float = 1.5) -> None:
        self.resize_scale = resize_scale

    def clean(self, image_path: str | Path):
        try:
            import cv2
            from PIL import Image
        except ImportError:
            from PIL import Image

            return Image.open(image_path)

        image = cv2.imread(str(image_path))
        if image is None:
            raise ValueError(f"Unable to read image: {image_path}")

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        denoised = cv2.fastNlMeansDenoising(gray, h=10)

        if self.resize_scale != 1:
            denoised = cv2.resize(
                denoised,
                None,
                fx=self.resize_scale,
                fy=self.resize_scale,
                interpolation=cv2.INTER_CUBIC,
            )

        processed = cv2.adaptiveThreshold(
            denoised,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            31,
            2,
        )

        return Image.fromarray(processed)
