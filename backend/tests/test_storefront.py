API = "/api/v1"


def titles(res):
    assert res.status_code == 200, res.text
    return [p["title"] for p in res.json()["data"]]


def test_public_listing_hides_drafts_and_unbuyable(client, seed):
    shoes = seed.category("Shoes")
    seed.product(shoes, "Runner", [("R-1", 4200, 3)])
    seed.product(shoes, "Draft Boot", [("D-1", 100, 1)], status="draft")
    seed.product(shoes, "Retired", [("X-1", 100, 1)], status="archived")
    seed.product(shoes, "Ghost", [("G-1", 100, 1, False)])  # active product, no active variant

    res = client.get(f"{API}/products")
    assert titles(res) == ["Runner"]
    item = res.json()["data"][0]
    assert item["priceMinMinor"] == 4200 and item["inStock"] is True and item["currency"] == "USD"
    assert res.json()["meta"]["total"] == 1


def test_search_filters_sort_and_pages(client, seed):
    shoes = seed.category("Shoes")
    trail = seed.category("Trail", parent=shoes)
    bags = seed.category("Bags")
    seed.product(shoes, "Road Runner", [("A", 5000, 1)], description="Light road shoe", featured=True)
    seed.product(trail, "Trail Runner", [("B", 7000, 0)], description="Grippy trail shoe")
    seed.product(bags, "Day Pack", [("C", 3000, 4), ("C2", 9000, 1)], description="Small backpack")

    assert set(titles(client.get(f"{API}/products?q=runner"))) == {"Road Runner", "Trail Runner"}
    assert titles(client.get(f"{API}/products?category=shoes&sort=price_asc")) == ["Road Runner", "Trail Runner"]
    assert titles(client.get(f"{API}/products?category={trail}")) == ["Trail Runner"]
    assert titles(client.get(f"{API}/products?inStock=true&sort=price_desc")) == ["Road Runner", "Day Pack"]
    assert titles(client.get(f"{API}/products?minPrice=8000")) == ["Day Pack"]  # any variant in range
    assert titles(client.get(f"{API}/products?minPrice=4000&maxPrice=6000")) == ["Road Runner"]
    assert titles(client.get(f"{API}/products?featured=true")) == ["Road Runner"]
    assert titles(client.get(f"{API}/products?category=nope")) == []

    page2 = client.get(f"{API}/products?sort=price_asc&limit=2&page=2")
    assert titles(page2) == ["Trail Runner"] and page2.json()["meta"]["total"] == 3
    assert client.get(f"{API}/products?limit=500").status_code == 422


def test_staff_can_list_drafts_customers_cannot(client, seed, login_as):
    shoes = seed.category("Shoes")
    seed.product(shoes, "Runner")
    seed.product(shoes, "Draft Boot", status="draft")
    assert titles(client.get(f"{API}/products?status=all", headers=login_as("customer"))) == ["Runner"]
    assert set(titles(client.get(f"{API}/products?status=all", headers=login_as("staff")))) == {"Runner", "Draft Boot"}
    assert titles(client.get(f"{API}/products?status=draft", headers=login_as("admin"))) == ["Draft Boot"]


def test_product_detail_by_slug_or_id(client, seed, login_as, db):
    shoes = seed.category("Shoes")
    pid, (v1, v2) = seed.product(shoes, "Runner", [("R-1", 4200, 3), ("R-2", 4500, 0, False)])
    draft, _ = seed.product(shoes, "Draft Boot", status="draft")
    db.inventory.update_one({"variantId": v1}, {"$set": {"reserved": 1}})

    res = client.get(f"{API}/products/runner")
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["category"]["slug"] == "shoes"
    assert [v["sku"] for v in data["variants"]] == ["R-1"]  # inactive hidden
    assert data["variants"][0]["available"] == 2 and "inventory" not in data["variants"][0]
    assert client.get(f"{API}/products/{pid}").json()["data"]["slug"] == "runner"

    assert client.get(f"{API}/products/draft-boot").status_code == 404
    assert client.get(f"{API}/products/{draft}", headers=login_as("staff")).status_code == 200
    staff_view = client.get(f"{API}/products/runner", headers=login_as("staff")).json()["data"]
    assert len(staff_view["variants"]) == 2 and staff_view["variants"][0]["inventory"]["reserved"] == 1
