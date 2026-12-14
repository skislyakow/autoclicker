import json

import pytest

from app.layout import LayoutConfig


def test_defaults_match_1280x720_display():
    layout = LayoutConfig()
    assert layout.main_page_pixel == (150, 400)
    assert layout.predefined_outcomes == {"1": (483, 570), "x": (543, 570), "2": (606, 570)}
    assert layout.complex_outcome_scrolls == 7


def test_from_env_without_override(monkeypatch):
    monkeypatch.delenv("GUI_LAYOUT", raising=False)
    assert LayoutConfig.from_env() == LayoutConfig()


def test_from_env_applies_json_override(monkeypatch):
    monkeypatch.setenv(
        "GUI_LAYOUT",
        json.dumps(
            {
                "main_page_pixel": [10, 20],
                "predefined_outcomes": {"1": [30, 40]},
                "complex_outcome_scrolls": 3,
            }
        ),
    )
    layout = LayoutConfig.from_env()
    assert layout.main_page_pixel == (10, 20)
    assert layout.predefined_outcomes == {"1": (30, 40)}
    assert layout.complex_outcome_scrolls == 3


@pytest.mark.parametrize(
    "value, message",
    [
        ("{", "корректным JSON"),
        ('["not", "object"]', "JSON-объектом"),
        ('{"unknown": 1}', "Неизвестные поля"),
        ('{"main_page_pixel": "x,y"}', "массивом координат"),
    ],
)
def test_from_env_rejects_invalid_layout(monkeypatch, value, message):
    monkeypatch.setenv("GUI_LAYOUT", value)
    with pytest.raises(ValueError, match=message):
        LayoutConfig.from_env()
