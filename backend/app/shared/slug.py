import re
import unicodedata

from app.core.errors import AppError


def slugify(text: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")[:80].strip("-")
    if not slug:
        raise AppError(422, "invalid_slug", "Slug must contain letters or numbers")
    return slug
