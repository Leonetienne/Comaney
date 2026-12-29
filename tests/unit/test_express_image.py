"""
AI Express image preprocessing: HEIC decoding, downscaling and unreadable files.
Run with: venv/bin/pytest tests/unit/test_express_image.py -v
"""
import base64
import io

import pillow_heif
import pytest
from PIL import Image

from budget.express_image import UnreadableImageError, prepare_image


def _heic(size, mode="RGB") -> bytes:
    buf = io.BytesIO()
    pillow_heif.from_pillow(Image.new(mode, size, "red")).save(buf)
    return buf.getvalue()


def _png(size) -> bytes:
    buf = io.BytesIO()
    Image.new("RGBA", size, "red").save(buf, "PNG")
    return buf.getvalue()


@pytest.mark.parametrize("data", [
    _heic((2000, 1000)),
    _heic((2000, 1000), "RGBA"),
    _png((2000, 1000)),
])
def test_image_becomes_downscaled_jpeg(data):
    b64, mime = prepare_image(io.BytesIO(data))
    img = Image.open(io.BytesIO(base64.b64decode(b64)))
    assert mime == "image/jpeg"
    assert (img.format, img.size) == ("JPEG", (1600, 800))
    red, green, blue = img.convert("RGB").getpixel((800, 400))
    assert red > 200 and green < 50 and blue < 50


@pytest.mark.parametrize("data", [
    b"not an image",
    _heic((400, 400))[:200],
    _png((400, 400))[:100],
])
def test_unreadable_file(data):
    with pytest.raises(UnreadableImageError, match="cannot be read"):
        prepare_image(io.BytesIO(data))


def test_oversized_heic_is_refused(monkeypatch):
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 100)
    with pytest.raises(UnreadableImageError):
        prepare_image(io.BytesIO(_heic((64, 64))))
