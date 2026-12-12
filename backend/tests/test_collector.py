from fastapi.testclient import TestClient


def test_collector_demo_connector_and_dedup(client: TestClient, auth_headers: dict):
    store = client.post(
        "/api/v1/stores",
        json={"name": "فروشگاه دمو", "slug": "demo"},
        headers=auth_headers,
    ).json()
    source = client.post(
        "/api/v1/sources",
        json={
            "store_id": store["id"],
            "name": "منبع دمو",
            "source_type": "manual",
            "connector_key": "demo",
        },
        headers=auth_headers,
    ).json()

    # اجرای اول: باید ردیف‌های جدید بسازد
    resp = client.post(f"/api/v1/sources/{source['id']}/check", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["last_status"] == "ok"

    resp = client.get("/api/v1/discounts", params={"status": "pending"})
    first_count = len(resp.json())
    assert first_count >= 2

    # اجرای دوم: نباید تکراری ثبت کند
    client.post(f"/api/v1/sources/{source['id']}/check", headers=auth_headers)
    resp = client.get("/api/v1/discounts", params={"status": "pending"})
    assert len(resp.json()) == first_count


def test_collector_unknown_connector_reports_error(client: TestClient, auth_headers: dict):
    store = client.post(
        "/api/v1/stores",
        json={"name": "فروشگاه خراب", "slug": "broken"},
        headers=auth_headers,
    ).json()
    source = client.post(
        "/api/v1/sources",
        json={
            "store_id": store["id"],
            "name": "منبع ناموجود",
            "source_type": "website",
            "connector_key": "does-not-exist",
        },
        headers=auth_headers,
    ).json()
    resp = client.post(f"/api/v1/sources/{source['id']}/check", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["last_status"] == "error"
    assert resp.json()["last_error"]


def test_review_queue_flow(client: TestClient, auth_headers: dict):
    resp = client.post(
        "/api/v1/review-queue",
        json={"title": "مورد نیازمند بررسی", "payload": '{"price": "?"}'},
    )
    assert resp.status_code == 201
    item_id = resp.json()["id"]

    resp = client.post(
        f"/api/v1/review-queue/{item_id}/decision",
        json={"decision": "approved", "notes": "تأیید شد"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "approved"

    # تصمیم مجدد مجاز نیست
    resp = client.post(
        f"/api/v1/review-queue/{item_id}/decision",
        json={"decision": "rejected"},
        headers=auth_headers,
    )
    assert resp.status_code == 409
