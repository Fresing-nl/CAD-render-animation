"""The words and small sums of the clash check before a render (task 0852h). No Blender; ``blender/film_check.py`` uses it."""

from __future__ import annotations

from . import clash
from .words import plural

LONG = 60.0                 # s: a check expected to take longer runs beside the render when the user says so
SURE_AFTER = 3.0            # s of checking before its length is guessed
SURE_SHARE = 0.03           # … and at least this share of it done

SKIP = "Render without the check"
BESIDE = "Render now, check beside"


def in_piece(frame_from: int, frame_to: int, piece) -> bool:
    """Whether a clash falls in the film's From – to piece ((0, 0) = the whole film)."""
    first, last = piece or (0, 0)
    return not first or (frame_to >= first and frame_from <= last)


def total_time(elapsed: float, share: float) -> float | None:
    """How long the whole check takes, from what is done (None: too early to say)."""
    if elapsed < SURE_AFTER or share < SURE_SHARE:
        return None
    return elapsed / min(1.0, share)


def look(clashes: int) -> str:
    """'Look: 3 clashes' – the button (fits half a side panel)."""
    return f"Look: {plural(clashes, 'clash')}"


def question(clashes: int, worst: float, a: str, b: str, film: str = "") -> str:
    """'3 clashes, worst 38 mm: tool in workpiece'; ``film`` in front when more than one renders."""
    head = f"'{film}': " if film else ""
    size = f"worst {clash.mm(worst)}" if clashes > 1 else clash.mm(worst)
    return f"{head}{plural(clashes, 'clash')}, {size}: {a} in {b}"


def left_words(seconds: float | None) -> str:
    """', about 20 s left' ('' while nobody knows)."""
    if seconds is None:
        return ""
    if seconds < 90:
        return f", about {max(5, int(round(seconds / 5.0)) * 5)} s left"
    return f", about {int(round(seconds / 60.0))} min left"


def line(share: float, left: float | None, long: bool, film: str = "", building: bool = False) -> str:
    """The sentence under Render animation while the check runs."""
    if building:
        return f"Building {film} to check it for clashes …" if film else "Building the film to check it for clashes …"
    text = f"Checking for clashes: {share * 100:.0f}%{left_words(left)}"
    return text + (" – it can go on beside the render" if long else " – then it renders")
