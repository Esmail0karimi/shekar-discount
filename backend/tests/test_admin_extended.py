from fastapi.testclient import TestClient


def _login(client: TestClient, username: str, password: str) -> dict:
    resp = client.post("/api/v1/auth/login", data={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _make_editor(client: TestClient, admin: dict, username: str = "editor1") -> dict:
    password = f"{username}-pass-1"
    resp = client.post(
        "/api/v1/admin/users",
        json={"username": username, "password": password, "role": "editor"},
        headers=admin,
    )
    if resp.status_code == 409:  # قبلاً در تست دیگری ساخته شده
        return _login(client, username, password)
    assert resp.status_code == 201, resp.text
    return _login(client, username, password)


# ---------------------------------------------------------------- کاربران


def test_users_requires_admin(client: TestClient, auth_headers: dict):
    editor = _make_editor(client, auth_headers)
    assert client.get("/api/v1/admin/users", headers=editor).status_code == 403
    assert client.get("/api/v1/admin/users").status_code == 401


def test_user_create_login_update(client: TestClient, auth_headers: dict):
    resp = client.post(
        "/api/v1/admin/users",
        json={"username": "viewer1", "password": "viewer-pass-1", "role": "viewer"},
        headers=auth_headers,
    )
    assert resp.status_code == 201, resp.text
    user_id = resp.json()["id"]

    # تکراری
    resp = client.post(
        "/api/v1/admin/users",
        json={"username": "viewer1", "password": "viewer-pass-1"},
        headers=auth_headers,
    )
    assert resp.status_code == 409

    # ورود با کاربر جدید
    _login(client, "viewer1", "viewer-pass-1")

    # ارتقای نقش + بازنشانی رمز
    resp = client.patch(
        f"/api/v1/admin/users/{user_id}",
        json={"role": "editor", "password": "new-pass-123"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["role"] == "editor"
    _login(client, "viewer1", "new-pass-123")

    # غیرفعال‌سازی
    resp = client.patch(
        f"/api/v1/admin/users/{user_id}", json={"is_active": False}, headers=auth_headers
    )
    assert resp.status_code == 200
    assert resp.json()["is_active"] is False
    resp = client.post(
        "/api/v1/auth/login", data={"username": "viewer1", "password": "new-pass-123"}
    )
    assert resp.status_code == 403


def test_admin_cannot_demote_or_deactivate_self(client: TestClient, auth_headers: dict):
    me = client.get("/api/v1/auth/me", headers=auth_headers).json()
    resp = client.patch(
        f"/api/v1/admin/users/{me['id']}", json={"is_active": False}, headers=auth_headers
    )
    assert resp.status_code == 400
    resp = client.patch(
        f"/api/v1/admin/users/{me['id']}", json={"role": "viewer"}, headers=auth_headers
    )
    assert resp.status_code == 400


def test_editor_can_use_reports_but_not_users(client: TestClient, auth_headers: dict):
    editor = _make_editor(client, auth_headers)
    assert client.get("/api/v1/admin/reports", headers=editor).status_code == 200
    assert client.get("/api/v1/collector-runs", headers=editor).status_code == 200
    assert (
        client.post(
            "/api/v1/admin/users",
            json={"username": "x-user", "password": "password-1"},
            headers=editor,
        ).status_code
        == 403
    )


# ---------------------------------------------------------------- دسته‌бندی‌ها


def test_category_crud(client: TestClient, auth_headers: dict):
    resp = client.post(
        "/api/v1/categories",
        json={"name": "دسته تست", "slug": "test-cat"},
        headers=auth_headers,
    )
    assert resp.status_code == 201, resp.text
    cat_id = resp.json()["id"]

    resp = client.patch(
        f"/api/v1/categories/{cat_id}",
        json={"name": "دسته ویرایش‌شده", "slug": "test-cat", "parent_id": None, "is_active": True},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "دسته ویرایش‌شده"

    # والدِ خودش مجاز نیست
    resp = client.patch(
        f"/api/v1/categories/{cat_id}",
        json={"name": "x", "slug": "test-cat", "parent_id": cat_id, "is_active": True},
        headers=auth_headers,
    )
    assert resp.status_code == 400

    assert (
        client.delete(f"/api/v1/categories/{cat_id}", headers=auth_headers).status_code == 204
    )
    cats = client.get("/api/v1/categories").json()
    assert all(c["id"] != cat_id for c in cats)


# ---------------------------------------------------------------- لاگ و گزارش


def test_collector_runs_and_reports(client: TestClient, auth_headers: dict):
    store = client.post(
        "/api/v1/stores", json={"name": "فروشگاه گزارش", "slug": "report-store"}, headers=auth_headers
    ).json()
    source = client.post(
        "/api/v1/sources",
        json={
            "store_id": store["id"],
            "name": "منبع گزارش",
            "source_type": "manual",
            "connector_key": "demo",
        },
        headers=auth_headers,
    ).json()
    resp = client.post(f"/api/v1/sources/{source['id']}/check", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["last_status"] == "ok"

    runs = client.get("/api/v1/collector-runs", headers=auth_headers)
    assert runs.status_code == 200
    items = runs.json()
    assert len(items) >= 1
    assert items[0]["source_name"] == "منبع گزارش"
    assert items[0]["status"] in ("success", "partial", "failed")

    reports = client.get("/api/v1/admin/reports", headers=auth_headers)
    assert reports.status_code == 200
    data = reports.json()
    for key in ("totals", "per_store", "top_products", "recent_runs", "unverified_discounts"):
        assert key in data
    assert data["totals"]["stores"] >= 1
    assert any(s["store_id"] == store["id"] for s in data["per_store"])
    assert len(data["recent_runs"]) >= 1
