import pytest

import app.betting as betting
from app.layout import LayoutConfig


class DummyNotifier:
    def __init__(self):
        self.messages = []

    def log(self, message, is_debug_message=False):
        self.messages.append(message)


@pytest.fixture
def gui_calls(monkeypatch):
    calls = []
    monkeypatch.setattr(betting.gui, "click", lambda *a, **k: calls.append(("click", a)))
    monkeypatch.setattr(betting.gui, "wait", lambda seconds: calls.append(("wait", seconds)))
    return calls


def make_task(outcome="1"):
    return {
        "match_name": "Team A - Team B",
        "outcome": outcome,
        "coef_condition": ">2.0",
        "bet_amount": 100.0,
    }


def test_predefined_outcome_success(monkeypatch, gui_calls):
    monkeypatch.setattr(betting, "do_bet_placement", lambda *args: True)
    notifier = DummyNotifier()

    betting.process_bet(make_task(), notifier)

    assert ("click", (483, 570)) in gui_calls
    assert ("click", (70, 142)) in gui_calls
    assert any("успешно размещена" in msg for msg in notifier.messages)


def test_failed_placement_is_reported(monkeypatch, gui_calls):
    monkeypatch.setattr(betting, "do_bet_placement", lambda *args: False)
    notifier = DummyNotifier()

    betting.process_bet(make_task("x"), notifier)

    assert ("click", (543, 570)) in gui_calls
    assert any("Не удалось разместить ставку" in msg for msg in notifier.messages)


def test_complex_outcome_uses_search_helper(monkeypatch, gui_calls):
    monkeypatch.setattr(
        betting, "find_complex_outcome_and_click", lambda *args: True
    )
    monkeypatch.setattr(betting, "do_bet_placement", lambda *args: True)
    notifier = DummyNotifier()

    betting.process_bet(make_task("1.5"), notifier)

    assert ("click", (277, 526)) in gui_calls
    assert any("успешно размещена" in msg for msg in notifier.messages)


def test_custom_layout_is_used(monkeypatch, gui_calls):
    monkeypatch.setattr(betting, "do_bet_placement", lambda *args: True)
    layout = LayoutConfig(predefined_outcomes={"1": (100, 200)}, reset_click=(5, 6))
    notifier = DummyNotifier()

    betting.process_bet(make_task(), notifier, layout)

    assert ("click", (100, 200)) in gui_calls
    assert ("click", (5, 6)) in gui_calls


def test_placeholder_helpers_keep_original_contract():
    assert betting.find_match("anything") is None
    assert betting.find_complex_outcome_and_click("x", 7, (0, 0, 1, 1)) is False
    assert betting.find_bet_input_coords() == (None, None)
    assert betting.do_bet_placement("1", ">2", 100) is False
