"""Конфигурация проекта. Значения читаются из файла .env."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _parse_ids(raw: str) -> tuple[int, ...]:
    ids: list[int] = []
    for part in raw.replace(";", ",").split(","):
        part = part.strip()
        if part.isdigit():
            ids.append(int(part))
    return tuple(ids)


@dataclass(frozen=True)
class Config:
    bot_token: str
    admin_ids: tuple[int, ...]
    database_url: str
    contact_telegram: str
    contact_instagram: str
    contact_email: str
    contact_website: str


def load_config() -> Config:
    data_dir = BASE_DIR / "data"
    data_dir.mkdir(exist_ok=True)
    default_url = f"sqlite+aiosqlite:///{(data_dir / 'laukew.db').as_posix()}"
    return Config(
        bot_token=os.getenv("BOT_TOKEN", "").strip(),
        admin_ids=_parse_ids(os.getenv("ADMIN_IDS", "")),
        database_url=os.getenv("DATABASE_URL", "").strip() or default_url,
        contact_telegram=os.getenv("CONTACT_TELEGRAM", "").strip(),
        contact_instagram=os.getenv("CONTACT_INSTAGRAM", "").strip(),
        contact_email=os.getenv("CONTACT_EMAIL", "").strip(),
        contact_website=os.getenv("CONTACT_WEBSITE", "").strip(),
    )
