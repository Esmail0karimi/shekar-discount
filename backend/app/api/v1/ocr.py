from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import require_editor
from app.models.user import User
from app.ocr.engine import engine_status
from app.services.ocr_pipeline import preview_image as pipeline_preview
from app.services.ocr_pipeline import process_image as pipeline_process

router = APIRouter()


async def _read_upload(file: UploadFile) -> bytes:
    data = await file.read()
    if not data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="فایل خالی است")
    return data


@router.get("/ocr/status")
def ocr_status(_: User = Depends(require_editor)) -> dict:
    status_info = engine_status()
    status_info["max_upload_mb"] = settings.max_upload_mb
    return status_info


@router.post("/ocr/preview")
async def ocr_preview(
    file: UploadFile = File(...),
    _: User = Depends(require_editor),
) -> dict:
    """OCR + استخراج روی تصویر، بدون ثبت در سامانه (آزمونی)."""
    data = await _read_upload(file)
    result = pipeline_preview(data)
    return _serialize(result)


@router.post("/ocr/process", status_code=status.HTTP_201_CREATED)
async def ocr_process(
    file: UploadFile = File(...),
    store_id: int = Form(...),
    source_url: str | None = Form(None),
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> dict:
    """پردازش کامل: ثبت تخفیف در انتظار تأیید یا قرار دادن در صف بررسی."""
    data = await _read_upload(file)
    result = pipeline_process(db, data, store_id=store_id, source_url=source_url)
    if result.status == "rejected":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=result.message)
    return _serialize(result)


def _serialize(result) -> dict:
    payload = {
        "status": result.status,
        "message": result.message,
        "image_url": result.image_url,
        "ocr_text": result.ocr_text,
        "engine": result.engine,
        "engine_confidence": result.engine_confidence,
        "verification": result.verification.value if result.verification else None,
        "verification_reason": result.verification_reason,
        "product_matched": result.product_matched,
        "discount_id": result.discount_id,
        "review_id": result.review_id,
        "reasons": result.reasons,
        "extracted": None,
    }
    if result.extracted:
        e = result.extracted
        payload["extracted"] = {
            "name": e.name,
            "old_price": e.old_price,
            "new_price": e.new_price,
            "discount_percent": e.discount_percent,
            "end_date": e.end_date.isoformat() if e.end_date else None,
            "confidence": e.confidence,
            "needs_review": e.needs_review,
        }
    return payload
