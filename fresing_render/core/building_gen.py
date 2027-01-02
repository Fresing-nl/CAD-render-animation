"""Buildings from a number (task 1018a): kind + style + number -> a ``building.Building``. Pure Python, no Blender. The
hand-over note: ``tasks/1018/BUILDING-API.md``.

    b = make("row", 217, style="nl_thirties", fixed={"storeys": 3})
    b = make("shop", 5, style="it_old_town", outline=[…], fronts=[0, 1], neighbours=[…])      on a given outline
    b = change(b, "main/0/0/2", "D")       a door in the ground floor's third bay, by hand
    b = change(b, "storeys", 4)            made again with four storeys, everything else as it was
    b = again(b)                           the next number, on the same outline, with every change by hand
    said(b)                                what was changed by hand, in words

**The same number gives the same building**, on every PC and in every later version: the numbers come from the workshop
generator's ``Rng`` (whole-number arithmetic), one stream per group of rules, so a wish in one group does not move the
others. ``RULES`` is the version of these rules, kept with the building, as is the version of its style; a better rule is
a new version beside the old one (``_VERSIONS``), and ``tests/data/building_golden.json`` holds the old ones to it.
"""

from __future__ import annotations

import math
from copy import deepcopy
from itertools import product

from . import building as B
from . import building_kinds as K
from . import building_roof as BR
from . import building_shape as S
from . import building_styles as ST
from .building_styles import layout as LAY
from .building import BuildingError, Building, Opening, Part, Roof, Wall
from .workshop_gen import Rng

RULES = 1
NUMBERS = (0, 999999999)
PIER = 0.24                            # m of wall between two openings, at the least
NEAR = 2.0                             # m: no window that looks at a neighbour nearer than this
OUTLINE_MOST = 60                      # corners

# what can be fixed before the number is drawn, and what it may be
WISHES = {
    "storeys": ("a whole number of storeys", 1, B.STOREYS_MOST), "w": ("the width", 2.0, 300.0),
    "d": ("the depth", 2.0, 300.0), "h": ("a storey's height", 2.2, 12.0), "ground_h": ("the ground floor's height", 2.2, 12.0),
    "pitch": ("the roof's slope", 3.0, 80.0), "plinth": ("the floor above the ground", 0.0, 2.0),
    "roof": ("the roof", ST.ROOF_WORDS), "ridge": ("the ridge", ("along", "across")),
    "plan": ("the shape", ("rect", "L", "T", "U", "ring")), "care": ("the care", B.CARE),
    "year": ("the year", 1000, 2100), "attic": ("windows in the gable", (True, False)),
}


def _rng(n, group: str) -> Rng:
    return Rng(n, "building/" + group)


def _pair(v) -> tuple:
    return (v, v) if isinstance(v, (int, float)) else (v[0], v[1])


def _between(r: Rng, v, step: float = 0.05) -> float:
    a, b = _pair(v)
    x = r.u()                                           # drawn always: a fixed range moves nothing behind it
    return round(min(b, a + step * int(x * (int((b - a) / step + 1e-6) + 1))), 3)


def _whole(r: Rng, v) -> int:
    a, b = _pair(v)
    return min(int(b), int(a + r.u() * (b - a + 1)))


def _share(r: Rng, weights: dict):
    return r.weighted(tuple(weights.items()))


# ----------------------------------------------------------------------------------------------------------------------
# what was asked
# ----------------------------------------------------------------------------------------------------------------------

def _wishes(fixed) -> dict:
    out = {}
    if fixed is not None and not isinstance(fixed, dict):
        raise BuildingError(f"What is fixed is {fixed!r} – named wishes are needed ({', '.join(WISHES)}).")
    for k, v in (fixed or {}).items():
        if k == "layout":
            out[k] = deepcopy(v)
            continue
        if k not in WISHES:
            raise BuildingError(f"{k!r} cannot be fixed (there are {', '.join(WISHES)}).")
        what, *allowed = WISHES[k]
        if isinstance(allowed[0], tuple):
            if v not in allowed[0] or isinstance(v, bool) != isinstance(allowed[0][0], bool):
                raise BuildingError(f"{what.capitalize()} is {v!r} – there are {', '.join(map(str, allowed[0]))}.")
        else:
            lo, hi = allowed
            whole = isinstance(lo, int)
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi or (whole and v != int(v)):
                raise BuildingError(f"{what.capitalize()} is {v!r} – it goes from {lo:g} to {hi:g}"
                                    f"{', in whole numbers' if whole else ''}.")
            v = int(v) if whole else round(float(v), 3)
        out[k] = v
    return out


def _number(v) -> int:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or not NUMBERS[0] <= v <= NUMBERS[1] or v != int(v):
        raise BuildingError(f"The number is {v!r} – a whole number from 0 to {NUMBERS[1]} is needed.")
    return int(v)


# ----------------------------------------------------------------------------------------------------------------------
# the parts' outlines
# ----------------------------------------------------------------------------------------------------------------------

def _size_holds(w: float, d: float, s: dict, kind: str, version: tuple, heights: list, left: list) -> tuple:
    """A wished width and depth, made big enough for the kind and its stair, and no bigger than one building may be."""
    wall, was = 2 * s["wall"], (w, d)
    thin, least = K.LEAST[K.like(kind, *version)]
    w, d = max(w, thin), max(d, thin)
    if w * d < least:
        w, d = (w, round(least / w + 0.05, 2)) if w > d else (round(least / d + 0.05, 2), d)
    if len(heights) > 1 and s.get("stair", "home") != "none" and s.get("shape") not in ("round", "octagon"):
        wide, long, straight = K.stair(max(heights[:-1]), s.get("stair") == "common")
        a, c = min(w, d) - wall, max(w, d) - wall
        if not (a >= wide and c >= long or s.get("stair") != "common" and c >= straight):
            a, c = max(a, wide) + wall + 0.01, max(c, long) + wall + 0.01
            w, d = (round(a, 2), round(c, 2)) if w < d else (round(c, 2), round(a, 2))
    if s.get("shape") in ("round", "octagon"):
        w = min(w, 100.0)
    elif w * d > 20000:
        w, d = (w, round(20000 / w, 2)) if d > w else (round(20000 / d, 2), d)
    if (w, d) != was:
        left.append(f"{was[0]:g} × {was[1]:g} m cannot be: it became {w:g} × {d:g} m.")
    return w, d


def _plan(r: Rng, s: dict, fixed: dict, holds, left: list) -> tuple:
    """(outline, yards) of the main part, its front along y = 0."""
    w = _between(r, s["w"])
    d = _between(r, s.get("d", s["w"]))
    shape = _share(r, s["plan"])
    t, a, side = _between(r, s["wing"]), r.u(), r.u() < 0.5
    w, d, shape = fixed.get("w", w), fixed.get("d", d), fixed.get("plan", shape)
    if "w" in fixed or "d" in fixed:
        w, d = holds(w, d)
    if s.get("shape") in ("round", "octagon"):
        if "d" in fixed or "plan" in fixed:
            left.append("A round building has no depth or shape of its own: only its width counts.")
        n = 8 if s["shape"] == "octagon" else s.get("layout", {}).get("sides", 12 if w < 6 else 16)
        c = S.ring(0, 0, w / 2 / math.cos(math.pi / n), n)
        k = min(range(n), key=lambda i: (round((c[i][1] + c[(i + 1) % n][1]) / 2, 6), i))       # the facet at the front
        return [(round(x + w / 2, 3), round(y + w / 2, 3)) for x, y in c[k:] + c[:k]], []
    t = min(t, w * 0.6, d * 0.6)
    long = d + round((0.4 + 0.5 * a) * d, 2)
    if t < 2 * s["wall"] + 1.2:                                 # no wing is that thin
        shape = "rect"
    if shape == "L" and w - t > 1.5:
        o = [(0, 0), (w, 0), (w, d), (t, d), (t, long), (0, long)] if side else \
            [(0, 0), (w, 0), (w, long), (w - t, long), (w - t, d), (0, d)]
    elif shape == "T" and w - t > 3:
        x = round((w - t) / 2, 3)
        o = [(0, 0), (w, 0), (w, d), (x + t, d), (x + t, long), (x, long), (x, d), (0, d)]
    elif shape == "U" and w - 2 * t > 4:
        o = [(0, 0), (w, 0), (w, long), (w - t, long), (w - t, d), (t, d), (t, long), (0, long)]
    elif shape == "ring" and min(w, d) - 2 * t > 5:
        return S.rect(0, 0, w, d), [S.cw(S.rect(t, t, round(w - t, 3), round(d - t, 3)))]
    else:
        o = S.rect(0, 0, w, d)
        if fixed.get("plan", "rect") != "rect":
            left.append(f"There is no room for the shape {fixed['plan']}: {w:g} × {d:g} m stays a plain box.")
    return [(round(x, 3) + 0.0, round(y, 3) + 0.0) for x, y in o], []


def _beside(r: Rng, q: dict, box, main_w: float, side: str) -> list | None:
    """The outline of a part at a side of the main part's box."""
    x0, y0, x1, y1 = box
    wide, deep = x1 - x0, y1 - y0
    along = wide if side in ("front", "back") else deep
    w = round(_between(r, q["wx"], 0.01) * wide, 2) if "wx" in q else _between(r, q.get("w", [3, 5]))
    d = round(_between(r, q["dx"], 0.01) * deep, 2) if "dx" in q else _between(r, q.get("d", [3, 5]))
    gap = _between(r, q.get("gap_to", 0.0))
    at, u = q.get("at", "middle"), r.u()
    size = w if side in ("front", "back") else d
    if gap == 0 and size > along and not (q.get("body") == "posts" or "wx" in q):
        size = along
    t = {"middle": (along - size) / 2, "front": 0.0, "back": along - size,
         "end": 0.0 if u < 0.5 else along - size}.get(at, (along - size) / 2)
    t = round(t, 3)
    if side == "front":
        o = S.rect(x0 + t, y0 - gap - d, x0 + t + size, y0 - gap)
    elif side == "back":
        o = S.rect(x0 + t, y1 + gap, x0 + t + size, y1 + gap + d)
    elif side == "left":
        o = S.rect(x0 - gap - w, y0 + t, x0 - gap, y0 + t + size)
    else:
        o = S.rect(x1 + gap, y0 + t, x1 + gap + w, y0 + t + size)
    return [(round(x, 3) + 0.0, round(y, 3) + 0.0) for x, y in o]


def _on_top(r: Rng, q: dict, p: Part) -> list:
    """The outlines of a part on top of another one: one, or four at the corners."""
    boxes = [S.bbox(p.outline)] if not p.yards else []
    if not boxes or not S.orthogonal(p.outline) or len(p.outline) > 4:
        rs = S.rectangles(p.outline, p.yards) if S.orthogonal(p.outline) and len(p.outline) <= 30 else []
        if rs:
            boxes = [rs[0]]
        else:                                           # any shape: a square that fits round its centre
            c = S.centre(p.outline)
            if not S.inside_shape(c, p.outline, p.yards):
                return []
            k = min(S.to_ring(c, x) for x in B.rings(p)) * 0.7
            boxes = [(c[0] - k, c[1] - k, c[0] + k, c[1] + k)]
    x0, y0, x1, y1 = boxes[0]
    wide, deep = x1 - x0, y1 - y0
    w = _between(r, q["wx"], 0.01) * wide if "wx" in q else _between(r, q.get("w", [2, 3]))
    d = _between(r, q["dx"], 0.01) * deep if "dx" in q else _between(r, q.get("d", [2, 3]))
    w, d = min(w, wide * 0.95), min(d, deep * 0.95)
    if min(w, d) < 0.8:
        return []
    spot, cx = q.get("spot", "middle"), (x0 + x1) / 2
    if spot == "front":
        at = [(cx - w / 2, y0 + min(0.4, (deep - d) / 2))]
    elif spot == "corner":
        at = [(x0, y0) if r.u() < 0.5 else (x1 - w, y0)]
    elif spot == "corners":
        at = [(x0, y0), (x1 - w, y0), (x1 - w, y1 - d), (x0, y1 - d)]
    else:
        at = [(cx - w / 2, (y0 + y1 - d) / 2)]
    if q.get("shape") in ("round", "octagon"):
        n = 16 if q["shape"] == "round" else 8
        k = min(w, d) / 2
        return [[(round(x, 3), round(y, 3)) for x, y in S.ring(a + w / 2, b + d / 2, k, n)] for a, b in at]
    return [[(round(x, 3), round(y, 3)) for x, y in S.rect(a, b, a + w, b + d)] for a, b in at]


