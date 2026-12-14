"""Single background worker that prepares the GUI and consumes bet tasks."""

from __future__ import annotations

import threading
import time

from .betting import process_bet
from .browser import BrowserController
from .config import Config
from .task_store import TaskStore
from .telegram_client import TelegramNotifier


class Worker:
    def __init__(
        self,
        config: Config,
        notifier: TelegramNotifier,
        browser: BrowserController,
        store: TaskStore,
    ):
        self.config = config
        self.notifier = notifier
        self.browser = browser
        self.store = store
        self.ready = threading.Event()

    def setup(self) -> None:
        self.browser.open_browser_and_navigate()
        self.browser.close_initial_popups()
        self.browser.do_login()
        self.ready.set()
        self.notifier.log("Бот готов к работе.")

    def run(
        self,
        stop_event: threading.Event | None = None,
    ) -> None:
        try:
            self.setup()
        except Exception as exc:
            self.notifier.log(
                f"[FATAL_SETUP_ERROR] Ошибка при настройке: {exc}. Worker не будет работать."
            )
            # Let main() exit so Docker's restart policy can start a fresh container.
            if stop_event is not None:
                stop_event.set()
            return

        while stop_event is None or not stop_event.is_set():
            try:
                leased = self.store.lease()
                if leased is None:
                    if stop_event is not None:
                        stop_event.wait(1)
                    else:
                        time.sleep(1)
                    continue
                task_id, task = leased
                try:
                    process_bet(task, self.notifier, self.config.layout)
                    self.store.complete(task_id)
                except Exception as exc:
                    self.notifier.log(f"[WORKER_ERROR] Критическая ошибка: {exc}")
                    self.store.fail(task_id)
            except Exception as exc:  # defensive: queue errors must not kill the thread
                self.notifier.log(f"[WORKER_ERROR] Критическая ошибка: {exc}")
