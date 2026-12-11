"""Alt+click "Pick from list" – what the list holds and where its rows are (prep of task 0553c, study 0553 q5). No
Blender.

The owner's pick q5 (7 Dec 2026): *Alt+click opens a small list: the levels and the parts behind, with their names.*

**The rows**, top to bottom:

* the **levels** of the part under the pointer – its chain ``[top, level 1, …, part]`` (``blender/logic.chain_of``),
  each indented one step deeper than the one above, the top named "the whole model";
* a heading "Behind it", then the **parts behind** it on the same ray, front to back (at most ``MAX_BEHIND``), each
  with the sub-assembly it is in, in grey – so two parts of the same name can be told apart.

The row that is picked now (the app's last click, or the level the header row would pick) has a dot. No "N below"
counts in the rows (study 0553: 1.1 s per opening on the 100k ship): hovering a row shows its parts in the view, and
the 0476a label there says how many.

**The box** is drawn by the app (as task 0338's Unlock popup), not a Blender popup: Blender's popups tell Python
nothing about which row the pointer is over, and the owner's hover-shows-the-parts needs exactly that. ``layout``
places it next to the pointer and keeps it in the view; ``row_at`` says which row a point is on.
"""

from __future__ import annotations

from dataclasses import dataclass, field

MAX_BEHIND = 8                    # parts behind listed (the study's prototype: 8)
NAME_CHARS = 40                   # a row's name is cut at this many characters
TOP_TEXT = "the whole model"
BEHIND_TEXT = "Behind it, front to back"
TITLE = "Pick from list"

# sizes at UI scale 1 (px)
ROW_H = 22
HEAD_H = 24
PAD = 6
INDENT = 14
TEXT_PT = 12
MIN_W = 220
MAX_W = 520
GAP = 12                          # from the pointer to the box


@dataclass(frozen=True)
class Row:
    """One row: ``kind`` "level" (``depth`` = its place on the chain, 0 = top), "behind" (``index`` = its place among
    the parts behind, 0 = the first behind the front part), "head" (a heading, not pickable)."""
    kind: str
    text: str
    note: str = ""                # grey after the name: "the whole model", "in TROLLEY.ASM"
    depth: int = 0                # level rows: the place on the chain; behind rows: the indent (0)
    index: int = -1
    picked: bool = False          # the dot: what is picked now

    @property
    def pickable(self) -> bool:
        return self.kind in ("level", "behind")


def short(name: str, n: int = NAME_CHARS) -> str:
    return name if len(name) <= n else name[:n - 1] + "…"


def rows(chain_names: list, behind: list, picked_depth: int | None = None) -> list:
    """The list's rows. ``chain_names`` = names top … part; ``behind`` = [(name, the sub-assembly it is in or "")],
    front to back; ``picked_depth`` = the place on the chain that is picked now (a dot), or None."""
    out = [Row("head", TITLE)]
    n = len(chain_names)
    for d, name in enumerate(chain_names):
        note = TOP_TEXT if d == 0 and n > 1 else ""
        out.append(Row("level", short(name), note, depth=d, index=d, picked=(picked_depth == d)))
    if behind:
        out.append(Row("head", BEHIND_TEXT))
        for i, (name, owner) in enumerate(behind[:MAX_BEHIND]):
            out.append(Row("behind", short(name), f"in {short(owner, 24)}" if owner else "", index=i))
    return out


@dataclass
class Box:
    """Where the list is: ``x, y`` = bottom left, ``w, h`` in region pixels; ``tops`` = each row's top y."""
    x: float
    y: float
    w: float
    h: float
    s: float
    tops: list = field(default_factory=list)
    heights: list = field(default_factory=list)


def layout(rows_: list, mouse: tuple, region: tuple, s: float = 1.0, text_w=None) -> Box:
    """The box for ``rows_`` next to the pointer ``mouse`` (region pixels) in a region ``(w, h)``: right of and below
    the pointer, moved left / up where it would leave the region. ``text_w(text, pt)`` = a text's width in px (Blender:
    ``blf.dimensions``; default a fair guess). ``s`` = the UI scale."""
    text_w = text_w or (lambda t, pt: len(t) * pt * 0.55)
    pt = TEXT_PT * s
    widths = []
    for r in rows_:
        w = text_w(r.text, pt) + (text_w("   " + r.note, pt) if r.note else 0)
        w += (INDENT * r.depth + 2 * PAD + 16) * s       # 16: the dot's room
        widths.append(w)
    w = min(max(max(widths, default=0), MIN_W * s), MAX_W * s)
    heights = [(HEAD_H if r.kind == "head" else ROW_H) * s for r in rows_]
    h = sum(heights) + 2 * PAD * s
    rw, rh = region
    x = mouse[0] + GAP * s
    if x + w > rw - 4 * s:
        x = mouse[0] - GAP * s - w                       # no room on the right: on the left of the pointer
    x = max(4 * s, min(x, rw - w - 4 * s))
    top = mouse[1] + (PAD + HEAD_H + ROW_H / 2) * s     # the first level row (the top) level with the pointer
    top = min(top, rh - 4 * s)                           # not above the region
    top = max(top, h + 4 * s) if h + 8 * s <= rh else rh - 4 * s   # not below it (a list taller than the view: cut)
    y = top - h
    tops, t = [], top - PAD * s
    for hh in heights:
        tops.append(t)
        t -= hh
    return Box(x, y, w, h, s, tops, heights)


def row_at(box: Box, rows_: list, x: float, y: float) -> int:
    """The number of the pickable row under (x, y), or -1 (outside, a heading, the padding)."""
    if not (box.x <= x <= box.x + box.w and box.y <= y <= box.y + box.h):
        return -1
    for i, (t, hh) in enumerate(zip(box.tops, box.heights)):
        if t - hh < y <= t:
            return i if rows_[i].pickable else -1
    return -1


def inside(box: Box, x: float, y: float) -> bool:
    return box.x <= x <= box.x + box.w and box.y <= y <= box.y + box.h


def step(rows_: list, current: int, down: bool) -> int:
    """Up / Down arrow: the next pickable row (stops at the ends); from -1 the first (Down) or the last (Up)."""
    idx = [i for i, r in enumerate(rows_) if r.pickable]
    if not idx:
        return -1
    if current not in idx:
        return idx[0] if down else idx[-1]
    k = idx.index(current) + (1 if down else -1)
    return idx[max(0, min(k, len(idx) - 1))]


def unique_behind(hits: list, front: str, limit: int = MAX_BEHIND) -> list:
    """The parts behind from the ray's hits front to back (``[(distance, name)]``, a part may be hit several times –
    its front and back faces): each part once, the front part left out, nearest first, at most ``limit``."""
    out, seen = [], {front}
    for _t, name in sorted(hits, key=lambda h: h[0]):
        if name in seen:
            continue
        seen.add(name)
        out.append(name)
        if len(out) >= limit:
            break
    return out
