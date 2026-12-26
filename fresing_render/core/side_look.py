"""The side panel's look (task 0481a, study 0481, prototype 0244; owner's picks 4 Dec 2026) – no Blender.

The right side panel draws its steps and functions so you see where each starts and ends: a step's bar a little
lighter with a line in the app colour on its left, a closed function's row a little darker and indented, an open
function framed with the line down its left, a fold inside it with a dashed line that ends with the fold. Blender lets
an add-on draw none of that in a panel, so the title rows carry a **marker** (a bar of one exact colour on the left edge
of their arrow icon) and an overlay drawn after the panel (``blender/side_look.py``) reads an ``STRIP`` px strip of the
panel's own pixels, finds the markers in ONE pass (``find_all``), works out the rectangles (``plan``) and paints the
markers over.

* ``MARKS`` – step · fn (a function) · fnk (a function with sub-functions: its line runs on below them) · fold (an
  open fold) · foldc (a closed fold) · end (where an open fold's body ends: its dashed line stops there). Each has one
  channel at 0 and one at 255 – no grey and no shade of ``core/colours`` has that (``colours.safe``) – and stays away
  from the lesson highlight's markers.
* ``Look`` / ``look(ground, line)`` – the colours, relative to the panel's ground as the theme in use gives it (a light
  mode later must not need this task again, lead 6 Dec): the step bar ``bar`` counts lighter (darker on a ground with
  no room above), a closed function row ``row`` counts darker, the frame and the dashed line ``FRAME_STEP`` /
  ``DASH_STEP`` away from the ground (lighter on a dark ground, darker on a light one).
* ``one_open`` – one function open at a time in a step: which panels a newly opened one folds.
"""

from __future__ import annotations

from dataclasses import dataclass

# the markers (r, g, b): one channel 0, one 255, the third 128 – apart from every lesson marker (``highlight.MARKS``:
# channels only 0 / 255) by 128 in one channel
MARKS = {
    "step": (255, 0, 128),
    "fn": (0, 128, 255),
    "fnk": (128, 0, 255),       # a function with sub-functions (CNC machine, Milling)
    "fold": (128, 255, 0),
    "foldc": (255, 128, 0),     # a closed fold
    "end": (0, 255, 128),       # the end of an open fold's body
}
STRIP = 80                      # px at UI scale 1: the part of the panel's left that is read
TOL = 4                         # a pixel is a marker's when every channel is within this
MIN_SPOT = 3                    # pixels a marker needs to count (a marker bar is ~2.5 x 16 px at 100 %)
MARK_W = 5                      # the marker bar's width in a 32 px icon

LIGHTER = 13                    # counts: the step bar (#303030 -> #3D3D3D in Blender's dark theme)
DARKER = 10                     # a closed function row (#303030 -> #262626)
FRAME_STEP = 39                 # the open function's frame (#303030 -> #575757)
DASH_STEP = 85                  # the dashed fold line (#303030 -> #858585)
LINE_W = 3                      # the green line and the step's edge, px at UI scale 1
BAR_HALF = 11.5                 # half the height of a step bar, px at UI scale 1
ROW_HALF = 10                   # half the height of a function row
EDGE_X = 8                      # where the bars start, px from the region's left at UI scale 1
RIGHT_UI = 30                   # room left on the right of the side panel (its scroll bar)


def _clamp(v: int) -> int:
    return max(0, min(255, int(round(v))))


def lum(rgb) -> float:
    """0 … 1: how light a colour is (plain weights, enough to tell a dark ground from a light one)."""
    r, g, b = rgb[:3]
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0


@dataclass(frozen=True)
class Look:
    ground: tuple               # (r, g, b) 0 … 255: the panel's ground
    bar: int                    # counts added to a step bar (negative: taken off)
    row: int                    # counts added to a closed function row (negative: darker)
    frame: tuple                # the open function's frame (Blender's box outline)
    dash: tuple                 # the dashed fold line
    line: tuple                 # the app colour's line shade: arrows, the green line, the step's edge

    def shade(self, rgb, delta: int) -> tuple:
        return tuple(_clamp(v + delta) for v in rgb[:3])

    @property
    def bar_colour(self) -> tuple:
        return self.shade(self.ground, self.bar)

    @property
    def row_colour(self) -> tuple:
        return self.shade(self.ground, self.row)


def look(ground, line=(145, 195, 127)) -> Look:
    """The colours of the look on a ``ground`` (r, g, b 0 … 255, or 0 … 1 floats) – amounts relative to it."""
    g = tuple(ground[:3])
    if all(isinstance(v, float) for v in g) and max(g) <= 1.0:
        g = tuple(_clamp(v * 255) for v in g)
    g = tuple(_clamp(v) for v in g)
    light = lum(g) > 0.5
    bar = LIGHTER if max(g) + LIGHTER <= 255 else -LIGHTER
    row = -DARKER if min(g) - DARKER >= 0 else DARKER
    if bar == row:                                      # (a ground of pure white or black: never the same row)
        row = -2 * DARKER
    step = -1 if light else 1
    frame = tuple(_clamp(v + step * FRAME_STEP) for v in g)
    dash = tuple(_clamp(v + step * DASH_STEP) for v in g)
    return Look(ground=g, bar=bar, row=row, frame=frame, dash=dash, line=tuple(int(v) for v in line[:3]))


