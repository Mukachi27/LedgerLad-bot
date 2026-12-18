from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
STATIC_DIR = Path(__file__).resolve().parent / "static"
DB_PATH = DATA_DIR / "expenses.db"

load_dotenv(BASE_DIR / ".env")


@dataclass
class Settings:
    db_path: Path
    port: int
    mini_app_url: str
    bot_token: str

    @property
    def bot_configured(self) -> bool:
        return bool(self.bot_token and ":" in self.bot_token)


def load_settings() -> Settings:
    load_dotenv(BASE_DIR / ".env", override=True)
    port_raw = os.getenv("PORT", "8765").strip() or "8765"
    try:
        port = int(port_raw)
    except ValueError:
        port = 8765
    return Settings(
        db_path=DB_PATH,
        port=port,
        mini_app_url=os.getenv("MINI_APP_URL", "https://traty.edlsss.claude-hub.ru").strip().rstrip("/"),
        bot_token=os.getenv("BOT_TOKEN", "").strip(),
    )
