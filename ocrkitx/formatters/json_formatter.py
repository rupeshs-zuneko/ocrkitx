from __future__ import annotations

from typing import Dict, Any

from ocrkitx.models import OCRResult


class JsonFormatter:
    def format(self, result: OCRResult) -> Dict[str, Any]:
        return result.to_dict()
