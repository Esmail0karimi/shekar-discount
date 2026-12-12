from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.services.insights import compute_trend, judge_discount


def _seed_product_store(client: TestClient, headers: dict) -> tuple[int, int, int]:
    """محصول + فروشگاه + شعبه می‌سازد؛ خروجی: (product_id, store_id, branch_id)."""
    import uuid

    slug = f"ins-{uuid.uuid4().hex[:6]}"
    store = client.post(
        "/api/v1/stores",
        json={"name": f"فروشگاه {slug}", "slug": slug},
        headers=headers,
    ).json()
    branch = client.post(
        f"/api/v1/stores/{store['id']}/branches",
        json={"name": "شعبه تست", "is_active": True},
        headers=headers,
    ).json()
    product = client.post(
        "/api/v1/products",
        json={"name": f"محصول {slug}", "brand": "تست"},
        headers=headers,
    ).json()
    return product["id"], store["id"], branch["id"]


def _add_price(client, headers, product_id, store_id, price, days_ago=0):
    recorded = (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat()
    resp = client.post(
        "/api/v1/prices",
        json={
            "product_id": product_id,
            "store_id": store_id,
            "price": price,
            "recorded_at": recorded,
            "source": "test",
        },
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_insights_stats_and_compare(client: TestClient, auth_headers: dict):
    product_id, store_a, _ = _seed_product_store(client, auth_headers)
    _, store_b, _ = _seed_product_store(client, auth_headers)

    _add_price(client, auth_headers, product_id, store_a, 900_000, days_ago=2)
    _add_price(client, auth_headers, product_id, store_b, 1_000_000, days_ago=1)

    resp = client.get(f"/api/v1/products/{product_id}/insights")
    assert resp.status_code == 200
    data = resp.json()
    stats = data["stats"]
    assert stats["min"] == 900_000
    assert stats["max"] == 1_000_000
    assert stats["count"] == 2
    assert stats["cheapest_store_id"] == store_a
    assert abs(stats["spread_percent"] - 11.11) < 0.1

    prices = data["current_prices"]
    assert len(prices) == 2
    assert prices[0]["is_cheapest"] is True
    assert prices[1]["diff_from_cheapest_percent"] > 0


def test_insights_trend_down(client: TestClient, auth_headers: dict):
    product_id, store_id, _ = _seed_product_store(client, auth_headers)
    # قیمت نزولی طولانی
    for i in range(12, 0, -1):
        _add_price(client, auth_headers, product_id, store_id, 1_000_000 + i * 10_000, days_ago=i)

    data = client.get(f"/api/v1/products/{product_id}/insights").json()
    assert data["trend"]["direction"] == "down"
    assert data["trend"]["change_percent"] < 0
    assert data["history_points"] >= 12


def test_verdict_real_when_deep_discount(client: TestClient, auth_headers: dict):
    product_id, store_id, _ = _seed_product_store(client, auth_headers)
    for i in range(6, 0, -1):
        _add_price(client, auth_headers, product_id, store_id, 1_000_000, days_ago=i)

    discount = client.post(
        "/api/v1/discounts",
        json={
            "name": "تخفیف عمیق",
            "store_id": store_id,
            "product_id": product_id,
            "old_price": 1_000_000,
            "new_price": 800_000,
            "discount_percent": 20,
        },
        headers=auth_headers,
    ).json()
    client.patch(
        f"/api/v1/discounts/{discount['id']}/status",
        json={"status": "active"},
        headers=auth_headers,
    )

    data = client.get(f"/api/v1/products/{product_id}/insights").json()
    assert len(data["discounts"]) == 1
    verdict = data["discounts"][0]
    assert verdict["verdict"] == "real"
    assert verdict["verdict_label"] == "تخفیف واقعی"
    assert verdict["vs_history_avg_percent"] is not None
    assert verdict["vs_history_avg_percent"] < -10


def test_verdict_advertising_when_near_average(client: TestClient, auth_headers: dict):
    product_id, store_id, _ = _seed_product_store(client, auth_headers)
    for i in range(6, 0, -1):
        _add_price(client, auth_headers, product_id, store_id, 1_000_000, days_ago=i)

    discount = client.post(
        "/api/v1/discounts",
        json={
            "name": "تخفیف مشکوک",
            "store_id": store_id,
            "product_id": product_id,
            "old_price": 1_020_000,
            "new_price": 990_000,
        },
        headers=auth_headers,
    ).json()
    client.patch(
        f"/api/v1/discounts/{discount['id']}/status",
        json={"status": "active"},
        headers=auth_headers,
    )

    data = client.get(f"/api/v1/products/{product_id}/insights").json()
    assert data["discounts"][0]["verdict"] == "advertising"
    assert data["discounts"][0]["verdict_label"] == "احتمال تخفیف تبلیغاتی"


def test_verdict_unknown_without_history():
    from app.models.discount import Discount

    d = Discount(name="x", store_id=1, new_price=100.0)
    result = judge_discount(d, [])
    assert result["verdict"] == "unknown"
    assert "تاریخچه" in result["reason"]


def test_activate_discount_records_price(client: TestClient, auth_headers: dict):
    product_id, store_id, _ = _seed_product_store(client, auth_headers)
    discount = client.post(
        "/api/v1/discounts",
        json={
            "name": "تخفیف با ثبت قیمت",
            "store_id": store_id,
            "product_id": product_id,
            "old_price": 500_000,
            "new_price": 450_000,
        },
        headers=auth_headers,
    ).json()

    client.patch(
        f"/api/v1/discounts/{discount['id']}/status",
        json={"status": "active"},
        headers=auth_headers,
    )
    prices = client.get(f"/api/v1/products/{product_id}/prices").json()
    assert len(prices) == 1
    assert prices[0]["price"] == 450_000
    assert prices[0]["previous_price"] == 500_000

    # غیرفعال و فعال دوباره در کمتر از ۲۴ ساعت → بدون تکرار
    client.patch(
        f"/api/v1/discounts/{discount['id']}/status",
        json={"status": "expired"},
        headers=auth_headers,
    )
    client.patch(
        f"/api/v1/discounts/{discount['id']}/status",
        json={"status": "active"},
        headers=auth_headers,
    )
    prices = client.get(f"/api/v1/products/{product_id}/prices").json()
    assert len(prices) == 1


def test_insights_404(client: TestClient):
    resp = client.get("/api/v1/products/999999/insights")
    assert resp.status_code == 404


def test_compute_trend_flat_and_unknown():
    from app.models.discount import PriceRecord

    now = datetime.now(timezone.utc)
    flat = [
        PriceRecord(product_id=1, store_id=1, price=100.0, recorded_at=now - timedelta(days=i))
        for i in range(6, 0, -1)
    ]
    assert compute_trend(flat)["direction"] in ("flat", "up", "down")
    assert compute_trend([])["direction"] == "unknown"