def marker_clashes(others: dict, tol: int = 8) -> list:
    """Pairs of (our marker, other name) closer than ``tol`` in every channel – the markers must stay apart from the
    lesson's markers and from every colour the app draws (``colours.MARKERS`` / shades): a test asks."""
    out = []
    for k, m in MARKS.items():
        for name, o in others.items():
            if max(abs(m[i] - o[i]) for i in range(3)) <= tol and tuple(o) != tuple(m):
                out.append((k, name))
    for k, m in MARKS.items():
        for k2, m2 in MARKS.items():
            if k < k2 and max(abs(m[i] - m2[i]) for i in range(3)) <= 2 * TOL:
                out.append((k, k2))
    return out


# ---------------------------------------------------------------------------
# finding the markers (pure NumPy: px[y, x] = r, g, b(, a) as bytes, y up)
# ---------------------------------------------------------------------------

def find_all(px, tol: int = TOL) -> dict:
    """Every marker's spots in ONE pass: {kind: [(x0, y0, x1, y1), …]} highest on screen first. A marker has a channel
    at 0 and one at 255; the panel's greys and the app colour's shades never do, so only those few pixels are compared
    with each marker (study 0481: one pass 2–3 ms, one search per marker 12–15 ms)."""
    import numpy as np
    out = {k: [] for k in MARKS}
    r, g, b = px[:, :, 0], px[:, :, 1], px[:, :, 2]     # element-wise: a reduce over a 3-long axis is ~10 x slower
    lo, hi = tol, 255 - tol
    ys, xs = np.nonzero(((r <= lo) | (g <= lo) | (b <= lo)) & ((r >= hi) | (g >= hi) | (b >= hi)))
    if len(ys) < MIN_SPOT:
        return out
    cand = px[ys, xs, :3].astype(np.int16)
    w = px.shape[1]
    for k, m in MARKS.items():
        hit = (np.abs(cand - np.array(m, np.int16)) <= tol).all(axis=1)
        if int(hit.sum()) < MIN_SPOT:
            continue
        order = np.argsort(ys[hit] * w + xs[hit], kind="stable")
        yy, xx = ys[hit][order], xs[hit][order]
        cuts = np.nonzero(np.diff(yy) > 2)[0] + 1
        spots = []
        for a, z in zip([0, *cuts], [*cuts, len(yy)]):
            if z - a >= MIN_SPOT:
                spots.append((int(xx[a:z].min()), int(yy[a]), int(xx[a:z].max()), int(yy[z - 1])))
        out[k] = spots[::-1]
    return out


def count(found: dict) -> int:
    return sum(len(v) for v in found.values())


def left_over(px, tol: int = TOL) -> int:
    """Pixels that still have a marker's colour (after the overlay painted them over: 0 – the tests' check)."""
    return sum((z[2] - z[0] + 1) * (z[3] - z[1] + 1) for spots in find_all(px, tol).values() for z in spots)


def frame_of(px, x: int, y: int, frame, tol: int = 1):
    """The frame round an open function's title row: left from the marker at row ``y`` to the frame's edge, then down
    that edge while it has the frame's colour. (edge x, bottom y) or None (no frame: the function is closed)."""
    import numpy as np
    h = px.shape[0]
    if not 0 <= y < h:
        return None
    row = px[y, :max(x, 1), :3].astype(np.int16)
    hit = np.nonzero(np.abs(row - np.array(frame[:3], np.int16)).max(axis=1) <= tol)[0]
    if not len(hit):
        return None
    ex = int(hit[-1])
    col = px[:y + 1, ex, :3].astype(np.int16)
    on = np.abs(col - np.array(frame[:3], np.int16)).max(axis=1) <= tol
    off = np.nonzero(~on[::-1])[0]
    n = int(off[0]) if len(off) else y + 1
    return ex, y - n + 1


@dataclass(frozen=True)
class Rect:
    kind: str                   # bar · row · cover · edge · line · dash
    x0: int
    y0: int
    x1: int
    y1: int
    blend: str                  # ADD · SUB · ALPHA
    rgba: tuple                 # 0 … 1


@dataclass(frozen=True)
class Row:
    kind: str                   # step · fn
    x0: int
    y0: int
    x1: int
    y1: int
    delta: int                  # counts the row was made lighter (+) / darker (−)


def _f(rgb, a: float = 1.0) -> tuple:
    return (*[v / 255.0 for v in rgb[:3]], a)


def _pair_folds(found: dict) -> list:
    """[(open fold spot, its end spot or None)] – walked top to bottom, an end closes the latest open fold."""
    events = [(-m[1], 0, "fold", m) for m in found["fold"]] + [(-m[1], 1, "end", m) for m in found["end"]]
    events.sort()
    stack, pairs = [], []
    for _y, _o, kind, m in events:
        if kind == "fold":
            stack.append(m)
        elif stack:
            pairs.append((stack.pop(), m))
    pairs += [(m, None) for m in stack]
    return pairs


