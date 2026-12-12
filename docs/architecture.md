# معماری سامانه شکار تخفیف ساری (Shekar Discount)

## نمای کلی

```
┌──────────────────────────────────────────────────────────────┐
│  Next.js 15 (TypeScript + Tailwind v4 + RTL + PWA/Serwist)   │
│  ├── صفحات عمومی: خانه، محصولات، فروشگاه‌ها، نصب، آفلاین     │
│  └── پنل مدیریت: /admin (ورود JWT، داشبورد، تأیید تخفیف‌ها)  │
└──────────────────────────┬───────────────────────────────────┘
                           │ REST API (JSON + Bearer Token)
┌──────────────────────────▼───────────────────────────────────┐
│  FastAPI (Python 3.12)                                        │
│  ├── api/v1/        auth, stores, products, discounts,        │
│  │                 sources, review-queue, admin               │
│  ├── core/         config, security (PBKDF2+JWT), database    │
│  ├── models/       SQLAlchemy 2.0 (10 جدول)                   │
│  ├── schemas/      Pydantic v2 (ورودی/خروجی API)              │
│  ├── services/     pricing (اعتبارسنجی قیمت), stats            │
│  ├── collectors/   BaseConnector + registry + Connector نمونه │
│  ├── ocr/          OCREngine (اینترفیس قابل جایگزینی، فاز ۵)   │
│  └── scheduler/    APScheduler (زمان‌بندی مستقل هر منبع)       │
└──────────────────────────┬───────────────────────────────────┘
                           │
        توسعه محلی: SQLite │ استقرار: PostgreSQL (Docker)
```

## چرا این تکنولوژی‌ها

| لایه | انتخاب | دلیل |
|---|---|---|
| Frontend | Next.js 15 + TS + Tailwind | اکوسیستم PWA بالغ (Serwist)، سرعت، RTL |
| PWA | Serwist 9 (`@serwist/next`) | راه‌حل رسیده‌نگه‌داشته‌شده در اکوسیستم Next.js؛ جایگزین next-pwa منسوخ |
| Backend | FastAPI | مستندات خودکار OpenAPI، تایپ‌اسیفای، جداسازی کامل API برای اندروید آینده |
| ORM | SQLAlchemy 2.0 | همان کد روی SQLite (توسعه) و PostgreSQL (استقرار) |
| زمان‌بند | APScheduler | بدون هزینه Redis/Celery؛ رابط طوری است که بعداً Celery جایگزین شود |
| احراز هویت | JWT (PyHash PBKDF2) | بدون وابستگی سنگین؛ رمزها هرگز در Git نیستند |
| استقرار | Docker Compose + Nginx | یک دستور راه‌اندازی؛ HTTPS با گواهی قابل اضافه کردن |

## مدل داده (10 جدول)

- **users** — نقش‌ها: admin / editor / viewer
- **stores** — فروشگاه (نام، لوگو، آدرس، مختصات، تلگرام، وضعیت، آخرین بررسی)
- **branches** — شعبه (تخفیف سراسری فروشگاه با `branch_id=null` از تخفیف شعبه تفکیک می‌شود)
- **categories** — دسته‌بندی سلسله‌مراتبی
- **products** — بانک محصول (بارکد، برند، وزن/حجم، `merged_into_id` برای ادغام تکراری‌ها)
- **discounts** — تخفیف اعلام‌شده + `verification` (اعتبارسنجی قیمت) + یکتای جلوگیری از تکرار
- **price_records** — تاریخچه قیمت (مبنای مقایسه بین فروشگاه‌ها)
- **discount_sources** — منبع اطلاعات + `interval_minutes` + وضعیت آخرین بررسی
- **collector_runs** — لاگ اجرای هر Connector (تعداد یافت/جدید/خطا)
- **review_items** — صف بررسی موارد مبهم OCR/هوش مصنوعی

### دو مفهوم جدا (مهم)

1. **تخفیف اعلام‌شده** (`discounts.discount_percent`): درصدی که فروشگاه ادعا کرده است.
2. **مقایسه قیمت بازار** (`price_records`): قیمت واقعی ثبت‌شده محصول در هر فروشگاه.

`services/pricing.py` درصد محاسبه‌شده از قیمت قبلی/جدید را با درصد اعلام‌شده مقایسه می‌کند؛ اختلاف > ۵٪ یا قیمت نامعقول → `unverified`.

## جمع‌آوری داده (Collector)

