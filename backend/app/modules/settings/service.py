from datetime import UTC, datetime

from pymongo import ReturnDocument
from pymongo.database import Database

from app.core.errors import AppError
from app.shared import audit


def public_settings(doc: dict) -> dict:
    return {k: v for k, v in doc.items() if k != "_id"}


def get_store_settings(db: Database) -> dict:
    doc = db.store_settings.find_one({"_id": "store"})
    if not doc:
        raise AppError(503, "not_initialized", "Store is not initialized; run scripts.init_db")
    return doc


def update_store_settings(db: Database, actor: dict, changes: dict) -> dict:
    current = get_store_settings(db)
    if not changes:
        return current
    if changes.get("currency", current["currency"]) != current["currency"] and db.orders.count_documents({}, limit=1):
        raise AppError(409, "currency_locked", "Currency cannot change after the first order")
    updated = db.store_settings.find_one_and_update(
        {"_id": "store"},
        {"$set": {**changes, "updatedAt": datetime.now(UTC)}},
        return_document=ReturnDocument.AFTER,
    )
    before = {k: current.get(k) for k in changes}
    audit.record(db, actor["_id"], "store_settings", "store", "update", {"before": before, "after": changes})
    return updated
