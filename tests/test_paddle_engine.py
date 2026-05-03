from pathlib import Path

from ocrkitx.engines.paddle_engine import PaddleEngine


def test_paddle_engine_reports_unsupported_non_image():
    result = PaddleEngine().extract(Path("sample.pdf"))

    assert result.confidence == 0.0
    assert result.errors
