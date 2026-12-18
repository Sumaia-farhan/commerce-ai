from app.core.security import sign_claims, verify_claims
from app.modules.carts.service import verify_quote
from app.core.errors import AppError
import pytest
from datetime import timedelta

API = "/api/v1"


def add(client, headers, vid, quantity=1):
    return client.post(f"{API}/cart/items", headers=headers, json={"variantId": str(vid), "quantity": quantity})


def test_cart_add_update_remove(client, seed, login_as):
    me = login_as("customer")
    _, (a, b) = seed.product(seed.category("Shoes"), "Runner", [("R-1", 4200, 5), ("R-2", 1000, 5)])

    assert client.get(f"{API}/cart", headers=me).json()["data"]["items"] == []
    assert add(client, me, a, 2).status_code == 201
    cart = add(client, me, a, 1).json()["data"]  # same SKU increments
    assert len(cart["items"]) == 1 and cart["items"][0]["quantity"] == 3
    cart = add(client, me, b).json()["data"]
    assert cart["subtotalMinor"] == 3 * 4200 + 1000 and cart["itemCount"] == 4

    res = client.patch(f"{API}/cart/items/{a}", headers=me, json={"quantity": 1, "version": cart["version"]})
    assert res.status_code == 200 and res.json()["data"]["subtotalMinor"] == 4200 + 1000
    stale = client.patch(f"{API}/cart/items/{a}", headers=me, json={"quantity": 2, "version": cart["version"]})
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "cart_conflict"

    cart = client.delete(f"{API}/cart/items/{b}", headers=me).json()["data"]
    assert [i["sku"] for i in cart["items"]] == ["R-1"]


def test_cart_limits_and_stock(client, seed, login_as):
    me = login_as("customer")
    shoes = seed.category("Shoes")
    _, (a, out, off) = seed.product(shoes, "Runner", [("R-1", 4200, 20), ("R-0", 100, 0), ("R-X", 100, 5, False)])
    draft, (d,) = seed.product(shoes, "Draft", [("D-1", 100, 5)], status="draft")

    assert add(client, me, a, 11).status_code == 422  # schema cap
    add(client, me, a, 10)
    assert add(client, me, a, 1).json()["error"]["code"] == "quantity_limit"
    assert add(client, me, out).json()["error"]["code"] == "insufficient_stock"
    assert add(client, me, off).json()["error"]["code"] == "unavailable"
    assert add(client, me, d).json()["error"]["code"] == "unavailable"
    assert add(client, me, "not-an-id").status_code == 404

    many = [(f"M-{i}", 100, 5) for i in range(20)]
    _, vids = seed.product(shoes, "Many", many)
    for vid in vids[:19]:
        assert add(client, me, vid).status_code == 201
    assert add(client, me, vids[19]).json()["error"]["code"] == "cart_full"


def test_only_customers_have_carts(client, login_as):
    assert client.get(f"{API}/cart").status_code == 401
    assert client.get(f"{API}/cart", headers=login_as("staff")).status_code == 403


def test_carts_are_private(client, seed, login_as):
    alice, bob = login_as("customer"), login_as("customer")
    _, (a,) = seed.product(seed.category("Shoes"), "Runner", [("R-1", 4200, 5)])
    add(client, alice, a)
    assert client.get(f"{API}/cart", headers=bob).json()["data"]["items"] == []


def test_warnings_when_stock_changes_and_quote(client, seed, login_as, db):
    me = login_as("customer")
    db.store_settings.update_one({"_id": "store"}, {"$set": {"shippingFeeMinor": 500}})
    _, (a, b) = seed.product(seed.category("Shoes"), "Runner", [("R-1", 4200, 5), ("R-2", 1000, 5)])
    add(client, me, a, 2)
    add(client, me, b, 1)

    res = client.post(f"{API}/checkout/quote", headers=me, json={"deliveryMethod": "delivery"})
    assert res.status_code == 200, res.text
    quote = res.json()["data"]
    assert (quote["subtotalMinor"], quote["shippingMinor"], quote["totalMinor"]) == (9400, 500, 9900)
    pickup = client.post(f"{API}/checkout/quote", headers=me, json={"deliveryMethod": "pickup"}).json()["data"]
    assert pickup["totalMinor"] == 9400

    customer = db.users.find_one({"role": "customer"})
    claims = verify_quote(quote["quoteToken"], customer)
    assert claims["totalMinor"] == 9900 and claims["cartVersion"] == quote["cartVersion"]
    with pytest.raises(AppError):
        verify_quote(quote["quoteToken"] + "x", customer)  # tampered
    with pytest.raises(AppError):
        verify_quote(quote["quoteToken"], {"_id": "someone-else"})
    expired, _ = sign_claims({"sub": str(customer["_id"])}, "quote", timedelta(seconds=-1))
    assert verify_claims(expired, "quote") is None

    db.inventory.update_one({"variantId": a}, {"$set": {"onHand": 1}})
    cart = client.get(f"{API}/cart", headers=me).json()["data"]
    assert cart["hasIssues"] and cart["items"][0]["warning"] == "insufficient_stock"
    res = client.post(f"{API}/checkout/quote", headers=me, json={"deliveryMethod": "pickup"})
    assert res.status_code == 409 and res.json()["error"]["code"] == "cart_invalid"


def test_quote_needs_items(client, login_as):
    res = client.post(f"{API}/checkout/quote", headers=login_as("customer"), json={"deliveryMethod": "pickup"})
    assert res.json()["error"]["code"] == "cart_empty"
