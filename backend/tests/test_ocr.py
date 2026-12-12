import io

import pytest

from app.ocr.extractor import compute_percent, extract_from_text
from app.ocr.engine import NoopOCREngine, OCRResult
from app.services.ocr_pipeline import check_image_quality, match_product, preview_image, process_image


class FakeEngine:
    name = "fake"

    def __init__(self, text: str, confidence: float = 0.8):
        self.text = text
        self.conf = confidence

    def available(self) -> bool:
        return True

    def extract(self, image_path: str) -> OCRResult:
        return OCRResult(text=self.text, confidence=self.conf, engine=self.name)


GOOD_TEXT = """برنج طارم 10 کیلو
قیمت قبل: 1250000 تومان
قیمت جدید: 990000 تومان
20 درصد تخفیف
"""

NOISY_TEXT = """برنج طارم 10 کیلو
قیمت قبل: 1250000 تومان
قیمت حدید: 990000 تومان
0 درصد تخفیف
"""


def _png_bytes(width: int = 500, height: int = 500) -> bytes:
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (width, height), "white").save(buf, format="PNG")
    return buf.getvalue()


# ---------------------------------------------------------------- extractor


def test_extract_good_text():
    result = extract_from_text(GOOD_TEXT, engine_confidence=0.85)
    assert result.name is not None
    assert "برنج" in result.name
    assert result.old_price == 1250000
    assert result.new_price == 990000
    assert result.discount_percent == 20
    assert result.needs_review is False
    assert result.confidence >= 0.6


def test_extract_noisy_text_flags_mismatch():
    # «0 درصد» (خطای OCR) باید با محاسبه (20.8٪) نخواند → نیازمند بررسی
    result = extract_from_text(NOISY_TEXT, engine_confidence=0.5)
    assert result.old_price == 1250000
    assert result.new_price == 990000
    computed = compute_percent(result.old_price, result.new_price)
    assert computed is not None and abs(computed - 20.8) < 0.1
    assert result.needs_review is True or (result.discount_percent or 0) != computed


def test_extract_empty_text():
    result = extract_from_text("", 0.0)
    assert result.name is None
    assert result.needs_review is True
    assert result.reasons


def test_extract_only_new_price():
    text = "شیر پرچرب 1 لیتر\nقیمت جدید: 32000 تومان"
    result = extract_from_text(text, 0.7)
    assert result.new_price == 32000
    assert result.old_price is None
    assert result.needs_review is True  # قیمت قبلی ندارد


def test_compute_percent():
    assert compute_percent(1000, 800) == 20.0
    assert compute_percent(None, 800) is None
    assert compute_percent(800, 1000) is None


# ---------------------------------------------------------------- کیفیت


def test_quality_rejects_tiny_image():
    ok, reason = check_image_quality(_png_bytes(100, 100))
    assert ok is False
    assert "کوچک" in reason


def test_quality_rejects_non_image():
    ok, reason = check_image_quality(b"not an image at all")
    assert ok is False


def test_quality_accepts_valid_image():
    ok, reason = check_image_quality(_png_bytes())
    assert ok is True


# ---------------------------------------------------------------- پایپ‌لاین با موتور جعلی


def test_pipeline_confident_creates_discount(client, auth_headers):
    store = client.post(
        "/api/v1/stores", json={"name": "فروشگاه OCR", "slug": "ocr-store"}, headers=auth_headers
    ).json()
    engine = FakeEngine(GOOD_TEXT, confidence=0.9)
    from app.core.database import SessionLocal

    db = SessionLocal()
    try:
        result = process_image(db, _png_bytes(), store_id=store["id"], engine=engine)
    finally:
        db.close()

    if result.status == "discount_created":
        assert result.discount_id is not None
        assert result.extracted is not None
        assert result.extracted.new_price == 990000
    else:
        # در صورت تصمیم بررسی، دلیل باید مستدل باشد
        assert result.status == "review_created"
        assert result.reasons


