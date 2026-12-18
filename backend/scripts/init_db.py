"""Verify transactions, create indexes and the store_settings singleton. Safe to re-run."""
from datetime import UTC, datetime

from app.database.connection import get_db
from app.database.indexes import ensure_indexes
from app.database.transactions import verify_transactions


def init_db(db) -> None:
    verify_transactions(db)
    ensure_indexes(db)
    now = datetime.now(UTC)
    db.store_settings.update_one(
        {"_id": "store"},
        {
            "$setOnInsert": {
                "name": "CommerceAI Store",
                "currency": "USD",
                "timezone": "UTC",
                "shippingFeeMinor": 0,
                "aiEnabled": False,
                "dailyAiLimit": 30,
                "createdAt": now,
                "updatedAt": now,
            }
        },
        upsert=True,
    )


if __name__ == "__main__":
    db = get_db()
    init_db(db)
    print(f"Database '{db.name}' ready: transactions OK, indexes created.")
