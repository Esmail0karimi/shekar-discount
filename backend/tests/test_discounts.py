from fastapi.testclient import TestClient

from app.services.pricing import compute_discount_percent, validate_price_pair
from app.models.discount import VerificationStatus


def test_compute_percent():
    assert compute_discount_percent(1000, 800) == 20.0
    assert compute_discount_percent(1000, 1000) == 0.0
    assert compute_discount_percent(1000, 1200) == 0.0
    assert compute_discount_percent(None, 800) is None
    assert compute_discount_percent(0, 800) is None


def test_validate_pair_match():
    status, error = validate_price_pair(1000, 800, 20)
    assert status == VerificationStatus.VERIFIED
    assert error is None


def test_validate_pair_mismatch():
    status, error = validate_price_pair(1000, 900, 50)
    assert status == VerificationStatus.UNVERIFIED
    assert error is not None


def test_validate_pair_new_higher():
    status, _ = validate_price_pair(1000, 1200, None)
    assert status == VerificationStatus.UNVERIFIED


def _seed(client: TestClient, headers: dict) -> tuple[int, int]:
    import uuid

    slug = f"cmp-{uuid.uuid4().hex[:8]}"
    store = client.post(
        "/api/v1/stores",
        json={"name": f"فروشگاه مقایسه {slug}", "slug": slug},
        headers=headers,
    )
    assert store.status_code == 201, store.text
    product = client.post(
        "/api/v1/products",
        json={"name": f"برنج تست {slug}", "brand": "تست"},
        headers=headers,
    )
    assert product.status_code == 201, product.text
    return store.json()["id"], product.json()["id"]


def test_discount_create_verifies_prices(client: TestClient, auth_headers: dict):
    store_id, product_id = _seed(client, auth_headers)
    resp = client.post(
        "/api/v1/discounts",
        json={
            "name": "تخفیف برنج",
            "store_id": store_id,
            "product_id": product_id,
            "old_price": 1000000,
            "new_price": 800000,
            "discount_percent": 20,
        },
        headers=auth_headers,
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["verification"] == "verified"
    assert data["status"] == "pending"
    assert data["computed_percent"] == 20.0


def test_discount_mismatch_is_unverified(client: TestClient, auth_headers: dict):
    store_id, _ = _seed(client, auth_headers)
    resp = client.post(
        "/api/v1/discounts",
        json={
            "name": "تخفیف مشکوک",
            "store_id": store_id,
            "old_price": 1000000,
            "new_price": 950000,
            "discount_percent": 40,
        },
        headers=auth_headers,
    )
    assert resp.status_code == 201
    assert resp.json()["verification"] == "unverified"


def test_discount_list_filters_and_sort(client: TestClient, auth_headers: dict):
    store_id, product_id = _seed(client, auth_headers)
    for i, (old, new, pct) in enumerate([(1000, 500, 50), (2000, 1800, 10)]):
        resp = client.post(
            "/api/v1/discounts",
            json={
                "name": f"تخفیف {i}",
                "store_id": store_id,
                "product_id": product_id,
                "old_price": old,
                "new_price": new,
                "discount_percent": pct,
            },
            headers=auth_headers,
        )
        assert resp.status_code == 201
        client.patch(
            f"/api/v1/discounts/{resp.json()['id']}/status",
            json={"status": "active"},
            headers=auth_headers,
        )

    resp = client.get("/api/v1/discounts", params={"status": "active"})
    assert resp.status_code == 200
    assert len(resp.json()) >= 2

    resp = client.get("/api/v1/discounts", params={"min_percent": 40})
    assert resp.status_code == 200
    assert all(
        (d["discount_percent"] or 0) >= 40 or (d["computed_percent"] or 0) >= 40
        for d in resp.json()
    )

    resp = client.get("/api/v1/discounts", params={"sort": "highest_percent"})
    assert resp.status_code == 200
    percents = [d["discount_percent"] or 0 for d in resp.json()]
    assert percents == sorted(percents, reverse=True)


def test_price_history_and_current_prices(client: TestClient, auth_headers: dict):
    store_id, product_id = _seed(client, auth_headers)
    for price in (900000, 850000, 800000):
        resp = client.post(
            "/api/v1/prices",
            json={"product_id": product_id, "store_id": store_id, "price": price},
            headers=auth_headers,
        )
        assert resp.status_code == 201

    resp = client.get(f"/api/v1/products/{product_id}/price-history")
    assert resp.status_code == 200
    history = resp.json()
    assert len(history) == 3
    assert history[-1]["price"] == 800000

    resp = client.get(f"/api/v1/products/{product_id}/prices")
    assert resp.status_code == 200
    current = resp.json()
    assert len(current) == 1
    assert current[0]["price"] == 800000
    assert current[0]["previous_price"] == 850000


def test_dashboard_stats(client: TestClient, auth_headers: dict):
    resp = client.get("/api/v1/admin/stats", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["stores"] >= 1
    assert "active_discounts" in data
    assert "pending_review" in data
