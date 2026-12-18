from datetime import UTC, datetime, timedelta

from pymongo.database import Database

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.security import hash_token, new_opaque_token, verify_password


def login(db: Database, email: str, password: str) -> tuple[dict, str]:
    user = db.users.find_one({"emailKey": email.strip().lower()})
    if not verify_password(user["passwordHash"] if user else None, password) or user["status"] != "active":
        raise AppError(401, "invalid_credentials", "Invalid email or password")
    return user, start_session(db, user["_id"])


def start_session(db: Database, user_id) -> str:
    raw, now = new_opaque_token(), datetime.now(UTC)
    db.sessions.insert_one({
        "userId": user_id,
        "refreshTokenHash": hash_token(raw),
        "expiresAt": now + timedelta(days=get_settings().refresh_token_days),
        "revokedAt": None,
        "rotation": 0,
        "lastUsedAt": now,
        "createdAt": now,
        "updatedAt": now,
    })
    return raw


def rotate_session(db: Database, raw: str | None) -> tuple[dict, str]:
    """Swap the refresh token atomically: a replayed or concurrent old token loses."""
    if not raw:
        raise AppError(401, "invalid_session", "Session expired, please log in again")
    new, now = new_opaque_token(), datetime.now(UTC)
    session = db.sessions.find_one_and_update(
        {"refreshTokenHash": hash_token(raw), "revokedAt": None, "expiresAt": {"$gt": now}},
        {"$set": {"refreshTokenHash": hash_token(new), "lastUsedAt": now, "updatedAt": now}, "$inc": {"rotation": 1}},
    )
    user = session and db.users.find_one({"_id": session["userId"], "status": "active"})
    if not user:
        raise AppError(401, "invalid_session", "Session expired, please log in again")
    return user, new


def end_session(db: Database, raw: str | None) -> None:
    if raw:
        now = datetime.now(UTC)
        db.sessions.update_one(
            {"refreshTokenHash": hash_token(raw), "revokedAt": None},
            {"$set": {"revokedAt": now, "updatedAt": now}},
        )


def revoke_all_sessions(db: Database, user_id) -> None:
    now = datetime.now(UTC)
    db.sessions.update_many({"userId": user_id, "revokedAt": None}, {"$set": {"revokedAt": now, "updatedAt": now}})
