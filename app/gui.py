"""Thin wrappers around pyautogui.

Keeping GUI calls behind small functions makes the rest of the code testable
and keeps pyautogui optional at import time (useful in CI and for unit tests).
"""

from __future__ import annotations

import time

try:  # pragma: no cover - depends on the host system
    import pyautogui
except ImportError:  # pragma: no cover
    pyautogui = None


def _gui():
    if pyautogui is None:
        raise RuntimeError(
            "pyautogui не установлен. Установите зависимости: "
            "pip install -r requirements.txt"
        )
    return pyautogui


def click(x: int, y: int | None = None, **kwargs) -> None:
    coords = (x,) if y is None else (x, y)
    _gui().click(*coords, **kwargs)


def write(text: str, interval: float = 0.0) -> None:
    _gui().write(text, interval=interval)


def press(key: str) -> None:
    _gui().press(key)


def hotkey(*keys: str) -> None:
    _gui().hotkey(*keys)


def position():
    return _gui().position()


def wait(seconds: float) -> None:
    time.sleep(seconds)


def verify_screen_color(
    pixel_coord: tuple[int, int],
    target_color: tuple[int, int, int],
    tolerance: int = 10,
    timeout: float = 30,
) -> bool:
    """Poll a pixel until it matches the target color or the timeout expires."""
    start_time = time.monotonic()
    while time.monotonic() - start_time < timeout:
        try:
            pixel_color = _gui().pixel(pixel_coord[0], pixel_coord[1])
            if all(
                abs(c1 - c2) <= tolerance
                for c1, c2 in zip(pixel_color, target_color)
            ):
                return True
        except Exception:
            # A transient screenshot/error should not abort the whole check.
            pass
        wait(2)
    return False
