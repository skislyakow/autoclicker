"""Bet queue processing.

The outcome-specific helpers below are still placeholders: the original
project removed their implementations during the "new structure" refactor.
They keep their previous return values so the rest of the flow is unchanged.
"""

from __future__ import annotations

from . import gui
from .layout import LayoutConfig
from .telegram_client import TelegramNotifier


# --- TODO: restore these implementations -----------------------------------
def find_match(match_name: str) -> None:
    """Locate and select the match by name (not implemented)."""
    return None


def find_complex_outcome_and_click(
    search_text: str, max_scrolls: int, region: tuple
) -> bool:
    """Find a non-standard outcome in a scrollable list (not implemented)."""
    return False


def find_bet_input_coords(timeout: int = 15) -> tuple[int | None, int | None]:
    """Locate the bet amount input field (not implemented)."""
    return None, None


def do_bet_placement(outcome, coef_condition, bet_amount) -> bool:
    """Enter the amount and submit the bet (not implemented)."""
    return False
# ---------------------------------------------------------------------------


def process_bet(
    task: dict,
    notifier: TelegramNotifier,
    layout: LayoutConfig | None = None,
) -> None:
    """Execute one queued bet task using the supplied screen layout."""
    layout = layout or LayoutConfig()
    match_name = task["match_name"]
    outcome = task["outcome"]
    coef_condition = task["coef_condition"]
    bet_amount = task["bet_amount"]
    notifier.log(f"Начинаю обработку ставки: {match_name} / {outcome}")

    find_match(match_name)

    outcome_lower = outcome.strip().lower()
    predefined = layout.predefined_outcomes
    if outcome_lower not in predefined:
        gui.click(*layout.complex_extra_click)
        gui.wait(5)

    clicked = False
    if outcome_lower in predefined:
        gui.click(*predefined[outcome_lower])
        clicked = True
    elif find_complex_outcome_and_click(
        outcome.strip(),
        layout.complex_outcome_scrolls,
        layout.complex_outcome_region,
    ):
        clicked = True

    if clicked and do_bet_placement(outcome, coef_condition, bet_amount):
        notifier.log("Ставка успешно размещена.")
    else:
        notifier.log("Не удалось разместить ставку.")

    gui.click(*layout.reset_click)
    gui.wait(3)
