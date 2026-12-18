import io

import pytest
from PIL import Image

from app.modules.users.service import create_user

PW = "correct-horse-battery"
API = "/api/v1"


@pytest.fixture
def staff(client, db):
    create_user(db, "staff@example.com", PW, "Staff", role="staff")
    res = client.post(f"{API}/auth/login", json={"email": "staff@example.com", "password": PW})
    return {"Authorization": f"Bearer {res.json()['data']['accessToken']}"}


@pytest.fixture
def customer(client, db):
    create_user(db, "cust@example.com", PW, "Cust")
    res = client.post(f"{API}/auth/login", json={"email": "cust@example.com", "password": PW})
    return {"Authorization": f"Bearer {res.json()['data']['accessToken']}"}


def make_category(client, headers, name="Shoes", **extra):
    res = client.post(f"{API}/categories", headers=headers, json={"name": name, **extra})
    assert res.status_code == 201, res.text
    return res.json()["data"]


def make_product(client, headers, category_id, **extra):
    body = {"title": "Everyday Runner", "categoryId": category_id, **extra}
    res = client.post(f"{API}/products", headers=headers, json=body)
    assert res.status_code == 201, res.text
    return res.json()["data"]


def image_bytes(fmt="PNG", size=(64, 48), mode="RGB", **save):
    out = io.BytesIO()
    Image.new(mode, size, "white" if mode != "1" else 1).save(out, format=fmt, **save)
    return out.getvalue()


def upload(client, headers, product_id, data, name="photo.png", ctype="image/png"):
    return client.post(f"{API}/products/{product_id}/images", headers=headers,
                       files={"file": (name, data, ctype)}, data={"altText": "A shoe"})


# ---------- categories ----------

def test_category_tree_and_permissions(client, staff, customer):
    assert client.post(f"{API}/categories", headers=customer, json={"name": "X"}).status_code == 403
    assert client.post(f"{API}/categories", json={"name": "X"}).status_code == 401

    root = make_category(client, staff, "Shoes")
    child = make_category(client, staff, "Running Shoes", parentId=root["id"])
    assert child["slug"] == "running-shoes"

    tree = client.get(f"{API}/categories").json()["data"]  # public
    assert [c["name"] for c in tree] == ["Shoes"]
    assert tree[0]["children"][0]["id"] == child["id"]


def test_category_slug_unique_and_cycles_rejected(client, staff):
    root = make_category(client, staff, "Shoes")
    child = make_category(client, staff, "Trail", parentId=root["id"])
    grandchild = make_category(client, staff, "Ultra", parentId=child["id"])

    assert client.post(f"{API}/categories", headers=staff, json={"name": "shoes!"}).status_code == 409
    for new_parent in (root["id"], grandchild["id"]):
        res = client.patch(f"{API}/categories/{root['id']}", headers=staff, json={"parentId": new_parent})
        assert res.status_code == 409 and res.json()["error"]["code"] == "category_cycle"
    # moving to top level is fine
    assert client.patch(f"{API}/categories/{child['id']}", headers=staff, json={"parentId": None}).json()["data"]["parentId"] is None


def test_category_archive_rules(client, staff):
    root = make_category(client, staff, "Shoes")
    child = make_category(client, staff, "Trail", parentId=root["id"])
    assert client.delete(f"{API}/categories/{root['id']}", headers=staff).json()["error"]["code"] == "has_children"

    product = make_product(client, staff, child["id"])
    assert client.delete(f"{API}/categories/{child['id']}", headers=staff).json()["error"]["code"] == "has_products"

    client.delete(f"{API}/products/{product['id']}", headers=staff)
    assert client.delete(f"{API}/categories/{child['id']}", headers=staff).status_code == 200
    assert client.delete(f"{API}/categories/{root['id']}", headers=staff).status_code == 200
    assert client.get(f"{API}/categories").json()["data"] == []
    # archived categories can't receive products
    res = client.post(f"{API}/products", headers=staff, json={"title": "X", "categoryId": root["id"]})
    assert res.status_code == 422


# ---------- products & variants ----------

def test_product_publish_checks(client, staff, customer, db):
    cat = make_category(client, staff)
    assert client.post(f"{API}/products", headers=customer, json={"title": "X", "categoryId": cat["id"]}).status_code == 403

    product = make_product(client, staff, cat["id"], tags=["Shoes", "shoes", "Run"])
    assert product["status"] == "draft" and product["slug"] == "everyday-runner"
    assert product["tags"] == ["shoes", "run"]

    res = client.patch(f"{API}/products/{product['id']}", headers=staff, json={"status": "active"})
    assert res.status_code == 422 and res.json()["error"]["code"] == "not_publishable"
    assert len(res.json()["error"]["details"]) == 2  # description + active variant

    res = client.post(f"{API}/products/{product['id']}/variants", headers=staff,
                      json={"sku": " er-42-blk ", "label": "42 / Black", "attributes": {"size": "42", "color": "Black"},
                            "priceMinor": 4200})
    assert res.status_code == 201, res.text
    variant = res.json()["data"]
    assert variant["sku"] == "ER-42-BLK" and variant["currency"] == "USD"
    assert variant["inventory"] == {"onHand": 0, "reserved": 0, "available": 0, "lowStockThreshold": 5}

    res = client.patch(f"{API}/products/{product['id']}", headers=staff,
                       json={"status": "active", "description": "Cushioned daily trainer."})
    assert res.status_code == 200 and res.json()["data"]["status"] == "active"