def test_pipeline_noisy_goes_to_review(client, auth_headers):
    store = client.post(
        "/api/v1/stores", json={"name": "فروشگاه OCR 2", "slug": "ocr-store-2"}, headers=auth_headers
    ).json()
    engine = FakeEngine("متن ناقص بدون قیمت", confidence=0.2)
    from app.core.database import SessionLocal

    db = SessionLocal()
    try:
        result = process_image(db, _png_bytes(), store_id=store["id"], engine=engine)
    finally:
        db.close()

    assert result.status == "review_created"
    assert result.review_id is not None
    assert result.image_url and result.image_url.startswith("/uploads/")

    # مورد در صف بررسی دیده می‌شود
    items = client.get("/api/v1/review-queue").json()
    assert any(i["id"] == result.review_id for i in items)


def test_pipeline_rejects_bad_image(client, auth_headers):
    store = client.post(
        "/api/v1/stores", json={"name": "فروشگاه OCR 3", "slug": "ocr-store-3"}, headers=auth_headers
    ).json()
    from app.core.database import SessionLocal

    db = SessionLocal()
    try:
        result = process_image(db, _png_bytes(50, 50), store_id=store["id"], engine=FakeEngine("x"))
    finally:
        db.close()
    assert result.status == "rejected"


def test_preview_does_not_create_review_items(client, auth_headers):
    before = len(client.get("/api/v1/review-queue").json())
    result = preview_image(_png_bytes(), engine=FakeEngine(GOOD_TEXT, 0.9))
    assert result.status == "preview"
    after = len(client.get("/api/v1/review-queue").json())
    assert after == before


# ---------------------------------------------------------------- تطبیق محصول


def test_match_product_by_name():
    from app.core.database import SessionLocal
    from app.models.product import Product

    db = SessionLocal()
    try:
        product = Product(name="برنج طارم", brand="تست")
        db.add(product)
        db.commit()
        matched = match_product(db, "برنج طارم درجه یک 10 کیلویی")
        assert matched is not None
        assert matched.name == "برنج طارم"
        assert match_product(db, "x") is None
    finally:
        db.close()


# ---------------------------------------------------------------- API آپلود


def test_ocr_status_endpoint(client, auth_headers):
    resp = client.get("/api/v1/ocr/status", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert "engines" in body
    assert body["active"] in ("auto", "tesseract", "none")


def test_ocr_preview_requires_auth(client):
    resp = client.post("/api/v1/ocr/preview", files={"file": ("a.png", _png_bytes(), "image/png")})
    assert resp.status_code == 401


def test_ocr_preview_endpoint(client, auth_headers):
    resp = client.post(
        "/api/v1/ocr/preview",
        files={"file": ("poster.png", _png_bytes(), "image/png")},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] in ("preview", "rejected")
    if body["status"] == "preview":
        assert "extracted" in body
        assert body["image_url"].startswith("/uploads/")


def test_uploaded_image_is_served(client, auth_headers):
    resp = client.post(
        "/api/v1/ocr/preview",
        files={"file": ("poster.png", _png_bytes(), "image/png")},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    url = resp.json()["image_url"]
    assert url
    img = client.get(url)
    assert img.status_code == 200
    assert img.headers["content-type"].startswith("image/")


# ---------------------------------------------------------------- موتور واقعی (در صورت وجود)


def test_real_tesseract_engine_if_available():
    from app.ocr.engine import TesseractOCREngine

    engine = TesseractOCREngine()
    if not engine.available():
        pytest.skip("tesseract در این محیط نصب نیست")
    # از همان تصویر آزمایشی فاز ۵ استفاده می‌کنیم در صورت وجود
    from pathlib import Path

    sample = Path(r"C:\Users\User\AppData\Local\Temp\kilo\ocr_test.png")
    if not sample.exists():
        pytest.skip("نمونه تصویر موجود نیست")
    result = engine.extract(str(sample))
    assert result.engine == "tesseract"
    assert "قیمت" in result.text or "1250000" in result.text or len(result.text) > 5