def _heights(r: Rng, s: dict, fixed: dict, main: bool) -> tuple:
    """(storeys' heights, plinth, knee)."""
    n = _whole(r, s.get("storeys", 1))
    h = _between(r, s["h"])
    g = _between(r, s.get("ground_h", s["h"]))
    plinth = _between(r, s["plinth"])
    knee = _between(r, s["knee"])
    if main:
        n, plinth = fixed.get("storeys", n), fixed.get("plinth", plinth)
        h = fixed.get("h", h)
        g = fixed.get("ground_h", h if "h" in fixed or "ground_h" not in s else g)
    elif "ground_h" not in s:
        g = h
    heights = [g] + [h] * (n - 1)
    if "layout" in s:
        for i, level in enumerate(s["layout"].get("levels", ())[:n]):
            if not main or "h" not in fixed and (i or "ground_h" not in fixed):
                heights[i] = level.get("h", heights[i])
    return heights, plinth, knee


# ----------------------------------------------------------------------------------------------------------------------
# the fronts
# ----------------------------------------------------------------------------------------------------------------------

def _roles(p: Part, fronts: list, party: set) -> None:
    """A role for every wall by where it looks: the street's walls are given."""
    es = B.wall_edges(p)
    n = len(p.outline)
    fx, fy = S.outward(es[fronts[0]]) if fronts else (0.0, -1.0)
    for i, e in enumerate(es):
        if i >= n:
            role = "yard"
        elif i in party:
            role = "party"
        elif i in fronts:
            role = "front"
        else:
            x, y = S.outward(e)
            role = "back" if x * fx + y * fy < -0.7 else "side"
        p.walls.append(Wall(role))


def _least_w(s: dict, letter: str) -> float:
    o = s["openings"].get(letter)
    if not o:
        return 0.0
    w = o["w"]
    return w["least"] if isinstance(w, dict) else _pair(w)[0]


class _Fronts:
    """Lays the letters of one part's walls."""

    def __init__(self, b: Building, p: Part, s: dict, design: int, main_wall: int, bay: float, ground_bay: float, side_bay: float,
                 blocked: list, pier: float = 0.0):
        self.b, self.p, self.s = b, p, s
        self.design, self.name = design, "fronts " + _family(p.id)
        self.main, self.blocked = main_wall, blocked
        self.edges = B.wall_edges(p)
        self.floors = B.floors(p)
        self.rows: list = []
        self.layout = LAY.of(b, p)
        self.pier = self.layout.get("pier", PIER if p.body != "round" else .02)
        self.divisions = []
        self.reserved = set() if self.layout else None
        n = len(p.heights)
        for i, e in enumerate(self.edges):
            role = p.walls[i].role
            size = S.length(e) - 2 * s["margin"]
            rows = []
            for st in range(n):
                t = ground_bay if st == 0 and role in ("front", "yard") else side_bay if role == "side" else bay
                t = max(t, 1.0 if role == "party" else 1.2)
                k = int(size / t + 0.5) if size >= 1.2 and p.body != "posts" and role != "party" else 0
                if k == 0 and size >= 1.2 and p.body != "posts" and role != "party":
                    k = 1
                while k > 1 and size / k < pier:
                    k -= 1
                rows.append(["W" if role in ("front", "back", "yard") else B.BLANK] * min(k, 200))
            if i == main_wall and "bays" in self.layout and role == "front" and p.body == "walls":
                weights = self.layout["bays"]
                if size * min(weights) / sum(weights) >= self.pier + .2:
                    rows = [["W"] * len(weights) for _ in range(n)]
                    self.divisions = LAY.limits(self.layout, S.length(e), s["margin"], len(weights))
                else:
                    b.left_out.append(f"{p.id}: the front is too narrow for these bays.")
                    del self.layout["bays"]
            self.rows.append(rows)
        self.gables = ["" for _ in self.edges]

    def lay(self, rules: list) -> None:
        for k, q in enumerate(rules):
            on = q.get("on", "front")
            on = on if isinstance(on, list) else [on]
            doors = isinstance(q["put"], str) and any(c in "XG" for c in q["put"]) and q.get("at", "every") != "every"
            for i, w in enumerate(self.p.walls):
                if doors and i != self.main and self._shorter(i):           # not a back door in every facet of a round back
                    continue
                if w.role == "party" or not (w.role in on or ("main" in on and i == self.main)):
                    continue
                # a stream of its own: the end house of a row, with one more free wall, stays like the others
                self.r = _rng(self.design, f"{self.name} {k} {i}")
                self._rule(q, i)

    def _shorter(self, i: int) -> bool:
        """One of more than two walls of its kind, and not the longest of them."""
        same = [k for k, w in enumerate(self.p.walls) if w.role == self.p.walls[i].role]
        return len(same) > 2 and i != max(same, key=lambda k: (round(S.length(self.edges[k]), 2), -k))

    def _spots(self, q: dict, n: int, i: int, st: int) -> list:
        r, at = self.r, q.get("at", "every")
        if isinstance(at, dict):
            at = _share(r, at)
        if at in ("near front", "near back"):
            a, c = self.edges[i]
            u, v = self.edges[self.main]
            first = S.to_edge(a, u, v)[0] <= S.to_edge(c, u, v)[0]
            return [0 if first == (at == "near front") else n - 1]
        if at == "every":
            return list(range(n))
        if at in ("first", "last"):
            return [0 if at == "first" else n - 1]
        if at == "end":
            return [0 if r.u() < 0.5 else n - 1]
        if at == "ends":
            return sorted({0, n - 1})
        if at == "one":
            return [r.below(n)]
        if at in ("odd", "even"):
            return list(range(1 if at == "odd" else 0, n, 2))
        if at in ("door", "beside door"):
            g = self.rows[i][0]
            doors = [(k + 0.5) / len(g) for k, c in enumerate(g) if c == "D"]
            out = []
            for u in doors:
                k = min(n - 1, int(u * n))
                out.append(k if at == "door" else k + 1 if k + 1 < n and (u < 0.5 or k == 0) else max(0, k - 1))
            return sorted(set(out))
        # the middle, or one every ``step`` metres
        long = S.length(self.edges[i])
        k = max(1, int(long / q["step"] + 0.5)) if q.get("step") else 1
        return sorted({min(n - 1, int((m + 0.5) * n / k)) for m in range(k)})

    def _rule(self, q: dict, i: int) -> None:
        r, n = self.r, len(self.p.heights)
        if "storeys" in q and not _pair(q["storeys"])[0] <= n <= _pair(q["storeys"])[1]:
            return
        chance, each = q.get("chance", 1.0), q.get("each", "wall")
        if each == "wall" and r.u() >= chance:
            return
        rows, over = q.get("rows", "all"), q.get("over", "W")
        put = q["put"]
        if isinstance(put, dict) and each == "wall":
            put = _share(r, put)
        if rows == "gable":
            if i in self.p.roof.ends or i in self.p.roof.halves:
                k = 1 if len(self.rows[i][0]) < 4 else 3 if q.get("at") == "every" else 1
                self.gables[i] = (put if isinstance(put, str) else _share(r, put))[0] * k
            return
        which = {"all": range(n), "ground": range(0, 1), "upper": range(1, n), "top": range(n - 1, n)}.get(rows) \
            if isinstance(rows, str) else [rows] if isinstance(rows, int) else range(rows[0], rows[1] + 1)
        spots: dict = {}
        for st in which:
            if not 0 <= st < n:
                continue
            row = self.rows[i][st]
            if len(row) < q.get("min", 1):
                continue
            if len(row) not in spots:                       # the same bays on every storey with as many
                spots[len(row)] = self._spots(q, len(row), i, st)
            for m, k in enumerate(spots[len(row)]):
                if each == "bay" and r.u() >= chance:
                    continue
                if over == "*" or row[k] in over:
                    x = _share(r, put) if isinstance(put, dict) else put
                    row[k] = x[(m if q.get("at") == "every" or "at" not in q else 0) % len(x)] if len(x) > 1 else x

    def width(self, i, k, default):
        return self.divisions[k + 1] - self.divisions[k] if self.divisions and i == self.main else default

    def join(self):
        if self.layout.pop("lobby", False) and self.rows[self.main]:
            # Centre the double entrance on the actual frontage, also on a mapped lot.
            count = len(self.rows[self.main][0])
            if count >= 2:
                first = (count - 2) // 2
                self.layout.setdefault("runs", []).append(dict(kind="entrance", storey=0, first=first, last=first+1))
        for r in self.layout.get("runs", ()):
            if r["kind"] not in LAY.WIDE:
                continue
            st, first, last = r["storey"], r["first"], r["last"]
            i = self.main
            row = self.rows[i][st] if st < len(self.p.heights) else []
            if last >= len(row):
                continue
            edges = LAY.limits(self.layout, S.length(self.edges[i]), self.s["margin"], len(row))
            a, c = edges[first] + self.pier/2, edges[last + 1] - self.pier/2
            ch = LAY.WIDE[r["kind"]]
            o = self.b.openings[ch]
            z = self.floors[st] + o.sill
            if c - a < o.w or o.sill + .8 * o.h > self.p.heights[st] - .2 or any(
                    a < u1 - .02 and c > u0 + .02 and z < high and z + o.h > low for u0, u1, low, high in self.blocked[i]):
                continue
            row[first:last + 1] = ch + "-" * (last - first)
            self.reserved.update((i, st, k) for k in range(first, last + 1))
        if "runs" in self.layout:
            good = []
            for r in self.layout.pop("runs"):
                if r["kind"] not in LAY.WIDE or (self.main, r["storey"], r["first"]) in self.reserved:
                    good.append(r)
                else:
                    self.b.left_out.append(f'{self.p.id}: no room for the {r["kind"]} across those bays.')
            if good:
                self.layout["runs"] = good

    def free(self, i: int, st: int, k: int, n: int, w: float, z0: float, z1: float) -> bool:
        size = S.length(self.edges[i])
        m = self.s["margin"]
        mid = m + (k + 0.5) * (size - 2 * m) / n
        if self.layout:
            if (i, st, k) in self.reserved:
                return False
            if self.divisions and i == self.main:
                mid = (self.divisions[k] + self.divisions[k + 1]) / 2
        for u0, u1, b0, b1 in self.blocked[i]:
            if mid + w / 2 > u0 + 0.02 and mid - w / 2 < u1 - 0.02 and z1 > b0 and z0 < b1 - 1e-6:
                return False
        return True


_FIT = {"D": "XW-", "X": "D-", "G": "D-", "S": "W-", "H": "W-", "B": "W-", "A": "W-", "C": "W-", "O": "W-", "L": "N-", "N": "-",
        "W": "-"}


def _openings(b: Building, s: dict, r: Rng) -> None:
    """The sizes and the drawn words of every letter the style has: one size for the whole building."""
    for ch in sorted(s["openings"]):
        o = s["openings"][ch]
        a, c, d = r.u(), r.u(), r.u()
        words = {}
        for k in sorted(o):
            if k in ST.OPENING_WORDS and ST._is_draw(k, o[k]):
                x = r.u()
                v = o[k]
                if isinstance(v, dict):
                    t = x * sum(v.values())
                    for name, share in v.items():
                        t -= share
                        if t < 0:
                            break
                    words[k] = name
                else:
                    x = v[0] + (v[1] - v[0]) * x
                    words[k] = int(x + 0.5) if isinstance(ST.OPENING_WORDS[k][0], int) else round(x, 2)

        def size(v, u):
            lo, hi = _pair(v)
            return round(lo + (hi - lo) * u, 2)
        share = 0.0
        if isinstance(o["w"], (list, int, float)) and _pair(o["w"])[1] > 1.6 and o.get("shutters", "none") not in ("none", "roller"):
            words["shutters"] = "none"                  # their leaves would be wider than any wall between
        if isinstance(o["w"], dict):
            share, w = o["w"]["share"], o["w"]["least"]
        else:
            w = size(o["w"], a)
        b.openings[ch] = Opening(o["kind"], w, size(o["h"], c), size(o["sill"], d), share, words)


def shop_ends(b):
    """Can the front door and display trade places? Only the explicit
    'end' rule, on a clear two-bay wall with no dependent layout or edits."""
    if (b.kind != "shop" or len(b.parts) != 1 or b.edits or b.things or b.dropped or
            "layout" in b.details or "growth" in b.more or b.made.get("given")):
        return False
    p = b.parts[0]
    if not p.walls or not p.walls[0].rows or p.walls[0].rows[0] not in ("DS", "SD"):
        return False
    rules = K.spec(b.kind, *ST._style_of(b))["rows"]
    return (any(r.get("on") == "main" and r.get("rows") == "ground" and r.get("put") == "D"
                and r.get("at") == "end" and r.get("over") == "S" for r in rules)
            and not any(r.get("at") in ("door", "beside door") for r in rules))


def shape_choices(src, words, keys):
    """Only draws the style actually offers, with the generated choice first."""
    variants = {}
    for key in keys:
        v = src.get(key)
        if isinstance(v, dict) and words.get(key) in v:
            values = [x for x in v if v[x] > 0 and x != words[key]]
        elif isinstance(v, list) and key in ("leaves", "bars", "bars_across"):
            values = [x for x in range(math.ceil(v[0]), math.floor(v[1])+1) if x != words[key]]
        else:
            continue
        if values:
            variants[key] = [words[key], *values]
    return [dict(zip(variants, vs)) for vs in product(*variants.values())] if variants else []


