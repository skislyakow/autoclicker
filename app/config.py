"""Configuration loaded from environment variables (or a local .env file)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

from .layout import LayoutConfig


class ConfigurationError(RuntimeError):
    """Raised when mandatory environment variables are missing."""


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Config:
    """All runtime settings in one immutable object."""

    telegram_bot_token: str
    bookmaker_phone: str
    bookmaker_password: str
    browser_auth_login: str
    browser_auth_password: str
    admin_chat_ids: frozenset[str] = frozenset()
    layout: LayoutConfig = field(default_factory=LayoutConfig)
    mistral_api_key: str | None = None
    ocr_provider: str = "mistral"
    debug_logging: bool = True
    subscribers_file: str = "subscribers.txt"
    tasks_db_path: str = "state/tasks.sqlite3"

    @property
    def telegram_base_url(self) -> str:
        return f"https://api.telegram.org/bot{self.telegram_bot_token}"

    @classmethod
    def from_env(cls) -> "Config":
        load_dotenv()

        mandatory = {
            "TELEGRAM_BOT_TOKEN": "токен Telegram-бота",
            "BOOKMAKER_PHONE": "телефон для входа на сайт",
            "BOOKMAKER_PASSWORD": "пароль для входа на сайт",
            "BROWSER_AUTH_LOGIN": "логин браузерной сессии",
            "BROWSER_AUTH_PASSWORD": "пароль браузерной сессии",
            "TELEGRAM_ADMIN_IDS": "список администраторов (chat_id через запятую)",
        }
        missing = [name for name in mandatory if not os.environ.get(name)]
        if missing:
            raise ConfigurationError(
                "Не заданы обязательные переменные окружения: "
                + ", ".join(missing)
                + ". Скопируйте .env.example в .env и заполните значения."
            )

        return cls(
            telegram_bot_token=os.environ["TELEGRAM_BOT_TOKEN"],
            bookmaker_phone=os.environ["BOOKMAKER_PHONE"],
            bookmaker_password=os.environ["BOOKMAKER_PASSWORD"],
            browser_auth_login=os.environ["BROWSER_AUTH_LOGIN"],
            browser_auth_password=os.environ["BROWSER_AUTH_PASSWORD"],
            admin_chat_ids=frozenset(
                part.strip()
                for part in os.environ["TELEGRAM_ADMIN_IDS"].split(",")
                if part.strip()
            ),
            layout=LayoutConfig.from_env(),
            mistral_api_key=os.environ.get("MISTRAL_API_KEY") or None,
            ocr_provider=os.environ.get("OCR_PROVIDER", "mistral"),
            debug_logging=_env_bool("DEBUG_LOGGING", default=True),
            subscribers_file=os.environ.get("SUBSCRIBERS_FILE", "subscribers.txt"),
            tasks_db_path=os.environ.get("TASKS_DB_PATH", "state/tasks.sqlite3"),
        )
