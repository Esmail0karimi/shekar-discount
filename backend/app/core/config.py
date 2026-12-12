from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Shekar Discount"
    app_env: str = "development"
    debug: bool = True

    secret_key: str = "change-me-to-a-long-random-string"
    access_token_expire_minutes: int = 60
    frontend_origin: str = "http://localhost:3000"

    database_url: str = "sqlite:///./data/shekar.db"

    admin_username: str = "admin"
    admin_initial_password: str = "admin123!"

    collector_enabled: bool = True
    upload_dir: str = "./data/uploads"
    ocr_engine: str = "auto"  # auto | tesseract | none
    tesseract_cmd: str = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    tessdata_dir: str = "./vendor/tessdata"
    ocr_lang: str = "fas+eng"
    max_upload_mb: int = 8


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
