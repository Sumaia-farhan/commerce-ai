import re
from datetime import UTC, datetime

from pymongo import ReturnDocument
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.core.errors import AppError
from app.database.transactions import run_in_transaction
from app.shared import audit
from app.shared.ids import oid_str


def inventory_row(inv: dict, variant: dict, product: dict) -> dict:
    available = inv["onHand"] - inv["reserved"]
    return {
        "variantId": str(variant["_id"]),
        "productId": str(product["_id"]),
        "productTitle": product["title"],
        "productStatus": product["status"],
        "sku": variant["sku"],
        "label": variant["label"],
        "active": variant["active"],
        "onHand": inv["onHand"],
        "reserved": inv["reserved"],
        "available": available,
        "lowStockThreshold": inv["lowStockThreshold"],
        "lowStock": available <= inv["lowStockThreshold"],
        "updatedAt": inv["updatedAt"],
    }


def _resolve(db: Database, sku: str) -> tuple[dict, dict]:
    variant = db.product_variants.find_one({"sku": sku.strip().upper()})
    if not variant:
        raise AppError(404, "not_found", "SKU not found")
    return variant, db.products.find_one({"_id": variant["productId"]})


def list_inventory(db: Database, q: str | None, low_stock: bool, page: int, limit: int) -> tuple[list[dict], int]:
    pipeline: list[dict] = [
        {"$lookup": {"from": "product_variants", "localField": "variantId", "foreignField": "_id", "as": "variant"}},
        {"$unwind": "$variant"},
        {"$lookup": {"from": "products", "localField": "variant.productId", "foreignField": "_id", "as": "product"}},
        {"$unwind": "$product"},
        {"$match": {"product.status": {"$ne": "archived"}}},
    ]
    if q:
        rx = {"$regex": re.escape(q), "$options": "i"}
        pipeline.append({"$match": {"$or": [{"variant.sku": rx}, {"product.title": rx}]}})
    if low_stock:
        pipeline.append({"$match": {"$expr": {"$lte": [{"$subtract": ["$onHand", "$reserved"]}, "$lowStockThreshold"]}}})
    pipeline += [
        {"$sort": {"variant.sku": 1}},
        {"$facet": {"items": [{"$skip": (page - 1) * limit}, {"$limit": limit}], "total": [{"$count": "n"}]}},
    ]
    result = next(db.inventory.aggregate(pipeline))
    rows = [inventory_row(r, r["variant"], r["product"]) for r in result["items"]]
    return rows, (result["total"][0]["n"] if result["total"] else 0)


def _replay(db: Database, existing: dict, variant: dict, product: dict, delta: int) -> dict:
    if existing["variantId"] != variant["_id"] or existing["deltaOnHand"] != delta:
        raise AppError(409, "operation_conflict", "This operation ID was already used for a different adjustment")
    return inventory_row(db.inventory.find_one({"variantId": variant["_id"]}), variant, product)


def adjust_stock(db: Database, actor: dict, sku: str, delta: int, reason: str, operation_id: str) -> dict:
    if delta == 0:
        raise AppError(422, "validation_error", "Adjustment must change the stock")
    variant, product = _resolve(db, sku)
    existing = db.inventory_movements.find_one({"operationId": operation_id})
    if existing:
        return _replay(db, existing, variant, product, delta)
    now = datetime.now(UTC)

    def write(session):
        inv = db.inventory.find_one_and_update(
            # reserved >= 0, so onHand + delta >= reserved also keeps onHand non-negative
            {"variantId": variant["_id"], "$expr": {"$gte": [{"$add": ["$onHand", delta]}, "$reserved"]}},
            {"$inc": {"onHand": delta, "version": 1}, "$set": {"updatedAt": now}},
            return_document=ReturnDocument.AFTER,
            session=session,
        )
        if not inv:
            raise AppError(409, "invalid_adjustment", "Stock cannot go below zero or below the reserved quantity")
        db.inventory_movements.insert_one({
            "variantId": variant["_id"], "orderId": None, "actorId": actor["_id"], "type": "adjustment",
            "deltaOnHand": delta, "deltaReserved": 0, "reason": reason, "operationId": operation_id, "createdAt": now,
        }, session=session)
        return inv

    try:
        inv = run_in_transaction(db, write)
    except DuplicateKeyError:  # a concurrent retry with the same operation ID won
        return _replay(db, db.inventory_movements.find_one({"operationId": operation_id}), variant, product, delta)
    return inventory_row(inv, variant, product)


def set_threshold(db: Database, actor: dict, sku: str, threshold: int) -> dict:
    variant, product = _resolve(db, sku)
    inv = db.inventory.find_one_and_update(
        {"variantId": variant["_id"]},
        {"$set": {"lowStockThreshold": threshold, "updatedAt": datetime.now(UTC)}, "$inc": {"version": 1}},
        return_document=ReturnDocument.AFTER,
    )
    audit.record(db, actor["_id"], "inventory", variant["_id"], "threshold", {"lowStockThreshold": threshold})
    return inventory_row(inv, variant, product)


def list_movements(db: Database, sku: str, page: int, limit: int) -> tuple[list[dict], int]:
    variant, _ = _resolve(db, sku)
    query = {"variantId": variant["_id"]}
    cursor = db.inventory_movements.find(query).sort("createdAt", -1).skip((page - 1) * limit).limit(limit)
    rows = [{
        "id": str(m["_id"]),
        "type": m["type"],
        "deltaOnHand": m["deltaOnHand"],
        "deltaReserved": m["deltaReserved"],
        "reason": m["reason"],
        "orderId": oid_str(m.get("orderId")),
        "actorId": oid_str(m.get("actorId")),
        "operationId": m["operationId"],
        "createdAt": m["createdAt"],
    } for m in cursor]
    return rows, db.inventory_movements.count_documents(query)
