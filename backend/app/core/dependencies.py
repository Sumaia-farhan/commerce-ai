from bson import ObjectId
from fastapi import Depends, Request
from pymongo.database import Database

from app.core.errors import AppError
from app.core.security import decode_access_token
from app.database.connection import get_db


def get_current_user(request: Request, db: Database = Depends(get_db)) -> dict:
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    user_id = decode_access_token(token) if scheme.lower() == "bearer" and token else None
    # Role and status come from the database on every request, never from the token.
    user = db.users.find_one({"_id": ObjectId(user_id)}) if user_id and ObjectId.is_valid(user_id) else None
    if not user or user["status"] != "active":
        raise AppError(401, "unauthorized", "Authentication required")
    return user


def require_roles(*roles: str):
    def dependency(user: dict = Depends(get_current_user)) -> dict:
        if user["role"] not in roles:
            raise AppError(403, "forbidden", "You do not have permission for this action")
        return user

    return dependency


require_staff = require_roles("staff", "admin")
require_admin = require_roles("admin")


def get_optional_user(request: Request, db: Database = Depends(get_db)) -> dict | None:
    """Anonymous when no Authorization header; a bad token is still a 401 so the client can refresh."""
    if not request.headers.get("Authorization"):
        return None
    return get_current_user(request, db)


def is_staff(user: dict | None) -> bool:
    return bool(user) and user["role"] in ("staff", "admin")
