import logging
import time
from collections import defaultdict
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.v1 import api_router
from app.core.config import settings

logging.basicConfig(level=logging.DEBUG if settings.debug else logging.INFO)


# ---------------------------------------------------------------- امنیت


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "geolocation=(), camera=(), microphone=()")
        return response


_login_failures: dict[str, list[float]] = defaultdict(list)
LOGIN_MAX_FAILURES = 10
LOGIN_WINDOW_SECONDS = 60.0


class LoginRateLimitMiddleware(BaseHTTPMiddleware):
    """محدودیت نرخ روی تلاش‌های ناموفق ورود (جلوگیری از Brute-Force)."""

    async def dispatch(self, request: Request, call_next):
        is_login = request.method == "POST" and request.url.path.endswith("/auth/login")
        ip = request.client.host if request.client else "unknown"
        now = time.monotonic()

        if is_login:
            _login_failures[ip] = [t for t in _login_failures[ip] if now - t < LOGIN_WINDOW_SECONDS]
            if len(_login_failures[ip]) >= LOGIN_MAX_FAILURES:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "تعداد تلاش‌های ناموفق ورود بیش از حد مجاز است؛ کمی بعد دوباره تلاش کنید"},
                )

        response = await call_next(request)

        if is_login and response.status_code in (401, 403):
            _login_failures[ip].append(time.monotonic())
        return response


@asynccontextmanager
async def lifespan(app: FastAPI):
    from app.scheduler import start_scheduler, stop_scheduler

    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(
    title="Shekar Discount API",
    description="API سامانه شکار تخفیف ساری — فروشگاه‌ها، محصولات، تخفیف‌ها و تاریخچه قیمت",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(LoginRateLimitMiddleware)
app.add_middleware(SecurityHeadersMiddleware)

app.include_router(api_router, prefix="/api/v1")

# سرو امن تصاویر آپلودشده (فقط پوشه uploads — نام فایل‌ها uuid است)
from pathlib import Path  # noqa: E402

from fastapi.staticfiles import StaticFiles  # noqa: E402

from app.core.config import settings  # noqa: E402

_upload_dir = Path(settings.upload_dir)
_upload_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(_upload_dir)), name="uploads")


@app.get("/health", tags=["health"])
def health() -> dict:
    return {"status": "ok", "app": settings.app_name}
