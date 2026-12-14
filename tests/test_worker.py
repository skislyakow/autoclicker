import queue
import threading

import app.worker as worker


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


def test_setup_failure_stops_worker(config):
    notifier = DummyNotifier()
    worker_instance = worker.Worker(config, notifier, DummyBrowser(fail=True))

    worker_instance.run(queue.Queue())

    assert "FATAL_SETUP_ERROR" in notifier.messages[-1]


def test_worker_processes_tasks_and_marks_them_done(config, monkeypatch):
    processed = []
    stop = threading.Event()
    monkeypatch.setattr(
        worker,
        "process_bet",
        lambda task, notifier, layout: (processed.append(task), stop.set()),
    )
    notifier = DummyNotifier()
    browser = DummyBrowser()
    task_queue = queue.Queue()
    task_queue.put({"outcome": "1"})

    worker.Worker(config, notifier, browser).run(task_queue, stop)

    assert browser.steps == ["navigate", "popups", "login"]
    assert processed == [{"outcome": "1"}]
    assert task_queue.unfinished_tasks == 0
