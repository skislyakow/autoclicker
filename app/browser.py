"""GUI automation: launching the browser and logging into the bookmaker."""

from __future__ import annotations

from . import gui
from .config import Config
from .telegram_client import TelegramNotifier


class BrowserController:
    """Performs the fixed sequence of clicks needed to reach a logged-in page."""

    def __init__(self, config: Config, notifier: TelegramNotifier):
        self.config = config
        self.notifier = notifier

    def close_initial_popups(self) -> None:
        layout = self.config.layout
        self.notifier.log("Закрытие первоначальных поп-апов...")
        gui.wait(5)
        gui.click(*layout.translation_cancel)  # "Cancel" on the translation popup
        gui.wait(1)
        gui.click(*layout.cookie_accept)  # Accept cookies
        gui.wait(2)
        self.notifier.log("Поп-апы закрыты.")

    def open_browser_and_navigate(self) -> None:
        layout = self.config.layout
        self.notifier.log("Запуск браузера и навигация...")
        gui.click(*layout.browser_address_field)
        gui.wait(0.3)
        gui.write(self.config.browser_auth_login, interval=0.05)
        gui.click(*layout.browser_address_submit)
        gui.wait(0.3)
        gui.write(self.config.browser_auth_password)
        gui.press("enter")
        gui.wait(2)

        gui.hotkey("ctrl", "l")
        gui.wait(1)
        gui.write("https://www.marathonbet.ru/", interval=0.05)
        gui.press("enter")

        if not gui.verify_screen_color(
            layout.main_page_pixel, layout.main_page_color, tolerance=5, timeout=45
        ):
            raise RuntimeError(
                "Не удалось подтвердить загрузку главной страницы по цвету левой панели"
            )
        self.notifier.log("Главная страница загружена.")

    def do_login(self) -> None:
        layout = self.config.layout
        self.notifier.log("Выполнение входа...")
        gui.click(*layout.login_button_main)
        gui.wait(5)

        if not gui.verify_screen_color(
            layout.login_button_popup, layout.login_button_color, tolerance=20, timeout=10
        ):
            raise RuntimeError("Не появилось окно для входа.")

        gui.click(*layout.login_field, clicks=2)
        gui.wait(0.3)
        gui.write(self.config.bookmaker_phone, interval=0.1)
        gui.click(*layout.password_field, clicks=2)
        gui.wait(0.3)
        gui.write(self.config.bookmaker_password, interval=0.1)
        gui.click(*layout.login_button_popup)

        if not gui.verify_screen_color(
            layout.chat_button_coord, layout.chat_button_color, tolerance=20, timeout=25
        ):
            raise RuntimeError("Не удалось подтвердить успешный вход.")
        self.notifier.log("Вход выполнен успешно.")
        gui.wait(2)
        gui.click(*layout.neutral_click)
        gui.wait(1)