- هر فروشگاه یک **Connector مستقل** زیر `backend/app/collectors/` با کلاس پایه `BaseConnector`.
- `registry.py` منبع را اجرا می‌کند؛ خطای یک Connector فقط در همان ثبت می‌شود (`collector_runs.status=failed`) و بقیه ادامه می‌یابند.
- **جلوگیری از تکرار**: یکتای (source, store, name, start_date) + تطبیق محصول با بارکد/نام/برند.
- **زمان‌بندی**: هر منبع `interval_minutes` خودش را دارد؛ شغل APScheduler هر ۵ دقیقه منابع سررسیدشده را اجرا می‌کند.
- `DemoConnector` فقط داده آزمایشی برچسب‌دار تولید می‌کند (پیش‌فرض غیرفعال).

## OCR / هوش مصنوعی (فاز ۵)

اینترفیس `OCREngine` با خروجی `OCRResult` (متن، اطمینان، داده ساختاریافته، `needs_review`)
در `app/ocr/engine.py` تعریف شده؛ موتور فعلی `none` است. افزودن PaddleOCR = پیاده‌سازی یک کلاس جدید
و ثبت در `get_engine()` — بدون تغییر بقیه سامانه.

## PWA

- **Manifest**: `frontend/public/manifest.webmanifest` (فارسی، RTL، standalone، آیکون‌های 192/512/maskable)
- **Service Worker**: `frontend/src/sw.ts` (Serwist)
  - استاتیک (`/_next/static`، آیکون‌ها): **CacheFirst**
  - API (`/api/`): **NetworkFirst** (timeout 6s) — کش فقط پشتیبان آفلاین است
  - صفحات (navigate): **NetworkFirst** + fallback به `/offline.html`
- **نصب**: رویداد `beforeinstallprompt` + راهنمای دستی در `/install`؛ پیام بعد از ۷ روز دوباره نمایش داده نمی‌شود (localStorage)
- **زمان آخرین به‌روزرسانی**: کامپوننت `LastUpdated` بر اساس آخرین پاسخ موفق API
- در production روی HTTPS (Nginx) فعال می‌شود؛ در dev غیرفعال تا HMR مختل نشود.

## امنیت

- رمز عبور: PBKDF2-SHA256 (120k iter, salt تصادفی) — بدون کتابخانه سنگین
- JWT HS256 با `SECRET_KEY` از متغیر محیطی
- کنترل نقش: `require_admin` / `require_editor` روی همه endpointهای نوشتنی
- اعتبارسنجی ورودی با Pydantic (طول، الگو، محدوده)
- CORS محدود به دامنه فرانت‌اند
- فایل‌های `.env` در `.gitignore`؛ فقط `.env.example` در Repository

## استقرار

```powershell
docker compose up -d
# → Nginx روی پورت 80: frontend + /api/ → backend + db: PostgreSQL
```

- تغییر `DATABASE_URL` کافی است برای جابه‌جایی SQLite ↔ PostgreSQL
- گواهی HTTPS: قرار دادن فایل‌ها در `nginx/certs/` و فعال‌سازی بلوک 443 در `nginx/nginx.conf`
- پشتیبان‌گیری: volume مربوط به `pgdata` + اسکریپت‌های آینده در `scripts/`

## نقشه راه فازها

| فاز | وضعیت |
|---|---|
| ۱ زیرساخت (Repository، دیتابیس، Backend، Frontend+PWA، Collector نمونه، تست) | ✅ انجام شد |
| ۲ تکمیل وب‌اپ: CRUD پنل مدیریت (فروشگاه/شعبه/محصول/منابع)، نقشه شعب، علاقه‌مندی | ✅ انجام شد |
| ۳ تکمیل پنل مدیریت: کاربران/نقش‌ها، دسته‌بندی‌ها، لاگ Collectorها، گزارش‌گیری | ✅ انجام شد |
| ۴ راستی‌آزمایی فروشگاه‌ها + Connectorهای قابل‌پیکربندی (JSON/HTML) + robots.txt | ✅ انجام شد |
| ۵ OCR واقعی (Tesseract فارسی) + استخراج ساختاریافته + صف بررسی تصویری | ✅ انجام شد |
| ۶ تاریخچه قیمت + نمودار مقایسه + داوری تخفیف واقعی/تبلیغاتی | ✅ انجام شد |
| ۷ حساب کاربری، علاقه‌مندی همگام، Web Push، امنیت نهایی | ✅ انجام شد |
