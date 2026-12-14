"""Application entry point: ``python -m app.main``."""

from __future__ import annotations

import logging
import queue
import threading
import time

from .browser import BrowserController
from .config import Config, ConfigurationError
from .ocr import create_mistral_client
from .telegram_client import TelegramNotifier
from .worker import Worker


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")

    try:
        config = Config.from_env()
    except ConfigurationError as exc:
        print(f"[ERROR] {exc}")
        raise SystemExit(1) from exc

    try:
        create_mistral_client(config)
        print("[INFO] Mistral AI client initialized.")
    except Exception as exc:
        print(f"[CRITICAL_ERROR] Не удалось инициализировать Mistral AI client: {exc}.")
        raise SystemExit(1) from exc

    notifier = TelegramNotifier(config)
    notifier.load_subscribers()

    task_queue: queue.Queue = queue.Queue()
    worker = Worker(config, notifier, BrowserController(config, notifier))

    threading.Thread(
        target=notifier.poll_updates,
        args=(task_queue,),
        name="telegram-poller",
        daemon=True,
    ).start()
    threading.Thread(
        target=worker.run,
        args=(task_queue,),
        name="bet-worker",
        daemon=True,
    ).start()

    notifier.log("🤖 Бот запущен! Очередь задач активна.")
    try:
        while True:
            time.sleep(60)
    except KeyboardInterrupt:
        notifier.log("Остановка бота.")


if __name__ == "__main__":
    main()
