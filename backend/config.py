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

    # Folder where Telethon stores per-user session files
    SESSIONS_DIR: Path = BASE_DIR / "sessions"

    # CORS: comma separated list of allowed frontend origins
    CORS_ORIGINS: list[str] = os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")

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