def plan(px, found: dict, width: int, scale: float, lk: Look, right_margin: float = RIGHT_UI):
    """What the overlay draws over a panel of ``width`` px: ([Rect], [Row]) – in drawing order (rows, then the
    markers painted over, then the lines). ``px`` (the strip read) gives each marker's ground and finds the frames."""
    import numpy as np
    s = scale or 1.0
    h, w = px.shape[:2]
    right = width - round(right_margin * s)
    lw = max(2, round(LINE_W * s))
    half, bar = round(ROW_HALF * s), round(BAR_HALF * s)
    x_edge = round(EDGE_X * s)
    rects, rows = [], []
    fns = sorted(found["fn"] + found["fnk"], key=lambda m: -m[1])
    kids = set(found["fnk"])
    frames = [frame_of(px, m[0], (m[1] + m[3]) // 2, lk.frame) for m in fns]
    add = (abs(lk.bar) / 255.0,) * 3
    for (x0, y0, x1, y1) in found["step"]:
        cy = (y0 + y1) // 2
        rects.append(Rect("bar", x_edge, cy - bar, right, cy + bar, "ADD" if lk.bar > 0 else "SUB", (*add, 1.0)))
        rows.append(Row("step", x_edge, cy - bar, right, cy + bar, lk.bar))
    sub = (abs(lk.row) / 255.0,) * 3
    for (x0, y0, x1, y1), fr in zip(fns, frames):
        cy = (y0 + y1) // 2
        if fr is None:
            xa = x0 - round(4 * s)
            rects.append(Rect("row", xa, cy - half, right, cy + half, "SUB" if lk.row < 0 else "ADD", (*sub, 1.0)))
            rows.append(Row("fn", xa, cy - half, right, cy + half, lk.row))
        else:
            rows.append(Row("fn", fr[0], cy - half, right, cy + half, 0))
    for spots in found.values():                         # the markers painted over with the row's own ground
        for (x0, y0, x1, y1) in spots:
            cy = min(max((y0 + y1) // 2, 0), h - 1)
            ground = px[cy, min(x1 + 2, w - 1), :3].astype(np.int16)
            d = next((r.delta for r in rows if r.y0 <= cy <= r.y1 and r.x0 <= x0), 0)
            rects.append(Rect("cover", x0 - 1, y0 - 1, x1 + 2, y1 + 2, "ALPHA",
                              _f([_clamp(v + d) for v in ground])))
    g = _f(lk.line)
    for (x0, y0, x1, y1) in found["step"]:
        cy = (y0 + y1) // 2
        rects.append(Rect("edge", x_edge, cy - bar, x_edge + lw, cy + bar, "ALPHA", g))
    stops = sorted(fns + found["step"], key=lambda m: -m[1])
    for i, ((x0, y0, x1, y1), fr) in enumerate(zip(fns, frames)):
        if fr is None:
            continue
        ex, bottom = fr
        if fns[i] in kids:                               # sub-functions sit below the frame: on to the next row
            below = [m for m in stops if m[1] < y0 - 2]
            bottom = (below[0][3] + round(14 * s)) if below else 0
        rects.append(Rect("line", ex, bottom + round(3 * s), ex + lw, (y0 + y1) // 2 + half, "ALPHA", g))
    dash = _f(lk.dash)
    for (x0, y0, x1, y1), end in _pair_folds(found):    # an open fold: a dashed line down its body, to its end
        top = y0 - round(4 * s)
        floor = (end[3] + round(2 * s)) if end is not None else 0
        fr = next((f for f, m in zip(frames, fns) if f is not None and f[1] < y0 < m[1]), None)
        if fr is not None:
            floor = max(floor, fr[1] + round(8 * s))
        nxt = [m for m in stops if m[1] < y0 - 2]       # never past the next function or step
        if nxt:
            floor = max(floor, nxt[0][3] + round(6 * s))
        x = (x0 + x1) // 2 + round(10 * s)
        y = top
        step = round(8 * s)
        dash_len = round(4 * s)
        while y > floor:
            rects.append(Rect("dash", x, max(y - dash_len, floor), x + max(1, round(s)), y, "ALPHA", dash))
            y -= step
    return rects, rows


# ---------------------------------------------------------------------------
# one function open at a time
# ---------------------------------------------------------------------------

def one_open(name: str, parent: dict, level: int) -> list:
    """The panels that fold when ``name`` opens: the other functions of its step (level 1 only – a step's own
    functions; sections, sub-functions and the left panel keep their folds)."""
    if level != 1:
        return []
    p = parent.get(name, "")
    if not p:
        return []
    return [n for n, q in parent.items() if q == p and n != name]


def title_room(width_px: float, scale: float, title_px: float, boxed: bool) -> float:
    """Px left on a title row for the state on its right (arrow, icon, title and the margins taken off): the fallback
    draws a step in a box and drops the state before the title would be cut ("Scene & Rend…")."""
    s = scale or 1.0
    used = (20 + 20 + 26 + RIGHT_UI) * s + title_px + (12 * s if boxed else 0)
    return width_px - used