def _fit(b: Building, p: Part, f: _Fronts, s: dict) -> None:
    """What is wider than its bay, stands before a neighbour or higher than its storey gives way."""
    for i, wall in enumerate(p.walls):
        n_wall = S.length(f.edges[i])
        for st, row in enumerate(f.rows[i]):
            n = len(row)
            if not n:
                continue
            k = B.shrink(p, f.floors[st])
            bay = (n_wall * k - 2 * s["margin"]) / n
            gap = f.pier if i == f.main else .02 if p.body == "round" else PIER
            z = f.floors[st]
            for m, ch in enumerate(row):
                if ch == B.BLANK:
                    continue
                for c in (ch, s["openings"].get(ch, {}).get("else", ""), *_FIT.get(ch, "W-")):
                    if c == B.BLANK:
                        break
                    o = b.openings.get(c)
                    if o is None:
                        continue
                    if st and o.kind in ("door", "gate", "shop") and not (
                            i == f.main and o.kind == "door" and LAY.step(f.layout, st, m)):
                        c = "W" if ch != "W" else B.BLANK
                        o = b.openings["W"]
                        if c == B.BLANK:
                            break
                    width = f.width(i, m, bay) if f.divisions else bay
                    w = max(o.w, o.share * width)
                    if w + gap <= width + 1e-9 and o.sill + 0.8 * o.h <= p.heights[st] - 0.2 \
                            and f.free(i, st, m, n, w, z + o.sill, z + o.sill + o.h):
                        break
                else:
                    c = B.BLANK
                row[m] = c


def _fit_heights(b: Building, keep=()) -> None:
    """Every window, door and gate fits under the ceiling of the lowest storey it stands in."""
    room: dict = {}
    for p in b.parts:
        for w in p.walls:
            for st, row in enumerate(w.rows):
                for ch in set(row):
                    if ch in b.openings:
                        room[ch] = min(room.get(ch, 99.0), p.heights[st])
    for ch, h in room.items():
        o = b.openings[ch]
        most = round(h - 0.2 - o.sill, 3)
        if o.h > most:
            o.h = most
    for ch in [c for c in b.openings if c not in room and not any(c in w.gable for p in b.parts for w in p.walls)
               and not any(c == d["letter"] for p in b.parts for d in p.roof.dormers)]:
        if ch not in "WD" and ch not in keep:
            del b.openings[ch]                          # not used: not kept


# ----------------------------------------------------------------------------------------------------------------------
# the roof
# ----------------------------------------------------------------------------------------------------------------------

def _gables(p: Part, ridge: str, fronts: list) -> list:
    """The walls that become gables: the ends of the wings. ``ridge``: along or across the main front."""
    es = [(e, S.direction(e), S.length(e)) for e in S.edges(p.outline)]
    n = len(es)
    if p.yards:
        return []
    if n == 4:
        f = fronts[0] if fronts else 0
        return sorted(((f + 1) % 4, (f + 3) % 4) if ridge == "along" else (f, (f + 2) % 4))
    found = []
    for i in range(n):
        (_a, d0, n0), (_b, d1, n1), (_c, d2, n2) = es[i - 1], es[i], es[(i + 1) % n]
        left = d0[0] * d1[1] - d0[1] * d1[0] > 0.3 and d1[0] * d2[1] - d1[1] * d2[0] > 0.3
        if left and d0[0] * d2[0] + d0[1] * d2[1] < -0.85 and n1 > 1.0:
            found.append((n1 / max(0.1, min(n0, n2)), n1, i))
    out: list = []
    for ratio, _n, i in sorted(found):
        if ratio < 1.6 and (i - 1) % n not in out and (i + 1) % n not in out:
            out.append(i)
    return sorted(out)


def _roof(p: Part, s: dict, r: Rng, fixed: dict, fronts: list, party: set, left: list, name: str) -> list | None:
    """Draws the part's roof; gives back its faces."""
    kind = _share(r, s["roofs"])
    pitch, pitch2 = _between(r, s["pitch"], 0.5), _between(r, s["pitch2"], 0.5)
    ridge, cut = _share(r, s["ridge"]), _between(r, s["cut"])
    over, verge, parapet = _between(r, s["overhang"], 0.01), _between(r, s["verge"], 0.01), _between(r, s["parapet"])
    kind, pitch, ridge = fixed.get("roof", kind), fixed.get("pitch", pitch), fixed.get("ridge", ridge)
    n = sum(len(x) for x in B.rings(p))
    ways = [kind] + [k for k in ("hip", "flat") if k != kind]
    if kind == "flat":
        ways = ["flat"]
    for way in ways:
        q = Roof(way, 0.0 if way == "flat" else pitch)
        if way == "flat":
            q.parapet = parapet
            p.roof = q
            if way != kind:
                left.append(f"{name}: a {kind} roof does not stand on this outline – it is flat.")
            return B.roof_faces(p)
        sides = set(party) if way in ("hip", "halfhip", "mansard", "spire") or ridge == "along" else set()
        ends = _gables(p, ridge, fronts) if way in ("gable", "gambrel", "barrel", "halfhip") else []
        if way == "halfhip":
            q.halves = [i for i in ends if i not in sides]
            q.cut = cut if 0.05 < cut < 0.95 else 0.6
        elif way == "gambrel":
            q.type, q.pitch, q.cut, q.pitch2 = "mansard", max(60.0, pitch), max(0.6, cut), pitch2
        elif way == "mansard":
            q.pitch, q.cut, q.pitch2 = max(64.0, pitch), max(1.5, cut), pitch2
        elif way == "barrel":
            q.pitch = max(50.0, pitch)
        elif way == "mono":
            back = [i for i, w in enumerate(p.walls) if w.role == "back"] or [0]
            q.low = max(back, key=lambda i: (S.length(B.wall_edges(p)[i]), -i))
            q.pitch = min(pitch, 15.0) if "pitch" not in fixed else pitch
            ends = []
        q.ends = sorted(sides | (set(ends) - set(q.halves)))
        q.overhang, q.verge = over, verge
        if len(q.ends) >= n:
            continue
        p.roof = q
        faces = B.roof_faces(p)
        if faces is None:
            continue
        high = BR.height(faces) - B.eaves(p)
        low = math.degrees(math.atan(math.tan(math.radians(q.pitch)) * s["roof_most"] / high * 0.98)) if high > 0 else 0.0
        if high > s["roof_most"] and way in ("gable", "hip", "halfhip", "mono") and "pitch" not in fixed and low >= 12:
            q.pitch = round(low, 1)                                             # a wide building has a flatter roof
            faces = B.roof_faces(p)
            high = BR.height(faces) - B.eaves(p) if faces else 1e9
        if high > s["roof_most"] and way != "spire":
            if way in ("gable", "halfhip", "gambrel", "barrel", "mono"):        # too wide for it
                continue
            q.cap = round(min(s["roof_most"], 5.0), 2)
            faces = B.roof_faces(p)
            if faces is None:
                continue
        if way != kind:
            left.append(f"{name}: a {kind} roof does not stand on this outline – it is a {way} roof.")
        return faces
    return None


def _rise(face, u: float, n: float, a, d) -> float:
    """How high a roof face goes above the eaves over the place ``u`` along its wall."""
    pts = [((x - a[0]) * d[0] + (y - a[1]) * d[1], z) for x, y, z in face.points]
    z0 = min(z for _u, z in pts)
    best = 0.0
    for (u0, y0), (u1, y1) in S.edges(pts):
        if min(u0, u1) - 1e-6 <= u <= max(u0, u1) + 1e-6:
            t = 0.0 if abs(u1 - u0) < 1e-9 else (u - u0) / (u1 - u0)
            best = max(best, y0 + (y1 - y0) * t - z0)
            if abs(u1 - u0) < 1e-9:
                best = max(best, y0 - z0, y1 - z0)
    return best


def gable_holds(b: Building, p: Part, wall: int, faces) -> bool:
    """Everything in a wall's gable lies inside it."""
    face = [f for f in faces or () if f.edge == wall and f.kind == "gable"]
    if not face:
        return False
    a, c = S.edges(B.rings_at(p, B.eaves(p))[0])[wall] if wall < len(p.outline) else B.wall_edges(p)[wall]
    n, d = math.dist(a, c), S.direction((a, c))
    e = B.eaves(p)
    return all(_rise(f, u, n, a, d) >= o.z1 - e + 0.15 for o in B.openings(b, p, wall) if o.storey < 0
               for u in (o.u0 - 0.1, o.u1 + 0.1) for f in face[:1])


def dormer_holds(p: Part, d: dict, faces) -> bool:
    """A dormer stands on a slope that is wide and high enough for it."""
    face = [f for f in faces or () if f.edge == d["wall"] and f.kind == "slope" and f.stage == 0]
    if not face or not 0 <= d["wall"] < len(B.wall_edges(p)):
        return False
    a, c = B.wall_edges(p)[d["wall"]]
    n, v = math.dist(a, c), S.direction((a, c))
    u0, u1 = d["at"] - d["w"] / 2, d["at"] + d["w"] / 2
    return d["w"] >= 0.6 and u0 >= 0.3 and u1 <= n - 0.3 and \
        all(_rise(face[0], u, n, a, v) >= d["h"] + 0.35 for u in (u0 - 0.1, d["at"], u1 + 0.1))


def _dormers(b: Building, p: Part, s: dict, r: Rng, main: int, faces) -> None:
    q = s["dormers"]
    yes, n = r.u() < q["chance"], _whole(r, q["count"])
    w, h, back = _between(r, q["w"]), _between(r, q["h"]), r.u() < 0.35
    if "bay" in q or "face" in q:
        if not yes or not n or q["letter"] not in b.openings:
            return
        i = main if q.get("face", "front") == "front" else max(
            (j for j, wall in enumerate(p.walls) if wall.role == "back"),
            key=lambda j: S.length(B.wall_edges(p)[j]), default=None)
        if i is not None and p.walls[i].rows:
            wall = p.walls[i]
            count = len(wall.rows[-1])
            if count:
                edges = LAY.limits(LAY.of(b, p) if i == main else {}, S.length(B.wall_edges(p)[i]), wall.margin, count)
                for k in ([q["bay"]] if "bay" in q else range(min(n, count))):
                    if k < count:
                        d = dict(wall=i, at=round((edges[k] + edges[k + 1]) / 2, 3), w=w, h=h, form=q["form"], letter=q["letter"])
                        if dormer_holds(p, d, faces) and all(abs(x["at"] - d["at"]) > w + .1 for x in p.roof.dormers):
                            p.roof.dormers.append(d)
        if not p.roof.dormers:
            b.left_out.append(f"{p.id}: no room for the dormer on the chosen bay and slope.")
        return
    if not yes or p.roof.type in ("flat", "spire", "barrel", "mono") or q["letter"] not in b.openings:
        return
    walls = [main] + [i for i, x in enumerate(p.walls) if x.role in ("back",) and back]
    for i in walls:
        long = S.length(B.wall_edges(p)[i])
        many = min(n, int(long / (w + 0.8)))
        for k in range(many):
            d = {"wall": i, "at": round((k + 0.5) * long / many, 3), "w": w, "h": h, "form": q["form"], "letter": q["letter"]}
            if dormer_holds(p, d, faces):
                p.roof.dormers.append(d)


def dormer_space(p, dormer):
    """Plan of the cheeks, including the cap where it runs back into the slope."""
    a, b = B.wall_edges(p)[dormer["wall"]]
    dx, dy = S.direction((a, b))
    centre, half = dormer["at"], dormer["w"] / 2 + .12
    run = (dormer["h"] + .95) / max(.05, math.tan(math.radians(p.roof.pitch)))
    return [(a[0]+u*dx-v*dy, a[1]+u*dy+v*dx)
            for u, v in ((centre-half, 0), (centre+half, 0), (centre+half, run), (centre-half, run))]


