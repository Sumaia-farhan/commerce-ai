from pymongo.database import Database
from pymongo.errors import OperationFailure

CHECK_COLLECTION = "_startup_checks"


def verify_transactions(db: Database) -> None:
    """Commit a real multi-document transaction, or raise. Standalone servers fail here."""
    client = db.client
    try:
        with client.start_session() as session:
            with session.start_transaction():
                coll = db[CHECK_COLLECTION]
                coll.update_one({"_id": "txn-a"}, {"$inc": {"n": 1}}, upsert=True, session=session)
                coll.update_one({"_id": "txn-b"}, {"$inc": {"n": 1}}, upsert=True, session=session)
    except OperationFailure as exc:
        raise RuntimeError(
            "MongoDB transactions unavailable: run mongod as a replica set (see docs/system-spec.md §8)"
        ) from exc
    db[CHECK_COLLECTION].delete_many({"_id": {"$in": ["txn-a", "txn-b"]}})


def run_in_transaction(db: Database, callback):
    """Run callback(session) in a transaction; the driver retries transient errors."""
    with db.client.start_session() as session:
        return session.with_transaction(callback)
