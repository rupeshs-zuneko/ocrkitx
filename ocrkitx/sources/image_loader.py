from __future__ import annotations

from pathlib import Path


class ImageLoader:
    def load(self, file_path: str | Path):
        from PIL import Image

        return Image.open(file_path)