def _chimneys(p: Part, s: dict, r: Rng, party: set, faces, over: list) -> None:
    q = s["chimneys"]
    yes, n = r.u() < q["chance"], _whole(r, q["count"])
    a, c = _between(r, q.get("w", q["size"])), _between(r, q.get("d", q["size"]))
    above, u = _between(r, q["above"]), r.u()
    if q["at"] == "shared" or not yes or p.roof.type in ("spire",) or p.body != "walls":
        return
    over = over + [dormer_space(p, d) for d in p.roof.dormers]
    top = B.eaves(p) + (BR.height(faces) - B.eaves(p) if p.roof.type != "flat" else 0.0)
    ridge = [(x, y) for f in faces for x, y, z in f.points if z > top - 0.02] if p.roof.type != "flat" else []
    if ridge:
        lo, hi = min(ridge), max(ridge)
        shared = [B.wall_edges(p)[i] for i in party]
        if q["at"] == "party" and shared:                       # at the end of the ridge where the neighbour is
            a_, b_ = (min(S.to_edge(e, *w)[0] for w in shared) for e in (lo, hi))
            if abs(a_ - b_) > 0.5:
                u = 0.0 if a_ < b_ else 0.9
    else:
        x0, y0, x1, y1 = S.bbox(p.outline)
        lo, hi = (x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2)
    long = math.dist(lo, hi)
    where = q["at"]
    for k in range(n):
        if where in ("party", "gable") and long > 2:
            t = a / 2 + 0.02 if (u < 0.5) == (k % 2 == 0) else long - a / 2 - 0.02
        else:
            t = long * (0.25 + 0.5 * (k + u) / n)
        x, y = (lo[0] + (hi[0] - lo[0]) * t / long, lo[1] + (hi[1] - lo[1]) * t / long) if long > 0.1 else lo
        if abs(hi[1] - lo[1]) > abs(hi[0] - lo[0]):
            a, c = c, a
        if all(S.inside_shape((x + i * a / 2 * 0.98, y + j * c / 2 * 0.98), p.outline, p.yards)
               for i in (-1, 1) for j in (-1, 1)) and all(math.dist((x, y), g[:2]) > 1.2 for g in p.roof.chimneys) \
                and not any(S.overlap(S.rect(x - a / 2 - 0.3, y - c / 2 - 0.3, x + a / 2 + 0.3, y + c / 2 + 0.3), o) for o in over):
            p.roof.chimneys.append([round(x, 3), round(y, 3), a, c, above])


# ----------------------------------------------------------------------------------------------------------------------
# neighbours
# ----------------------------------------------------------------------------------------------------------------------

def shared_stack(b):
    """One owner for a pair. Rebuild only on the actual overlap of the two walls."""
    p = b.parts[0]
    b.made["pair"] = True
    q = K.spec(b.kind, *ST._style_of(b))["chimneys"]
    rng = _rng(b.made.get("design", b.made["number"]), "chimneys main")
    if rng.u() >= q["chance"] or not _whole(rng, q["count"]) or p.body != "walls":
        return
    w = _between(rng, q.get("w", q["size"]))
    d = _between(rng, q.get("d", q["size"]))
    above = _between(rng, q["above"])
    edges = B.wall_edges(p)
    for i, lo, hi, _, away in b.made.get("near", ()):
        if i >= len(edges) or away > .01 or p.walls[i].role != "party" or hi-lo < d + .2:
            continue
        (x, y), (nx, _) = edges[i][0], S.outward(edges[i])
        if nx > .99999:
            mid = y + (lo+hi)/2
            space = S.rect(x-w/2-.3, mid-d/2-.3, x+w/2+.3, mid+d/2+.3)
            if any(S.overlap(space, dormer_space(p, dormer)) for dormer in p.roof.dormers):
                continue
            b.made["shared_stack"] = True
            p.roof.chimneys.append([x, round(y + (lo+hi)/2, 3), w, d, above])
            return


def _neighbours(v) -> list:
    """[(outline, height)] of what was given as neighbours; height 0 = not known."""
    out = []
    try:
        for q in v or ():
            h = 0.0
            if len(q) == 2 and isinstance(q[1], (int, float)):
                q, h = q[0], float(q[1])
            q = [(float(x), float(y)) for x, y in q]
            if not all(math.isfinite(n) for n in (h, *(n for c in q for n in c))):
                raise ValueError
            if len(q) >= 3:
                out.append((q, h))
    except (TypeError, ValueError, KeyError, IndexError, OverflowError):
        raise BuildingError("The neighbours are no list of outlines, each alone or with its height.") from None
    return out


def _spans(e, p) -> list:
    """Where a neighbour stands at a wall: [[u0, u1, metres away]], exactly."""
    n = S.length(e)
    (ax, ay), (dx, dy), (nx, ny) = e[0], S.direction(e), S.outward(e)
    at = [((x - ax) * dx + (y - ay) * dy, (x - ax) * nx + (y - ay) * ny) for x, y in p]
    if max(v for _u, v in at) <= 0.02 or min(v for _u, v in at) > NEAR or max(u for u, _v in at) <= 0 or min(u for u, _v in at) >= n:
        return []
    cuts = {0.0, n}
    for (u0, v0), (u1, v1) in S.edges(at):
        cuts |= {u0, u1}
        for w in (0.02, NEAR):
            if (v0 - w) * (v1 - w) < 0:
                cuts.add(u0 + (u1 - u0) * (w - v0) / (v1 - v0))
    cuts = sorted(u for u in cuts if 0 <= u <= n)

    def away(u):
        over = sorted(v0 + (v1 - v0) * (u - u0) / (u1 - u0) for (u0, v0), (u1, v1) in S.edges(at) if (u0 > u) != (u1 > u))
        over = [v for v in over if v > 0.02]
        return 0.0 if len(over) % 2 else over[0] if over else 1e9
    out: list = []
    for a, c in zip(cuts, cuts[1:]):
        if c - a < 0.005:
            continue
        k = max(1, min(20, math.ceil(abs(away(a + (c - a) * 0.01) - away(c - (c - a) * 0.01)) / 0.3)))      # it stands askew
        for m in range(k):
            u0, u1 = a + (c - a) * m / k, a + (c - a) * (m + 1) / k
            w = away((u0 + u1) / 2)
            if w > NEAR:
                continue
            if out and u0 - out[-1][1] < 0.006 and abs(out[-1][2] - w) < 0.3:
                out[-1][1], out[-1][2] = u1, min(w, out[-1][2])
            else:
                out.append([u0, u1, w])
    return out


def near(outline, yards, neighbours) -> list:
    """What stands at the walls of an outline: [[wall, u0, u1, height, metres away]] – ``neighbours`` are outlines in the
    same frame, or (outline, height). Under 0.3 m away the wall is shared; up to 2 m no window looks at it."""
    out = []
    es = [e for r in [outline, *yards] for e in S.edges(r)]
    x0, y0, x1, y1 = S.bbox(outline)
    boxes = [(S.clean(S.ccw(p)), h, S.bbox(p)) for p, h in _neighbours(neighbours)]
    boxes = [(p, h) for p, h, c in boxes if c[0] < x1 + NEAR and c[2] > x0 - NEAR and c[1] < y1 + NEAR and c[3] > y0 - NEAR]
    for i, e in enumerate(es):
        n = S.length(e)
        if n < 0.3:
            continue
        for p, h in boxes:
            out += [[i, max(0.0, math.floor(a * 100) / 100), round(min(n, math.ceil(c * 100) / 100), 2), round(h, 2), round(w, 2)]
                    for a, c, w in _spans(e, p)]
    return out


def _stands(outline, yards, walls_near) -> list:
    """The other way: what is known of the neighbours, as outlines 3 m deep: [(outline, height)]."""
    es = [e for r in [outline, *yards] for e in S.edges(r)]
    out = []
    for w, u0, u1, h, away in walls_near:
        (ax, ay), (dx, dy), (nx, ny) = es[w][0], S.direction(es[w]), S.outward(es[w])
        out.append(([(ax + dx * u + nx * v, ay + dy * u + ny * v) for u, v in ((u0, away), (u0, away + 3), (u1, away + 3), (u1, away))], h))
    return out


def _on_it(outline, neighbours) -> bool:
    return any(S.overlap(outline, S.ccw(q), 0.2) for q, _h in neighbours)


# ----------------------------------------------------------------------------------------------------------------------
# the rules, version 1
# ----------------------------------------------------------------------------------------------------------------------

def _colours(b: Building, s: dict, r: Rng, own: Rng, avoid) -> None:
    sets = s["colours"]
    plain = ST.get(ST.BASE)["colours"][0]
    for _try in range(6):
        c = r.weighted(tuple((x, x["share"]) for x in sets))
        looks = {}
        for slot in B.SLOTS:
            v = c.get(slot, plain.get(slot))
            q = own if slot in s.get("own", ()) else r
            x = q.u()
            if isinstance(v, dict):
                t = x * sum(v.values())
                for name, share in v.items():
                    t -= share
                    if t < 0:
                        break
                v = name
            if v:
                looks[slot] = v
        if looks["wall"] not in avoid:
            break
    b.looks = looks


def _details(b: Building, s: dict, r: Rng) -> None:
    for k in sorted(s["details"]):
        v = s["details"][k]
        if ST._is_draw(k, v):
            x = r.u()
            if isinstance(v, dict):
                t = x * sum(v.values())
                for name, share in v.items():
                    t -= share
                    if t < 0:
                        break
                b.details[k] = name
            else:
                b.details[k] = round(v[0] + (v[1] - v[0]) * x, 2)


def _care(r: Rng, year: int) -> str:
    age = 2026 - year
    x = r.u()
    if age < 8:
        return "new" if x < 0.85 else "lived in"
    if age < 40:
        return "lived in" if x < 0.85 else "old"
    return "lived in" if x < 0.42 else "old" if x < 0.70 else "renovated" if x < 0.94 else "run down"


def _split(r: Rng, s: dict, p: Part, n_front: int) -> Part | None:
    """An L or a T of two rectangles, now and then: the smaller one becomes a wing of its own, a storey lower."""
    if len(p.outline) not in (6, 8) or p.yards or not S.orthogonal(p.outline) or len(p.heights) < 2 or r.u() > 0.35:
        return None
    rs = S.rectangles(p.outline)
    if len(rs) != 2 or min(rs[1][2] - rs[1][0], rs[1][3] - rs[1][1]) < 3.0:
        return None
    front = S.edges(p.outline)[n_front]
    big = [S.rect(*q) for q in rs]
    if any(S.to_ring(c, big[0]) > 1e-3 for c in front):               # the main front stays whole on the main part
        return None
    p.outline = [(round(x, 3), round(y, 3)) for x, y in big[0]]
    return Part("wing", [(round(x, 3), round(y, 3)) for x, y in big[1]], heights=p.heights[:-1], base=p.base)


