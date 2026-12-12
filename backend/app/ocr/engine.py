"""لایه OCR — موتور قابل جایگزین.

اینترفیس `OCREngine` ثابت می‌ماند؛ برای افزودن موتور جدید (PaddleOCR و...)
کافی است کلاس پیاده‌سازی شود و در `get_engine` ثبت شود.
"""

from __future__ import annotations

import logging
import os
import shutil
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.core.config import settings

logger = logging.getLogger("shekar.ocr")


@dataclass
class OCRResult:
    text: str
    confidence: float
    structured: dict[str, Any] = field(default_factory=dict)
    needs_review: bool = True
    engine: str = "none"


class OCREngine(ABC):
    name: str = "base"

    @abstractmethod
    def extract(self, image_path: str) -> OCRResult:
        raise NotImplementedError

    @abstractmethod
    def available(self) -> bool:
        raise NotImplementedError


class NoopOCREngine(OCREngine):
    """موتور غیرفعال: چیزی استخراج نمی‌کند و همه موارد را برای بررسی علامت می‌زند."""

    name = "none"

    def available(self) -> bool:
        return True

    def extract(self, image_path: str) -> OCRResult:
        return OCRResult(text="", confidence=0.0, needs_review=True, engine=self.name)


class TesseractOCREngine(OCREngine):
    """Tesseract با پشتیبانی فارسی (fas) — نیازمند نصب باینری و داده آموزشی."""

    name = "tesseract"

    def __init__(self, cmd: str | None = None, tessdata_dir: str | None = None, lang: str | None = None):
        self.cmd = cmd or settings.tesseract_cmd
        self.tessdata_dir = Path(tessdata_dir or settings.tessdata_dir)
        self.lang = lang or settings.ocr_lang

    def _resolve_cmd(self) -> str | None:
        if Path(self.cmd).exists():
            return self.cmd
        return shutil.which("tesseract")

    def available(self) -> bool:
        if self._resolve_cmd() is None:
            return False
        # داده آموزشی زبان اصلی باید موجود باشد
        primary = self.lang.split("+")[0]
        if self.tessdata_dir.exists() and (self.tessdata_dir / f"{primary}.traineddata").exists():
            return True
        # در غیر این صورت به tessdata پیش‌فرض خود tesseract اکتفا می‌کنیم
        return shutil.which("tesseract") is not None

    def extract(self, image_path: str) -> OCRResult:
        if not self.available():
            return OCRResult(text="", confidence=0.0, needs_review=True, engine=self.name)

        import pytesseract

        cmd = self._resolve_cmd()
        pytesseract.pytesseract.tesseract_cmd = cmd or "tesseract"

        env_backup = os.environ.get("TESSDATA_PREFIX")
        if self.tessdata_dir.exists() and (self.tessdata_dir / f"{self.lang.split('+')[0]}.traineddata").exists():
            os.environ["TESSDATA_PREFIX"] = str(self.tessdata_dir.resolve())
        try:
            text = pytesseract.image_to_string(image_path, lang=self.lang, config="--psm 6")
            data = pytesseract.image_to_data(
                image_path, lang=self.lang, config="--psm 6", output_type=pytesseract.Output.DICT
            )
            confidences = [float(c) for c in data.get("conf", []) if str(c) not in ("-1", "")]
            confidence = round(sum(confidences) / len(confidences) / 100, 3) if confidences else 0.0
        except Exception as exc:  # noqa: BLE001 — هر خطای موتور باید ایزوله شود
            logger.exception("tesseract failed")
            return OCRResult(text="", confidence=0.0, needs_review=True, engine=self.name, structured={"error": str(exc)})
        finally:
            if env_backup is None:
                os.environ.pop("TESSDATA_PREFIX", None)
            else:
                os.environ["TESSDATA_PREFIX"] = env_backup

        return OCRResult(
            text=text.strip(),
            confidence=confidence,
            needs_review=True,  # پیش‌فرض تا استخراج‌کننده تصمیم بگیرد
            engine=self.name,
        )


def get_engine(name: str | None = None) -> OCREngine:
    chosen = (name or settings.ocr_engine or "auto").lower()
    if chosen == "none":
        return NoopOCREngine()
    if chosen in ("tesseract", "auto"):
        engine = TesseractOCREngine()
        if engine.available():
            return engine
        if chosen == "tesseract":
            logger.warning("tesseract requested but unavailable; falling back to noop")
        return NoopOCREngine()
    return NoopOCREngine()


def engine_status() -> dict[str, Any]:
    """وضعیت موتورها برای نمایش در پنل مدیریت."""
    tess = TesseractOCREngine()
    return {
        "active": (settings.ocr_engine or "auto").lower(),
        "engines": [
            {"name": "tesseract", "label": "Tesseract (فارسی)", "available": tess.available()},
            {"name": "none", "label": "غیرفعال", "available": True},
        ],
    }
