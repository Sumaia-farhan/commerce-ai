"""Read-side catalog queries: public listing and product detail."""
from bson import ObjectId
from pymongo.database import Database

from app.core.errors import AppError
from app.modules.products.service import public_media, public_product, public_variant
from app.modules.settings.service import get_store_settings

SORTS = {
    "newest": {"createdAt": -1, "_id": -1},
    "price_asc": {"priceMin": 1, "_id": 1},
    "price_desc": {"priceMin": -1, "_id": 1},
    "relevance": {"_score": -1, "_id": 1},
}


def _category_ids(db: Database, category: str) -> list:
    """The category (by id or slug) plus all of its active descendants."""
    query = {"_id": ObjectId(category)} if ObjectId.is_valid(category) else {"slug": category.lower()}
    root = db.categories.find_one({**query, "archivedAt": None}, {"_id": 1})
    if not root:
        return []
    ids, frontier = [root["_id"]], [root["_id"]]
    while frontier:
        frontier = [c["_id"] for c in db.categories.find({"parentId": {"$in": frontier}, "archivedAt": None}, {"_id": 1})
                    if c["_id"] not in ids]
        ids += frontier
    return ids


def _media_brief(m: dict) -> dict:
    full = public_media(m)
    return {"url": full["url"], "thumbUrl": full["thumbUrl"], "altText": full["altText"]}


def _first_image(product: dict, images: list[dict]) -> dict | None:
    ready = {m["_id"]: m for m in images if m["status"] == "ready"}
    return next((_media_brief(ready[i]) for i in product["imageIds"] if i in ready), None)


def list_products(db: Database, *, q: str | None, category: str | None, min_price: int | None,
                  max_price: int | None, in_stock: bool | None, featured: bool | None, sort: str | None,
                  page: int, limit: int, statuses: list[str]) -> tuple[list[dict], int]:
    # shortcut: prices/stock are joined per query; precompute them on the product if the catalog grows large.
    match: dict = {"status": {"$in": statuses}}
    if q:
        match["$text"] = {"$search": q}
    if category:
        match["categoryId"] = {"$in": _category_ids(db, category)}
    if featured is not None:
        match["featured"] = featured

    pipeline: list[dict] = [{"$match": match}]
    if q:
        pipeline.append({"$addFields": {"_score": {"$meta": "textScore"}}})
    pipeline.append({"$lookup": {
        "from": "product_variants",
        "let": {"pid": "$_id"},
        "pipeline": [
            {"$match": {"$expr": {"$and": [{"$eq": ["$productId", "$$pid"]}, {"$eq": ["$active", True]}]}}},
            {"$lookup": {"from": "inventory", "localField": "_id", "foreignField": "variantId", "as": "inv"}},
            {"$project": {"priceMinor": 1, "available": {"$max": [0, {"$subtract": [
                {"$ifNull": [{"$first": "$inv.onHand"}, 0]}, {"$ifNull": [{"$first": "$inv.reserved"}, 0]}]}]}}},
        ],
        "as": "variants",
    }})
    if statuses == ["active"]:
        pipeline.append({"$match": {"variants.0": {"$exists": True}}})  # nothing to buy: hide it
    if min_price is not None or max_price is not None:
        bounds = {k: v for k, v in (("$gte", min_price), ("$lte", max_price)) if v is not None}
        pipeline.append({"$match": {"variants": {"$elemMatch": {"priceMinor": bounds}}}})
    pipeline.append({"$addFields": {
        "priceMin": {"$min": "$variants.priceMinor"},
        "priceMax": {"$max": "$variants.priceMinor"},
        "available": {"$sum": "$variants.available"},
    }})
    if in_stock:
        pipeline.append({"$match": {"available": {"$gt": 0}}})
    sort_key = sort if sort in SORTS and (sort != "relevance" or q) else ("relevance" if q else "newest")
    pipeline += [
        {"$sort": SORTS[sort_key]},
        {"$facet": {
            "items": [
                {"$skip": (page - 1) * limit},
                {"$limit": limit},
                {"$lookup": {"from": "media", "localField": "imageIds", "foreignField": "_id", "as": "images"}},
            ],
            "total": [{"$count": "n"}],
        }},
    ]
    result = next(db.products.aggregate(pipeline))
    currency = get_store_settings(db)["currency"]
    items = [{
        "id": str(p["_id"]),
        "title": p["title"],
        "slug": p["slug"],
        "categoryId": str(p["categoryId"]),
        "status": p["status"],
        "featured": p["featured"],
        "priceMinMinor": p.get("priceMin"),
        "priceMaxMinor": p.get("priceMax"),
        "currency": currency,
        "inStock": p["available"] > 0,
        "image": _first_image(p, p["images"]),
    } for p in result["items"]]
    return items, (result["total"][0]["n"] if result["total"] else 0)


def product_detail(db: Database, id_or_slug: str, staff: bool) -> dict:
    query = {"_id": ObjectId(id_or_slug)} if ObjectId.is_valid(id_or_slug) else {"slug": id_or_slug.lower()}
    product = db.products.find_one(query)
    if not product or (not staff and product["status"] != "active"):
        raise AppError(404, "not_found", "Product not found")

    variant_query = {"productId": product["_id"]} | ({} if staff else {"active": True})
    variants = list(db.product_variants.find(variant_query).sort("createdAt", 1))
    inventory = {i["variantId"]: i for i in db.inventory.find({"variantId": {"$in": [v["_id"] for v in variants]}})}
    images = {m["_id"]: m for m in db.media.find({"_id": {"$in": product["imageIds"]}, "status": "ready"})}
    category = db.categories.find_one({"_id": product["categoryId"]})

    def variant_view(v: dict) -> dict:
        inv = inventory.get(v["_id"]) or {"onHand": 0, "reserved": 0, "lowStockThreshold": 0}
        available = max(0, inv["onHand"] - inv["reserved"])
        if staff:
            return {**public_variant(v, inv), "available": available, "inStock": available > 0}
        return {**public_variant(v), "available": available, "inStock": available > 0}

    return {
        **public_product(product),
        "category": category and {"id": str(category["_id"]), "name": category["name"], "slug": category["slug"]},
        "images": [public_media(images[i]) for i in product["imageIds"] if i in images],
        "variants": [variant_view(v) for v in variants],
    }
