from fastapi.testclient import TestClient


def _create_store(client: TestClient, headers: dict, slug: str = "refah-test") -> dict:
    resp = client.post(
        "/api/v1/stores",
        json={"name": f"فروشگاه {slug}", "slug": slug},
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_store_requires_auth(client: TestClient):
    assert client.get("/api/v1/stores").status_code == 200  # خواندن عمومی
    resp = client.post("/api/v1/stores", json={"name": "x", "slug": "x"})
    assert resp.status_code == 401


def test_store_crud_and_branch(client: TestClient, auth_headers: dict):
    store = _create_store(client, auth_headers)

    resp = client.get("/api/v1/stores")
    assert resp.status_code == 200
    assert any(s["id"] == store["id"] for s in resp.json())

    resp = client.post(
        f"/api/v1/stores/{store['id']}/branches",
        json={"name": "شعبه مرکزی", "address": "ساری"},
        headers=auth_headers,
    )
    assert resp.status_code == 201, resp.text

    resp = client.get(f"/api/v1/stores/{store['id']}")
    assert resp.status_code == 200
    detail = resp.json()
    assert detail["branch_count"] == 1
    assert detail["branches"][0]["name"] == "شعبه مرکزی"

    # تکراری بودن اسلاگ
    resp = client.post(
        "/api/v1/stores",
        json={"name": "دیگر", "slug": "refah-test"},
        headers=auth_headers,
    )
    assert resp.status_code == 409

    # حذف منطقی
    resp = client.delete(f"/api/v1/stores/{store['id']}", headers=auth_headers)
    assert resp.status_code == 204
    resp = client.get(f"/api/v1/stores/{store['id']}")
    assert resp.status_code == 200
    assert resp.json()["is_active"] is False


def test_editor_can_read_admin_can_delete(client: TestClient, auth_headers: dict):
    store = _create_store(client, auth_headers, slug="canbo-test")
    # کاربر بدون توکن نمی‌تواند حذف کند
    assert client.delete(f"/api/v1/stores/{store['id']}").status_code == 401
