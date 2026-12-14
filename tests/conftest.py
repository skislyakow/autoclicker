import pytest

from app.config import Config


@pytest.fixture
def config() -> Config:
    return Config(
        telegram_bot_token="test-token",
        bookmaker_phone="+70000000000",
        bookmaker_password="test-password",
        browser_auth_login="test-login",
        browser_auth_password="test-secret",
        admin_chat_ids=frozenset({"42"}),
    )
