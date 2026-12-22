"""Copies in a pattern (task 0798): where each copy of a machine stands – no Blender.

A pattern is ONE settings dict (``DEFAULTS``) round one **original**. ``slots(settings, pivot, size)`` gives the places:

* ``pivot`` – the original's foot: the middle of its box, at its lowest point (world, metres);
* ``size`` – its box (x, y, z);
* a ``Slot`` – ``key`` (stays the same while the numbers change: "3" in a row, "2,1" in a grid), ``pos`` (where the
  copy's foot goes), ``turn`` (radians about the vertical through the foot). ``matrix(slot, pivot)`` is the world
  matrix that brings the original there.

Layouts: ``ROW`` (along X / Y turned by ``angle``, or up), ``GRID`` (along that direction and square to it), ``CIRCLE``
(the original stands on it), ``LINE`` (along a polyline; the original stays where it is, every copy stands on the
line). In ``ROW``, ``GRID`` and ``CIRCLE`` the numbers count the original, as a user counts machines.

How far apart (``measure``): ``MIDDLES`` between the middles, ``GAP`` free space between two machines, ``TOTAL`` the
whole row from the outside of the first to the outside of the last (a line: spread evenly over all of it).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

LAYOUTS = ("ROW", "GRID", "CIRCLE", "LINE")
MEASURES = ("MIDDLES", "GAP", "TOTAL")
MAX_COPIES = 2000                   # copies in one pattern (more is a mistyped number)
LIGHT_FROM = 5000                   # objects the working copies would add from which light copies are proposed

DEFAULTS = {
    "layout": "ROW", "count": 5, "count2": 3, "measure": "MIDDLES", "dist": 5.0, "dist2": 5.0,
    "axis": "X", "angle": 0.0,      # a row's / grid's direction: X, Y or Z (up), turned by ``angle`` (radians)
    "radius": 10.0, "sweep": 2.0 * math.pi, "turn_with": True,
    "turn": 0.0,                    # LINE: turned by this on top of the line's direction
    "offset": 0.0,                  # LINE: beside the line (+ left of its direction)
    "line": (),                     # LINE: ((x, y, z), …) world, metres
}


@dataclass(frozen=True)
class Slot:
    key: str
    pos: tuple
    turn: float = 0.0


def full(settings: dict) -> dict:
    out = dict(DEFAULTS)
    out.update({k: v for k, v in settings.items() if k in DEFAULTS})
    return out


def direction(axis: str, angle: float) -> tuple:
    if axis == "Z":
        return (0.0, 0.0, 1.0)
    a = angle + (math.pi / 2.0 if axis == "Y" else 0.0)
    return (_clean(math.cos(a)), _clean(math.sin(a)), 0.0)


def _clean(v: float) -> float:
    return 0.0 if abs(v) < 1e-12 else v


def extent(size, d) -> float:
    """How far apart two boxes of ``size`` must stand along ``d`` so they just touch."""
    best = math.inf
    for s, c in zip(size, d):
        if abs(c) > 1e-9:
            best = min(best, float(s) / abs(c))
    return 0.0 if math.isinf(best) else best


def pitch(value: float, measure: str, count: int, ext: float) -> float:
    """The distance between the middles for a typed ``value``. A minus sign goes the other way."""
    sign = -1.0 if value < 0 else 1.0
    if measure == "GAP":
        return sign * (abs(value) + ext)
    if measure == "TOTAL":
        return sign * (abs(value) - ext) / max(1, count - 1)
    return value


def value_of(p: float, measure: str, count: int, ext: float) -> float:
    """The number to show for the distance ``p`` between middles (the inverse of ``pitch``)."""
    sign = -1.0 if p < 0 else 1.0
    if measure == "GAP":
        return sign * max(0.0, abs(p) - ext)
    if measure == "TOTAL":
        return sign * (abs(p) * max(1, count - 1) + ext)
    return p


# ---------------------------------------------------------------------------
# a line
# ---------------------------------------------------------------------------

def _runs(line) -> list:
    """[(start point, unit direction, length)] of the line's pieces, the empty ones left out."""
    out = []
    pts = [tuple(float(v) for v in p) for p in line]
    for a, b in zip(pts, pts[1:]):
        d = tuple(q - p for p, q in zip(a, b))
        n = math.sqrt(sum(v * v for v in d))
        if n > 1e-9:
            out.append((a, tuple(v / n for v in d), n))
    return out


def line_length(line) -> float:
    return sum(r[2] for r in _runs(line))


def closed(line) -> bool:
    return len(line) > 3 and math.dist(line[0], line[-1]) < 1e-6


