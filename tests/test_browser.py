import pytest

from app.browser import BrowserController


class DummyNotifier:
    def __init__(self):
        self.messages = []

    def log(self, message, is_debug_message=False):
        self.messages.append(message)


@pytest.fixture
def gui_spy(monkeypatch):
    calls = []
    monkeypatch.setattr("app.browser.gui.click", lambda *a, **k: calls.append(("click", a)))
    monkeypatch.setattr(
        "app.browser.gui.write",
        lambda text, interval=0: calls.append(("write", text)),
    )
    monkeypatch.setattr("app.browser.gui.press", lambda key: calls.append(("press", key)))
    monkeypatch.setattr("app.browser.gui.hotkey", lambda *keys: None)
    monkeypatch.setattr("app.browser.gui.wait", lambda seconds: None)
    monkeypatch.setattr("app.browser.gui.verify_screen_color", lambda *a, **k: True)
    return calls


def test_navigation_uses_credentials_from_config(config, gui_spy):
    controller = BrowserController(config, DummyNotifier())

    controller.open_browser_and_navigate()

    written = [call[1] for call in gui_spy if call[0] == "write"]
    assert config.browser_auth_login in written
    assert config.browser_auth_password in written
    assert "https://www.marathonbet.ru/" in written


def test_login_uses_phone_and_password_from_config(config, gui_spy):
    controller = BrowserController(config, DummyNotifier())

    controller.do_login()

    written = [call[1] for call in gui_spy if call[0] == "write"]
    assert config.bookmaker_phone in written
    assert config.bookmaker_password in written


def test_navigation_fails_when_page_is_not_confirmed(config, monkeypatch):
    monkeypatch.setattr("app.browser.gui.click", lambda *a, **k: None)
    monkeypatch.setattr("app.browser.gui.write", lambda *a, **k: None)
    monkeypatch.setattr("app.browser.gui.press", lambda *a, **k: None)
    monkeypatch.setattr("app.browser.gui.hotkey", lambda *a, **k: None)
    monkeypatch.setattr("app.browser.gui.wait", lambda *a, **k: None)
    monkeypatch.setattr("app.browser.gui.verify_screen_color", lambda *a, **k: False)

    with pytest.raises(RuntimeError, match="главной страницы"):
        BrowserController(config, DummyNotifier()).open_browser_and_navigate()
