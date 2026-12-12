"""پایپ‌لاین پردازش تصویر تخفیف: کیفیت → OCR → استخراج → تطبیق → ثبت یا صف بررسی."""

from __future__ import annotations

import json
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.discount import Discount, DiscountStatus, PriceRecord, VerificationStatus
from app.models.product import Product
from app.models.review import ReviewItem, ReviewStatus
from app.models.source import DiscountSource
from app.ocr.engine import OCREngine, get_engine
from app.ocr.extractor import ExtractedDiscount, compute_percent, extract_from_text
from app.services.pricing import validate_price_pair

logger = logging.getLogger("shekar.ocr.pipeline")

ALLOWED_FORMATS = {"PNG": ".png", "JPEG": ".jpg", "WEBP": ".webp", "GIF": ".gif"}


@dataclass
class PipelineResult:
    status: str  # rejected | preview | discount_created | review_created
    message: str
    image_url: str | None = None
    ocr_text: str = ""
    engine: str = "none"
    engine_confidence: float = 0.0
    extracted: ExtractedDiscount | None = None
    verification: VerificationStatus | None = None
    verification_reason: str | None = None
    product_matched: bool = False
    discount_id: int | None = None
    review_id: int | None = None
    reasons: list[str] = field(default_factory=list)


def _save_upload(data: bytes) -> tuple[Path, str]:
    from PIL import Image
    import io

    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    image = Image.open(io.BytesIO(data))
    fmt = (image.format or "").upper()
    if fmt not in ALLOWED_FORMATS:
        raise ValueError(f"فرمت تصویر پشتیبانی نمی‌شود: {fmt or 'نامشخص'}")
    ext = ALLOWED_FORMATS[fmt]
    path = upload_dir / f"{uuid.uuid4().hex}{ext}"
    # ذخیره مجدد با پارامترهای امن (حذف متادیتا)
    if fmt == "JPEG":
        image.convert("RGB").save(path, "JPEG", quality=90)
    else:
        image.save(path, fmt)
    return path, f"/uploads/{path.name}"


def check_image_quality(data: bytes) -> tuple[bool, str]:
    import io

    from PIL import Image

    if len(data) > settings.max_upload_mb * 1024 * 1024:
        return False, f"حجم تصویر بیش از {settings.max_upload_mb} مگابایت است"
    try:
        image = Image.open(io.BytesIO(data))
        image.verify()
        image = Image.open(io.BytesIO(data))
    except Exception:  # noqa: BLE001
        return False, "فایل تصویر معتبر نیست"
    width, height = image.size
    if width < 300 or height < 300:
        return False, f"ابعاد تصویر کوچک است ({width}x{height}) — حداقل ۳۰۰x۳۰۰"
    return True, "ok"


def match_product(db: Session, name: str | None) -> Product | None:
    """تطبیق ساده محصول با بانک اطلاعاتی (نام حاوی یکدیگر، فقط حروف/ارقام مشترک)."""
    if not name:
        return None
    normalized = "".join(ch for ch in name if ch.isalpha() or ch.isdigit())
    if len(normalized) < 4:
        return None
    candidates = (
        db.execute(
            select(Product).where(Product.is_active.is_(True), Product.merged_into_id.is_(None))
        )
        .scalars()
        .all()
    )
    for product in candidates:
        p_norm = "".join(ch for ch in product.name if ch.isalpha() or ch.isdigit())
        if not p_norm:
            continue
        if p_norm in normalized or normalized in p_norm:
            return product
        # تطبیق نسبی: بخش مشترک حداقل ۷۰٪ نام کوتاه‌تر
        shorter, longer = sorted([p_norm, normalized], key=len)
        common = sum(1 for ch in shorter if ch in longer)
        if common / len(shorter) >= 0.7:
            return product
    return None


def run_ocr(
    data: bytes,
    engine: OCREngine | None = None,
) -> tuple[str, float, ExtractedDiscount, str]:
    """OCR + استخراج. خروجی: (متن، اطمینان موتور، استخراج‌شده، نام موتور)."""
    import io
    import tempfile

    engine = engine or get_engine()
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        tmp.write(data)
        tmp_path = tmp.name
    try:
        ocr = engine.extract(tmp_path)
    finally:
        Path(tmp_path).unlink(missing_ok=True)
    extracted = extract_from_text(ocr.text, engine_confidence=ocr.confidence)
    return ocr.text, ocr.confidence, extracted, engine.name


def preview_image(data: bytes, engine: OCREngine | None = None) -> PipelineResult:
    """فقط OCR + استخراج، بدون ذخیره در دیتابیس (آزمونی)."""
    ok, reason = check_image_quality(data)
    if not ok:
        return PipelineResult(status="rejected", message=reason)
    try:
        _, image_url = _save_upload(data)
    except ValueError as exc:
        return PipelineResult(status="rejected", message=str(exc))
    text, conf, extracted, engine_name = run_ocr(data, engine)
    return PipelineResult(
        status="preview",
        message="استخراج انجام شد (بدون ثبت در سامانه)",
        image_url=image_url,
        ocr_text=text,
        engine=engine_name,
        engine_confidence=conf,
        extracted=extracted,
        reasons=list(extracted.reasons),
    )


