"""Floor markings: lines, walkways, hatched zones (task 0624a; designed in prep P0624, ``tasks/0624_prep/DESIGN.md``).

Pure Python, no Blender. A marking is a plain dict in ``Workshop.markings``:

    {"id": "mk1", "kind": "walkway", "points": [[2, 3], [20, 3]], "closed": false,
     "width": 1.2, "line": 0.1, "look": "marking_yellow"}

* ``line``    – one painted line along the points (``line`` wide);
* ``walkway`` – two lines ``width`` apart (the walkway between them; the wear map can take it as a people lane);
* ``zone``    – a closed outline (a box round a machine, a storage place);
* ``hatch``   – a closed area with stripes at 45° (at least ``HATCH`` = 0.2 m wide, as far apart again – narrower ones
  blur into a solid patch far away), the floor shows between; its outline ``line`` wide.

All marking faces lie 2 mm over the floor, surface kind ``marking``, material choice = ``look`` (0621's
``marking_yellow`` / ``marking_white``; their material wears through to the floor). Every marking is in ONE part,
``markings`` (a change of one rebuilds them all: flat faces only, ~1 ms).
"""

from __future__ import annotations

import math

from . import workshop as W

KINDS = ("line", "walkway", "zone", "hatch")
LOOKS = ("marking_yellow", "marking_white")
Z = 0.002                      # over the floor's top
LINE = (0.05, 0.30)            # a line's width: smallest, largest
WIDTH = (0.6, 6.0)             # a walkway's width
HATCH = 0.2                    # a hatch's stripes at least this wide (and as far apart): 0.1 m blurred into a solid
                               # patch 25 m away in a 960 px picture, 0.2 m still read as stripes (task 0624a, R6)
KEYS = ("kind", "points", "closed", "width", "line", "look")
PREFIX = "mk"                  # marking ids: "mk1", "mk2" … (0623's runways are "k1" …)


def new_id(ws) -> str:
    """The next free marking id: "mk1", "mk2" …"""
    have = {d.get("id") for d in ws.markings if isinstance(d, dict)} if isinstance(ws.markings, list) else set()
    n = 1
    while f"{PREFIX}{n}" in have:
        n += 1
    return f"{PREFIX}{n}"


def entry(ws, kid: str):
    """The stored dict of marking ``kid`` (the same object, so an edit changes ``ws``), or None."""
    for d in ws.markings if isinstance(ws.markings, list) else []:
        if isinstance(d, dict) and d.get("id") == kid:
            return d
    return None


def _num(v, dflt, lo, hi):
    return min(max(float(v), lo), hi) if W._is_num(v) else dflt


def _bad_num(v, lo, hi) -> bool:
    return not (W._is_num(v) and lo <= v <= hi)


_WORDS = {"kind": "its kind", "width": "its width", "line": "its line width", "look": "its look",
          "closed": "whether it is closed", "points": "its points"}


class Mark:
    """One marking read from its dict (wrong values become safe ones, ``bad`` names them)."""

    def __init__(self, d: dict):
        self.id = d.get("id", "")
        kind = d.get("kind", "line")
        self.kind = kind if isinstance(kind, str) and kind in KINDS else "line"
        pts = d.get("points", [])
        raw = [(float(p[0]), float(p[1])) for p in pts if isinstance(p, (list, tuple)) and len(p) == 2
               and W._is_num(p[0]) and W._is_num(p[1])] if isinstance(pts, list) else []
        self.points = [p for i, p in enumerate(raw)            # a point on top of the one before (a double click)
                       if i == 0 or math.hypot(p[0] - raw[i - 1][0], p[1] - raw[i - 1][1]) > 1e-3]
        self.closed = bool(d.get("closed", False)) if isinstance(d.get("closed", False), bool) else False
        self.closed = self.closed or self.kind in ("zone", "hatch")
        self.width = _num(d.get("width", 1.2), 1.2, *WIDTH)
        self.line = _num(d.get("line", 0.1), 0.1, *LINE)
        look = d.get("look", "")
        self.look = look if isinstance(look, str) and look in LOOKS else ""
        self.bad = [k for k, wrong in (
            ("kind", self.kind != kind), ("width", "width" in d and _bad_num(d["width"], *WIDTH)),
            ("line", "line" in d and _bad_num(d["line"], *LINE)), ("look", look not in ("", self.look)),
            ("closed", not isinstance(d.get("closed", False), bool)),
            ("points", not isinstance(pts, list) or len(raw) != len(pts))) if wrong]
        if len(self.points) > 2 and self.points[-1] == self.points[0]:
            self.points.pop()                                   # a closed outline clicked back onto its start
        self.ok = isinstance(self.id, str) and len(self.points) >= (3 if self.closed else 2) and \
            (abs(W._area(self.points)) > 1e-4 if self.closed else
             sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(self.points, self.points[1:])) > 1e-3)


