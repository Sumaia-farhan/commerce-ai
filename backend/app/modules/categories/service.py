from datetime import UTC, datetime

from pymongo import ReturnDocument
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.core.errors import AppError
from app.shared import audit
from app.shared.ids import oid_str, parse_oid
from app.shared.slug import slugify


def public_category(c: dict) -> dict:
    return {
        "id": str(c["_id"]),
        "name": c["name"],
        "slug": c["slug"],
        "description": c.get("description"),
        "parentId": oid_str(c.get("parentId")),
        "archivedAt": c.get("archivedAt"),
    }


def get_category(db: Database, category_id: str) -> dict:
    category = db.categories.find_one({"_id": parse_oid(category_id, "Category")})
    if not category:
        raise AppError(404, "not_found", "Category not found")
    return category


def _active_parent(db: Database, parent_id: str | None):
    if parent_id is None:
        return None
    parent = db.categories.find_one({"_id": parse_oid(parent_id, "Parent category"), "archivedAt": None})
    if not parent:
        raise AppError(422, "invalid_parent", "Parent category not found or archived")
    return parent["_id"]


def create_category(db: Database, actor: dict, data) -> dict:
    now = datetime.now(UTC)
    category = {
        "name": data.name,
        "slug": slugify(data.slug or data.name),
        "description": data.description,
        "parentId": _active_parent(db, data.parentId),
        "archivedAt": None,
        "createdAt": now,
        "updatedAt": now,
    }
    try:
        category["_id"] = db.categories.insert_one(category).inserted_id
    except DuplicateKeyError:
        raise AppError(409, "slug_taken", "A category with this slug already exists") from None
    audit.record(db, actor["_id"], "category", category["_id"], "create", {"name": data.name})
    return category


def update_category(db: Database, actor: dict, category_id: str, changes: dict) -> dict:
    category = get_category(db, category_id)
    if category.get("archivedAt"):
        raise AppError(409, "archived", "Archived categories cannot be edited")
    if "slug" in changes:
        changes["slug"] = slugify(changes["slug"])
    if "parentId" in changes:
        parent = _active_parent(db, changes["parentId"])
        node, seen = parent, set()
        while node is not None and node not in seen:  # walk up: reaching ourselves means a cycle
            if node == category["_id"]:
                raise AppError(409, "category_cycle", "A category cannot be moved under itself or its children")
            seen.add(node)
            node = (db.categories.find_one({"_id": node}, {"parentId": 1}) or {}).get("parentId")
        changes["parentId"] = parent
    if not changes:
        return category
    try:
        updated = db.categories.find_one_and_update(
            {"_id": category["_id"]},
            {"$set": {**changes, "updatedAt": datetime.now(UTC)}},
            return_document=ReturnDocument.AFTER,
        )
    except DuplicateKeyError:
        raise AppError(409, "slug_taken", "A category with this slug already exists") from None
    audit.record(db, actor["_id"], "category", category["_id"], "update", {"fields": sorted(changes)})
    return updated


def archive_category(db: Database, actor: dict, category_id: str) -> dict:
    category = get_category(db, category_id)
    if category.get("archivedAt"):
        return category
    if db.categories.count_documents({"parentId": category["_id"], "archivedAt": None}, limit=1):
        raise AppError(409, "has_children", "Archive or move the child categories first")
    if db.products.count_documents({"categoryId": category["_id"], "status": {"$ne": "archived"}}, limit=1):
        raise AppError(409, "has_products", "Move or archive the products in this category first")
    now = datetime.now(UTC)
    updated = db.categories.find_one_and_update(
        {"_id": category["_id"]},
        {"$set": {"archivedAt": now, "updatedAt": now}},
        return_document=ReturnDocument.AFTER,
    )
    audit.record(db, actor["_id"], "category", category["_id"], "archive", {})
    return updated


def category_tree(db: Database) -> list[dict]:
    categories = list(db.categories.find({"archivedAt": None}).sort("name", 1))
    nodes = {c["_id"]: {**public_category(c), "children": []} for c in categories}
    roots = []
    for c in categories:
        parent = nodes.get(c.get("parentId"))
        (parent["children"] if parent else roots).append(nodes[c["_id"]])
    return roots
