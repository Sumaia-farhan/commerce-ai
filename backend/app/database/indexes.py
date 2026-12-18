from pymongo import ASCENDING as A, DESCENDING as D, TEXT, IndexModel
from pymongo.database import Database


def _u(*keys) -> IndexModel:
    return IndexModel(list(keys), unique=True)


def _i(*keys) -> IndexModel:
    return IndexModel(list(keys))


# Spec sections 6 and 7.
INDEXES: dict[str, list[IndexModel]] = {
    "users": [_u(("emailKey", A))],
    "sessions": [
        _u(("refreshTokenHash", A)),
        _i(("userId", A)),
        IndexModel([("expiresAt", A)], expireAfterSeconds=0),
    ],
    "categories": [_u(("slug", A)), _i(("parentId", A))],
    "products": [
        _u(("slug", A)),
        _i(("status", A), ("categoryId", A)),
        IndexModel(
            [("title", TEXT), ("description", TEXT), ("tags", TEXT)],
            weights={"title": 10, "tags": 5, "description": 1},
            name="product_text",
        ),
    ],
    "product_variants": [_u(("sku", A)), _i(("productId", A))],
    "media": [_u(("objectKey", A)), _i(("productId", A))],
    "inventory": [_u(("variantId", A))],
    "inventory_movements": [_u(("operationId", A)), _i(("variantId", A), ("createdAt", D))],
    "carts": [_u(("customerId", A))],
    "orders": [
        _u(("orderNo", A)),
        _u(("customerId", A), ("checkoutKey", A)),
        _i(("customerId", A), ("placedAt", D)),
        _i(("status", A), ("placedAt", D)),
        _i(("paymentStatus", A), ("paidAt", D)),
    ],
    "payments": [_u(("orderId", A))],
    "reviews": [_u(("customerId", A), ("productId", A)), _i(("productId", A), ("status", A))],
    "conversations": [_i(("ownerId", A))],
    "messages": [
        _u(("conversationId", A), ("requestId", A), ("role", A)),
        _i(("conversationId", A), ("createdAt", A)),
    ],
    "ai_artifacts": [_i(("requestedBy", A))],
    "jobs": [_i(("status", A), ("runAfter", A))],
    "ai_runs": [_u(("requestId", A))],
    "audit_logs": [_i(("entityType", A), ("entityId", A), ("createdAt", D))],
    "idempotency_keys": [
        _u(("userId", A), ("operation", A), ("key", A)),
        IndexModel([("expiresAt", A)], expireAfterSeconds=0),
    ],
    "daily_usage": [_u(("userId", A), ("dateKey", A))],
}


def ensure_indexes(db: Database) -> None:
    for name, models in INDEXES.items():
        db[name].create_indexes(models)
