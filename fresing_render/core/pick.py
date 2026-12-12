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


# ---------------------------------------------------------------------------------------------------------------------
# task 0553b: the level row in the 3D view's header, Page Up / Page Down, the breadcrumb
# ---------------------------------------------------------------------------------------------------------------------

# the header row's choices: (id stored per user, label, the level ``depth_of`` reads) – the order the row shows
ROW = (("PART", "Part", "part"), ("SUB", "Sub", "sub"), ("L1", "1", 1), ("L2", "2", 2), ("L3", "3", 3),
       ("TOP", "Top", "top"))
DEFAULT_ID = "L1"                 # = what a click picked before 0553a (owner's pick q1: "starts at 1")
NAME_CHARS = 22                   # a crumb's name is cut at this many characters


def level_of_id(ident: str):
    """The level a stored row id names (an unknown id – a newer app's, a broken file – is level 1)."""
    for i, _label, level in ROW:
        if i == ident:
            return level
    return 1


def id_of_depth(depth: int, n: int) -> str:
    """The row id that shows a pick ``depth`` on a chain of ``n``: the part → PART, the top → TOP, 1 / 2 / 3 → L1 …;
    deeper than 3 (and not the part) → SUB when it is the part's own sub-assembly, else the deepest number (L3)."""
    name = level_name(depth, n)
    if name in ("part", "top"):
        return name.upper()
    if depth == n - 2:
        return "SUB" if depth > 3 else f"L{depth}"
    return f"L{min(depth, 3)}"


def step(depth: int, n: int, up: bool) -> int:
    """Page Up / Page Down from a pick at ``depth`` on a chain of ``n``: one level up (towards the top) or down
    (towards the part), stopping at the ends (no wrap: a key held down must not jump from the top to the part)."""
    if n <= 1:
        return 0
    return max(0, depth - 1) if up else min(n - 1, depth + 1)


def short(name: str) -> str:
    """A crumb's text: the name, cut at ``NAME_CHARS`` characters with "…"."""
    return name if len(name) <= NAME_CHARS else name[:NAME_CHARS - 1] + "…"


def plan(names: list, picked: int, room: float, cost=None, keep_end: int = 2) -> tuple:
    """The breadcrumb that fits ``room``: ``(shown, folded)``. ``shown`` = [(index on the chain, or -1 for the "…"
    button, text)]; ``folded`` = the indices the "…" button opens (a menu). The top, the picked crumb and the last
    ``keep_end`` crumbs stay; the others fold from the top's side, so the part and where the pick sits stay in view.
    When even that is too wide, fewer stay: the last one, then the top goes too (the picked crumb always stays).
    ``cost(text)`` = how much room a crumb's button takes (default: its characters + 3); ``room`` in the same unit."""
    cost = cost or (lambda t: len(t) + 3)
    idx = list(range(len(names)))
    texts = [short(n) for n in names]
    fold_cost = cost("…")

    def size(keep):
        out, gap = 0.0, False
        for i in idx:
            if i in keep:
                out += cost(texts[i])
                gap = False
            elif not gap:
                out += fold_cost
                gap = True
        return out
    keep = set(idx)
    for end, top in ((keep_end, True), (min(keep_end, 1), True), (0, True), (0, False)):
        keep = set(idx)
        must = {picked} | (set(idx[-end:]) if end else set()) | ({0} if top else set())
        for i in idx[(1 if top else 0):]:
            if size(keep) <= room:
                break
            if i not in must:
                keep.discard(i)
        if size(keep) <= room:
            break
    shown, folded, gap = [], [], False
    for i in idx:
        if i in keep:
            shown.append((i, texts[i]))
            gap = False
        else:
            folded.append(i)
            if not gap:
                shown.append((-1, "…"))
                gap = True
    return shown, folded


def crumbs(names: list, picked: int, width_chars: float, keep_end: int = 2) -> list:
    """``plan``'s ``shown`` list with room counted in characters (tests, plain use)."""
    return plan(names, picked, width_chars, keep_end=keep_end)[0]
