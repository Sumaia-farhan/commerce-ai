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
