import os

import pytest
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError, ServerSelectionTimeoutError

from app.database.indexes import INDEXES
from scripts.init_db import init_db

URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017/?replicaSet=rs0")


@pytest.fixture(scope="module")
def db():
    client = MongoClient(URI, serverSelectionTimeoutMS=2000)
    try:
        client.admin.command("ping")
    except ServerSelectionTimeoutError:
        pytest.skip("MongoDB replica set not reachable")
    database = client["commerceai_test"]  # separate test DB, never the dev one
    client.drop_database(database.name)
    yield database
    client.drop_database(database.name)
    client.close()


def test_init_db_is_idempotent(db):
    init_db(db)
    init_db(db)
    assert db.store_settings.count_documents({}) == 1
    for name, models in INDEXES.items():
        assert len(db[name].index_information()) == len(models) + 1  # + _id


def test_unique_sku_enforced(db):
    init_db(db)
    db.product_variants.insert_one({"sku": "SKU-1"})
    with pytest.raises(DuplicateKeyError):
        db.product_variants.insert_one({"sku": "SKU-1"})


def test_transaction_rolls_back(db):
    init_db(db)
    with db.client.start_session() as s:
        with pytest.raises(RuntimeError):
            with s.start_transaction():
                db.inventory.insert_one({"variantId": "v1", "onHand": 5, "reserved": 0}, session=s)
                raise RuntimeError("abort")
    assert db.inventory.count_documents({"variantId": "v1"}) == 0
