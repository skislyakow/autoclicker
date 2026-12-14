import app.gui as gui


class FakeGui:
    def __init__(self, pixel=None):
        self.pixel_value = pixel
        self.calls = []

    def click(self, *args, **kwargs):
        self.calls.append(("click", args, kwargs))

    def write(self, text, interval=0):
        self.calls.append(("write", text, interval))

    def press(self, key):
        self.calls.append(("press", key))

    def hotkey(self, *keys):
        self.calls.append(("hotkey", keys))

    def position(self):
        return (12, 34)

    def pixel(self, x, y):
        self.calls.append(("pixel", x, y))
        if isinstance(self.pixel_value, Exception):
            raise self.pixel_value
        return self.pixel_value


def test_wrappers_delegate_to_pyautogui(monkeypatch):
    fake = FakeGui()
    monkeypatch.setattr(gui, "pyautogui", fake)

    gui.click(1, 2)
    gui.click(3)
    gui.write("text", interval=0.1)
    gui.press("enter")
    gui.hotkey("ctrl", "l")

    assert fake.calls == [
        ("click", (1, 2), {}),
        ("click", (3,), {}),
        ("write", "text", 0.1),
        ("press", "enter"),
        ("hotkey", ("ctrl", "l")),
    ]
    assert gui.position() == (12, 34)


def test_missing_pyautogui_raises_helpful_error(monkeypatch):
    monkeypatch.setattr(gui, "pyautogui", None)
    try:
        gui.click(1, 2)
    except RuntimeError as exc:
        assert "pyautogui" in str(exc)
    else:
        raise AssertionError("expected RuntimeError")


def test_verify_screen_color_success(monkeypatch):
    fake = FakeGui(pixel=(247, 247, 247))
    monkeypatch.setattr(gui, "pyautogui", fake)
    monkeypatch.setattr(gui.time, "monotonic", iter([0, 1]).__next__)

    assert gui.verify_screen_color((150, 400), (247, 247, 247), timeout=5) is True
    assert fake.calls == [("pixel", 150, 400)]


def test_verify_screen_color_timeout(monkeypatch):
    fake = FakeGui(pixel=(0, 0, 0))
    monkeypatch.setattr(gui, "pyautogui", fake)
    monkeypatch.setattr(gui.time, "monotonic", iter([0, 1, 6]).__next__)
    waits = []
    monkeypatch.setattr(gui, "wait", waits.append)

    assert gui.verify_screen_color((1, 2), (247, 247, 247), timeout=5) is False
    assert waits == [2]


def test_verify_screen_color_survives_screenshot_errors(monkeypatch):
    fake = FakeGui(pixel=OSError("screen unavailable"))
    monkeypatch.setattr(gui, "pyautogui", fake)
    monkeypatch.setattr(gui.time, "monotonic", iter([0, 1, 6]).__next__)
    monkeypatch.setattr(gui, "wait", lambda seconds: None)

    assert gui.verify_screen_color((1, 2), (247, 247, 247), timeout=5) is False
