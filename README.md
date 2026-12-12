# شکار تخفیف ساری (Shekar Discount)

سامانه هوشمند شناسایی، جمع‌آوری، دسته‌بندی و نمایش تخفیف‌های فروشگاه‌ها و هایپرمارکت‌های شهر ساری.

> **نسخه:** فاز ۱ (زیرساخت) — Web Application + PWA
> **زبان رابط کاربری:** فارسی | **جهت:** RTL | **منطقه هدف:** ساری (قابل توسعه به شهرهای دیگر)

## اهداف

- نمایش یکپارچه تخفیف‌های فروشگاه‌های مختلف در یک صفحه
- مقایسه قیمت محصولات بین فروشگاه‌ها
- جمع‌آوری خودکار تخفیف‌ها از منابع مجاز (وب‌سایت، شبکه‌های اجتماعی، کاتالوگ)
- استخراج اطلاعات تخفیف از تصاویر با OCR/هوش مصنوعی
- تاریخچه قیمت و تشخیص تخفیف واقعی در برابر تخفیف تبلیغاتی
- PWA قابل نصب روی صفحه اصلی موبایل — بدون نیاز به APK

## معماری

```
frontend/   Next.js + TypeScript + Tailwind + RTL + PWA (Serwist)
backend/    FastAPI + SQLAlchemy + JWT + Collectorها + OCR + زمان‌بند
docs/       معماری، تصمیم‌های فنی، گزارش فازها
scripts/    اسکریپت‌های راه‌اندازی و پشتیبان‌گیری
```

- **توسعه محلی:** SQLite + APScheduler (بدون نیاز به Docker/Redis)
- **استقرار نهایی:** PostgreSQL + Docker Compose + Nginx + HTTPS (تغییر فقط با `DATABASE_URL` و فایل‌های compose)

جزئیات کامل: [docs/architecture.md](docs/architecture.md)

## سریع‌ترین راه‌اندازی

### پیش‌نیازها

- Python 3.11+ و Node.js 18+

### Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env   # در ویندوز: Copy-Item .env.example .env
python -m app.cli init-db
alembic upgrade head   # مهاجرت‌ها (اختیاری؛ init-db خودش جدول‌ها را می‌سازد)
uvicorn app.main:app --reload
```

API: http://127.0.0.1:8000 — مستندات: http://127.0.0.1:8000/docs

### Frontend

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

وب‌اپ: http://localhost:3000

### تست‌ها

```powershell
cd backend; python -m pytest
cd frontend; npm.cmd run build
```

### استقرار با Docker

```powershell
docker compose up -d
```

## حساب مدیر پیش‌فرض

بعد از `python -m app.cli init-db` یک کاربر مدیر ساخته می‌شود:

- نام کاربری: `admin`
- رمز پیش‌فرض: `admin123!` (در اولین ورود حتماً تغییر دهید — از `ADMIN_INITIAL_PASSWORD` در `.env` قابل تغییر است)

## وضعیت قابلیت‌ها (فاز ۱)

| قابلیت | وضعیت |
|---|---|
| ساختار پروژه و Repository | ✅ |
| دیتابیس (فروشگاه، شعبه، محصول، تخفیف، تاریخچه قیمت، منبع، صف بررسی) | ✅ |
| مهاجرت دیتابیس (Alembic) | ✅ |
| احراز هویت و نقش‌ها (JWT) | ✅ |
| REST API | ✅ |
| PWA (manifest, service worker, نصب، آفلاین) | ✅ |
| صفحات پایه وب‌اپ (خانه، محصولات، فروشگاه‌ها، جزئیات محصول) | ✅ |
| پنل مدیریت (پایه: ورود، داشبورد، تأیید تخفیف، صف بررسی) | ✅ |
| پنل مدیریت — CRUD فروشگاه/شعبه/محصول/منابع + ادغام محصول + بررسی دستی منابع | ✅ فاز ۲ |
| پنل مدیریت — کاربران و نقش‌ها، دسته‌بندی‌ها، لاگ Collectorها، گزارش‌گیری | ✅ فاز ۳ |
| نقشه شعب (Leaflet + OpenStreetMap، رایگان و قابل جایگزینی) | ✅ فاز ۲ |
| علاقه‌مندی محصولات/تخفیف‌ها (ذخیره محلی بدون حساب) | ✅ فاز ۲ |
| Collector + یک Connector نمونه + زمان‌بندی مستقل منابع | ✅ (نمونه) |
| استقرار Docker (compose + Nginx) | ✅ (فایل‌ها آماده) |
| تست‌های Backend (20 تست) و Build فرانت‌اند | ✅ |
| Connectorهای واقعی فروشگاه‌ها | ⏳ فاز ۴ |
| OCR/هوش مصنوعی | ⏳ فاز ۵ |
| تاریخچه قیمت کامل و نمودار | ⏳ فاز ۶ (پایه موجود) |
| اعلان‌ها و نقشه | ⏳ فاز ۷ |

داده‌های موجود در محیط توسعه **آزمایشی و برچسب‌دار** هستند و به‌عنوان اطلاعات واقعی ارائه نمی‌شوند.

## قوانین پروژه

- تمام کدها، مستندات و تغییرات داخل همین Repository مدیریت می‌شوند.
- رمزها و کلیدهای محرمانه هرگز Commit نمی‌شوند (فقط `.env.example`).
- بعد از هر مرحله مهم Commit معنادار ثبت می‌شود.
