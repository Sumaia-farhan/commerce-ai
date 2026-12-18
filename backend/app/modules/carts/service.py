from datetime import UTC, datetime, timedelta

from bson import ObjectId
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.core.errors import AppError
from app.core.security import sign_claims, verify_claims
from app.integrations import media
from app.modules.settings.service import get_store_settings
from app.shared.ids import parse_oid

MAX_LINES, MAX_QUANTITY = 20, 10
QUOTE_TTL = timedelta(minutes=15)


# ---------- reading ----------

def _load(db: Database, customer_id) -> dict:
    return db.carts.find_one({"customerId": customer_id}) or {"customerId": customer_id, "version": 0, "items": []}


def _lines(db: Database, items: list[dict]) -> list[dict]:
    """Enrich cart items with live prices and stock. Never trusts anything stored in the cart but IDs and quantities."""
    ids = [i["variantId"] for i in items]
    variants = {v["_id"]: v for v in db.product_variants.find({"_id": {"$in": ids}})}
    products = {p["_id"]: p for p in db.products.find({"_id": {"$in": [v["productId"] for v in variants.values()]}})}
    stock = {i["variantId"]: i for i in db.inventory.find({"variantId": {"$in": ids}})}
    thumbs = {m["_id"]: m["objectKey"] for m in db.media.find(
        {"_id": {"$in": [p["imageIds"][0] for p in products.values() if p["imageIds"]]}, "status": "ready"})}

    lines = []
    for item in items:
        v = variants.get(item["variantId"])
        p = v and products.get(v["productId"])
        inv = stock.get(item["variantId"]) or {"onHand": 0, "reserved": 0}
        available = max(0, inv["onHand"] - inv["reserved"])
        if not (v and p and v["active"] and p["status"] == "active"):
            warning = "unavailable"
        elif available == 0:
            warning = "out_of_stock"
        elif available < item["quantity"]:
            warning = "insufficient_stock"
        else:
            warning = None
        price = v["priceMinor"] if v else 0
        image_key = p and p["imageIds"] and thumbs.get(p["imageIds"][0])
        lines.append({
            "variantId": str(item["variantId"]),
            "productId": str(p["_id"]) if p else None,
            "productTitle": p["title"] if p else "Unavailable item",
            "productSlug": p["slug"] if p else None,
            "sku": v["sku"] if v else None,
            "label": v["label"] if v else None,
            "attributes": v["attributes"] if v else {},
            "unitPriceMinor": price,
            "quantity": item["quantity"],
            "lineTotalMinor": price * item["quantity"],
            "available": available,
            "warning": warning,
            "thumbUrl": media.public_url(image_key, thumb=True) if image_key else None,
        })
    return lines


def view_cart(db: Database, customer: dict) -> dict:
    cart = _load(db, customer["_id"])
    lines = _lines(db, cart["items"])
    return {
        "version": cart["version"],
        "items": lines,
        "currency": get_store_settings(db)["currency"],
        "subtotalMinor": sum(line["lineTotalMinor"] for line in lines if line["warning"] != "unavailable"),
        "itemCount": sum(line["quantity"] for line in lines),
        "hasIssues": any(line["warning"] for line in lines),
    }


# ---------- writing ----------

def _save(db: Database, cart: dict, items: list[dict]) -> bool:
    """Compare-and-swap on cart version, so concurrent edits never silently overwrite each other."""
    now = datetime.now(UTC)
    if "_id" not in cart:
        try:
            db.carts.insert_one({"customerId": cart["customerId"], "version": 1, "items": items,
                                 "createdAt": now, "updatedAt": now})
            return True
        except DuplicateKeyError:
            return False
    result = db.carts.update_one({"_id": cart["_id"], "version": cart["version"]},
                                 {"$set": {"items": items, "updatedAt": now}, "$inc": {"version": 1}})
    return result.modified_count == 1


def _mutate(db: Database, customer_id, change) -> None:
    for _ in range(3):
        cart = _load(db, customer_id)
        if _save(db, cart, change([dict(i) for i in cart["items"]])):
            return
    raise AppError(409, "cart_conflict", "Your cart changed at the same time; please try again")


