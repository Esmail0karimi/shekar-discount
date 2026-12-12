"""لایه OCR/هوش مصنوعی — فاز ۵.

اینترفیس `OCREngine` طراحی شده تا موتور (PaddleOCR، Tesseract، سرویس ابری و...)
قابل جایگزینی باشد بدون تغییر بقیه سامانه.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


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


class NoopOCREngine(OCREngine):
    """موتور غیرفعال (پیش‌فرض توسعه): چیزی استخراج نمی‌کند."""

    name = "none"

    def extract(self, image_path: str) -> OCRResult:
        return OCRResult(text="", confidence=0.0, needs_review=True, engine=self.name)


def get_engine(name: str) -> OCREngine:
    # در فاز ۵ موتور PaddleOCR اینجا اضافه می‌شود
    return NoopOCREngine()