def _make_1(kind: str, style: str, version: int, n: int, design: int, fixed: dict, outline, yards, fronts, walls_near,
            avoid, ground=None) -> Building:
    s = K.spec(kind, style, version)
    if "layout" in fixed:
        s = {**s, "layout": fixed["layout"]}
    given = outline is not None
    b = Building(kind, style, wall=s["wall"])
    left = b.left_out

    # ---- the year and the care
    ry = _rng(design, "year")
    lo, hi = ST.get(style, version)["years"]
    year = lo + int(ry.u() * (hi - lo + 1))
    b.year = fixed.get("year", year)
    care = _care(_rng(n, "care"), b.year)
    b.care = fixed.get("care", care)

    # ---- the main part
    rs = _rng(design, "size")
    rh = _rng(design, "storeys")
    heights, plinth, knee = _heights(rh, s, fixed, True)
    if sum(heights) > 380:                                      # 40 storeys of 12 m
        heights = [round(h * 380 / sum(heights), 2) for h in heights]
        left.append(f"No building is that high: its storeys became {heights[-1]:g} m.")
    usual = _pair(s.get("storeys", 1))[1]
    if len(heights) > 2 * usual + 2 and s.get("stair") == "none":
        left.append(f"{_a(kind).capitalize()} has {usual} storey{'s' if usual > 1 else ''} at the most as a rule: {len(heights)} make it "
                    f"{sum(heights):.0f} m high.")
    if ground:
        outline, yards = ground["outline"], ground["yards"]
        fronts = list(range(len(outline))) if s["fronts"] == "all" else [0]
    elif given:
        fronts = list(fronts) if fronts else [max(range(len(outline)), key=lambda i: (round(S.length(S.edges(outline)[i]), 3), -i))]
    else:
        outline, yards = _plan(rs, s, fixed, lambda w, d: _size_holds(w, d, s, kind, (style, version), heights, left), left)
        fronts = list(fronts) if fronts else list(range(len(outline))) if s["fronts"] == "all" else [0]
    main = Part("main", outline, yards, heights, plinth, knee, body=s.get("body", "walls") if not given or
                s.get("body") != "round" or s.get("layout", {}).get("inscribe") else "walls")
    if "taper" in s:
        main.taper = _between(_rng(design, "taper"), s["taper"], 0.01)
    b.parts = [main]
    front_edge = S.edges(outline)[fronts[0]]
    party = {i for i in range(len(outline))
             if sum(u1 - u0 for w, u0, u1, _h, away in walls_near if w == i and away < 0.3)
             > 0.5 * S.length(S.edges(outline)[i])}
    party -= set(fronts)
    specs = {"main": s}
    all_edges = S.edges(outline)
    if walls_near and max(x[0] for x in walls_near) >= len(all_edges) + sum(map(len, yards)):
        raise BuildingError("The neighbours belong to an outline with more walls.")
    beside_it = _stands(outline, yards, walls_near)

    # ---- a lower wing
    if kind in ("detached", "farm", "office", "school", "flats") and not party:
        wing = _split(_rng(design, "wing"), s, main, fronts[0])
        if wing:
            b.parts.append(wing)
            specs["wing"] = {**s, "parts": [], "dormers": {**s["dormers"], "chance": 0.0}, "chimneys": {**s["chimneys"], "chance": 0.0}}

    # ---- what stands beside it
    main_box = S.bbox(outline)
    later = []
    for q in s["parts"]:
        rp = _rng(design, "part " + q["id"])
        yes = rp.u() < q.get("chance", 1.0)
        if given:
            q = {**q, **q["given"]} if "given" in q else q if q.get("side") == "top" else None
        if not yes or q is None:
            continue
        if q.get("like") == "main":
            t = {**s, **{k: v for k, v in q.items() if k != "like"}, "parts": []}
        else:
            t = ST.merge({**K.BASE, "openings": s["openings"], "details": s["details"], "bay": s["bay"], "h": s["h"],
                          "pitch": s["pitch"], "overhang": s["overhang"], "verge": s["verge"], "margin": s["margin"], "light": s["light"],
                          "dormers": K.BASE["dormers"], "chimneys": K.BASE["chimneys"], "wall": s["wall"]},
                         {k: v for k, v in q.items() if k not in ("side", "given")})
        if q.get("side") == "top":
            later.append((q, t, rp))
            continue
        for side in (("left", "right") if q["side"] == "both" else (q["side"],)):
            if side == "right" and q["side"] == "both":         # the same again, on the other side
                rp = _rng(design, "part " + q["id"])
                rp.u()
            if q.get("like") == "main":
                many = _whole(rp, q.get("count", 1))
                size = main_box[2] - main_box[0]
                x = main_box[0]
                for k in range(many):
                    x += size + _between(rp, q.get("gap_to", 0.5))
                    x = round(x, 3)
                    pid = q["id"] if k == 0 else f"{q['id']}{k + 1}"
                    width = _between(rp, q["w"]) if "w" in q and main.body == "round" else size
                    scale = width / (main_box[2] - main_box[0])
                    cy = (main_box[1] + main_box[3]) / 2
                    ring = [(round((a - main_box[0])*scale + x, 3), round(cy + (c-cy)*scale, 3)) for a, c in outline]
                    b.parts.append(Part(pid, ring, [], list(heights), plinth, body=main.body, taper=main.taper))
                    size = width
                    specs[pid] = t
                continue
            if side in ("front", "back", "left", "right"):
                # it stands against the wall there, not at the box's edge: an L or a T has no wall along all of it
                box = main_box
                if len(outline) != 4 and q.get("body") != "posts":
                    es = [e for e in S.edges(outline) if S.outward(e)[{"front": 1, "back": 1, "left": 0, "right": 0}[side]]
                          * {"front": -1, "back": 1, "left": -1, "right": 1}[side] > 0.99]
                    at = {"front": lambda e: -e[0][1], "back": lambda e: e[0][1], "left": lambda e: -e[0][0],
                          "right": lambda e: e[0][0]}[side]
                    es = [e for e in es if at(e) > max(map(at, es)) - 0.01]
                    e = max(es, key=S.length)
                    box = S.bbox(e) if side in ("front", "back") else S.bbox(e)
                    box = (box[0], main_box[1], box[2], main_box[3]) if side in ("front", "back") \
                        else (main_box[0], box[1], main_box[2], box[3])
                o = _beside(rp, q, box, main_box[2] - main_box[0], side)
            pid = q["id"] + ("" if q["side"] != "both" else f"_{side}")
            hs, _p, kn = _heights(rp, t, {}, False)
            if "levels" not in q.get("layout", {}) and q["side"] != "top" and "h" not in q and "ground_h" not in q and len(hs) <= len(heights):
                hs = heights[:len(hs)]                          # its floors lie level with the main part's
            if "more" in q:
                hs = heights + [heights[-1] if len(heights) > 1 else t_low(heights)] * _whole(rp, q["more"])
                hs = hs[:B.STOREYS_MOST]
            if q.get("body", "walls") == "walls" and S.narrowest(o) < 2 * b.wall + 1.05:
                left.append(f"There is no room for the {q['id']}.")
                continue
            if any(S.overlap(o, x.outline) for x in b.parts) or any(S.overlap(o, x) for x, _h in beside_it) or ground and \
                    any(not (ground["box"][0] - 0.01 <= x <= ground["box"][2] + 0.01 and ground["box"][1] - 0.01 <= y <= ground["box"][3] + 0.01)
                        for x, y in o):
                left.append(f"There is no room for the {q['id']}.")
                continue
            base = _p if "plinth" in q else 0.0 if q.get("body") == "posts" else plinth
            b.parts.append(Part(pid, o, [], hs, base, kn, body=q.get("body", "walls")))
            specs[pid] = t

    # ---- roles and roofs: from the ground up
    rr = _rng(design, "roof")
    faces = {}
    for p in b.parts:
        t = specs[p.id]
        if p is main and len(main.outline) == len(all_edges):
            p_front, p_party = fronts, party
        else:
            look = S.outward(front_edge)
            p_front = [i for i, e in enumerate(S.edges(p.outline)) if sum(a * c for a, c in zip(S.outward(e), look)) > 0.9]
            if p.body == "round":
                p_front = p_front[:1] or [0]
            p_party = set()
        _roles(p, p_front, p_party)
        main_wall = p_front[0] if p_front else 0
        q = rr if p is main else _rng(design, "roof " + _family(p.id))
        faces[p.id] = _roof(p, t, q, fixed if p is main else {}, [main_wall], p_party, left, p.id.replace("_", " ").capitalize())
        if faces[p.id] is None:
            raise BuildingError("No roof can be made over this outline.")
        t = dict(t)
        t["main_wall"] = main_wall
        specs[p.id] = t
    for q, t, rp in later:
        if "only" in q and q["only"] != main.roof.type:             # no lift house on a tiled roof
            continue
        for k, o in enumerate(_on_top(rp, q, main)):
            pid = q["id"] if k == 0 else f"{q['id']}{k + 1}"
            hs, _p, kn = _heights(rp, t, {}, False)
            deep = 0.0
            if main.roof.type != "flat":                    # it starts at the eaves and has to come out of the roof
                c = S.centre(o)
                deep = max((BR.height_at(faces["main"], *x) or 0.0)
                           for x in [c, *((a[0] + (e[0] - a[0]) * k / 8, a[1] + (e[1] - a[1]) * k / 8) for a, e in S.edges(o) for k in range(8))]) - B.eaves(main)
                if deep > 0.3:                              # a blind storey up to where it is clear of the roof
                    hs = [round(max(2.0, deep + 0.1), 3), *hs]
            p = Part(pid, o, [], hs, round(B.eaves(main), 3), kn, on="main", body=q.get("body", "walls"))
            if any(x.on and S.overlap(o, x.outline) for x in b.parts):
                continue
            b.parts.append(p)
            _roles(p, [0], set())
            faces[pid] = _roof(p, t, rp, {}, [0], set(), left, pid.capitalize())
            specs[pid] = {**t, "main_wall": 0}

    # ---- the fronts
    ro = _rng(design, "openings")
    _openings(b, s, ro)
    rf = _rng(design, "fronts")
    bay, side_bay = _between(rf, s["bay"]), _between(rf, s.get("side_bay", s["bay"]))
    ground_bay = _between(rf, s.get("ground_bay", [bay, bay]))
    o = b.openings["W"]
    leaves = ST.piece(b, "W").get("shutters", "none") in ("louvred", "panel", "board")
    pier = o.w * 2 + 0.1 if leaves else o.w + PIER                  # open shutters lie on the wall beside
    laid = []
    for p in b.parts:
        t = specs[p.id]
        blocked = [[] for _ in p.walls]
        meets = []                                              # (wall, m away) of neighbours that go on above the eaves
        for i in range(len(p.walls)):
            for u0, u1, z0, z1 in B.covers(b, p, i):
                blocked[i].append((u0, u1, z0, z1))
                if u1 - u0 > 0.95 * S.length(B.wall_edges(p)[i]) and z0 <= 0 and z1 >= B.eaves(p) - 0.05:
                    p.walls[i].role = "joint"
        if p is main or p.id == "wing":
            for w, u0, u1, h, away in walls_near:
                higher = h <= 0 or h > B.eaves(p) - 0.3
                if p is main and len(main.outline) == len(all_edges):
                    blocked[w].append((u0, u1, -1.0, h if h > 0 else 1e9))
                    if higher:
                        meets.append((w, away))
                else:                                       # the wall was cut up: by where it lies
                    of = (all_edges + [e for y in yards for e in S.edges(y)])[w]
                    (ax, ay), d = of[0], S.direction(of)
                    for i, (c, e) in enumerate(B.wall_edges(p)):
                        if S.direction((c, e))[0] * d[0] + S.direction((c, e))[1] * d[1] > 0.99 and \
                                abs((c[0] - ax) * d[1] - (c[1] - ay) * d[0]) < 0.02:
                            t0 = (c[0] - ax) * d[0] + (c[1] - ay) * d[1]
                            blocked[i].append((u0 - t0, u1 - t0, -1.0, h if h > 0 else 1e9))
                            if higher and u1 > t0 and u0 < t0 + S.length((c, e)):
                                meets.append((i, away))
        elif beside_it:                                         # a tower at the edge, a garage: by what stands around it
            for i, u0, u1, h, away in near(p.outline, p.yards, beside_it):
                blocked[i].append((u0, u1, -1.0, h if h > 0 else 1e9))
                if h <= 0 or h > B.eaves(p) - 0.3:
                    meets.append((i, away))
        for i, away in meets:                                   # no eaves in the neighbour's wall
            if p.roof.type != "flat" and p.walls[i].role != "party":
                if i in p.roof.ends:
                    p.roof.verge = round(min(p.roof.verge, max(0.0, away - 0.01)), 2)
                else:
                    p.roof.overhang = round(min(p.roof.overhang, max(0.0, away - 0.01)), 2)
        own = _between(rf, t["bay"]) if p is not main else bay
        if t.get("layout"):
            data = deepcopy(t["layout"])
            if "axes" in data and not LAY.grid(p, data["axes"]):
                left.append(f"{p.id}: the post axes do not fit under this roof.")
                del data["axes"]
            if p.body != "walls":
                for word in ("bays", "pier", "runs", "steps", "thresholds", "corners", "verges"):
                    if word in data:
                        left.append(f"{p.id}: {word} needs a straight wall.")
                        del data[word]
            if p.body != "round":
                for word in ("angles", "profile", "sealed", "inscribe"):
                    if word in data:
                        left.append(f"{p.id}: {word} needs a round wall.")
                        del data[word]
            b.details.setdefault("layout", {})[p.id] = data
            b.details.setdefault("layout_front", {})[p.id] = t["main_wall"]
        f = _Fronts(b, p, t, design, t["main_wall"], own, ground_bay if p is main else own,
                    side_bay if p is main else own, blocked, 0.0 if p.body == "round" else pier)
        if _deep(p, t) or p.id == "wing" and any(w.role == "joint" for w in p.walls):    # front and back alone light too little
            t = {**t, "rows": [*t["rows"], {"on": "side", "put": "W", "over": "-", "at": "every"}]}
        f.lay(t["rows"])
        _fit(b, p, f, t)
        if f.layout:
            if p.body == "round" and f.layout.get("sealed"):
                for rows in f.rows:
                    rows[:] = [[] for _ in rows]
            if p.body == "round" and "angles" in f.layout:
                for r in f.layout["angles"]:
                    if r["storey"] < len(p.heights):
                        for rows in f.rows:
                            rows[r["storey"]] = []
            f.near = walls_near if p is main else []
            f.join()
            LAY.fit_steps(f)
        laid.append((p, f, t))
    _front_door(b, laid, s)
    _light(b, laid, left)
    _ways_in(b, laid, fronts, left)
    for p, f, t in laid:
        for i, w in enumerate(p.walls):
            rows = ["".join(x) for x in f.rows[i]]
            w.rows = rows if any(set(x) - {B.BLANK} for x in rows) else []
            w.gable = f.gables[i] if fixed.get("attic", True) else ""
            if w.gable and p.on == "" and p.id != "main" and any(S.to_ring(S.centre(list(B.wall_edges(p)[i])), x.outline) < 0.1
                                                                  for x in b.parts if x is not p and not x.on):
                w.gable = ""
            w.margin = t["margin"]
            if w.gable and any(o.storey < 0 and o.u1 > u0 and o.u0 < u1 and o.z0 < z1 for o in B.openings(b, p, i)
                               for u0, u1, _z0, z1 in [*B.covers(b, p, i), *f.blocked[i]]):
                w.gable = ""                                    # a tower or a neighbour stands in front of it
    chosen = {t["dormers"]["letter"] for p, f, t in laid if "face" in t["dormers"] or "bay" in t["dormers"]}
    for _, f, _ in laid:
        if f.layout:
            chosen.update(r["put"] for r in f.layout.get("angles", ()))
    _fit_heights(b, chosen)
    for p, f, t in laid:
        for i, w in enumerate(p.walls):
            if w.gable and not gable_holds(b, p, i, faces[p.id]):
                w.gable = "W" if w.gable != "W" else ""
                if w.gable and not gable_holds(b, p, i, faces[p.id]):
                    w.gable = ""
        rx = _rng(design, "roof things " + p.id)
        _dormers(b, p, t, rx, t["main_wall"], faces[p.id])
        _chimneys(p, t, _rng(design, "chimneys " + p.id), party, faces[p.id], [x.outline for x in b.parts if x.on == p.id])
    if any(d["letter"] not in b.openings for p in b.parts for d in p.roof.dormers):
        for p in b.parts:
            p.roof.dormers = [d for d in p.roof.dormers if d["letter"] in b.openings]

    if "layout" in b.details:
        for p, f, t in laid:
            LAY.finish(b, p, f, left)

    # ---- the looks
    _colours(b, s, _rng(design, "looks"), _rng(n, "own looks"), avoid)
    _details(b, s, _rng(design, "details"))
    for p in b.parts:
        for slot, v in sorted(specs.get(p.id, s).get("looks", {}).items()):
            x = _rng(design, f"looks {_family(p.id)} {slot}")
            p.looks[slot] = _share(x, v) if isinstance(v, dict) else v
    rg = _rng(design, "plot")
    b.plot = {"front": _between(rg, s["setback"], 0.25), "fence": _share(rg, s["fence"])}
    if b.plot["front"] < 0.5 or s.get("layout", {}).get("apron"):
        b.plot["fence"] = "none"

    # ---- the frame: its nearest left corner is the origin (a drawn one; a given outline stays where it is)
    b.__dict__["whole"] = (outline, yards)
    if not given and not ground:
        x0 = min(q[0] for p in b.parts for q in p.outline)
        y0 = min(q[1] for p in b.parts if p.body != "posts" or kind == "petrol" or p is main for q in p.outline)
        if x0 or y0:
            for p in b.parts:
                p.outline = [(round(x - x0, 3) + 0.0, round(y - y0, 3) + 0.0) for x, y in p.outline]
                p.yards = [[(round(x - x0, 3) + 0.0, round(y - y0, 3) + 0.0) for x, y in r] for r in p.yards]
                p.roof.chimneys = [[round(c[0] - x0, 3), round(c[1] - y0, 3), *c[2:]] for c in p.roof.chimneys]
            b.__dict__["whole"] = tuple([[(round(x - x0, 3) + 0.0, round(y - y0, 3) + 0.0) for x, y in r] for r in v] for v in ([outline], yards))
            b.__dict__["whole"] = (b.__dict__["whole"][0][0], b.__dict__["whole"][1])
    high = B.top(b) if "pitch" in fixed else 0.0
    if high - B.eaves(main) > 2 * s["roof_most"]:
        left.append(f"With a slope of {fixed['pitch']:g}° the roof is {high - B.eaves(main):.0f} m high.")
    return b


