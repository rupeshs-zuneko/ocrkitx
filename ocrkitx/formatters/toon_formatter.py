from __future__ import annotations

from typing import Any

from ocrkitx.models import OCRResult


class ToonFormatter:
    """Formats OCRResult as a compact Token-Oriented Object Notation string."""

    def format(self, result: OCRResult) -> str:
        return self._format_value(result.to_dict()).rstrip()

    def _format_value(self, value: Any, indent: int = 0) -> str:
        if isinstance(value, dict):
            return self._format_dict(value, indent)
        if isinstance(value, list):
            return self._format_list(value, indent)
        return f"{self._space(indent)}{self._scalar(value)}\n"

    def _format_dict(self, value: dict[str, Any], indent: int) -> str:
        lines = []
        for key, item in value.items():
            if isinstance(item, dict):
                if item:
                    lines.append(f"{self._space(indent)}{key}:")
                    lines.append(self._format_dict(item, indent + 2).rstrip())
                else:
                    lines.append(f"{self._space(indent)}{key}: {{}}")
            elif isinstance(item, list):
                if item:
                    lines.append(f"{self._space(indent)}{key}:")
                    lines.append(self._format_list(item, indent + 2).rstrip())
                else:
                    lines.append(f"{self._space(indent)}{key}: []")
            else:
                lines.append(f"{self._space(indent)}{key}: {self._scalar(item)}")
        return "\n".join(lines) + "\n"

    def _format_list(self, value: list[Any], indent: int) -> str:
        lines = []
        for item in value:
            if isinstance(item, dict):
                lines.append(f"{self._space(indent)}-")
                lines.append(self._format_dict(item, indent + 2).rstrip())
            elif isinstance(item, list):
                lines.append(f"{self._space(indent)}-")
                lines.append(self._format_list(item, indent + 2).rstrip())
            else:
                lines.append(f"{self._space(indent)}- {self._scalar(item)}")
        return "\n".join(lines) + "\n"

    def _scalar(self, value: Any) -> str:
        if value is None:
            return "null"
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, (int, float)):
            return str(value)
        text = str(value).replace("\r\n", "\n").replace("\r", "\n")
        if "\n" in text:
            return "|" + "\n" + "\n".join(f"  {line}" for line in text.splitlines())
        if text == "":
            return '""'
        if any(char in text for char in [":", "#", "{", "}", "[", "]"]) or text.strip() != text:
            return '"' + text.replace('"', '\\"') + '"'
        return text

    def _space(self, indent: int) -> str:
        return " " * indent