def _purchasable(db: Database, variant_id: str) -> tuple[ObjectId, int]:
    vid = parse_oid(variant_id, "Variant")
    variant = db.product_variants.find_one({"_id": vid, "active": True})
    product = variant and db.products.find_one({"_id": variant["productId"], "status": "active"})
    if not product:
        raise AppError(422, "unavailable", "This item is not available")
    inv = db.inventory.find_one({"variantId": vid}) or {"onHand": 0, "reserved": 0}
    return vid, max(0, inv["onHand"] - inv["reserved"])


def _check_stock(available: int, quantity: int) -> None:
    if available < quantity:
        raise AppError(409, "insufficient_stock", f"Only {available} left in stock", {"available": available})


def add_item(db: Database, customer: dict, variant_id: str, quantity: int) -> None:
    vid, available = _purchasable(db, variant_id)

    def change(items: list[dict]) -> list[dict]:
        line = next((i for i in items if i["variantId"] == vid), None)
        new_quantity = (line["quantity"] if line else 0) + quantity
        if new_quantity > MAX_QUANTITY:
            raise AppError(422, "quantity_limit", f"At most {MAX_QUANTITY} of one item per order")
        if not line and len(items) >= MAX_LINES:
            raise AppError(422, "cart_full", f"A cart can hold at most {MAX_LINES} different items")
        _check_stock(available, new_quantity)
        if line:
            line["quantity"] = new_quantity
        else:
            items.append({"variantId": vid, "quantity": quantity})
        return items

    _mutate(db, customer["_id"], change)


def update_item(db: Database, customer: dict, variant_id: str, quantity: int, version: int) -> None:
    vid = parse_oid(variant_id, "Cart item")
    cart = _load(db, customer["_id"])
    if cart["version"] != version:
        raise AppError(409, "cart_conflict", "Your cart changed; review it and try again", {"version": cart["version"]})
    items = [dict(i) for i in cart["items"]]
    line = next((i for i in items if i["variantId"] == vid), None)
    if not line:
        raise AppError(404, "not_found", "Item is not in your cart")
    if quantity > line["quantity"]:
        _check_stock(_purchasable(db, variant_id)[1], quantity)
    line["quantity"] = quantity
    if not _save(db, cart, items):
        raise AppError(409, "cart_conflict", "Your cart changed; review it and try again")


def remove_item(db: Database, customer: dict, variant_id: str) -> None:
    vid = parse_oid(variant_id, "Cart item")
    _mutate(db, customer["_id"], lambda items: [i for i in items if i["variantId"] != vid])


# ---------- quote ----------

def build_quote(db: Database, customer: dict, delivery_method: str) -> dict:
    cart = _load(db, customer["_id"])
    if not cart["items"]:
        raise AppError(422, "cart_empty", "Your cart is empty")
    lines = _lines(db, cart["items"])
    if any(line["warning"] for line in lines):
        raise AppError(409, "cart_invalid", "Some items are unavailable or exceed stock", {"cart": view_cart(db, customer)})
    settings = get_store_settings(db)
    subtotal = sum(line["lineTotalMinor"] for line in lines)
    shipping = settings["shippingFeeMinor"] if delivery_method == "delivery" else 0
    quote = {
        "cartVersion": cart["version"],
        "deliveryMethod": delivery_method,
        "currency": settings["currency"],
        "lines": [{"variantId": line["variantId"], "unitPriceMinor": line["unitPriceMinor"],
                   "quantity": line["quantity"]} for line in lines],
        "subtotalMinor": subtotal,
        "shippingMinor": shipping,
        "totalMinor": subtotal + shipping,
    }
    token, expires_at = sign_claims({**quote, "sub": str(customer["_id"])}, "quote", QUOTE_TTL)
    return {**quote, "items": lines, "quoteToken": token, "expiresAt": expires_at}


def verify_quote(token: str, customer: dict) -> dict:
    """Used by checkout: the signed quote proves which prices the customer agreed to."""
    claims = verify_claims(token, "quote")
    if not claims or claims.get("sub") != str(customer["_id"]):
        raise AppError(409, "quote_invalid", "Quote expired or invalid; please review your order again")
    return claims