def process_image(
    db: Session,
    data: bytes,
    store_id: int,
    source_url: str | None = None,
    engine: OCREngine | None = None,
) -> PipelineResult:
    """پردازش کامل: ثبت تخفیف (در انتظار تأیید) یا ریختن در صف بررسی."""
    from app.models.store import Store

    if db.get(Store, store_id) is None:
        return PipelineResult(status="rejected", message="فروشگاه یافت نشد")

    ok, reason = check_image_quality(data)
    if not ok:
        return PipelineResult(status="rejected", message=reason)

    try:
        _, image_url = _save_upload(data)
    except ValueError as exc:
        return PipelineResult(status="rejected", message=str(exc))

    text, conf, extracted, engine_name = run_ocr(data, engine)

    verification, verify_reason = validate_price_pair(
        extracted.old_price, extracted.new_price, extracted.discount_percent
    )
    computed = compute_percent(extracted.old_price, extracted.new_price)

    # کنترل سازگاری درصد اعلام‌شده با محاسبه
    if (
        extracted.discount_percent is not None
        and computed is not None
        and abs(computed - extracted.discount_percent) > 5
    ):
        verification = VerificationStatus.UNVERIFIED
        verify_reason = (
            f"درصد خوانده‌شده ({extracted.discount_percent}٪) با درصد محاسبه‌شده ({computed}٪) نمی‌خواند"
        )

    product = match_product(db, extracted.name)

    base = PipelineResult(
        status="",
        message="",
        image_url=image_url,
        ocr_text=text,
        engine=engine_name,
        engine_confidence=conf,
        extracted=extracted,
        verification=verification,
        verification_reason=verify_reason,
        product_matched=product is not None,
        reasons=list(extracted.reasons),
    )

    confident = (
        not extracted.needs_review
        and extracted.name is not None
        and extracted.new_price is not None
        and verification == VerificationStatus.VERIFIED
    )

    now = datetime.now(timezone.utc)

    if confident:
        discount = Discount(
            name=extracted.name or "تخفیف بدون نام",
            product_id=product.id if product else None,
            store_id=store_id,
            old_price=extracted.old_price,
            new_price=extracted.new_price,
            discount_percent=extracted.discount_percent,
            end_date=extracted.end_date,
            status=DiscountStatus.PENDING,
            verification=verification,
            source_url=source_url,
            raw_data=json.dumps(
                {"ocr_text": text, "engine": engine_name, "confidence": conf}, ensure_ascii=False
            ),
            collected_at=now,
        )
        db.add(discount)
        if product and extracted.new_price:
            db.add(
                PriceRecord(
                    product_id=product.id,
                    store_id=store_id,
                    price=extracted.new_price,
                    source=f"ocr:{engine_name}",
                    verification=verification,
                    recorded_at=now,
                )
            )
        db.commit()
        db.refresh(discount)
        base.status = "discount_created"
        base.discount_id = discount.id
        base.message = "تخفیف استخراج و در صف تأیید ثبت شد"
        return base

    # حالت مبهم → صف بررسی انسانی همراه با تصویر
    reasons = list(extracted.reasons)
    if verify_reason:
        reasons.append(verify_reason)
    if not reasons:
        reasons.append("اطلاعات استخراج‌شده برای ثبت خودکار کافی نیست")

    payload = {
        "kind": "ocr",
        "image_url": image_url,
        "ocr_text": text,
        "engine": engine_name,
        "confidence": conf,
        "reasons": reasons,
        "extracted": {
            "name": extracted.name,
            "old_price": extracted.old_price,
            "new_price": extracted.new_price,
            "discount_percent": extracted.discount_percent,
            "end_date": extracted.end_date.isoformat() if extracted.end_date else None,
        },
        "discount": {
            "store_id": store_id,
            "name": extracted.name or "تخفیف OCR بدون نام",
            "product_id": product.id if product else None,
            "old_price": extracted.old_price,
            "new_price": extracted.new_price,
            "discount_percent": extracted.discount_percent,
            "start_date": None,
            "end_date": extracted.end_date.isoformat() if extracted.end_date else None,
            "source_url": source_url,
        },
        "verification": verification.value,
    }
    item = ReviewItem(
        title=f"OCR: {extracted.name or 'بدون نام محصول'}",
        payload=json.dumps(payload, ensure_ascii=False),
        image_url=image_url,
        source_url=source_url,
        status=ReviewStatus.PENDING,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    base.status = "review_created"
    base.review_id = item.id
    base.message = "اطلاعات ناقص/مشکوک است — در صف بررسی مدیر قرار گرفت"
    base.reasons = reasons
    return base
