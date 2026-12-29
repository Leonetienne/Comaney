"""Prepares receipt images uploaded to AI Express. Django-free."""
import base64
import io
import logging

import pillow_heif
from PIL import Image

_log = logging.getLogger(__name__)

MAX_PX = 1600
JPEG_QUALITY = 82

UNREADABLE_IMAGE_MESSAGE = "This image cannot be read. Accepted formats: JPEG, PNG, WebP, GIF, HEIC."


class UnreadableImageError(ValueError):
    """The uploaded file is damaged or in a format the server cannot decode."""

    def __init__(self):
        super().__init__(UNREADABLE_IMAGE_MESSAGE)


def _open_heic(image_file) -> Image.Image:
    heif = pillow_heif.open_heif(image_file)
    width, height = heif.size
    # Pillow's own size check only covers Image.open
    if width * height > 2 * Image.MAX_IMAGE_PIXELS:
        raise Image.DecompressionBombError(f"HEIC image too large: {width}x{height}")
    return heif.to_pillow()


def _open_image(image_file) -> Image.Image:
    """Decode an uploaded image to RGB or L, or raise UnreadableImageError."""
    try:
        img = _open_heic(image_file) if pillow_heif.is_supported(image_file) else Image.open(image_file)
        img.load()
        return img if img.mode in ("RGB", "L") else img.convert("RGB")
    except Exception as exc:
        # Decoders raise many unrelated types for damaged input
        _log.warning("unreadable image upload: %s", exc)
        raise UnreadableImageError() from exc


def prepare_image(image_file) -> tuple[str, str]:
    """Downscale and JPEG-compress an uploaded image, return (base64, mime_type)."""
    img = _open_image(image_file)
    w, h = img.size
    if max(w, h) > MAX_PX:
        scale = MAX_PX / max(w, h)
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=JPEG_QUALITY, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("utf-8"), "image/jpeg"
