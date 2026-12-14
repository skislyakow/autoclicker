import queue
import threading

import pytest

from app.telegram_client import TelegramNotifier


class FakeResponse:
    def __init__(self, payload=None):
        self.payload = payload if payload is not None else {}

    def json(self):
        return self.payload

    def raise_for_status(self):
        return None


class StopPolling(BaseException):
    pass


def test_send_message_posts_to_telegram(config, monkeypatch):
    captured = {}

    def fake_post(url, data, timeout):
        captured.update(url=url, data=data, timeout=timeout)
        return FakeResponse()

    monkeypatch.setattr("app.telegram_client.requests.post", fake_post)
    TelegramNotifier(config).send_message("42", "hello")

    assert captured["url"] == "https://api.telegram.org/bottest-token/sendMessage"
    assert captured["data"] == {"chat_id": "42", "text": "hello"}
    assert captured["timeout"] == 10


def test_debug_logging_can_be_disabled(config, monkeypatch, capsys):
    monkeypatch.setattr(
        "app.telegram_client.requests.post",
        lambda *a, **k: FakeResponse(),
    )
    config = config.__class__(**{**config.__dict__, "debug_logging": False})
    notifier = TelegramNotifier(config)
    notifier.subscribers.add("42")

    notifier.log("hidden", is_debug_message=True)
    assert "hidden" not in capsys.readouterr().out


def test_log_delivers_messages_to_subscribers(config, monkeypatch, capsys):
    sent = []
    monkeypatch.setattr(
        "app.telegram_client.requests.post",
        lambda url, data, timeout: sent.append(data) or FakeResponse(),
    )
    notifier = TelegramNotifier(config)
    notifier.subscribers = {"42", "43"}

    notifier.log("visible")
    assert "visible" in capsys.readouterr().out
    assert sorted(item["chat_id"] for item in sent) == ["42", "43"]
    assert all(item["text"] == "visible" for item in sent)


def test_subscribers_are_loaded_and_sorted_on_save(config, tmp_path):
    config_path = tmp_path / "subscribers.txt"
    config_path.write_text("43\n\n42\n", encoding="utf-8")
    config = config.__class__(**{**config.__dict__, "subscribers_file": str(config_path)})

    notifier = TelegramNotifier(config)
    notifier.load_subscribers()
    assert notifier.subscribers == {"42", "43"}

    notifier.subscribers.add("41")
    notifier.save_subscribers()
    assert config_path.read_text(encoding="utf-8") == "41\n42\n43\n"


def test_handle_start_subscribes_chat(config, tmp_path, monkeypatch):
    monkeypatch.setattr(
        "app.telegram_client.requests.post",
        lambda *a, **k: FakeResponse(),
    )
    config = config.__class__(
        **{**config.__dict__, "subscribers_file": str(tmp_path / "subscribers.txt")}
    )
    notifier = TelegramNotifier(config)

    notifier.handle_message("/start", "42", queue.Queue())
    assert notifier.subscribers == {"42"}
    assert "42" in (tmp_path / "subscribers.txt").read_text(encoding="utf-8")

    notifier.handle_message("/start", "42", queue.Queue())
    assert notifier.subscribers == {"42"}


def test_handle_bet_message_creates_task(config):
    notifier = TelegramNotifier(config)
    task_queue = queue.Queue()

    notifier.handle_message("Team1 - Team2, 1, >2.0, 1000.50", "42", task_queue)

    assert task_queue.get_nowait() == {
        "match_name": "Team1 - Team2",
        "outcome": "1",
        "coef_condition": ">2.0",
        "bet_amount": 1000.5,
    }


def test_handle_malformed_message_is_ignored(config):
    notifier = TelegramNotifier(config)
    task_queue = queue.Queue()
    notifier.handle_message("only,three,fields", "42", task_queue)
    assert task_queue.empty()


def test_poll_updates_dispatches_messages(config, monkeypatch):
    response = FakeResponse(
        {
            "result": [
                {
                    "update_id": 10,
                    "message": {"text": "A, x, 2.0, 100", "chat": {"id": 42}},
                }
            ]
        }
    )
    calls = []

    def fake_get(*args, **kwargs):
        calls.append(kwargs)
        if len(calls) > 1:
            raise StopPolling()
        return response

    monkeypatch.setattr("app.telegram_client.requests.get", fake_get)
    monkeypatch.setattr("app.telegram_client.time.sleep", lambda seconds: None)

    notifier = TelegramNotifier(config)
    task_queue = queue.Queue()
    with pytest.raises(StopPolling):
        notifier.poll_updates(task_queue)
    assert task_queue.get_nowait()["outcome"] == "x"


def capture_posts(monkeypatch):
    sent = []
    monkeypatch.setattr(
        "app.telegram_client.requests.post",
        lambda url, data, timeout: sent.append(data) or FakeResponse(),
    )
    return sent


def test_unknown_chat_cannot_subscribe_or_queue_tasks(config, monkeypatch):
    sent = capture_posts(monkeypatch)
    notifier = TelegramNotifier(config)
    task_queue = queue.Queue()

    notifier.handle_message("/start", "999", task_queue)
    notifier.handle_message("A, 1, 2.0, 100", "999", task_queue)

    assert notifier.subscribers == set()
    assert task_queue.empty()
    assert all(item["text"] == "Доступ только для администраторов." for item in sent)


def test_stop_command_requests_shutdown(config, monkeypatch):
    capture_posts(monkeypatch)
    stop_event = threading.Event()
    notifier = TelegramNotifier(config)

    notifier.handle_message("/stop", "42", queue.Queue(), stop_event)

    assert stop_event.is_set()


def test_status_command_uses_status_callback(config, monkeypatch):
    sent = capture_posts(monkeypatch)
    notifier = TelegramNotifier(config, status_callback=lambda: "очередь: 3")

    notifier.handle_message("/status", "42", queue.Queue())

    assert sent[-1]["text"] == "очередь: 3"
