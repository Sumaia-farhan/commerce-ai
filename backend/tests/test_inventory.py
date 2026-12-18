import uuid

API = "/api/v1"


def adjust(client, headers, sku, delta, op=None, reason="Recount"):
    return client.post(f"{API}/inventory/{sku}/adjustments", headers=headers,
                       json={"delta": delta, "reason": reason, "operationId": op or uuid.uuid4().hex})


def test_adjustments_are_validated_and_recorded(client, seed, login_as, db):
    staff = login_as("staff")
    seed.product(seed.category("Shoes"), "Runner", [("R-1", 4200, 0)])

    assert adjust(client, login_as("customer"), "R-1", 5).status_code == 403
    res = adjust(client, staff, "r-1", 5)  # SKU lookup is case-insensitive
    assert res.status_code == 201 and res.json()["data"]["onHand"] == 5
    assert adjust(client, staff, "R-1", -6).json()["error"]["code"] == "invalid_adjustment"
    assert adjust(client, staff, "R-1", 0).status_code == 422
    assert adjust(client, staff, "NOPE", 1).status_code == 404
    assert client.post(f"{API}/inventory/R-1/adjustments", headers=staff,
                       json={"delta": 1, "reason": "", "operationId": uuid.uuid4().hex}).status_code == 422

    history = client.get(f"{API}/inventory/R-1/movements", headers=staff).json()
    assert history["meta"]["total"] == 1 and history["data"][0]["deltaOnHand"] == 5


def test_adjustment_is_idempotent_by_operation_id(client, seed, login_as, db):
    staff = login_as("staff")
    seed.product(seed.category("Shoes"), "Runner", [("R-1", 4200, 0)])
    op = uuid.uuid4().hex
    assert adjust(client, staff, "R-1", 3, op).json()["data"]["onHand"] == 3
    assert adjust(client, staff, "R-1", 3, op).json()["data"]["onHand"] == 3  # retry: applied once
    assert db.inventory_movements.count_documents({}) == 1
    assert adjust(client, staff, "R-1", 4, op).json()["error"]["code"] == "operation_conflict"


def test_cannot_drop_below_reserved(client, seed, login_as, db):
    staff = login_as("staff")
    _, (vid,) = seed.product(seed.category("Shoes"), "Runner", [("R-1", 4200, 5)])
    db.inventory.update_one({"variantId": vid}, {"$set": {"reserved": 4}})
    assert adjust(client, staff, "R-1", -2).status_code == 409
    assert adjust(client, staff, "R-1", -1).json()["data"]["available"] == 0


def test_listing_low_stock_and_threshold(client, seed, login_as):
    staff = login_as("staff")
    shoes = seed.category("Shoes")
    seed.product(shoes, "Runner", [("R-1", 4200, 10), ("R-2", 4200, 1)])
    seed.product(shoes, "Old", [("O-1", 100, 0)], status="archived")

    res = client.get(f"{API}/inventory", headers=staff).json()
    assert [r["sku"] for r in res["data"]] == ["R-1", "R-2"]  # archived products excluded
    assert [r["sku"] for r in client.get(f"{API}/inventory?lowStock=true", headers=staff).json()["data"]] == ["R-2"]
    assert [r["sku"] for r in client.get(f"{API}/inventory?q=r-1", headers=staff).json()["data"]] == ["R-1"]

    res = client.patch(f"{API}/inventory/R-1", headers=staff, json={"lowStockThreshold": 20})
    assert res.status_code == 200 and res.json()["data"]["lowStock"] is True
    assert client.get(f"{API}/inventory", headers=login_as("customer")).status_code == 403