def test_variant_rules(client, staff, db):
    cat = make_category(client, staff)
    product = make_product(client, staff, cat["id"])
    url = f"{API}/products/{product['id']}/variants"
    variant = client.post(url, headers=staff, json={"sku": "ER-1", "label": "One", "priceMinor": 100}).json()["data"]

    dup = client.post(url, headers=staff, json={"sku": "er-1", "label": "Dup", "priceMinor": 100})
    assert dup.status_code == 409 and dup.json()["error"]["code"] == "sku_taken"
    assert db.inventory.count_documents({}) == 1  # failed insert left no orphan inventory

    assert client.post(url, headers=staff, json={"sku": "BAD SKU", "label": "x", "priceMinor": 1}).status_code == 422
    assert client.post(url, headers=staff, json={"sku": "OK-2", "label": "x", "priceMinor": -1}).status_code == 422
    assert client.post(url, headers=staff, json={"sku": "OK-3", "label": "x", "priceMinor": 9.99}).status_code == 422

    vurl = f"{url}/{variant['id']}"
    assert client.patch(vurl, headers=staff, json={"onHand": 50}).status_code == 422  # no stock edits here
    res = client.patch(vurl, headers=staff, json={"priceMinor": 150, "active": False})
    assert res.status_code == 200
    assert res.json()["data"]["priceMinor"] == 150 and res.json()["data"]["active"] is False

    other = make_product(client, staff, cat["id"], title="Other")
    assert client.patch(f"{API}/products/{other['id']}/variants/{variant['id']}", headers=staff,
                        json={"label": "x"}).status_code == 404


def test_archived_product_is_read_only(client, staff, db):
    cat = make_category(client, staff)
    product = make_product(client, staff, cat["id"])
    res = client.delete(f"{API}/products/{product['id']}", headers=staff)
    assert res.status_code == 200 and res.json()["data"]["status"] == "archived"
    assert db.products.count_documents({}) == 1  # archived, not deleted
    assert client.patch(f"{API}/products/{product['id']}", headers=staff, json={"title": "New"}).status_code == 409
    assert client.post(f"{API}/products/{product['id']}/variants", headers=staff,
                       json={"sku": "A", "label": "a", "priceMinor": 1}).status_code == 409


def test_duplicate_product_slug(client, staff):
    cat = make_category(client, staff)
    make_product(client, staff, cat["id"])
    res = client.post(f"{API}/products", headers=staff, json={"title": "Everyday  Runner!", "categoryId": cat["id"]})
    assert res.status_code == 409


# ---------- images ----------

def test_image_upload_reencodes_and_strips_metadata(client, staff, customer):
    cat = make_category(client, staff)
    product = make_product(client, staff, cat["id"])

    exif = Image.Exif()
    exif[0x010E] = "secret description"  # ImageDescription
    data = image_bytes("JPEG", (2400, 1200), exif=exif)
    assert upload(client, customer, product["id"], data).status_code == 403

    res = upload(client, staff, product["id"], data, "../../evil.jpg", "image/jpeg")
    assert res.status_code == 201, res.text
    img = res.json()["data"]
    assert img["width"] == 2400 and img["status"] == "ready"

    served = client.get(img["url"])
    assert served.status_code == 200 and served.headers["content-type"] == "image/webp"
    with Image.open(io.BytesIO(served.content)) as out:
        assert out.format == "WEBP" and max(out.size) == 1600
        assert not out.getexif()
    with Image.open(io.BytesIO(client.get(img["thumbUrl"]).content)) as thumb:
        assert max(thumb.size) == 400

    assert client.get(f"{API}/media/..%2F..%2Foriginals").status_code == 404

    refreshed = client.patch(f"{API}/products/{product['id']}", headers=staff, json={}).json()["data"]
    assert refreshed["imageIds"] == [img["id"]]


def test_image_validation(client, staff):
    cat = make_category(client, staff)
    product = make_product(client, staff, cat["id"])

    assert upload(client, staff, product["id"], b"not an image").status_code == 422
    gif = image_bytes("GIF")
    assert upload(client, staff, product["id"], gif, "a.gif", "image/gif").status_code == 422
    huge = b"\x00" * (5 * 1024 * 1024 + 1)
    assert upload(client, staff, product["id"], huge).status_code == 413
    bomb = image_bytes("PNG", (6000, 6000), mode="1")  # tiny file, 36M pixels
    res = upload(client, staff, product["id"], bomb)
    assert res.status_code == 413 and res.json()["error"]["code"] == "image_too_large"


def test_archived_image_is_hidden_and_unlinked(client, staff):
    cat = make_category(client, staff)
    product = make_product(client, staff, cat["id"])
    img = upload(client, staff, product["id"], image_bytes()).json()["data"]
    vurl = f"{API}/products/{product['id']}/variants"
    variant = client.post(vurl, headers=staff, json={"sku": "IMG-1", "label": "x", "priceMinor": 1,
                                                     "imageId": img["id"]}).json()["data"]
    assert variant["imageId"] == img["id"]

    res = client.delete(f"{API}/products/{product['id']}/images/{img['id']}", headers=staff)
    assert res.status_code == 200 and res.json()["data"]["status"] == "archived"
    assert client.get(img["url"]).status_code == 404
    unlinked = client.patch(f"{vurl}/{variant['id']}", headers=staff, json={}).json()["data"]
    assert unlinked["imageId"] is None
    assert client.patch(f"{vurl}/{variant['id']}", headers=staff, json={"imageId": img["id"]}).status_code == 422
