import os
import tempfile

# Must be set before the app (and its cached settings) is imported.
os.environ["MONGODB_DB"] = "commerceai_test"  # separate test DB, never the dev one
os.environ.setdefault("JWT_SECRET", "test-only-secret-" + "x" * 40)
os.environ["UPLOAD_ROOT"] = tempfile.mkdtemp(prefix="commerceai-uploads-")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from pymongo import MongoClient  # noqa: E402
from pymongo.errors import ServerSelectionTimeoutError  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.database.connection import get_db  # noqa: E402
from scripts.init_db import init_db  # noqa: E402


@pytest.fixture(scope="session")
def mongo_available():
    probe = MongoClient(get_settings().mongodb_uri, serverSelectionTimeoutMS=2000)
    try:
        probe.admin.command("ping")
    except ServerSelectionTimeoutError:
        pytest.skip("MongoDB replica set not reachable")
    finally:
        probe.close()


@pytest.fixture
def db(mongo_available):
    database = get_db()
    database.client.drop_database(database.name)
    init_db(database)
    yield database
    database.client.drop_database(database.name)


@pytest.fixture
def client(db):
    from app.main import app

    return TestClient(app)  # no `with`: lifespan check is covered by test_database


# ---------- shared helpers ----------

PASSWORD = "correct-horse-battery"


@pytest.fixture
def login_as(client, db):
    """login_as("staff") -> Authorization headers for a fresh user with that role."""
    from app.modules.users.service import create_user

    counter = iter(range(1000))

    def _login(role: str = "customer") -> dict:
        email = f"{role}{next(counter)}@example.com"
        create_user(db, email, PASSWORD, role.title(), role=role)
        res = client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
        return {"Authorization": f"Bearer {res.json()['data']['accessToken']}"}

    return _login


@pytest.fixture
def seed(db):
    """Insert catalog data directly; API behaviour is covered by test_catalog.py."""
    from datetime import UTC, datetime, timedelta

    from bson import ObjectId

    clock = iter(range(10_000))

    def now():
        return datetime(2026, 1, 1, tzinfo=UTC) + timedelta(seconds=next(clock))

    class Seed:
        def category(self, name: str, parent=None):
            doc = {"name": name, "slug": name.lower().replace(" ", "-"), "description": None,
                   "parentId": parent, "archivedAt": None, "createdAt": now(), "updatedAt": now()}
            return db.categories.insert_one(doc).inserted_id

        def product(self, category, title: str, variants=None, status="active",
                    featured=False, description="A product.", tags=()):
            created = now()
            pid = db.products.insert_one({
                "title": title, "slug": title.lower().replace(" ", "-"), "description": description,
                "categoryId": category, "tags": list(tags), "status": status, "imageIds": [],
                "featured": featured, "createdBy": ObjectId(), "createdAt": created, "updatedAt": created,
            }).inserted_id
            vids = []
            variants = variants or [(title.upper().replace(" ", "-"), 1000, 5)]
            for sku, price, on_hand, *rest in variants:
                active = rest[0] if rest else True
                vid = db.product_variants.insert_one({
                    "productId": pid, "sku": sku, "label": sku, "attributes": {}, "priceMinor": price,
                    "currency": "USD", "imageId": None, "active": active, "createdAt": now(), "updatedAt": now(),
                }).inserted_id
                db.inventory.insert_one({"variantId": vid, "onHand": on_hand, "reserved": 0,
                                         "lowStockThreshold": 2, "version": 0, "createdAt": now(), "updatedAt": now()})
                vids.append(vid)
            return pid, vids

    return Seed()