def _deep(p: Part, t: dict) -> bool:
    if not t.get("light") or p.body != "walls" or p.on:
        return False
    if len(p.outline) > 4 and not p.yards:
        return True
    e = S.edges(p.outline)[t["main_wall"]]
    x, y = S.outward(e)
    far = [a * x + b * y for a, b in p.outline]
    return max(far) - min(far) > 2 * t["light"] and not p.yards


def _family(pid: str) -> str:
    """The two wings of a station are drawn alike."""
    return pid.rsplit("_", 1)[0]


def t_low(heights: list) -> float:
    return min(3.0, heights[-1])


def _light(b: Building, laid: list, left: list) -> None:
    """Every storey people live or work in has a window."""
    for p, f, t in laid:
        if not t.get("light") or p.body != "walls" or p.on or p.id in ("garage", "stairs", "barn"):
            continue
        for st in range(len(p.heights)):
            if any(b.openings[c].kind in B.LIGHT for rows in f.rows for c in rows[st] if c in b.openings) \
                    if all(len(rows) > st for rows in f.rows) else True:
                continue
            order = sorted(range(len(p.walls)), key=lambda i: ({"front": 0, "back": 1, "yard": 2}.get(p.walls[i].role, 3), i))
            o = b.openings["W"]
            done = False
            for i in order:
                row = f.rows[i][st]
                n = len(row)
                for k in sorted(range(n), key=lambda k: (abs(2 * k + 1 - n), k)):
                    if row[k] != B.BLANK:
                        continue
                    row[k] = "W"
                    bay = (S.length(f.edges[i]) - 2 * t["margin"]) / n
                    z = f.floors[st]
                    if o.w + (f.pier if i == f.main else PIER) <= f.width(i, k, bay) and f.free(i, st, k, n, o.w, z + o.sill, z + o.sill + o.h):
                        done = True
                        break
                    row[k] = B.BLANK
                if done:
                    break
            if not done:
                left.append(f"{p.id.capitalize()}, {storey_name(st)}: no wall is free for a window.")


def _front_door(b: Building, laid: list, s: dict) -> None:
    """A part that stands before the front door sends it to the next bay, or into its own front."""
    if not any("D" in (q["put"] if isinstance(q["put"], (str, dict)) else "") and q.get("on") in ("main", "front") for q in s["rows"]):
        return
    if "layout" in b.details and any(f.layout.get("steps") for p, f, _ in laid if not p.on):
        return
    ground = [x for x in laid if not x[0].on and x[0].body != "posts"]
    if any(b.openings[c].kind in ("door", "shop") for p, f, _t in ground for i, w in enumerate(p.walls) if w.role == "front"
           for c in f.rows[i][0] if c in b.openings):
        return
    o = b.openings["D"]
    for p, f, t in ground:
        i = t["main_wall"]
        if p.walls[i].role != "front":
            continue
        row, z = f.rows[i][0], f.floors[0]
        n = len(row)
        bay = (S.length(f.edges[i]) - 2 * t["margin"]) / max(1, n)
        for k in sorted(range(n), key=lambda k: (row[k] not in "W-", k)):
            if o.w + f.pier <= f.width(i, k, bay) + 1e-9 and f.free(i, 0, k, n, o.w, z, z + min(o.h, p.heights[0] - 0.2)):
                row[k] = "D"
                return


def _ways_in(b: Building, laid: list, fronts: list, left: list) -> None:
    """The building can be entered from outside."""
    p, f, t = laid[0]
    if "layout" in b.details and not K.needs_entry(b):
        return
    if p.body == "round" and any(r["storey"] == 0 and r["put"] in b.openings and
                                b.openings[r["put"]].kind in B.WAYS_IN for r in f.layout.get("angles", ())):
        return
    for q, g, _t in laid:
        if q.on or q.body == "posts":
            continue
        if g.layout.get("steps"):
            return
        for i, w in enumerate(q.walls):
            if w.role != "yard" and g.rows[i] and any(b.openings[c].kind in ("door", "gate") for c in g.rows[i][0] if c in b.openings):
                return
    order = sorted((i for i, w in enumerate(p.walls) if w.role not in ("party", "yard", "joint")),
                   key=lambda i: (i not in fronts, p.walls[i].role != "back", -S.length(f.edges[i]), i))
    z = f.floors[0]
    for ch in ("D", "X"):
        o = b.openings[ch]
        o_h = min(o.h, p.heights[0] - 0.2)
        for i in order:
            size = S.length(f.edges[i])
            if not f.rows[i] or not f.rows[i][0]:
                if size < o.w + (0.3 if p.body != "round" else 0.02) + 2 * t["margin"]:
                    continue
                f.rows[i] = [[B.BLANK] * (1 if st == 0 else len(r)) for st, r in enumerate(f.rows[i])]
            row = f.rows[i][0]
            n = len(row)
            bay = (size - 2 * t["margin"]) / n
            for k in range(n):
                gap = f.pier if i == f.main else .02 if p.body == "round" else PIER
                if o.w + gap <= f.width(i, k, bay) + 1e-9 and f.free(i, 0, k, n, o.w, z, z + o_h):
                    row[k] = ch
                    return
    left.append("No wall is free for a door.")


_VERSIONS = {1: _make_1}


# ----------------------------------------------------------------------------------------------------------------------
# making
# ----------------------------------------------------------------------------------------------------------------------

def _ground(outline, yards, kind: str, style: str) -> tuple:
    """A given outline made fit: cleaned, the right way round; a sentence when nothing can stand on it."""
    try:
        o = [(round(float(x), 3) + 0.0, round(float(y), 3) + 0.0) for x, y in outline]
        ys = [[(round(float(x), 3) + 0.0, round(float(y), 3) + 0.0) for x, y in r] for r in yards or ()]
    except (TypeError, ValueError):
        raise BuildingError("The outline is no list of corners (x, y).") from None
    if any(not abs(v) < 1e5 for r in [o, *ys] for q in r for v in q):
        raise BuildingError("The outline's corners are too far from its origin (100 km): put it in a frame of its own.")
    if len(o) < 3:
        raise BuildingError(f"The outline has {len(o)} corners.")
    o = S.clean(o)
    if len(o) < 3 or abs(S.area(o)) < 0.5:
        raise BuildingError("The outline has no area.")
    if S.self_crossing(o):
        raise BuildingError("The outline crosses itself.")
    o = S.ccw(o)
    while len(o) > 9 and max(map(S.length, S.edges(o))) < 2.0:       # a round house in many short pieces: no window fits in one
        o = S.clean(o[::2])
    if len(o) > OUTLINE_MOST:
        raise BuildingError(f"The outline has {len(o)} corners – at most {OUTLINE_MOST} (draw it simpler first).")
    keep = []
    for r in ys:
        r = S.clean(r) if len(r) >= 3 else r
        if len(r) < 3 or abs(S.area(r)) < 9.0 or S.self_crossing(r):
            continue                                    # a light shaft: roofed over
        if not all(S.inside(q, o) and S.to_ring(q, o) > 1.0 for q in r) or any(S.inside(q, r) for q in o) \
                or any(S.cross(*e, *f) for e in S.edges(r) for f in S.edges(o)):
            raise BuildingError("A yard reaches outside the building.")
        if any(S.overlap(S.ccw(r), S.ccw(k)) for k in keep):
            raise BuildingError("Two yards lie on each other.")
        keep.append(S.cw(r))
    if len(o) + sum(map(len, keep)) > OUTLINE_MOST:
        raise BuildingError("The outline and its yards have too many corners (draw them simpler first).")
    thin, small = K.least(kind, style)
    a = S.area(o) + sum(S.area(r) for r in keep)
    if a < small - 1e-6:
        raise BuildingError(f"{a:.0f} m² is too small for {_a(kind)} (at least {small:g} m²).")
    got = S.narrowest(o, keep)
    if got < thin - 1e-6:
        raise BuildingError(f"The outline is {got:.1f} m wide at its thinnest – too thin for {_a(kind)} "
                            f"(at least {thin:g} m).")
    return o, keep


def _a(word: str) -> str:
    return f"{'an' if word[:1] in 'aeio' else 'a'} {word}"


def varied(b: Building) -> Building:
    """Give a new, sited house all five numbered sets before planning the street.

    Keep the returned copy. Loading or drawing a house never opts it in.
    """
    from .building_pieces import life, roof_parts, shell, windows
    if "growth" in b.more:
        from . import building_grow
        base, options = building_grow._source(b)
        return building_grow._regrow(varied(base), options)
    if not b.made:
        raise BuildingError("Only a numbered building can take the new sets.")
    b = shell.new_front(roof_parts.varied(windows.for_number(b)))
    b = life.numbered(b, B.number_of(b))
    b.made = {**b.made, "varied": True, "divisions": {}}
    return b


def make(kind: str = "detached", number: int = 1, style: str = "", outline=None, yards=(), fronts=None, neighbours=(),
         fixed: dict | None = None, design: int | None = None, avoid=(), walls_near=None, rules: int = RULES,
         style_version: int = 0, mirror: bool = False) -> Building:
    """A building.

    ``style``       "" = the best one for the kind (``building_styles.fitting``)
    ``outline``     metres in the building's own frame, any shape; without one the kind's own size is drawn. ``fronts`` =
                    the walls at a street, the main one first (none: the longest); ``neighbours`` = the outlines near it, in
                    the same frame, each alone or as (outline, height)
    ``fixed``       what is not left to the number: ``WISHES``
    ``design``      the number all the same houses of a row share; what is each house's own (its door's colour, its care, what
                    people add) still comes from ``number``
    ``avoid``       wall looks it should not get (the house beside it)
    ``mirror``      a drawn building the other way round, left for right (the second half of a pair)

    ``BuildingError`` = nothing can stand there, and why. ``Building.left_out`` = what was wanted and gave way."""
    return _make(kind, number, style, outline, yards, fronts, neighbours, fixed, design, avoid, walls_near, rules, style_version, mirror, None)


