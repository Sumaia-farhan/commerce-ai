from functools import lru_cache

from pymongo import MongoClient
from pymongo.database import Database

from app.core.config import get_settings


@lru_cache
def get_client() -> MongoClient:
    # Lazy: no connection is opened until the first query.
    return MongoClient(get_settings().mongodb_uri, tz_aware=True)


def get_db() -> Database:
    return get_client()[get_settings().mongodb_db]
