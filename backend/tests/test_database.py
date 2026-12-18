import pytest
from pymongo.errors import DuplicateKeyError

from app.database.indexes import INDEXES
from scripts.init_db import init_db


def test_init_db_is_idempotent(db):
    init_db(db)
    assert db.store_settings.count_documents({}) == 1
    for name, models in INDEXES.items():
        assert len(db[name].index_information()) == len(models) + 1  # + _id


def test_unique_sku_enforced(db):
    db.product_variants.insert_one({"sku": "SKU-1"})
    with pytest.raises(DuplicateKeyError):
        db.product_variants.insert_one({"sku": "SKU-1"})


def test_transaction_rolls_back(db):
    with db.client.start_session() as s:
        with pytest.raises(RuntimeError):
            with s.start_transaction():
                db.inventory.insert_one({"variantId": "v1", "onHand": 5, "reserved": 0}, session=s)
                raise RuntimeError("abort")
    assert db.inventory.count_documents({"variantId": "v1"}) == 0
