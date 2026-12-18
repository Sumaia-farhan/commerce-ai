from fastapi.testclient import TestClient

from app.main import app
from app.modules.users.service import create_user

PW = "correct-horse-battery"
API = "/api/v1"


def register(client, email="ann@example.com", **extra):
    return client.post(f"{API}/auth/register", json={"email": email, "password": PW, "fullName": "Ann", **extra})


def login(client, email, pw=PW):
    res = client.post(f"{API}/auth/login", json={"email": email, "password": pw})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['data']['accessToken']}"}


def csrf(client):
    return {"X-CSRF-Token": client.cookies.get("csrf_token")}


def refresh_with(raw_refresh):
    """Refresh from a fresh client holding only the given token."""
    return TestClient(app).post(
        f"{API}/auth/refresh",
        headers={"Cookie": f"refresh_token={raw_refresh}; csrf_token=t", "X-CSRF-Token": "t"},
    )


def test_register_login_and_me(client):
    res = register(client, "Ann@Example.com")
    assert res.status_code == 201
    user = res.json()["data"]
    assert user["role"] == "customer" and "passwordHash" not in user

    headers = login(client, "ann@example.com")  # email match is case-insensitive
    me = client.get(f"{API}/users/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["data"]["email"] == "Ann@example.com"  # validator lowercases the domain
    assert "passwordHash" not in me.text


def test_register_cannot_choose_role_and_never_echoes_password(client):
    res = register(client, role="admin")
    assert res.status_code == 422
    assert PW not in res.text


def test_duplicate_email_conflicts(client):
    assert register(client).status_code == 201
    res = register(client, "ANN@example.com")
    assert res.status_code == 409 and res.json()["error"]["code"] == "email_taken"


def test_login_errors_are_generic(client):
    register(client)
    wrong_pw = client.post(f"{API}/auth/login", json={"email": "ann@example.com", "password": "nope-nope"})
    unknown = client.post(f"{API}/auth/login", json={"email": "ghost@example.com", "password": PW})
    assert wrong_pw.status_code == unknown.status_code == 401
    assert wrong_pw.json()["error"] == unknown.json()["error"]


def test_protected_routes_need_valid_token(client):
    assert client.get(f"{API}/users/me").status_code == 401
    assert client.get(f"{API}/users/me", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_profile_update_cannot_touch_role(client):
    register(client)
    headers = login(client, "ann@example.com")
    assert client.patch(f"{API}/users/me", headers=headers, json={"role": "admin"}).status_code == 422
    res = client.patch(f"{API}/users/me", headers=headers, json={"fullName": "Ann B", "phone": "+1 555 0100"})
    assert res.status_code == 200
    assert res.json()["data"]["fullName"] == "Ann B" and res.json()["data"]["role"] == "customer"


def test_refresh_rotates_and_old_token_is_dead(client):
    register(client)
    login(client, "ann@example.com")
    old_refresh = client.cookies.get("refresh_token")

    assert client.post(f"{API}/auth/refresh").status_code == 403  # missing CSRF header
    res = client.post(f"{API}/auth/refresh", headers=csrf(client))
    assert res.status_code == 200 and res.json()["data"]["accessToken"]
    assert client.cookies.get("refresh_token") != old_refresh

    assert refresh_with(old_refresh).status_code == 401


def test_logout_revokes_session(client):
    register(client)
    login(client, "ann@example.com")
    current = client.cookies.get("refresh_token")
    assert client.post(f"{API}/auth/logout", headers=csrf(client)).status_code == 204

    assert refresh_with(current).status_code == 401


def test_admin_routes_are_admin_only(client, db):
    create_user(db, "admin@example.com", PW, "Admin", role="admin")
    create_user(db, "staff@example.com", PW, "Staff", role="staff")
    cust = create_user(db, "cust@example.com", PW, "Cust")
    admin, staff, customer = (login(client, f"{r}@example.com") for r in ("admin", "staff", "cust"))

    for headers, expected in ((customer, 403), (staff, 403), (admin, 200)):
        assert client.get(f"{API}/admin/settings", headers=headers).status_code == expected
        assert client.get(f"{API}/admin/users", headers=headers).status_code == expected
    assert client.patch(f"{API}/admin/users/{cust['_id']}", headers=staff, json={"role": "staff"}).status_code == 403


def test_admin_updates_settings_with_audit(client, db):
    create_user(db, "admin@example.com", PW, "Admin", role="admin")
    admin = login(client, "admin@example.com")

    res = client.patch(f"{API}/admin/settings", headers=admin, json={"shippingFeeMinor": 500, "timezone": "Africa/Nairobi"})
    assert res.status_code == 200
    assert res.json()["data"]["shippingFeeMinor"] == 500
    assert db.audit_logs.count_documents({"entityType": "store_settings"}) == 1

    assert client.patch(f"{API}/admin/settings", headers=admin, json={"timezone": "Mars/Base"}).status_code == 422
    assert client.patch(f"{API}/admin/settings", headers=admin, json={"shippingFeeMinor": -1}).status_code == 422


def test_currency_locked_after_first_order(client, db):
    create_user(db, "admin@example.com", PW, "Admin", role="admin")
    admin = login(client, "admin@example.com")
    assert client.patch(f"{API}/admin/settings", headers=admin, json={"currency": "EUR"}).status_code == 200
    db.orders.insert_one({"orderNo": "T-1"})
    res = client.patch(f"{API}/admin/settings", headers=admin, json={"currency": "USD"})
    assert res.status_code == 409 and res.json()["error"]["code"] == "currency_locked"


def test_last_admin_is_protected(client, db):
    first = create_user(db, "admin@example.com", PW, "Admin", role="admin")
    staff = create_user(db, "staff@example.com", PW, "Staff", role="staff")
    admin = login(client, "admin@example.com")

    res = client.patch(f"{API}/admin/users/{first['_id']}", headers=admin, json={"role": "staff"})
    assert res.status_code == 409 and res.json()["error"]["code"] == "last_admin"
    assert client.patch(f"{API}/admin/users/{first['_id']}", headers=admin, json={"status": "disabled"}).status_code == 409

    assert client.patch(f"{API}/admin/users/{staff['_id']}", headers=admin, json={"role": "admin"}).status_code == 200
    assert client.patch(f"{API}/admin/users/{first['_id']}", headers=admin, json={"role": "staff"}).status_code == 200


def test_disabled_user_is_locked_out(client, db):
    create_user(db, "admin@example.com", PW, "Admin", role="admin")
    cust = create_user(db, "cust@example.com", PW, "Cust")
    admin = login(client, "admin@example.com")
    cust_client = TestClient(app)
    customer = login(cust_client, "cust@example.com")

    assert client.patch(f"{API}/admin/users/{cust['_id']}", headers=admin, json={"status": "disabled"}).status_code == 200
    assert cust_client.get(f"{API}/users/me", headers=customer).status_code == 401  # role/status checked live
    assert cust_client.post(f"{API}/auth/refresh", headers=csrf(cust_client)).status_code == 401
    bad = cust_client.post(f"{API}/auth/login", json={"email": "cust@example.com", "password": PW})
    assert bad.status_code == 401


def test_bad_object_id_is_404(client, db):
    create_user(db, "admin@example.com", PW, "Admin", role="admin")
    admin = login(client, "admin@example.com")
    assert client.patch(f"{API}/admin/users/not-an-id", headers=admin, json={"role": "staff"}).status_code == 404
