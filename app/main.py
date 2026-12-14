"""Application entry point: ``python -m app.main``."""

from __future__ import annotations

import logging
import threading

from .browser import BrowserController
from .config import Config, ConfigurationError
from .ocr import create_mistral_client
from .task_store import TaskStore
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

    stop_event = threading.Event()

    def status() -> str:
        return (
            f"В очереди задач: {store.count()}; "
            f"подписчиков: {len(notifier.subscribers)}; "
            f"готов к работе: {'да' if worker.ready.is_set() else 'нет'}"
        )

    notifier = TelegramNotifier(config, status_callback=status)
    notifier.load_subscribers()

    store = TaskStore(config.tasks_db_path)
    recovered = store.recover()
    worker = Worker(config, notifier, BrowserController(config, notifier), store)

    threading.Thread(
        target=notifier.poll_updates,
        args=(store, stop_event),
        name="telegram-poller",
        daemon=True,
    ).start()
    threading.Thread(
        target=worker.run,
        args=(stop_event,),
        name="bet-worker",
        daemon=True,
    ).start()

    if recovered:
        notifier.log(f"Восстановлено задач после перезапуска: {recovered}.")
    notifier.log("🤖 Бот запущен! Очередь задач активна. Команды: /status, /stop")
    try:
        stop_event.wait()
    except KeyboardInterrupt:
        stop_event.set()
        notifier.log("Остановка по Ctrl+C.")
    notifier.log("Остановка бота.")


if __name__ == "__main__":
    main()
