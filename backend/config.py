"""Application configuration loaded from environment variables."""
import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env located next to this file
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    # Telegram API credentials (https://my.telegram.org -> API development tools)
    API_ID: int = int(os.getenv("API_ID", "0"))
    API_HASH: str = os.getenv("API_HASH", "")

    # Folder kept for backwards compatibility; sessions are no longer stored on
    # disk (StringSession is used instead), so this is unused at runtime.
    SESSIONS_DIR: Path = BASE_DIR / "sessions"

    # CORS: comma separated list of allowed frontend origins, or "*" for any.
    # No cookies/credentials are used, so "*" is safe here.
    CORS_ORIGINS: list[str] = [
        o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()
    ]

    # Default safety values for the transfer engine
    DEFAULT_DELAY: int = int(os.getenv("DEFAULT_DELAY", "30"))  # seconds between adds
    DEFAULT_LIMIT: int = int(os.getenv("DEFAULT_LIMIT", "40"))  # max adds per run

    def validate(self) -> None:
        if not self.API_ID or not self.API_HASH:
            raise RuntimeError(
                "API_ID and API_HASH must be set in backend/.env. "
                "Get them from https://my.telegram.org"
            )


settings = Settings()
settings.SESSIONS_DIR.mkdir(exist_ok=True)