def _offset_line(pts: list, off: float, closed: bool) -> list:
    """The polyline moved ``off`` to its left, mitred at the bends (a bend sharper than ~150° is cut square)."""
    n = len(pts)
    out = []
    for i in range(n):
        if not closed and i in (0, n - 1):
            a, b = (pts[0], pts[1]) if i == 0 else (pts[-2], pts[-1])
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dy) or 1.0
            out.append((pts[i][0] - dy / L * off, pts[i][1] + dx / L * off))
            continue
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        d0 = (p1[0] - p0[0], p1[1] - p0[1])
        d1 = (p2[0] - p1[0], p2[1] - p1[1])
        l0, l1 = math.hypot(*d0) or 1.0, math.hypot(*d1) or 1.0
        n0 = (-d0[1] / l0, d0[0] / l0)
        n1 = (-d1[1] / l1, d1[0] / l1)
        mx, my = n0[0] + n1[0], n0[1] + n1[1]
        k = mx * n0[0] + my * n0[1]
        if k < 0.25:                                  # nearly turning back: no mitre
            mx, my, k = n1[0], n1[1], 1.0
        out.append((p1[0] + mx / k * off, p1[1] + my / k * off))
    return out


def _strip(part: W.Part, pts: list, w: float, closed: bool, look: str) -> None:
    """A painted strip ``w`` wide along the polyline: one convex quad per straight piece."""
    left = _offset_line(pts, w / 2, closed)
    right = _offset_line(pts, -w / 2, closed)
    n = len(pts)
    u = 0.0
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        L = math.hypot(pts[j][0] - pts[i][0], pts[j][1] - pts[i][1])
        quad = [right[i], right[j], left[j], left[i]]
        if W._area(quad) < 0:
            quad = quad[::-1]
        for piece in W._convex_pieces(quad) if not W._is_convex(quad) else [quad]:
            part.flat(piece, Z, "marking", look, True, pts[i], ((pts[j][0] - pts[i][0]) / (L or 1.0),
                                                             (pts[j][1] - pts[i][1]) / (L or 1.0)), u)
        u += L


def _hatch(part: W.Part, pts: list, w: float, line: float, look: str) -> None:
    """Stripes at 45° inside a closed area, ``w`` wide and ``w`` apart, and the outline ``line`` wide."""
    poly = pts if W._area(pts) > 0 else pts[::-1]
    nx, ny = math.sqrt(0.5), math.sqrt(0.5)
    ds = [x * nx + y * ny for x, y in poly]
    lo, hi = min(ds), max(ds)
    k = math.floor(lo / (2 * w))
    pieces = W._convex_pieces(poly) if not W._is_convex(poly) else [poly]
    while k * 2 * w < hi:
        c0, c1 = k * 2 * w, k * 2 * w + w
        for piece in pieces:
            band = W._clip(piece, nx, ny, c0, c1)
            if len(band) >= 3 and abs(W._area(band)) > 1e-6:
                part.flat(band, Z, "marking", look, True, (0.0, 0.0), (nx, -ny))
        k += 1
    _strip(part, poly, line, True, look)


def _build(T) -> W.Part:
    part = W.Part("markings", "floor")
    for mk in _read(T.ws):
        look = mk.look or "marking_yellow"
        if mk.kind == "line":
            _strip(part, mk.points, mk.line, mk.closed, look)
        elif mk.kind == "walkway":
            for side in (-1.0, 1.0):
                _strip(part, _offset_line(mk.points, side * (mk.width + mk.line) / 2, mk.closed), mk.line,
                       mk.closed, look)
        elif mk.kind == "zone":
            _strip(part, mk.points, mk.line, True, look)
        else:
            _hatch(part, mk.points, max(mk.line, HATCH), mk.line, look)
    return part


def _read(ws) -> list:
    out = []
    for d in ws.markings if isinstance(ws.markings, list) else []:
        if isinstance(d, dict):
            m = Mark(d)
            if m.ok:
                out.append(m)
    return out


def plan(T, detail: str) -> dict:
    return {"markings": (lambda: _build(T))} if _read(T.ws) else {}


def changes(T, rooms: set, marking=None, **_items) -> set:
    return {"markings"} if marking is not None else set()


def check(ws, T) -> list:
    out = []
    raw = ws.markings if isinstance(ws.markings, list) else []
    if not isinstance(ws.markings, list):
        out.append(W.Problem("number", "The markings cannot be read: they are not a list.", ("marking", "")))
    ids = [d.get("id") for d in raw if isinstance(d, dict) and isinstance(d.get("id"), str)]
    for mid in sorted({i for i in ids if ids.count(i) > 1}):
        out.append(W.Problem("mark_id", f"Two markings are called \"{W._q(mid)}\". Remove one or give it another "
                                        f"name.", ("marking", mid), stops=False))
    for d in raw:
        mid = d.get("id", "") if isinstance(d, dict) and isinstance(d.get("id", ""), str) else ""
        name = f"The marking \"{W._q(mid)}\"" if mid else "A marking without a name"
        if not isinstance(d, dict) or not Mark(d).ok:
            out.append(W.Problem("mark_points", f"{name} has too few points (or no length or area) to be drawn.",
                                 ("marking", mid)))
            continue
        m = Mark(d)
        for k in m.bad:
            out.append(W.Problem("number", f"{name}: {_WORDS[k]} is not what it should be – a safe value is "
                                           f"used.", ("marking", mid)))
        if not any(any(W._point_in(sh.poly, x, y) for sh in T.shapes) for x, y in m.points):
            out.append(W.Problem("mark_floor", f"{name} lies outside the rooms – it is drawn on no floor.",
                                 ("marking", m.id), stops=False))
    return out
