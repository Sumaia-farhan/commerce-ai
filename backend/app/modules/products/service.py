from datetime import UTC, datetime

from pymongo import ReturnDocument
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.core.errors import AppError
from app.database.transactions import run_in_transaction
from app.integrations import media
from app.modules.settings.service import get_store_settings
from app.shared import audit
from app.shared.ids import oid_str, parse_oid
from app.shared.slug import slugify


# ---------- serializers ----------

def public_product(p: dict) -> dict:
    return {
        "id": str(p["_id"]),
        "title": p["title"],
        "slug": p["slug"],
        "description": p["description"],
        "categoryId": str(p["categoryId"]),
        "tags": p["tags"],
        "status": p["status"],
        "featured": p["featured"],
        "imageIds": [str(i) for i in p["imageIds"]],
        "createdAt": p["createdAt"],
        "updatedAt": p["updatedAt"],
        "archivedAt": p.get("archivedAt"),
    }


def public_variant(v: dict, inventory: dict | None = None) -> dict:
    data = {
        "id": str(v["_id"]),
        "productId": str(v["productId"]),
        "sku": v["sku"],
        "label": v["label"],
        "attributes": v["attributes"],
        "priceMinor": v["priceMinor"],
        "currency": v["currency"],
        "imageId": oid_str(v.get("imageId")),
        "active": v["active"],
    }
    if inventory:
        data["inventory"] = {
            "onHand": inventory["onHand"],
            "reserved": inventory["reserved"],
            "available": inventory["onHand"] - inventory["reserved"],
            "lowStockThreshold": inventory["lowStockThreshold"],
        }
    return data


def public_media(m: dict) -> dict:
    return {
        "id": str(m["_id"]),
        "productId": oid_str(m.get("productId")),
        "url": media.public_url(m["objectKey"]),
        "thumbUrl": media.public_url(m["objectKey"], thumb=True),
        "altText": m.get("altText"),
        "width": m["width"],
        "height": m["height"],
        "status": m["status"],
    }


# ---------- products ----------

def get_product(db: Database, product_id: str) -> dict:
    product = db.products.find_one({"_id": parse_oid(product_id, "Product")})
    if not product:
        raise AppError(404, "not_found", "Product not found")
    return product


def _editable_product(db: Database, product_id: str) -> dict:
    product = get_product(db, product_id)
    if product["status"] == "archived":
        raise AppError(409, "archived", "Archived products cannot be edited")
    return product


def _active_category(db: Database, category_id: str):
    category = db.categories.find_one({"_id": parse_oid(category_id, "Category"), "archivedAt": None})
    if not category:
        raise AppError(422, "invalid_category", "Category not found or archived")
    return category["_id"]


def _unique_tags(tags: list[str]) -> list[str]:
    return list(dict.fromkeys(tags))


def publish_problems(db: Database, product: dict) -> list[str]:
    problems = []
    if not product["description"].strip():
        problems.append("description is required")
    if not db.categories.find_one({"_id": product["categoryId"], "archivedAt": None}):
        problems.append("category must be active")
    if not db.product_variants.find_one({"productId": product["_id"], "active": True}):
        problems.append("at least one active variant is required")
    return problems


def create_product(db: Database, actor: dict, data) -> dict:
    now = datetime.now(UTC)
    product = {
        "title": data.title,
        "slug": slugify(data.slug or data.title),
        "description": data.description,
        "categoryId": _active_category(db, data.categoryId),
        "tags": _unique_tags(data.tags),
        "status": "draft",
        "imageIds": [],
        "featured": data.featured,
        "createdBy": actor["_id"],
        "createdAt": now,
        "updatedAt": now,
    }
    try:
        product["_id"] = db.products.insert_one(product).inserted_id
    except DuplicateKeyError:
        raise AppError(409, "slug_taken", "A product with this slug already exists") from None
    audit.record(db, actor["_id"], "product", product["_id"], "create", {"title": data.title})
    return product


def update_product(db: Database, actor: dict, product_id: str, changes: dict) -> dict:
    product = _editable_product(db, product_id)
    if "slug" in changes:
        changes["slug"] = slugify(changes["slug"])
    if "categoryId" in changes:
        changes["categoryId"] = _active_category(db, changes["categoryId"])
    if "tags" in changes:
        changes["tags"] = _unique_tags(changes["tags"])
    merged = {**product, **changes}
    if merged["status"] == "active":
        problems = publish_problems(db, merged)
        if problems:
            raise AppError(422, "not_publishable", "Product is not ready to publish", problems)
    if not changes:
        return product
    try:
        updated = db.products.find_one_and_update(
            {"_id": product["_id"]},
            {"$set": {**changes, "updatedAt": datetime.now(UTC)}},
            return_document=ReturnDocument.AFTER,
        )
    except DuplicateKeyError:
        raise AppError(409, "slug_taken", "A product with this slug already exists") from None
    audit.record(db, actor["_id"], "product", product["_id"], "update", {"fields": sorted(changes)})
    return updated


