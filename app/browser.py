"""GUI automation: launching the browser and logging into the bookmaker."""

from __future__ import annotations

from . import gui
from .config import Config
from .telegram_client import TelegramNotifier

# Screen coordinates and colors are tied to the 1280x720 VNC display
# configured in start.sh. Keep them here instead of scattering literals.
BROWSER_ADDRESS_FIELD = (413, 363)
BROWSER_ADDRESS_SUBMIT = (410, 396)
MAIN_PAGE_PIXEL = (150, 400)
MAIN_PAGE_COLOR = (247, 247, 247)
LOGIN_BUTTON_MAIN = (900, 240)
LOGIN_BUTTON_POPUP = (600, 516)
LOGIN_BUTTON_COLOR = (0, 170, 140)
LOGIN_FIELD = (600, 377)
PASSWORD_FIELD = (600, 429)
CHAT_BUTTON_COORD = (820, 290)
CHAT_BUTTON_COLOR = (0, 170, 140)


class BrowserController:
    """Performs the fixed sequence of clicks needed to reach a logged-in page."""

    def __init__(self, config: Config, notifier: TelegramNotifier):
        self.config = config
        self.notifier = notifier

    def close_initial_popups(self) -> None:
        self.notifier.log("Закрытие первоначальных поп-апов...")
        gui.wait(5)
        gui.click(660, 520)  # "Cancel" on the translation popup
        gui.wait(1)
        gui.click(930, 690)  # Accept cookies
        gui.wait(2)
        self.notifier.log("Поп-апы закрыты.")

    def open_browser_and_navigate(self) -> None:
        self.notifier.log("Запуск браузера и навигация...")
        gui.click(*BROWSER_ADDRESS_FIELD)
        gui.wait(0.3)
        gui.write(self.config.browser_auth_login, interval=0.05)
        gui.click(*BROWSER_ADDRESS_SUBMIT)
        gui.wait(0.3)
        gui.write(self.config.browser_auth_password)
        gui.press("enter")
        gui.wait(2)

        gui.hotkey("ctrl", "l")
        gui.wait(1)
        gui.write("https://www.marathonbet.ru/", interval=0.05)
        gui.press("enter")

        if not gui.verify_screen_color(
            MAIN_PAGE_PIXEL, MAIN_PAGE_COLOR, tolerance=5, timeout=45
        ):
            raise RuntimeError(
                "Не удалось подтвердить загрузку главной страницы по цвету левой панели"
            )
        self.notifier.log("Главная страница загружена.")

    def do_login(self) -> None:
        self.notifier.log("Выполнение входа...")
        gui.click(*LOGIN_BUTTON_MAIN)
        gui.wait(5)

        if not gui.verify_screen_color(
            LOGIN_BUTTON_POPUP, LOGIN_BUTTON_COLOR, tolerance=20, timeout=10
        ):
            raise RuntimeError("Не появилось окно для входа.")

        gui.click(*LOGIN_FIELD, clicks=2)
        gui.wait(0.3)
        gui.write(self.config.bookmaker_phone, interval=0.1)
        gui.click(*PASSWORD_FIELD, clicks=2)
        gui.wait(0.3)
        gui.write(self.config.bookmaker_password, interval=0.1)
        gui.click(*LOGIN_BUTTON_POPUP)

        if not gui.verify_screen_color(
            CHAT_BUTTON_COORD, CHAT_BUTTON_COLOR, tolerance=20, timeout=25
        ):
            raise RuntimeError("Не удалось подтвердить успешный вход.")
        self.notifier.log("Вход выполнен успешно.")
        gui.wait(2)
        gui.click(10, 10)
        gui.wait(1)
