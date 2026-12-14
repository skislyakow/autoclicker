"""Single background worker that prepares the GUI and consumes bet tasks."""

from __future__ import annotations

import queue
import threading

from .betting import process_bet
from .browser import BrowserController
from .config import Config
from .telegram_client import TelegramNotifier


class Worker:
    def __init__(
        self,
        config: Config,
        notifier: TelegramNotifier,
        browser: BrowserController,
    ):
        self.config = config
        self.notifier = notifier
        self.browser = browser
        self.ready = threading.Event()

    def setup(self) -> None:
        self.browser.open_browser_and_navigate()
        self.browser.close_initial_popups()
        self.browser.do_login()
        self.ready.set()
        self.notifier.log("Бот готов к работе.")

    def run(
        self,
        task_queue: queue.Queue,
        stop_event: threading.Event | None = None,
    ) -> None:
        try:
            self.setup()
        except Exception as exc:
            self.notifier.log(
                f"[FATAL_SETUP_ERROR] Ошибка при настройке: {exc}. Worker не будет работать."
            )
            return

        while stop_event is None or not stop_event.is_set():
            try:
                task = task_queue.get()
                try:
                    process_bet(task, self.notifier, self.config.layout)
                except Exception as exc:
                    self.notifier.log(f"[WORKER_ERROR] Критическая ошибка: {exc}")
                finally:
                    task_queue.task_done()
            except Exception as exc:  # defensive: queue errors must not kill the thread
                self.notifier.log(f"[WORKER_ERROR] Критическая ошибка: {exc}")
