"""What one click on a part picks (task 0553a, study 0553 – owner's picks q2 "deeper", q6 "under"). No Blender.

A part's **chain** is the list from the model's top level down to the part: ``[top, level 1, level 2, …, part]``
(``blender/logic.chain_of``). A **level** names one place on it:

* ``"part"`` – the part itself;
* ``"sub"`` – the sub-assembly the part is in (its nearest parent below the top; a part right under the top: itself);
* ``1``, ``2``, ``3`` … – that level under the top (level 1 = what a click picked before 0553a); deeper than the chain
  = the part;
* ``"top"`` – the whole model.

**A click again** on the same part, within ``NEAR_PX`` pixels of the last click and with no other click in between,
goes one level deeper, down to the part, then back to the level the user picks with (the start). Another part, a
click further away, or a selection changed meanwhile starts again at the start level. Never a part behind: which part
is under the pointer is the ray's answer (``blender/hover.pick``), the same for every click at that spot.
"""

from __future__ import annotations

from dataclasses import dataclass

NEAR_PX = 4                       # a click again within this many pixels (each way) of the last one goes deeper
LEVELS = ("part", "sub", 1, 2, 3, "top")      # the choices 0553b's header row offers (any int works)


def depth_of(level, n: int) -> int:
    """The place on a chain of ``n`` entries (top … part) that ``level`` names: an index, 0 = the top."""
    if n <= 1:
        return 0
    if level == "top":
        return 0
    if level == "part":
        return n - 1
    if level == "sub":
        return n - 2 if n >= 3 else n - 1
    try:
        k = int(level)
    except (TypeError, ValueError):
        k = 1
    return max(1, min(k, n - 1))


def level_name(depth: int, n: int):
    """The level that ``depth`` is on a chain of ``n`` entries: "top", "part" or the level number."""
    if depth >= n - 1:
        return "part"
    if depth <= 0:
        return "top"
    return depth


@dataclass(frozen=True)
class Last:
    """The last click: where (window pixels), which part, how deep it picked."""
    x: int
    y: int
    part: str
    depth: int


def next_depth(last: Last | None, x: int, y: int, part: str, n: int, start: int) -> int:
    """How deep a click at (x, y) on ``part`` (a chain of ``n`` entries) picks: ``start`` for a new pick, one deeper for
    a click again on the same part within ``NEAR_PX`` – past the part, back to ``start``."""
    if last is None or last.part != part or abs(last.x - x) > NEAR_PX or abs(last.y - y) > NEAR_PX:
        return start
    d = last.depth + 1
    if d > n - 1:
        return start
    return d
