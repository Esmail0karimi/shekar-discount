import os
from pathlib import Path

# تنظیمات باید قبل از وارد شدن مدل‌های app خوانده شوند
os.environ["DATABASE_URL"] = "sqlite:///./data/test.db"
os.environ["COLLECTOR_ENABLED"] = "false"
os.environ["SECRET_KEY"] = "test-secret-key-0123456789abcdef0123456789abcdef"

Path("./data").mkdir(parents=True, exist_ok=True)
test_db_path = Path("./data/test.db")
if test_db_path.exists():
    test_db_path.unlink()

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User, UserRole  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_db():
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    db.add(
        User(
            username="admin",
            password_hash=hash_password("admin123!"),
            role=UserRole.ADMIN,
        )
    )
    db.commit()
    db.close()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client():
    # پاک‌سازی شمارنده محدودیت نرخ ورود بین تست‌ها (ایزوله‌سازی)
    from app import main as app_main

    app_main._login_failures.clear()
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def admin_token(client: TestClient) -> str:
    resp = client.post(
        "/api/v1/auth/login",
        data={"username": "admin", "password": "admin123!"},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


@pytest.fixture()
def auth_headers(admin_token: str) -> dict:
    return {"Authorization": f"Bearer {admin_token}"}