def _checked_near(v) -> list:
    if not isinstance(v, (list, tuple)):
        raise BuildingError("The neighbours at the walls are no list.")
    for x in v:
        if not (isinstance(x, (list, tuple)) and len(x) == 5 and all(isinstance(n, (int, float)) and not isinstance(n, bool) and abs(n) < 1e6 for n in x)
                and isinstance(x[0], int) and x[0] >= 0 and 0 <= x[1] <= x[2] and 0 <= x[4] <= NEAR):
            raise BuildingError(f"{x!r} is no neighbour at a wall: wall, from, to, height, metres away.")
    return [list(x) for x in v]


def whole(b: Building) -> tuple:
    """(outline, yards) of the ground plan the building was made on, before a wing was cut off it."""
    m = b.made if isinstance(b.made, dict) else {}
    return [tuple(q) for q in m.get("outline") or b.parts[0].outline], [[tuple(q) for q in r] for r in m.get("yards") or b.parts[0].yards]


def _turned(ring, wide: float) -> list:
    return [(round(wide - ring[(1 - j) % len(ring)][0], 3) + 0.0, ring[(1 - j) % len(ring)][1]) for j in range(len(ring))]


def _make(kind, number, style, outline, yards, fronts, neighbours, fixed, design, avoid, walls_near, rules, style_version, mirror,
          ground) -> Building:
    """``make``; ``ground`` = {"outline", "yards", "box"}: a drawn building that has to stay on the ground it stands on."""
    number = _number(number)
    design = number if design is None else _number(design)
    if not isinstance(kind, str) or not isinstance(style, str):
        raise BuildingError(f"A kind and a style are names, not {kind!r} and {style!r}.")
    if any(isinstance(v, bool) or not isinstance(v, int) for v in (rules, style_version)):
        raise BuildingError(f"The versions are {rules!r} and {style_version!r} – whole numbers are needed.")
    if not isinstance(avoid, (list, tuple, set, frozenset)) or not all(isinstance(x, str) for x in avoid):
        raise BuildingError("The looks to avoid are no list of looks.")
    if fronts is not None and not isinstance(fronts, (list, tuple, range)):
        raise BuildingError(f"The fronts are {fronts!r} – a list of walls is needed.")
    neighbours = _neighbours(neighbours)
    if walls_near is not None:
        walls_near = _checked_near(walls_near)
    if rules not in _VERSIONS:
        raise BuildingError(f"The rules' version is {rules!r} – this app knows {', '.join(map(str, _VERSIONS))}.")
    if not style:
        style = next((i for i, _s in ST.fitting(kind)), ST.BASE)
    if ST.raw(style, style_version) is None:
        raise BuildingError(f"There is no style {style!r} (there are {', '.join(ST.ids())}).")
    if kind not in K.kinds(style):
        raise BuildingError(f"There is no kind {kind!r} (there are {', '.join(K.kinds(style))}).")
    fixed = _wishes(fixed)
    if "layout" in fixed:
        problems = LAY.problems(fixed["layout"], set(K.spec(kind, style, style_version)["openings"]))
        if problems:
            raise BuildingError(" ".join(problems))
    site_plot = None
    given = outline is not None
    holes = []
    if given:
        before = outline
        outline, holes = _ground(outline, yards, kind, style)
        if fronts:
            fronts = _same_walls(before, outline, fronts)
        spec = K.spec(kind, style, style_version)
        layout = fixed.get("layout", spec.get("layout", {}))
        if spec.get("body") == "round" and layout.get("inscribe"):
            site_plot = {"outline": [list(q) for q in outline], "yards": [[list(q) for q in y] for y in holes],
                         "fronts": list(fronts or [])}
            width = fixed.get("w", _between(_rng(design, "size"), spec["w"]))
            outline = LAY.inscribe(outline, holes, width, layout.get("profile", ()), layout.get("sides"))
            holes, fronts = [], [0]
    elif fronts is not None or yards:
        raise BuildingError("Fronts and yards belong to a given outline.")
    if given:
        mirror = False
    if ground and ground.get("other"):                      # another kind on the same ground: can it stand there?
        _ground(ground["outline"], ground["yards"], kind, style)

    def plain(turned):
        return _make(kind, number, style, None, (), None, (), fixed, design, avoid, None, rules, style_version, turned, ground)
    if walls_near is None:
        if neighbours and not given:                    # the size first, then what stands beside it
            walls_near = near(*whole(plain(mirror)), neighbours)
        else:
            walls_near = near(outline, holes, neighbours) if neighbours else []
    version = style_version or ST.newest(style)
    if mirror and walls_near:                               # they are said for the building as it will stand
        o, ys = whole(plain(False))
        rs = [o, *ys]
        es = [e for r in rs for e in S.edges(r)]
        near_ = []
        for w, u0, u1, h, away in walls_near:
            k = _old_wall(rs, w)
            n = S.length(es[k])
            near_.append([k, round(n - u1, 2), round(n - u0, 2), h, away])
    else:
        near_ = walls_near
    site = ground
    if ground and mirror:                                   # it is turned round again at the end
        wide = min(x for x, _y in ground["outline"]) + max(x for x, _y in ground["outline"])
        x0, y0, x1, y1 = ground["box"]
        site = {"outline": _turned(ground["outline"], wide), "yards": [_turned(r, wide) for r in ground["yards"]],
                "box": [wide - x1, y0, wide - x0, y1]}
    b = _VERSIONS[rules](kind, style, version, number, design, fixed, outline, holes, fronts, near_, set(avoid), site)
    if mirror:
        _turn_round(b, bool(ground))
    main = b.__dict__.pop("whole")
    b.name = f"{kind.capitalize()} {number}"
    m = {"rules": rules, "number": number, "style_version": version}
    if design != number:
        m["design"] = design
    if mirror:
        m["mirror"] = True
    if fixed:
        m["fixed"] = fixed
    if avoid:
        m["avoid"] = sorted(avoid)
    if site_plot:
        m["site_plot"] = site_plot
    if given:
        m["given"] = True
        m["fronts"] = [int(i) for i in (fronts or [])]
        if _on_it(outline, neighbours):
            b.left_out.append(ON_IT)
    if ground:
        m["ground"] = {"outline": [list(q) for q in ground["outline"]], "box": list(ground["box"]),
                       **({"yards": [[list(q) for q in r] for r in ground["yards"]]} if ground["yards"] else {})}
    if [tuple(q) for q in b.parts[0].outline] != [tuple(q) for q in main[0]]:
        m["outline"] = [list(q) for q in main[0]]
        if main[1]:
            m["yards"] = [[list(q) for q in r] for r in main[1]]
    if neighbours and not walls_near and not given:
        m["beside"] = True                                  # they stand further off than 2 m, yet another shape might reach them
    if walls_near:
        m["near"] = [list(x) for x in walls_near]
    b.made = m
    return b


def _old_wall(rs: list, i: int) -> int:
    """The number a wall had before the building was turned round (and the other way: the same)."""
    start = 0
    for r in rs:
        if i < start + len(r):
            return start + (start - i) % len(r)
        start += len(r)
    raise BuildingError(f"There is no wall {i}.")


def _turn_round(b: Building, stays: bool = False) -> None:
    """Left for right, in its own frame. The main front stays wall 0. ``stays`` = the main part's ground does not move."""
    xs = [x for x, _y in b.__dict__["whole"][0]] if stays else [x for p in b.parts for x, _y in p.outline]
    wide = max(xs) + min(xs)
    b.__dict__["whole"] = (_turned(b.__dict__["whole"][0], wide), [_turned(r, wide) for r in b.__dict__["whole"][1]])
    for p in b.parts:
        long = [S.length(e) for e in B.wall_edges(p)]
        old = [_old_wall(B.rings(p), i) for i in range(len(long))]
        if "layout" in b.details:
            LAY.mirror(b, p, old)
        p.outline, *p.yards = [_turned(r, wide) for r in B.rings(p)]
        p.walls = [Wall(w.role, [x[::-1] for x in w.rows], w.gable[::-1], w.margin) for w in (p.walls[i] for i in old)]
        q = p.roof
        q.ends, q.halves, q.low = sorted(old[i] for i in q.ends), sorted(old[i] for i in q.halves), old[q.low]
        q.dormers = [{**d, "wall": old[d["wall"]], "at": round(long[d["wall"]] - d["at"], 3)} for d in q.dormers]
        q.chimneys = [[round(wide - c[0], 3), *c[1:]] for c in q.chimneys]


def _same_walls(before, after, fronts) -> list:
    """The numbers of the fronts in the cleaned outline."""
    out = []
    n = len(before)
    for i in fronts:
        if isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < n:
            raise BuildingError(f"Front {i!r}: the outline has the walls 0 to {n - 1}.")
        a, b = before[i], before[(i + 1) % n]
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        es = S.edges(after)
        k = min(range(len(es)), key=lambda j: (round(S.to_edge(mid, *es[j])[0], 4), j))
        if k not in out:
            out.append(k)
    return out


def _made(b: Building) -> dict:
    """How the building was made, checked: a file may hold anything."""
    m = b.made
    bad = BuildingError("How this building was made cannot be read – it can only be changed as it is.")
    if not isinstance(m, dict):
        raise bad

    def points(v, least=3) -> bool:
        return isinstance(v, (list, tuple)) and len(v) >= least and all(
            isinstance(q, (list, tuple)) and len(q) == 2 and all(isinstance(n, (int, float)) and not isinstance(n, bool) and abs(n) < 1e6 for n in q)
            for q in v)

    def rings(v) -> bool:
        return isinstance(v, (list, tuple)) and all(map(points, v))

    def whole_number(v) -> bool:
        return isinstance(v, int) and not isinstance(v, bool)
    if m.get("varied") and not isinstance(m.get("divisions"), dict):
        raise bad
    g = m.get("ground")
    if not all(whole_number(m.get(k)) for k in ("number", "rules", "style_version")) or "design" in m and not whole_number(m["design"]) \
            or not isinstance(m.get("fixed", {}), dict) or not isinstance(m.get("avoid", []), list) or "outline" in m and not points(m["outline"]) \
            or not rings(m.get("yards", [])) or not isinstance(m.get("fronts", []), list) or not isinstance(m.get("near", []), list) \
            or any(not isinstance(m.get(k, False), bool) for k in ("given", "mirror", "stay", "beside")) \
            or g is not None and not (isinstance(g, dict) and points(g.get("outline")) and rings(g.get("yards", []))
                                      and isinstance(g.get("box"), list) and len(g["box"]) == 4 and points([g["box"][:2], g["box"][2:]], 2)):
        raise bad
    return m


def _of(b: Building, number: int, design, style: str, kind: str, fixed: dict, version: int, rules: int, walls_near=None,
        keep: bool = True) -> Building:
    """The building made again. One that was drawn keeps its ground where others stand beside it (``keep``)."""
    m = _made(b)
    given = m.get("given", False)
    o, ys = whole(b)
    stand = m.get("near", []) if walls_near is None else walls_near
    ground, beside_it = None, []
    if not given:
        ground = m.get("ground")
        if keep and not ground and (stand or m.get("stay") or m.get("beside")) and walls_near is None:
            ground = {"outline": o, "yards": ys, "box": list(S.bbox([q for p in b.parts if not p.on for q in p.outline]))}
        elif not keep:
            ground = None
            if stand:                                       # its size changes: the neighbours stay where they are
                beside_it, stand = _stands(o, ys, _checked_near(stand)), None
        if ground:
            ground = {"outline": [tuple(q) for q in ground["outline"]], "yards": [[tuple(q) for q in r] for r in ground.get("yards", [])],
                      "box": ground["box"], "other": (kind, style) != (b.kind, b.style)}
    plot = m.get("site_plot", {})
    if plot:
        if not isinstance(plot, dict) or not all(k in plot for k in ("outline", "yards", "fronts")):
            raise BuildingError("The original plot cannot be read.")
        o, ys = plot["outline"], plot["yards"]
    new = _make(kind, number, style, o if given else None, ys if given else (), plot.get("fronts", m.get("fronts")) or None, beside_it, fixed, design,
                m.get("avoid", ()), stand, rules, version, m.get("mirror", False), ground)
    # Settling another party wall must not repaint the street's chosen front.
    # An old house with no plan follows the original generation path.
    same_plan = ((m.get("planned") or m.get("varied")) and number == m["number"] and design == m.get("design")
                 and (style, kind, version) == (b.style, b.kind, m["style_version"]) and fixed == m.get("fixed", {}))
    if same_plan:
        for ch, opening in new.openings.items():
            if ch in b.openings:
                opening.words.update(b.openings[ch].words)
        new.details.update({k: v for k, v in b.details.items() if k in ST.DETAIL_WORDS})
        if m.get("shop_end") and shop_ends(new):
            new.parts[0].walls[0].rows[0] = b.parts[0].walls[0].rows[0]
            new.made["shop_end"] = True
        if m.get("planned"):
            new.made["planned"] = True
        if m.get("varied"):
            new.made.update(varied=True, divisions=dict(m["divisions"]))
    if m.get("pair") and K.spec(kind, style, version)["chimneys"]["at"] == "shared":
        shared_stack(new)
    for k in ("stay", "beside"):
        if m.get(k):
            new.made[k] = True
    new.at, new.turn, new.level = list(b.at), b.turn, b.level
    new.plot = {**new.plot, **{k: v for k, v in b.plot.items() if k not in ("front", "fence")}}
    if m.get("stay") or same_plan:
        new.plot = dict(b.plot)
    new.more = dict(b.more)
    return varied(new) if m.get("varied") and not same_plan else new


