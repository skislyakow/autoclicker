"""Screen layout: coordinates and colors used by the GUI automation.

Defaults match the 1280x720 virtual display from ``start.sh``. Override them
with a JSON object in the ``GUI_LAYOUT`` environment variable when using a
different resolution or a different site layout, e.g.::

    GUI_LAYOUT={"main_page_pixel":[150,400],"predefined_outcomes":{"1":[483,570]}}
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, fields


@dataclass(frozen=True)
class LayoutConfig:
    browser_address_field: tuple[int, int] = (413, 363)
    browser_address_submit: tuple[int, int] = (410, 396)
    translation_cancel: tuple[int, int] = (660, 520)
    cookie_accept: tuple[int, int] = (930, 690)
    main_page_pixel: tuple[int, int] = (150, 400)
    main_page_color: tuple[int, int, int] = (247, 247, 247)
    login_button_main: tuple[int, int] = (900, 240)
    login_button_popup: tuple[int, int] = (600, 516)
    login_button_color: tuple[int, int, int] = (0, 170, 140)
    login_field: tuple[int, int] = (600, 377)
    password_field: tuple[int, int] = (600, 429)
    chat_button_coord: tuple[int, int] = (820, 290)
    chat_button_color: tuple[int, int, int] = (0, 170, 140)
    neutral_click: tuple[int, int] = (10, 10)
    predefined_outcomes: dict[str, tuple[int, int]] = field(
        default_factory=lambda: {"1": (483, 570), "x": (543, 570), "2": (606, 570)}
    )
    complex_extra_click: tuple[int, int] = (277, 526)
    complex_outcome_region: tuple[int, int, int, int] = (206, 151, 958, 641)
    complex_outcome_scrolls: int = 7
    reset_click: tuple[int, int] = (70, 142)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "predefined_outcomes",
            {key: tuple(value) for key, value in self.predefined_outcomes.items()},
        )

    @classmethod
    def from_env(cls) -> "LayoutConfig":
        """Build a layout from an optional JSON object in ``GUI_LAYOUT``."""
        raw = os.environ.get("GUI_LAYOUT")
        if not raw:
            return cls()
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError("GUI_LAYOUT должен быть корректным JSON") from exc
        if not isinstance(data, dict):
            raise ValueError("GUI_LAYOUT должен быть JSON-объектом")

        known = {field.name for field in fields(cls)}
        unknown = set(data) - known
        if unknown:
            raise ValueError(f"Неизвестные поля GUI_LAYOUT: {', '.join(sorted(unknown))}")

        defaults = cls()
        converted = {}
        for name, value in data.items():
            default = getattr(defaults, name)
            if isinstance(default, tuple):
                converted[name] = _as_tuple(value, name)
            elif isinstance(default, dict):
                if not isinstance(value, dict):
                    raise ValueError(f"GUI_LAYOUT.{name} должен быть объектом")
                converted[name] = {
                    str(key): _as_tuple(item, f"{name}.{key}")
                    for key, item in value.items()
                }
            elif isinstance(default, int):
                converted[name] = int(value)
            else:  # pragma: no cover - all fields are covered above
                converted[name] = value
        return cls(**converted)


def _as_tuple(value, name: str) -> tuple:
    if not isinstance(value, (list, tuple)):
        raise ValueError(f"GUI_LAYOUT.{name} должен быть массивом координат")
    return tuple(int(part) for part in value)
