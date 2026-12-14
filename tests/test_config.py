import pytest

from app.config import Config, ConfigurationError

REQUIRED = {
    "TELEGRAM_BOT_TOKEN": "token",
    "BOOKMAKER_PHONE": "phone",
    "BOOKMAKER_PASSWORD": "password",
    "BROWSER_AUTH_LOGIN": "login",
    "BROWSER_AUTH_PASSWORD": "secret",
    "TELEGRAM_ADMIN_IDS": "42, 43",
}


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setattr("app.config.load_dotenv", lambda: None)
    for name in [
        *REQUIRED,
        "MISTRAL_API_KEY",
        "DEBUG_LOGGING",
        "SUBSCRIBERS_FILE",
        "OCR_PROVIDER",
        "GUI_LAYOUT",
        "TASKS_DB_PATH",
    ]:
        monkeypatch.delenv(name, raising=False)
    for name, value in REQUIRED.items():
        monkeypatch.setenv(name, value)
    return monkeypatch


def test_from_env_reads_mandatory_values(env):
    config = Config.from_env()
    assert config.telegram_bot_token == "token"
    assert config.telegram_base_url == "https://api.telegram.org/bottoken"
    assert config.bookmaker_phone == "phone"
    assert config.bookmaker_password == "password"
    assert config.browser_auth_login == "login"
    assert config.browser_auth_password == "secret"
    assert config.admin_chat_ids == frozenset({"42", "43"})


def test_from_env_applies_defaults(env):
    config = Config.from_env()
    assert config.debug_logging is True
    assert config.ocr_provider == "mistral"
    assert config.subscribers_file == "subscribers.txt"
    assert config.tasks_db_path == "state/tasks.sqlite3"
    assert config.mistral_api_key is None


def test_from_env_loads_layout_override(env):
    env.setenv("GUI_LAYOUT", '{"main_page_pixel": [1, 2]}')
    assert Config.from_env().layout.main_page_pixel == (1, 2)


def test_from_env_reports_missing_variable(env):
    env.delenv("TELEGRAM_BOT_TOKEN")
    with pytest.raises(ConfigurationError, match="TELEGRAM_BOT_TOKEN"):
        Config.from_env()


def test_from_env_parses_optional_values(env):
    env.setenv("DEBUG_LOGGING", "off")
    env.setenv("OCR_PROVIDER", "none")
    env.setenv("MISTRAL_API_KEY", "key")
    env.setenv("SUBSCRIBERS_FILE", "state/subscribers.txt")
    env.setenv("TASKS_DB_PATH", "state/custom.sqlite3")
    config = Config.from_env()
    assert config.debug_logging is False
    assert config.ocr_provider == "none"
    assert config.mistral_api_key == "key"
    assert config.subscribers_file == "state/subscribers.txt"
    assert config.tasks_db_path == "state/custom.sqlite3"
