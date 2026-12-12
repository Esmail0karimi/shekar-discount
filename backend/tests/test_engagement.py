import time

from fastapi.testclient import TestClient


def _register(client: TestClient, username: str, password: str = "user-pass-123") -> dict:
    resp = client.post(
        "/api/v1/auth/register",
        json={"username": username, "password": password, "full_name": "کاربر تست"},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _login(client: TestClient, username: str, password: str = "user-pass-123") -> dict:
    resp = client.post("/api/v1/auth/login", data={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


# ---------------------------------------------------------------- ثبت‌نام


def test_register_and_login_viewer(client: TestClient):
    user = _register(client, "visitor1")
    assert user["role"] == "viewer"
    headers = _login(client, "visitor1")
    me = client.get("/api/v1/auth/me", headers=headers).json()
    assert me["username"] == "visitor1"
    assert me["role"] == "viewer"


def test_register_duplicate(client: TestClient):
    _register(client, "visitor2")
    resp = client.post(
        "/api/v1/auth/register",
        json={"username": "visitor2", "password": "user-pass-123"},
    )
    assert resp.status_code == 409


def test_register_weak_password(client: TestClient):
    resp = client.post(
        "/api/v1/auth/register", json={"username": "weakuser", "password": "123"}
    )
    assert resp.status_code == 422


# ---------------------------------------------------------------- علاقه‌مندی


def test_favorites_require_auth(client: TestClient):
    assert client.get("/api/v1/favorites").status_code == 401
    resp = client.post("/api/v1/favorites", json={"kind": "product", "target_id": 1})
    assert resp.status_code == 401


def test_favorites_crud_and_sync(client: TestClient):
    _register(client, "favuser")
    headers = _login(client, "favuser")

    # افزودن
    resp = client.post(
        "/api/v1/favorites",
        json={"kind": "product", "target_id": 11, "label": "برنج"},
        headers=headers,
    )
    assert resp.status_code == 201
    fav_id = resp.json()["id"]

    # تکراری → همان قبلی
    resp2 = client.post(
        "/api/v1/favorites", json={"kind": "product", "target_id": 11}, headers=headers
    )
    assert resp2.status_code == 201
    assert resp2.json()["id"] == fav_id

    # لیست
    items = client.get("/api/v1/favorites", headers=headers).json()
    assert len(items) == 1

    # همگام‌سازی از localStorage (مرورگر دیگر)
    resp = client.post(
        "/api/v1/favorites/sync",
        json={
            "items": [
                {"kind": "product", "target_id": 22, "label": "روغن"},
                {"kind": "store", "target_id": 3, "label": "فروشگاه"},
                {"kind": "product", "target_id": 11},  # تکراری — نباید دوباره اضافه شود
            ]
        },
        headers=headers,
    )
    assert resp.status_code == 200
    assert len(resp.json()) == 3

    # حذف
    resp = client.delete(f"/api/v1/favorites/{fav_id}", headers=headers)
    assert resp.status_code == 204
    items = client.get("/api/v1/favorites", headers=headers).json()
    assert len(items) == 2


def test_favorites_cannot_delete_others(client: TestClient):
    _register(client, "favuser2")
    headers = _login(client, "favuser2")
    resp = client.post(
        "/api/v1/favorites", json={"kind": "product", "target_id": 99}, headers=headers
    )
    fav_id = resp.json()["id"]

    _register(client, "favuser3")
    headers3 = _login(client, "favuser3")
    assert client.delete(f"/api/v1/favorites/{fav_id}", headers=headers3).status_code == 404


# ---------------------------------------------------------------- Web Push


def test_push_public_key(client: TestClient):
    resp = client.get("/api/v1/push/public-key")
    assert resp.status_code == 200
    key = resp.json()["public_key"]
    assert isinstance(key, str) and len(key) > 40


def test_push_subscribe_requires_auth(client: TestClient):
    resp = client.post(
        "/api/v1/push/subscribe",
        json={"endpoint": "https://push.example/abc", "keys": {"p256dh": "x" * 40, "auth": "y" * 16}},
    )
    assert resp.status_code == 401


def test_push_subscribe_and_unsubscribe(client: TestClient):
    _register(client, "pushuser")
    headers = _login(client, "pushuser")
    payload = {
        "endpoint": "https://push.example/endpoint-1",
        "keys": {"p256dh": "x" * 40, "auth": "y" * 16},
    }
    assert client.post("/api/v1/push/subscribe", json=payload, headers=headers).status_code == 201
    # ثبت مجدد همان endpoint بدون خطا
    assert client.post("/api/v1/push/subscribe", json=payload, headers=headers).status_code == 201

    assert (
        client.post("/api/v1/push/unsubscribe", json={"endpoint": payload["endpoint"]}, headers=headers).status_code
        == 204
    )


def test_notify_users_for_discount_targets_favorites(client: TestClient, monkeypatch, auth_headers):
    from app.core.database import SessionLocal
    from app.models.discount import Discount, DiscountStatus
    from app.models.engagement import Favorite, PushSubscription
    from app.models.user import User
    from app.services import notifier

    _register(client, "notifyuser")
    headers = _login(client, "notifyuser")
    store = client.post(
        "/api/v1/stores",
        json={"name": "فروشگاه هدف", "slug": "notify-target-store"},
        headers=auth_headers,
    ).json()
    product = client.post(
        "/api/v1/products",
        json={"name": "محصول اعلان", "brand": "تست"},
        headers=auth_headers,
    ).json()

    sent: list[dict] = []

    def fake_send(sub, title, body, url="/"):
        sent.append({"title": title, "url": url, "user_id": sub.user_id})
        return True

    monkeypatch.setattr(notifier, "send_to_subscription", fake_send)

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == "notifyuser").first()
        db.add(Favorite(user_id=user.id, kind="product", target_id=product["id"], label="محصول"))
        db.add(
            PushSubscription(
                endpoint="https://push.example/n1", p256dh="x" * 40, auth="y" * 16, user_id=user.id
            )
        )
        db.add(
            PushSubscription(
                endpoint="https://push.example/n2", p256dh="x" * 40, auth="y" * 16, user_id=None
            )
        )
        discount = Discount(
            name="تخفیف اعلانی",
            product_id=product["id"],
            store_id=store["id"],
            new_price=100.0,
            discount_percent=10,
            status=DiscountStatus.ACTIVE,
        )
        db.add(discount)
        db.commit()

        count = notifier.notify_users_for_discount(db, discount)
        # فقط کاربر علاقه‌مند (user_id همان notifyuser) هدف است؛ اشتراک بدون کاربر ارسال نمی‌شود
        assert count == 1
        assert len(sent) == 1
        assert sent[0]["user_id"] == user.id
        assert f"/products/{product['id']}" in sent[0]["url"]
    finally:
        db.close()


def test_notify_ending_soon(client: TestClient, monkeypatch, auth_headers):
    from datetime import datetime, timedelta, timezone

    from app.core.database import SessionLocal
    from app.models.discount import Discount, DiscountStatus
    from app.services import notifier

    # فروشگاه واقعی برای رعایت کلید خارجی
    store = client.post(
        "/api/v1/stores",
        json={"name": "فروشگاه اعلان", "slug": "notify-store"},
        headers=auth_headers,
    ).json()

    sent: list[str] = []
    monkeypatch.setattr(
        notifier, "send_to_subscription", lambda sub, title, body, url="/": sent.append(title) or True
    )

    db = SessionLocal()
    try:
        from app.models.engagement import PushSubscription

        db.add(
            PushSubscription(
                endpoint="https://push.example/ending", p256dh="x" * 40, auth="y" * 16, user_id=None
            )
        )
        db.add(
            Discount(
                name="رو به پایان",
                store_id=store["id"],
                new_price=50.0,
                status=DiscountStatus.ACTIVE,
                end_date=(datetime.now(timezone.utc) + timedelta(hours=12)).date(),
            )
        )
        db.commit()
        count = notifier.notify_ending_soon(db, hours=24)
        assert count >= 1
        assert any("پایان تخفیف" in t for t in sent)
    finally:
        db.close()


# ---------------------------------------------------------------- امنیت


def test_security_headers_present(client: TestClient):
    resp = client.get("/health")
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"
    assert resp.headers.get("Referrer-Policy")


def test_login_rate_limit_after_failures(client: TestClient):
    # ۱۰ تلاش ناموفق مجاز است؛ یازدهمین باید 429 بگیرد
    for i in range(10):
        resp = client.post(
            "/api/v1/auth/login", data={"username": "nobody", "password": f"wrong-{i}"}
        )
        assert resp.status_code == 401
    resp = client.post("/api/v1/auth/login", data={"username": "nobody", "password": "wrong"})
    assert resp.status_code == 429
    assert "مجاز" in resp.json()["detail"] or "تلاش" in resp.json()["detail"]