def at(runs: list, s: float) -> tuple:
    """(point, heading) at ``s`` metres along; at a corner the heading of the piece that starts there."""
    for k, (a, d, n) in enumerate(runs):
        if s < n - 1e-9 or k == len(runs) - 1:
            s = min(max(s, 0.0), n)
            return tuple(p + v * s for p, v in zip(a, d)), math.atan2(d[1], d[0])
        s -= n
    raise ValueError("the line has no length")


def _on_line(s: dict, size) -> list:
    runs = _runs(s["line"])
    if not runs:
        return []
    length = sum(r[2] for r in runs)
    ring = closed(s["line"])
    n = max(1, int(s["count"]))
    if s["measure"] == "TOTAL":
        step = length / (n if ring else max(1, n - 1))
        where = [k * step for k in range(n)]
    else:
        step = abs(pitch(s["dist"], s["measure"], 2, float(size[0])))
        if step < 1e-6:
            return []
        fit = int(math.floor(length / step + 1e-6)) + (0 if ring else 1)
        where = [k * step for k in range(min(max(1, fit), MAX_COPIES + 1))]
    out = []
    for k, w in enumerate(where):
        p, h = at(runs, w)
        p = (p[0] - s["offset"] * math.sin(h), p[1] + s["offset"] * math.cos(h), p[2])
        out.append(Slot(str(k), p, (h if s["turn_with"] else 0.0) + s["turn"]))
    return out


# ---------------------------------------------------------------------------
# the places
# ---------------------------------------------------------------------------

