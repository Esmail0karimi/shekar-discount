"""استخراج اطلاعات ساختاریافته تخفیف از متن خروجی OCR.

قوانین مهم:
- قیمت‌ها با ارقام فارسی/عربی و جداکننده‌ها نرمال می‌شوند
- «درصد اعلام‌شده» و «درصد محاسبه‌شده» جدا نگه داشته می‌شوند
- هیچ قیمتی حدس زده نمی‌شود؛ داده ناقص → needs_review با دلیل
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime

from app.collectors.configurable import normalize_number

_PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")

PRICE_HINT = re.compile(r"(تومان|ریال|قیمت|قبل|جدید|تخفیف|old|price)", re.IGNORECASE)
OLD_HINT = re.compile(r"(قیمت\s*(قبل|پیشین|قبلی|معتبر)|قبل\s*(از|تر)?\s*تخفیف|قیمت\s*حدها)", re.IGNORECASE)
NEW_HINT = re.compile(r"(قیمت\s*(جدید|نو)|بعد\s*از\s*تخفیف|جدید|حدهید|حدید)", re.IGNORECASE)
PERCENT_RE = re.compile(r"(\d{1,3})\s*(?:٪|%|درصد)")
# عدد «قیمت‌مانند»: حداقل ۳ رقم (برای جلوگیری از وزن/تعداد)
NUMBER_RE = re.compile(r"\d[\d,،\s]*\d|\d{3,}")
DATE_RE = re.compile(r"\b(20\d{2}|14\d{2})[/-](\d{1,2})[/-](\d{1,2})\b")
NON_NAME_LINE = re.compile(r"(تومان|ریال|قیمت|درصد|٪|%|http|tel:)", re.IGNORECASE)


@dataclass
class ExtractedDiscount:
    name: str | None = None
    old_price: float | None = None
    new_price: float | None = None
    discount_percent: float | None = None
    end_date: date | None = None
    brand: str | None = None
    conditions: str | None = None
    confidence: float = 0.0
    needs_review: bool = True
    reasons: list[str] = field(default_factory=list)


def _clean_lines(text: str) -> list[str]:
    lines = []
    for raw in text.splitlines():
        line = raw.strip()
        if line:
            lines.append(line)
    return lines


def _line_number_values(line: str) -> list[float]:
    values: list[float] = []
    for match in NUMBER_RE.finditer(line):
        raw = match.group(0).replace("،", "").replace(",", "").replace(" ", "")
        if len(raw) < 3:
            continue
        value = normalize_number(raw)
        if value is not None:
            values.append(value)
    return values


def extract_from_text(text: str, engine_confidence: float = 0.0) -> ExtractedDiscount:
    result = ExtractedDiscount()
    lines = _clean_lines(text)
    if not lines:
        result.reasons.append("متنی از تصویر استخراج نشد")
        result.confidence = 0.0
        return result

    old_candidates: list[float] = []
    new_candidates: list[float] = []
    any_prices: list[float] = []

    for line in lines:
        values = _line_number_values(line)
        if not values:
            continue
        # فقط خطوطی که «قیمت‌مانند»‌اند (تومان/قیمت/قبل/جدید یا عدد بزرگ)
        looks_price = bool(PRICE_HINT.search(line)) or any(v >= 1000 for v in values)
        if not looks_price:
            continue
        for v in values:
            if v >= 1000:
                any_prices.append(v)
        if OLD_HINT.search(line):
            old_candidates.extend(v for v in values if v >= 1000)
        elif NEW_HINT.search(line):
            new_candidates.extend(v for v in values if v >= 1000)

    # اگر برچسب‌ها پیدا نشدند و دقیقاً دو قیمت در متن هست: اولی قبلی، دومی جدید
    if not old_candidates and not new_candidates and len(any_prices) >= 2:
        # ترتیب خطوط: معمولاً قیمت قبل بالاتر است؛ اگر نزولی بود همین ترتیب را نگه می‌داریم
        if any_prices[0] >= any_prices[1]:
            old_candidates = [any_prices[0]]
            new_candidates = [any_prices[1]]
        else:
            new_candidates = [any_prices[0]]
            old_candidates = [any_prices[1]]

    if old_candidates:
        result.old_price = old_candidates[0]
    if new_candidates:
        # اگر چند «جدید» پیدا شد، کوچک‌ترین مقدار منطقی‌ترین است
        result.new_price = min(new_candidates)

    if result.old_price is not None and result.new_price is not None:
        if result.new_price >= result.old_price:
            result.reasons.append("قیمت جدید بزرگ‌تر یا مساوی قیمت قبلی است")
            result.new_price = None if result.new_price >= result.old_price else result.new_price
    elif (result.old_price is None) != (result.new_price is None):
        result.reasons.append("فقط یکی از دو قیمت قبل/جدید خوانده شد")

    # درصد اعلام‌شده (ممکن است در OCR خراب شده باشد — بعداً با محاسبه کنترل می‌شود)
    for line in lines:
        match = PERCENT_RE.search(line.translate(_PERSIAN_DIGITS).translate(_ARABIC_DIGITS))
        if match:
            value = int(match.group(1))
            if 0 < value <= 100:
                result.discount_percent = float(value)
            break

    # نام محصول: اولین خطی که «قیمت‌مانند» نیست و حداقل ۳ حرف دارد
    for line in lines:
        if NON_NAME_LINE.search(line):
            continue
        if re.search(r"[آ-یa-zA-Z]", line) and len(re.sub(r"\d", "", line).strip()) >= 3:
            result.name = line[:256]
            break
    if result.name is None:
        result.reasons.append("نام محصول از تصویر خوانده نشد")

    # تاریخ پایان فقط میلادی قابل تبدیل مستقیم است؛ شمسی برای بررسی انسانی می‌ماند
    for line in lines:
        match = DATE_RE.search(line)
        if match:
            year, month, day = int(match.group(1)), int(match.group(2)), int(match.group(3))
            if year >= 2000:
                try:
                    result.end_date = date(year, month, day)
                except ValueError:
                    result.reasons.append("تاریخ نامعتبر خوانده شد")
            else:
                result.reasons.append("تاریخ شمسی خوانده شد — نیازمند تأیید انسانی")
            break

    # امتیاز اطمینان
    score = max(0.0, min(1.0, engine_confidence))
    if result.old_price and result.new_price:
        score = max(score, 0.6)
    if result.name:
        score += 0.15
    if result.discount_percent is not None:
        score += 0.1
    if result.reasons:
        score -= 0.2 * len(result.reasons)
    result.confidence = round(max(0.0, min(1.0, score)), 3)

    # تصمیم بررسی
    if result.name is None or (result.old_price is None and result.new_price is None):
        result.needs_review = True
    elif result.reasons:
        result.needs_review = True
    elif result.confidence < 0.6:
        result.needs_review = True
    else:
        result.needs_review = False

    return result


def compute_percent(old_price: float | None, new_price: float | None) -> float | None:
    if not old_price or not new_price or new_price >= old_price:
        return None
    return round((old_price - new_price) / old_price * 100, 2)