def again(b: Building, number: int | None = None, design: int | None = None) -> Building:
    """Another number – the next one – on the same ground, with everything fixed and every change by hand. A house of a row
    keeps the row's design unless ``design`` gives another; one that has neighbours keeps its outline. What no longer fits
    stands in ``dropped``."""
    if "growth" in b.more:
        from . import building_grow
        return building_grow.again(b, number, design)
    if not b.made:
        raise BuildingError("This building was drawn by hand: there is no number to make again.")
    m = _made(b)
    number = m["number"] + 1 if number is None else number
    new = _of(b, number, design if design is not None else m.get("design"), b.style, b.kind, m.get("fixed", {}),
              m["style_version"], m["rules"])
    return _lay_on(new, {**b.dropped, **b.edits})


def beside(b: Building, neighbours) -> Building:
    """The same building with other neighbours: ``neighbours`` = outlines, each alone or as (outline, height), in the
    building's own frame. Walls that touch one become shared walls, windows that would look at one go."""
    if "growth" in b.more:
        from . import building_grow
        return building_grow._beside(b, neighbours)
    if not b.made:
        return b
    m = _made(b)
    main = whole(b)
    neighbours = _neighbours(neighbours)
    found = [list(x) for x in near(*main, neighbours)]
    if found == m.get("near", []):
        if neighbours and not found and not m.get("given") and not m.get("beside"):
            b = B.from_data(B.to_data(b))
            b.made["beside"] = True
        return b
    new = _of(b, m["number"], m.get("design"), b.style, b.kind, m.get("fixed", {}), m["style_version"], m["rules"], found)
    new.plot = dict(b.plot)
    if m.get("given") and _on_it(main[0], neighbours):
        new.left_out.append(ON_IT)
    return _lay_on(new, {**b.dropped, **b.edits})


def _lay_on(b: Building, edits: dict) -> Building:
    # A slot can introduce a letter, and a thing needs its slot. File key order is immaterial.
    for path in sorted(edits, key=lambda k: (k.startswith("things/"), k.startswith("openings/"))):
        value = edits[path]
        try:
            _set(b, path, value, replay=True)
        except BuildingError:
            b.dropped[path] = value
            continue
        b.edits[path] = value
        b.dropped.pop(path, None)
    return b


ON_IT = "Another building stands on the same ground."
REMAKE = ("kind", "style", "layout", *WISHES)


def change(b: Building, path: str, value) -> Building:
    """A change by hand, kept by every "Again". ``path`` is

    * a wish (``storeys``, ``roof``, ``year`` … ``WISHES``), ``layout`` for the whole main layout, ``style`` or ``kind``: the same number is made again with it;
    * a place in a front (``main/0/1/2``, ``main/1/g/0``) with a letter;
    * ``things/<place>`` with what stands there ("" = nothing);
    * any other value by its name: ``looks/wall``, ``openings/W/w``, ``openings/W/head``, ``details/eaves``,
      ``main/roof/overhang``, ``main/heights/0``, ``main/knee``, ``plot/fence``, ``wall``, ``name``.

    ``BuildingError`` says what is wrong with a path or a value; what a possible value does to the building says
    ``building_check.check``."""
    if not isinstance(path, str):
        raise BuildingError(f"{path!r} is no name of a value.")
    if "growth" in b.more:
        from . import building_grow
        return building_grow._change_source(b, path, value)
    if path in REMAKE and b.made:
        m = _made(b)
        fixed = dict(m.get("fixed", {}))
        kind, style, version = b.kind, b.style, m["style_version"]
        if path == "kind":
            kind = value
        elif path == "style":
            style, version = value, 0
        else:
            fixed[path] = value
        return _lay_on(_of(b, m["number"], m.get("design"), style, kind, fixed, version, m["rules"], keep=path not in ("w", "d", "plan")),
                       {**b.dropped, **b.edits})
    new = B.from_data(B.to_data(b))
    _set(new, path, value)
    new.edits[path] = value
    new.dropped.pop(path, None)
    # A hand-edited bay can disappear and return without a new number.
    thing = "things/" + path
    if value == B.BLANK and thing in new.edits:
        new.things.pop(path, None)
        new.dropped[thing] = new.edits.pop(thing)
    elif thing in new.dropped:
        _lay_on(new, {thing: new.dropped[thing]})
    return new


def _whole_name(x: str) -> int:
    if not (x.isascii() and x.isdigit() and len(x) < 6):
        raise BuildingError(f"{x!r} is no number of a wall, storey or bay.")
    return int(x)


def _set(b: Building, path: str, value, *, replay=False) -> None:
    if not isinstance(path, str):
        raise BuildingError(f"{path!r} is no name of a value.")
    p = path.split("/")
    none = BuildingError(f"There is no {path!r} in this building.")
    if p[0] == "things" and len(p) > 1:
        from . import building_life as L
        at = "/".join(p[1:])
        if not isinstance(value, str) or value and value not in L.WHAT:
            raise BuildingError(f"{value!r} is unknown (there are {', '.join(L.WHAT)}).")
        q = B.part(b, p[1])
        if q is None or len(p) not in (2, 3, 5) or (len(p) > 2 and _whole_name(p[2]) >= len(q.walls)):
            raise none
        if len(p) == 5 and _letter_at(q, p[2:]) in (None, B.BLANK):
            raise none
        b.things[at] = value
        return
    q = B.part(b, p[0])
    if q is not None and len(p) == 4:
        if _letter_at(q, p[1:]) is None:
            raise none
        if not isinstance(value, str) or len(value) != 1:
            raise BuildingError(f"{value!r} is no letter.")
        if replay and p[2] != "g" and int(p[2]) > 0 and value != B.BLANK:
            # When a floor comes back the steps may still be missing.
            kind = (b.openings[value].kind if value in b.openings else
                    K.spec(b.kind, *ST._style_of(b))["openings"].get(value, {}).get("kind"))
            if kind in ("door", "gate") and (int(p[1]) != LAY.main(b, q) or
                                             not LAY.step(LAY.of(b, q), int(p[2]), int(p[3]))):
                raise none
        if value != B.BLANK and value not in b.openings:
            o = K.spec(b.kind, *ST._style_of(b))["openings"].get(value) if isinstance(value, str) else None
            if o is None:
                raise BuildingError(f"{value!r} is no letter of this style.")
            w = o["w"]["least"] if isinstance(o["w"], dict) else sum(_pair(o["w"])) / 2
            b.openings[value] = Opening(o["kind"], round(w, 2), round(sum(_pair(o["h"])) / 2, 2),
                                        round(sum(_pair(o["sill"])) / 2, 2), o["w"]["share"] if isinstance(o["w"], dict) else 0.0)
        w, k = q.walls[int(p[1])], int(p[3])
        if p[2] == "g":
            row = w.gable or B.BLANK
            w.gable = row[:k] + value + row[k + 1:]
            if set(w.gable) == {B.BLANK}:
                w.gable = ""
        else:
            st = int(p[2])
            if not w.rows:
                w.rows = [B.BLANK * _bays(q, int(p[1])) for _ in q.heights]
            w.rows[st] = w.rows[st][:k] + value + w.rows[st][k + 1:]
        return
    d = B.to_data(b)
    at = d
    if q is not None and len(p) > 1:
        at = d["parts"][b.parts.index(q)]
        at["heights"] = B.unpack(at["heights"], "the storeys")
        obj, p = q, p[1:]
        if p[0] in ("id", "outline", "yards", "walls", "on"):
            raise none
    else:
        obj = b
        if p[0] in ("parts", "made", "edits", "dropped", "left_out", "more", "kind", "style", "things", "format", "at"):
            raise none
    if p[0] == "openings" and len(p) == 3 and p[1] in b.openings:
        o = b.openings[p[1]]
        if p[2] in ("w", "h", "sill", "share"):
            setattr(o, p[2], B._num(value, path))
        elif p[2] in ST.OPENING_WORDS:
            out: list = []
            ST._word(p[2], value, ST.OPENING_WORDS, path, out)
            if out or isinstance(value, dict) and p[2] not in ("balcony", "box"):
                raise BuildingError(" ".join(out) or f"{path}: one choice is needed.")
            o.words = {**o.words, p[2]: value}
        else:
            raise none
        return
    if p[0] == "looks" and len(p) == 2:
        bad = ST.look_problem(p[1], value)
        if bad:
            raise BuildingError(bad)
        obj.looks = {**obj.looks, p[1]: value}
        return
    if p[0] == "details" and len(p) == 2 and p[1] in ST.DETAIL_WORDS and obj is b:
        out = []
        ST._word(p[1], value, ST.DETAIL_WORDS, "The details", out)
        if out or isinstance(value, (dict, list)):
            raise BuildingError(" ".join(out) or f"{path}: one choice is needed.")
        b.details[p[1]] = value
        return
    if p[0] == "plot" and len(p) == 2 and p[1] in ("front", "fence"):
        if p[1] == "front":
            value = B._num(value, path)
        elif value not in ST.FENCES:
            raise BuildingError(f"The fence is {value!r} (there are {', '.join(ST.FENCES)}).")
        b.plot[p[1]] = value
        return
    if p[0] == "heights" and len(p) == 2:
        k = _whole_name(p[1])
        if k >= len(q.heights):
            raise none
        q.heights[k] = B._num(value, path)
        return
    if p[0] == "roof" and len(p) == 2:
        obj = obj.roof
        p = p[1:]
        at = at.setdefault("roof", {})
    if len(p) != 1 or not hasattr(obj, p[0]) or p[0] in ("openings", "looks", "details", "plot", "roof", "heights"):
        raise none
    at[p[0]] = value
    new = B.from_data(d)                                    # reads it, and says what is wrong with the value
    where = new if obj is b else B.part(new, q.id)
    setattr(obj, p[0], getattr(where.roof if isinstance(obj, Roof) else where, p[0]))


def _bays(p: Part, wall: int) -> int:
    return max(1, int((S.length(B.wall_edges(p)[wall]) - 2 * p.walls[wall].margin) / 2.8 + 0.5))


def _letter_at(p: Part, rest: list) -> str | None:
    """The letter at wall / storey / bay of a part; None = there is no such place."""
    i, k = _whole_name(rest[0]), _whole_name(rest[2])
    if i >= len(p.walls) or p.body == "posts":
        return None
    w = p.walls[i]
    if rest[1] == "g":
        if i not in p.roof.ends and i not in p.roof.halves or k >= max(1, len(w.gable)):
            return None
        return w.gable[k] if w.gable else B.BLANK
    st = _whole_name(rest[1])
    if st >= len(p.heights):
        return None
    n = len(w.rows[st]) if st < len(w.rows) and w.rows[st] else 0 if w.rows else _bays(p, i)
    if k >= n:
        return None
    return w.rows[st][k] if w.rows else B.BLANK


# ----------------------------------------------------------------------------------------------------------------------
# in words
# ----------------------------------------------------------------------------------------------------------------------

def storey_name(st: int) -> str:
    return "ground floor" if st == 0 else f"{_nth(st)} floor"


def _nth(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def wall_name(p: Part, i: int) -> str:
    """"front", "left side", "back 2" …"""
    role = p.walls[i].role if i < len(p.walls) else "side"
    if role == "party":
        role = "shared wall"
    elif role == "joint":
        role = "inner wall"
    same = [k for k, w in enumerate(p.walls) if w.role == p.walls[i].role] if i < len(p.walls) else [i]
    return role if len(same) < 2 else f"{role} {same.index(i) + 1}"


def said(b: Building) -> list:
    """Every change by hand in words, and those that no longer fit."""
    out = []
    for path, v in b.edits.items():
        out.append(_say(b, path, v))
    for path, v in b.dropped.items():
        out.append(f"No longer fits: {_say(b, path, v)}")
    return out


def _say(b: Building, path: str, v) -> str:
    p = path.split("/")
    q = B.part(b, p[0]) if p[0] != "things" else B.part(b, p[1]) if len(p) > 1 else None
    at = p[1:] if p[0] == "things" else p
    if q is not None and len(at) == 4 and at[1].isdigit():
        i = int(at[1])
        place = f"{wall_name(q, i)}, {'gable' if at[2] == 'g' else storey_name(int(at[2]))}, bay {int(at[3]) + 1}"
        if q.id != "main":
            place = f"{q.id.replace('_', ' ')}, {place}"
        if p[0] == "things":
            return f"{place}: {v or 'nothing'}".capitalize()
        return f"{place}: {B.LETTERS.get(v) or 'the style’s ' + repr(v)}".capitalize()
    name = " ".join(x.replace("_", " ") for x in p if x != "main")
    return f"{name}: {v}".capitalize()