def archive_product(db: Database, actor: dict, product_id: str) -> dict:
    product = get_product(db, product_id)
    if product["status"] == "archived":
        return product
    now = datetime.now(UTC)
    updated = db.products.find_one_and_update(
        {"_id": product["_id"]},
        {"$set": {"status": "archived", "archivedAt": now, "updatedAt": now}},
        return_document=ReturnDocument.AFTER,
    )
    audit.record(db, actor["_id"], "product", product["_id"], "archive", {"from": product["status"]})
    return updated


# ---------- variants ----------

def _ready_image(db: Database, product: dict, image_id: str | None):
    if image_id is None:
        return None
    image = db.media.find_one({"_id": parse_oid(image_id, "Image"), "productId": product["_id"], "status": "ready"})
    if not image:
        raise AppError(422, "invalid_image", "Image not found on this product")
    return image["_id"]


def create_variant(db: Database, actor: dict, product_id: str, data) -> tuple[dict, dict]:
    product = _editable_product(db, product_id)
    now = datetime.now(UTC)
    variant = {
        "productId": product["_id"],
        "sku": data.sku,
        "label": data.label,
        "attributes": data.attributes.model_dump(exclude_none=True),
        "priceMinor": data.priceMinor,
        "currency": get_store_settings(db)["currency"],
        "imageId": _ready_image(db, product, data.imageId),
        "active": data.active,
        "createdAt": now,
        "updatedAt": now,
    }
    inventory = {"onHand": 0, "reserved": 0, "lowStockThreshold": data.lowStockThreshold,
                 "version": 0, "createdAt": now, "updatedAt": now}

    def write(session):  # variant and its inventory record exist together or not at all
        variant_id = db.product_variants.insert_one(dict(variant), session=session).inserted_id
        db.inventory.insert_one({**inventory, "variantId": variant_id}, session=session)
        return variant_id

    try:
        variant["_id"] = run_in_transaction(db, write)
    except DuplicateKeyError:
        raise AppError(409, "sku_taken", "A variant with this SKU already exists") from None
    audit.record(db, actor["_id"], "variant", variant["_id"], "create", {"sku": data.sku})
    return variant, inventory


def update_variant(db: Database, actor: dict, product_id: str, variant_id: str, changes: dict) -> dict:
    product = _editable_product(db, product_id)
    variant = db.product_variants.find_one({"_id": parse_oid(variant_id, "Variant"), "productId": product["_id"]})
    if not variant:
        raise AppError(404, "not_found", "Variant not found")
    if "imageId" in changes:
        changes["imageId"] = _ready_image(db, product, changes["imageId"])
    if "attributes" in changes:
        changes["attributes"] = {k: v for k, v in changes["attributes"].items() if v is not None}
    if not changes:
        return variant
    updated = db.product_variants.find_one_and_update(
        {"_id": variant["_id"]},
        {"$set": {**changes, "updatedAt": datetime.now(UTC)}},
        return_document=ReturnDocument.AFTER,
    )
    audit.record(db, actor["_id"], "variant", variant["_id"], "update", {"fields": sorted(changes)})
    return updated


def get_inventory(db: Database, variant_id) -> dict | None:
    return db.inventory.find_one({"variantId": variant_id})


# ---------- images ----------

def add_image(db: Database, actor: dict, product_id: str, data: bytes, alt_text: str | None) -> dict:
    product = _editable_product(db, product_id)
    image = media.process_image(data)
    key, original_key = media.save(image, data)
    now = datetime.now(UTC)
    doc = {
        "productId": product["_id"],
        "objectKey": key,
        "originalKey": original_key,
        "mimeType": "image/webp",
        "sourceMimeType": image.source_mime,
        "bytes": len(image.full),
        "sha256": image.sha256,
        "width": image.width,
        "height": image.height,
        "altText": alt_text,
        "status": "ready",
        "uploadedBy": actor["_id"],
        "createdAt": now,
        "updatedAt": now,
    }
    doc["_id"] = db.media.insert_one(doc).inserted_id
    db.products.update_one({"_id": product["_id"]}, {"$push": {"imageIds": doc["_id"]}, "$set": {"updatedAt": now}})
    audit.record(db, actor["_id"], "media", doc["_id"], "upload", {"productId": str(product["_id"])})
    return doc


def archive_image(db: Database, actor: dict, product_id: str, media_id: str) -> dict:
    product = get_product(db, product_id)
    image = db.media.find_one({"_id": parse_oid(media_id, "Image"), "productId": product["_id"]})
    if not image:
        raise AppError(404, "not_found", "Image not found")
    if image["status"] == "archived":
        return image
    now = datetime.now(UTC)
    updated = db.media.find_one_and_update(
        {"_id": image["_id"]},
        {"$set": {"status": "archived", "updatedAt": now}},
        return_document=ReturnDocument.AFTER,
    )
    db.products.update_one({"_id": product["_id"]}, {"$pull": {"imageIds": image["_id"]}, "$set": {"updatedAt": now}})
    db.product_variants.update_many({"imageId": image["_id"]}, {"$set": {"imageId": None, "updatedAt": now}})
    audit.record(db, actor["_id"], "media", image["_id"], "archive", {})
    return updated
