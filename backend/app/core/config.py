import os
from pathlib import Path

from dotenv import load_dotenv

# 加载项目根目录的 .env 文件（使用绝对路径，避免依赖当前工作目录）
_project_root = Path(__file__).resolve().parent.parent.parent.parent
load_dotenv(_project_root / ".env")


class Settings:
    """Application settings loaded from environment variables."""

    def __init__(self) -> None:
        # ── Security ──────────────────────────────────────────────────
        self.SECRET_KEY: str = os.environ.get("SECRET_KEY", "please-change-this-secret")
        self.ALGORITHM: str = os.environ.get("JWT_ALGORITHM", "HS256")
        self.ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
            os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", 60)
        )
        self.REFRESH_TOKEN_EXPIRE_MINUTES: int = int(
            os.environ.get("REFRESH_TOKEN_EXPIRE_MINUTES", 60 * 24 * 7)
        )

        # ── Database ─────────────────────────────────────────────────
        # SQLite is zero-configuration for local development. Set DATABASE_URL
        # to a MySQL URL when using a MySQL server.
        default_sqlite_url = f"sqlite:///{(_project_root / 'dms.db').as_posix()}"
        self.SQLALCHEMY_DATABASE_URL: str = os.environ.get(
            "DATABASE_URL", default_sqlite_url
        )

        # ── Connection Pool ──────────────────────────────────────────
        self.DB_POOL_SIZE: int = int(os.environ.get("DB_POOL_SIZE", 10))
        self.DB_MAX_OVERFLOW: int = int(os.environ.get("DB_MAX_OVERFLOW", 20))
        self.DB_POOL_RECYCLE: int = int(os.environ.get("DB_POOL_RECYCLE", 3600))
        self.DB_POOL_PRE_PING: bool = os.environ.get("DB_POOL_PRE_PING", "true").lower() == "true"

        # ── Password Policy ───────────────────────────────────────────
        self.PASSWORD_MIN_LENGTH: int = int(os.environ.get("PASSWORD_MIN_LENGTH", 8))


settings = Settings()
