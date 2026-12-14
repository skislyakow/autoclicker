"""Telegram long-polling, subscriber storage and log delivery."""

from __future__ import annotations

import os
import threading
import time
from typing import Callable

import requests

from .config import Config
from .task_store import TaskStore


class TelegramNotifier:
    """Sends logs to subscribers and turns incoming messages into tasks."""

    def __init__(
        self,
        config: Config,
        status_callback: Callable[[], str] | None = None,
    ):
        self.config = config
        self.subscribers: set[str] = set()
        self.status_callback = status_callback

    # --- subscriber storage -------------------------------------------------
    def load_subscribers(self) -> None:
        if os.path.exists(self.config.subscribers_file):
            with open(self.config.subscribers_file, encoding="utf-8") as file:
                self.subscribers = {
                    line.strip() for line in file if line.strip()
                }

    def save_subscribers(self) -> None:
        parent = os.path.dirname(self.config.subscribers_file)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(self.config.subscribers_file, "w", encoding="utf-8") as file:
            for chat_id in sorted(self.subscribers):
                file.write(f"{chat_id}\n")

    # --- outgoing messages ---------------------------------------------------
    def send_message(self, chat_id: str, message: str) -> None:
        try:
            requests.post(
                f"{self.config.telegram_base_url}/sendMessage",
                data={"chat_id": chat_id, "text": message},
                timeout=10,
            ).raise_for_status()
        except Exception as exc:
            print(f"Ошибка отправки сообщения для {chat_id}: {exc}")

    def log(self, message: str, is_debug_message: bool = False) -> None:
        if is_debug_message and not self.config.debug_logging:
            return
        text = f"[DEBUG] {message}" if is_debug_message else message
        print(text)
        for chat_id in set(self.subscribers):
            self.send_message(chat_id, text)

    # --- incoming messages ---------------------------------------------------
    def _is_admin(self, chat_id: str) -> bool:
        return chat_id in self.config.admin_chat_ids

    def _reject(self, chat_id: str) -> None:
        self.send_message(chat_id, "Доступ только для администраторов.")

    def handle_message(
        self,
        text: str,
        chat_id: str,
        store: TaskStore,
        stop_event: threading.Event | None = None,
    ) -> None:
        """Process a single Telegram message from an administrator."""
        if not self._is_admin(chat_id):
            self._reject(chat_id)
            return

        command = text.strip().lower()
        if command == "/start":
            if chat_id not in self.subscribers:
                self.subscribers.add(chat_id)
                self.save_subscribers()
                self.send_message(chat_id, "Вы подписались на логи бота!")
            return

        if command == "/stop":
            self.log(f"Запрос на остановку от {chat_id}.")
            self.send_message(chat_id, "Остановка бота запрошена.")
            if stop_event is not None:
                stop_event.set()
            return

        if command == "/status":
            status = self.status_callback() if self.status_callback else "нет данных"
            self.send_message(chat_id, status)
            return

        parts = [part.strip() for part in text.split(",")]
        if len(parts) != 4:
            return

        try:
            task = {
                "match_name": parts[0],
                "outcome": parts[1],
                "coef_condition": parts[2],
                "bet_amount": float(parts[3].replace(",", ".")),
            }
        except ValueError:
            return

        store.add(task)
        self.log(f"Ставка '{parts[1]}' принята в очередь.")

    def poll_updates(
        self,
        store: TaskStore,
        stop_event: threading.Event | None = None,
    ) -> None:
        """Continuously poll Telegram and persist incoming tasks in ``store``."""
        offset = None
        error_delay = 5
        while stop_event is None or not stop_event.is_set():
            try:
                response = requests.get(
                    f"{self.config.telegram_base_url}/getUpdates",
                    params={"timeout": 10, "offset": offset},
                    timeout=15,
                ).json()
                for update in response.get("result", []):
                    offset = update["update_id"] + 1
                    message = update.get("message")
                    text = message.get("text", "") if message else ""
                    if not text:
                        continue
                    chat_id = str(message["chat"]["id"])
                    self.handle_message(text, chat_id, store, stop_event)
                error_delay = 5
            except Exception as exc:
                print(f"Ошибка обновлений: {exc}")
                if stop_event is not None:
                    stop_event.wait(error_delay)
                else:
                    time.sleep(error_delay)
                error_delay = min(error_delay * 2, 60)
