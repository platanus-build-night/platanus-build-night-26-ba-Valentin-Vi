from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = ConfigDict(env_file=".env")

    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_HOURS: int = 24
    DATABASE_URL: str = "sqlite+aiosqlite:///./sportify.db"

    # CORS — explicit origin list.
    # In production set e.g. CORS_ORIGINS='["https://your-app.vercel.app"]'
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    # Admin
    ADMIN_SECRET_KEY: str | None = None

    # Cloud — optional; local dev works with all defaults
    REDIS_URL: str | None = None
    R2_ACCOUNT_ID: str | None = None
    R2_ACCESS_KEY_ID: str | None = None
    R2_SECRET_ACCESS_KEY: str | None = None
    R2_BUCKET_NAME: str | None = None


settings = Settings()
