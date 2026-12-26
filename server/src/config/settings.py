"""Runtime settings, read from environment variables and server/.env (the former win)."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

SERVER_DIR = Path(__file__).resolve().parents[2]
load_dotenv(SERVER_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", f"sqlite:///{SERVER_DIR / 'opd_queue.db'}")
    # IANA name, e.g. "Asia/Kolkata". Decides when a new queue day starts.
    # Empty means the timezone of the machine the server runs on.
    hospital_tz: str = os.getenv("HOSPITAL_TZ", "")
    session_hours: int = int(os.getenv("SESSION_HOURS", "12"))
    client_dist: Path = Path(os.getenv("CLIENT_DIST", SERVER_DIR.parent / "client" / "dist"))


settings = Settings()
