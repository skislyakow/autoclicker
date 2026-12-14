import threading

import pytest

import app.worker as worker
from app.task_store import TaskStore


@pytest.fixture
def store(tmp_path):
    return TaskStore(str(tmp_path / "tasks.sqlite3"))


class DummyNotifier:
    def __init__(self):
        self.messages = []

    def log(self, message, is_debug_message=False):
        self.messages.append(message)


class DummyBrowser:
    def __init__(self, fail=False):
        self.fail = fail
        self.steps = []

    def open_browser_and_navigate(self):
        self.steps.append("navigate")
        if self.fail:
            raise RuntimeError("setup failed")

    def close_initial_popups(self):
        self.steps.append("popups")

    def do_login(self):
        self.steps.append("login")


def test_setup_failure_stops_worker(config, store):
    notifier = DummyNotifier()
    stop = threading.Event()
    worker_instance = worker.Worker(config, notifier, DummyBrowser(fail=True), store)

    worker_instance.run(stop)

    assert "FATAL_SETUP_ERROR" in notifier.messages[-1]
    assert not worker_instance.ready.is_set()
    assert stop.is_set()


def test_worker_processes_tasks_and_marks_them_done(config, store, monkeypatch):
    processed = []
    stop = threading.Event()
    monkeypatch.setattr(
        worker,
        "process_bet",
        lambda task, notifier, layout: (processed.append(task), stop.set()),
    )
    notifier = DummyNotifier()
    browser = DummyBrowser()
    store.add({"outcome": "1"})

    worker.Worker(config, notifier, browser, store).run(stop)

    assert browser.steps == ["navigate", "popups", "login"]
    assert processed == [{"outcome": "1"}]
    assert store.count() == 0


def test_failed_task_returns_to_queue(config, store, monkeypatch):
    stop = threading.Event()

    def failing_process(task, notifier, layout):
        stop.set()
        raise RuntimeError("bet failed")

    monkeypatch.setattr(worker, "process_bet", failing_process)
    store.add({"outcome": "x"})

    worker.Worker(config, DummyNotifier(), DummyBrowser(), store).run(stop)

    assert store.count() == 1
