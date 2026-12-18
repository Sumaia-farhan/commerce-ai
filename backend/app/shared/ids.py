from bson import ObjectId

from app.core.errors import AppError


def parse_oid(value: str, what: str = "Resource") -> ObjectId:
    if not ObjectId.is_valid(value):
        raise AppError(404, "not_found", f"{what} not found")
    return ObjectId(value)


def oid_str(value) -> str | None:
    return str(value) if value is not None else None
