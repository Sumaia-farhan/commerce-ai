from datetime import UTC, datetime

from bson import ObjectId
from pymongo import DESCENDING, ReturnDocument
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.core.errors import AppError
from app.core.security import hash_password
from app.modules.auth.service import revoke_all_sessions
from app.shared import audit


def public_user(user: dict) -> dict:
    return {
        "id": str(user["_id"]),
        "email": user["email"],
        "fullName": user["fullName"],
        "phone": user.get("phone"),
        "role": user["role"],
        "status": user["status"],
        "createdAt": user["createdAt"],
    }


def create_user(db: Database, email: str, password: str, full_name: str, role: str = "customer") -> dict:
    now = datetime.now(UTC)
    user = {
        "emailKey": email.strip().lower(),
        "email": email.strip(),
        "passwordHash": hash_password(password),
        "fullName": full_name.strip(),
        "role": role,
        "status": "active",
        "createdAt": now,
        "updatedAt": now,
    }
    try:
        user["_id"] = db.users.insert_one(user).inserted_id
    except DuplicateKeyError:
        raise AppError(409, "email_taken", "An account with this email already exists") from None
    return user


def update_profile(db: Database, user: dict, changes: dict) -> dict:
    if not changes:
        return user
    return db.users.find_one_and_update(
        {"_id": user["_id"]},
        {"$set": {**changes, "updatedAt": datetime.now(UTC)}},
        return_document=ReturnDocument.AFTER,
    )


def list_users(db: Database, page: int, limit: int) -> tuple[list[dict], int]:
    cursor = db.users.find().sort("createdAt", DESCENDING).skip((page - 1) * limit).limit(limit)
    return [public_user(u) for u in cursor], db.users.count_documents({})


def admin_update_user(db: Database, actor: dict, user_id: str, changes: dict) -> dict:
    target = db.users.find_one({"_id": ObjectId(user_id)}) if ObjectId.is_valid(user_id) else None
    if not target:
        raise AppError(404, "not_found", "User not found")
    if not changes:
        return target

    stays_admin = changes.get("role", target["role"]) == "admin" and changes.get("status", target["status"]) == "active"
    is_active_admin = target["role"] == "admin" and target["status"] == "active"
    # shortcut: count-then-update can race if two admins demote each other at the same instant; use a transaction if that matters.
    if is_active_admin and not stays_admin and db.users.count_documents({"role": "admin", "status": "active"}) <= 1:
        raise AppError(409, "last_admin", "The last active admin cannot be demoted or disabled")

    updated = db.users.find_one_and_update(
        {"_id": target["_id"]},
        {"$set": {**changes, "updatedAt": datetime.now(UTC)}},
        return_document=ReturnDocument.AFTER,
    )
    if changes.get("status") == "disabled":
        revoke_all_sessions(db, target["_id"])
    before = {k: target[k] for k in changes}
    audit.record(db, actor["_id"], "user", target["_id"], "admin_update", {"before": before, "after": changes})
    return updated
