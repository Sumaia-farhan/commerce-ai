"""Image validation, re-encoding and local storage. Originals stay private; only re-encoded WebP is served."""
import hashlib
import io
import re
import secrets
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import get_settings
from app.core.errors import AppError

ALLOWED_FORMATS = {"JPEG": ("image/jpeg", "jpg"), "PNG": ("image/png", "png"), "WEBP": ("image/webp", "webp")}
FULL_SIZE, THUMB_SIZE = 1600, 400
_KEY = re.compile(r"^[a-f0-9]{32}$")


@dataclass
class ProcessedImage:
    source_mime: str
    source_ext: str
    width: int
    height: int
    sha256: str
    full: bytes
    thumb: bytes


def _encode(img: Image.Image, size: int) -> bytes:
    copy = img.copy()
    copy.thumbnail((size, size))
    out = io.BytesIO()
    copy.save(out, format="WEBP", quality=85)  # no exif/icc passed: metadata is stripped
    return out.getvalue()


def process_image(data: bytes) -> ProcessedImage:
    s = get_settings()
    if len(data) > s.max_image_bytes:
        raise AppError(413, "file_too_large", f"Image must be at most {s.max_image_bytes} bytes")
    Image.MAX_IMAGE_PIXELS = s.max_image_pixels
    try:
        with Image.open(io.BytesIO(data)) as probe:  # reads the header only
            fmt, (width, height) = probe.format, probe.size
            if fmt in ALLOWED_FORMATS and width * height <= s.max_image_pixels:
                probe.verify()
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise AppError(422, "invalid_image", "File is not a valid JPEG, PNG or WebP image") from None
    if fmt not in ALLOWED_FORMATS:
        raise AppError(422, "invalid_image", "Only JPEG, PNG and WebP images are allowed")
    if width * height > s.max_image_pixels:
        raise AppError(413, "image_too_large", f"Image must be at most {s.max_image_pixels} pixels")
    try:
        with Image.open(io.BytesIO(data)) as img:
            img = ImageOps.exif_transpose(img)
            has_alpha = img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info)
            img = img.convert("RGBA" if has_alpha else "RGB")
            full, thumb = _encode(img, FULL_SIZE), _encode(img, THUMB_SIZE)
    except (OSError, SyntaxError, ValueError):
        raise AppError(422, "invalid_image", "Image could not be decoded") from None
    mime, ext = ALLOWED_FORMATS[fmt]
    return ProcessedImage(mime, ext, img.width, img.height, hashlib.sha256(data).hexdigest(), full, thumb)


def _root() -> Path:
    return Path(get_settings().upload_root)


def save(image: ProcessedImage, original: bytes) -> tuple[str, str]:
    """Write private original and public derivatives; return (objectKey, originalKey)."""
    key = secrets.token_hex(16)  # server-generated: user file names never reach the filesystem
    root = _root()
    (root / "originals").mkdir(parents=True, exist_ok=True)
    (root / "public").mkdir(parents=True, exist_ok=True)
    original_key = f"originals/{key}.{image.source_ext}"
    (root / original_key).write_bytes(original)
    (root / "public" / f"{key}.webp").write_bytes(image.full)
    (root / "public" / f"{key}-thumb.webp").write_bytes(image.thumb)
    return key, original_key


def public_path(key: str, thumb: bool = False) -> Path | None:
    if not _KEY.match(key):
        return None
    return _root() / "public" / f"{key}{'-thumb' if thumb else ''}.webp"


def public_url(key: str, thumb: bool = False) -> str:
    return f"/api/v1/media/{key}{'/thumb' if thumb else ''}"
