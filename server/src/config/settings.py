"""Runtime settings, read from environment variables and server/.env (the former win)."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

SERVER_DIR = Path(__file__).resolve().parents[2]
load_dotenv(SERVER_DIR / ".env")


def _database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip()
    if url:
        return url
    if os.getenv("VERCEL"):
        # Vercel's disk is read-only and temporary, so the SQLite fallback cannot work there.
        raise RuntimeError(
            "DATABASE_URL is not set. Add it in Vercel under Settings > Environment Variables, then redeploy."
        )
    return f"sqlite:///{SERVER_DIR / 'opd_queue.db'}"


@dataclass(frozen=True)
class Settings:
    database_url: str = _database_url()
    # IANA name, e.g. "Asia/Kolkata". Decides when a new queue day starts.
    # Empty means the timezone of the machine the server runs on.
    hospital_tz: str = os.getenv("HOSPITAL_TZ", "")
    session_hours: int = int(os.getenv("SESSION_HOURS", "12"))
    # Addresses of the site when it is hosted apart from this server, comma-separated.
    client_origins: tuple[str, ...] = tuple(
        origin.strip().rstrip("/") for origin in os.getenv("CLIENT_ORIGINS", "").split(",") if origin.strip()
    )
    client_dist: Path = Path(os.getenv("CLIENT_DIST", SERVER_DIR.parent / "client" / "dist"))


settings = Settings()