def slots(settings: dict, pivot, size) -> list:
    """Every copy's place (the original's own place is not in it)."""
    s = full(settings)
    p = tuple(float(v) for v in pivot)
    if s["layout"] == "LINE":
        return _on_line(s, size)
    n = max(1, int(s["count"]))
    if s["layout"] == "CIRCLE":
        whole = abs(abs(s["sweep"]) - 2.0 * math.pi) < 1e-6
        step = s["sweep"] / (n if whole else max(1, n - 1))
        u = direction("X", s["angle"])
        c = tuple(q + v * s["radius"] for q, v in zip(p, u))
        out = []
        for k in range(1, n):
            a = k * step
            x, y = p[0] - c[0], p[1] - c[1]
            pos = (c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a), p[2])
            out.append(Slot(str(k), pos, a if s["turn_with"] else 0.0))
        return out
    u = direction(s["axis"], s["angle"])
    a = pitch(s["dist"], s["measure"], n, extent(size, u))
    if s["layout"] == "ROW":
        return [Slot(str(k), tuple(q + v * a * k for q, v in zip(p, u))) for k in range(1, n)]
    m = max(1, int(s["count2"]))
    w = side(s["axis"], s["angle"])
    b = pitch(s["dist2"], s["measure"], m, extent(size, w))
    if n * m > 4 * MAX_COPIES:              # (``problem`` refuses it: no million places for a mistyped number)
        m = max(1, 4 * MAX_COPIES // n)
    return [Slot(f"{i},{j}", tuple(q + v * a * i + r * b * j for q, v, r in zip(p, u, w)))
            for j in range(m) for i in range(n) if i or j]


def side(axis: str, angle: float) -> tuple:
    """A grid's second direction: square to the first, level (a grid going up: its rows go along X turned)."""
    return direction("X" if axis == "Z" else "Y" if axis == "X" else "X", angle)


def matrix(slot: Slot, pivot) -> list:
    """The world matrix (4 rows) that brings the original to ``slot``."""
    c, s = math.cos(slot.turn), math.sin(slot.turn)
    x, y, z = (float(v) for v in pivot)
    return [[c, -s, 0.0, slot.pos[0] - (c * x - s * y)],
            [s, c, 0.0, slot.pos[1] - (s * x + c * y)],
            [0.0, 0.0, 1.0, slot.pos[2] - z],
            [0.0, 0.0, 0.0, 1.0]]


def problem(settings: dict, size) -> str:
    """Why this pattern cannot be made, in plain words ('' = it can)."""
    s = full(settings)
    if s["layout"] == "LINE":
        if line_length(s["line"]) < 1e-3:
            return "There is no line yet: draw one, or pick an edge, a road or a curve"
        if s["measure"] != "TOTAL" and abs(pitch(s["dist"], s["measure"], 2, float(size[0]))) < 1e-3:
            return "The distance is 0: the copies would stand in each other"
        n = len(slots(s, (0.0, 0.0, 0.0), size))
        return _too_many(n)
    n = max(1, int(s["count"]))
    if s["layout"] == "CIRCLE":
        if n < 2:
            return "Nothing to make: type how many there should be (2 or more)"
        if s["radius"] < 1e-3:
            return "The radius is 0: the copies would stand in each other"
        if abs(s["sweep"]) < 1e-4:
            return "The part of the circle is 0°: the copies would stand in each other"
        return _too_many(n - 1)
    m = max(1, int(s["count2"])) if s["layout"] == "GRID" else 1
    if n * m < 2:
        return "Nothing to make: type how many there should be (2 or more)"
    u = direction(s["axis"], s["angle"])
    rows = [(n, s["dist"], extent(size, u))]
    if s["layout"] == "GRID":
        rows.append((m, s["dist2"], extent(size, side(s["axis"], s["angle"]))))
    for k, v, ext in rows:
        if k < 2:
            continue
        if s["measure"] == "TOTAL" and abs(v) <= ext + 1e-6:
            return "The total length is not longer than one machine"
        if abs(pitch(v, s["measure"], k, ext)) < 1e-3:
            return "The distance is 0: the copies would stand in each other"
    return _too_many(n * m - 1)


def _too_many(n: int) -> str:
    return f"{n} copies: one pattern holds at most {MAX_COPIES}" if n > MAX_COPIES else ""


def overlap(settings: dict, size) -> float:
    """How far (m) neighbours stand in each other's boxes; 0 = they do not (a circle: neighbours along the chord)."""
    s = full(settings)
    if s["layout"] == "CIRCLE":
        got = slots(s, (0.0, 0.0, 0.0), size)
        if not got:
            return 0.0
        d = got[0].pos
        n = math.sqrt(sum(v * v for v in d))
        if n < 1e-9:
            return 0.0
        return max(0.0, extent(size, tuple(v / n for v in d)) - n)
    if s["layout"] == "LINE":
        if s["measure"] == "GAP":
            return 0.0
        n = max(1, int(s["count"]))
        step = (line_length(s["line"]) / max(1, n - 1) if s["measure"] == "TOTAL" and n > 1
                else abs(s["dist"]) if s["measure"] != "TOTAL" else math.inf)
        return max(0.0, float(size[0]) - step)
    u = direction(s["axis"], s["angle"])
    out = 0.0
    n = max(1, int(s["count"]))
    if n > 1:
        out = extent(size, u) - abs(pitch(s["dist"], s["measure"], n, extent(size, u)))
    if s["layout"] == "GRID" and int(s["count2"]) > 1:
        w = side(s["axis"], s["angle"])
        out = max(out, extent(size, w) - abs(pitch(s["dist2"], s["measure"], int(s["count2"]), extent(size, w))))
    return max(0.0, out) if out > 1e-6 else 0.0


def same_layout(a: dict, b: dict) -> bool:
    return full(a)["layout"] == full(b)["layout"]


def matched(old_keys: list, new_keys: list, same: bool) -> dict:
    """{old key: new key} when a pattern changes: by key while the layout is the same (a copy keeps its place in a grid
    that gets wider), else in order. A copy with no place left is not in it."""
    if same:
        new = set(new_keys)
        return {k: k for k in old_keys if k in new}
    return dict(zip(old_keys, new_keys))


def box_lines(slot: Slot, size) -> list:
    """The 12 edges of the copy's box at ``slot`` as pairs of points (the preview's outline)."""
    c, s = math.cos(slot.turn), math.sin(slot.turn)
    hx, hy, hz = size[0] / 2.0, size[1] / 2.0, float(size[2])

    def pt(x, y, z):
        return (slot.pos[0] + c * x - s * y, slot.pos[1] + s * x + c * y, slot.pos[2] + z)
    low = [pt(-hx, -hy, 0.0), pt(hx, -hy, 0.0), pt(hx, hy, 0.0), pt(-hx, hy, 0.0)]
    top = [(p[0], p[1], p[2] + hz) for p in low]
    out = []
    for k in range(4):
        out += [low[k], low[(k + 1) % 4], top[k], top[(k + 1) % 4], low[k], top[k]]
    return out


def hit(slot: Slot, size, origin, direction_) -> float | None:
    """How far along a ray the copy's box is met (None: missed) – a click in the preview."""
    c, s = math.cos(slot.turn), math.sin(slot.turn)
    o = [origin[k] - slot.pos[k] for k in range(3)]
    d = [float(v) for v in direction_]
    o = [c * o[0] + s * o[1], -s * o[0] + c * o[1], o[2]]
    d = [c * d[0] + s * d[1], -s * d[0] + c * d[1], d[2]]
    lo = (-size[0] / 2.0, -size[1] / 2.0, 0.0)
    hi = (size[0] / 2.0, size[1] / 2.0, float(size[2]))
    near, far = 0.0, math.inf
    for k in range(3):
        if abs(d[k]) < 1e-12:
            if not lo[k] - 1e-9 <= o[k] <= hi[k] + 1e-9:
                return None
            continue
        a, b = (lo[k] - o[k]) / d[k], (hi[k] - o[k]) / d[k]
        near, far = max(near, min(a, b)), min(far, max(a, b))
        if near > far:
            return None
    return near
