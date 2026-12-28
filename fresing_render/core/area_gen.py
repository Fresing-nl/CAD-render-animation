"""Yards, quays and fields made by rules (task 0860h; study 0635, chapter 5). Pure Python, no Blender.

    p = make("yard", "M", 217)             the plan: plain data, the same on every PC and in every later version
    b = build(p, at=(x, y, z))             that plan as what the app already has: a terrain with its pads, surfaces, quay,
                                           fence, roads and pond, a workshop, plants, things

**The plan** (``Plan.data``) is in its own frame: the middle of the machine's free place is (0, 0), z 0 is what the
machine stands on. ``build`` lays it round the user's machine: the machine never moves, and the ground under it is level at
its feet. Everything in a plan is one of the Outdoor tab's own pieces, so nothing here is drawn.

**The numbers are frozen.** A number the user has seen gives the same area for ever: ``RULES`` counts the versions, a
version that was on ``main`` is never changed (``tests/test_area_gen.py`` holds old numbers to what they gave).

**Never wrong.** What is laid out is checked (``faults``): no fence across a road, nothing in a door's way or on the
machine's place, nothing in the water. A thing that is only nice to have and does not fit is left out and said
(``Plan.left_out``); a layout that is wrong in its bones is thrown away and the number's next one taken.

Sizes are the usual ones for pictures (study 0635), no design.
"""

from __future__ import annotations

import copy
import json
import math
from dataclasses import dataclass, field

import numpy as np

from . import area_pieces as A
from . import path_c2 as C2
from . import roads as R
from . import terrain as T
from . import water as WA
from . import workshop as W
from . import workshop_gen as G
from . import workshop_halls as H
from . import workshop_site as S

RULES = 1
KINDS = ("yard", "quay", "field")
WORDS = {"yard": "Industrial yard", "quay": "Quay", "field": "Field with a road"}
SIZES = ("S", "M", "L")
SPOT = {"S": (14.0, 10.0), "M": (20.0, 14.0), "L": (30.0, 20.0)}      # the free place at least, along x and y
SPOT_MOST = (120.0, 80.0)
AROUND = 3.0                     # m of the free place round the machine
GROUND = {"S": 256.0, "M": 320.0, "L": 384.0}
STEP = 0.5
NUMBERS = (1, 999999)
TRIES = 24                       # layouts of one number that may be thrown away

TOP = 0.0                        # a slab's top lies at the machine's feet …
FLOOR = 0.145                    # … a hall's floor this far over it: its ground then lies under the slab
QUAY_TOP = -0.012                # the quay's coping: a hair under the slab behind it
BOX = (6.06, 2.44, 2.59)         # a 20 ft container
STACK = 2
LOOKS = ("blue", "red", "green", "grey", "white", "orange")
ROAD, SITE, TRACK = "area road", "area gate road", "area track"       # the roads' ids
PADS, SLAB, FENCE, QUAY, POND, GRAVEL = ("area ground", "area slab", "area fence", "area quay", "area pond", "area gravel")
OURS = (ROAD, SITE, TRACK, PADS, SLAB, FENCE, QUAY, POND, GRAVEL)
PLANTS = {"trees": ("broadleaf", "Trees", "wood"), "conifers": ("conifer", "Conifers", "wood"),
          "bushes": ("bush", "Hedge and bushes", "road"), "rocks": ("boulder", "Rocks", ""),
          "grass": ("grass", "Grass", "")}


class AreaGenError(W.WorkshopError):
    """What cannot be made, as a sentence for the user."""


@dataclass(frozen=True)
class Wish:
    """Something the user can hold whatever the number."""
    key: str
    words: str
    what: str                    # "choice", "count", "tick"
    kinds: tuple
    lo: int = 0
    hi: int = 0
    choices: tuple = ()
    tip: str = ""


_HALL = {"yard": ("small", "machine", "fabrication", "assembly", "warehouse"),
         "quay": ("fabrication", "machine", "assembly", "warehouse", "shipyard"), "field": ("shed", "small")}
WISHES = (
    Wish("hall", "Hall", "choice", KINDS, choices=tuple((k, G.K.table(1)[k]["words"]) for k in G.K.ORDER),
         tip="Which kind of building stands there."),
    Wish("store", "Store", "tick", ("yard",), tip="A second, smaller building."),
    Wish("fence", "Fence and gate", "tick", ("yard", "quay"), tip="A mesh fence round the ground, a gate where the road comes in."),
    Wish("parking", "Parking", "tick", ("yard",), tip="A gravel car park with cars outside the gate."),
    Wish("containers", "Containers", "count", ("yard", "quay"), 0, 24, tip="How many 20 ft containers stand there."),
    Wish("pond", "Pond", "tick", ("field",), tip="A pond in a hollow."),
    Wish("trees", "Trees", "choice", KINDS, choices=(("none", "None"), ("few", "A few"), ("many", "Many")),
         tip="How much grows round it."),
)
WISH = {w.key: w for w in WISHES}


def wishes(kind: str) -> list:
    return [w for w in WISHES if kind in w.kinds]


@dataclass
class Plan:
    data: dict
    left_out: list = field(default_factory=list)          # ``workshop_gen.Left``


# ----------------------------------------------------------------------------------------------------------------------
# small geometry
# ----------------------------------------------------------------------------------------------------------------------

r3 = G.r3


def _rot(p, q: int) -> tuple:
    """Turned by ``q`` quarter turns, exactly."""
    x, y = p
    for _ in range(q % 4):
        x, y = -y, x
    return (x + 0.0, y + 0.0)


def rect(x0, y0, x1, y1) -> list:
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def quad(x, y, length, width, turn=0.0) -> list:
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    if turn % 90 == 0:
        c, s = round(c), round(s)
    out = []
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        u, v = a * length / 2, b * width / 2
        out.append((x + c * u - s * v, y + s * u + c * v))
    return out


def _apart(p, q) -> float:
    """How far two convex outlines are apart along the best of their sides' normals (below 0: they meet)."""
    best = -math.inf
    for one, two in ((p, q), (q, p)):
        for i in range(len(one)):
            ax, ay = one[i - 1]
            bx, by = one[i]
            L = math.sqrt((bx - ax) ** 2 + (by - ay) ** 2)
            if L < 1e-9:
                continue
            nx, ny = (by - ay) / L, -(bx - ax) / L        # out of a counter-clockwise outline
            best = max(best, min((x - ax) * nx + (y - ay) * ny for x, y in two))
    return best


def _ccw(p) -> list:
    a = sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))
    return list(p) if a > 0 else list(p)[::-1]


def grown(p, d: float) -> list:
    """A convex counter-clockwise outline with every side ``d`` m further out (below 0: further in)."""
    n = len(p)
    lines = []
    for i in range(n):
        (ax, ay), (bx, by) = p[i], p[(i + 1) % n]
        L = math.sqrt((bx - ax) ** 2 + (by - ay) ** 2)
        nx, ny = (by - ay) / L, -(bx - ax) / L
        lines.append((ax + nx * d, ay + ny * d, (bx - ax) / L, (by - ay) / L))
    out = []
    for i in range(n):
        (px, py, ux, uy), (qx, qy, vx, vy) = lines[i - 1], lines[i]
        k = ((qx - px) * vy - (qy - py) * vx) / (ux * vy - uy * vx)
        out.append((r3(px + k * ux), r3(py + k * uy)))
    return out


def _within(p, q, by: float) -> bool:
    """Does ``q`` lie inside the convex outline ``p``, at least ``by`` m from its sides?"""
    for i in range(len(p)):
        (ax, ay), (bx, by_) = p[i - 1], p[i]
        L = math.sqrt((bx - ax) ** 2 + (by_ - ay) ** 2)
        if any((x - ax) * (by_ - ay) / L - (y - ay) * (bx - ax) / L > -by for x, y in q):
            return False
    return True


def _curve(points, step: float = 1.0) -> np.ndarray:
    """Points along the road's own line."""
    ln = C2.Line(tuple(tuple(map(float, p)) for p in points), R.DENSE)
    n = max(2, int(ln.length / step))
    return ln.xy[np.unique(np.linspace(0, len(ln.xy) - 1, n).astype(int))]


def _to_line(P: np.ndarray, x: float, y: float) -> float:
    return float(np.sqrt(((P - (x, y)) ** 2).sum(1).min()))


# ----------------------------------------------------------------------------------------------------------------------
# a building in the plan
# ----------------------------------------------------------------------------------------------------------------------

@dataclass
class _Hall:
    kind: str
    size: str
    number: int
    turn: int                    # degrees, a quarter turn's multiple
    w: float                     # outer sizes along x and y as it stands
    d: float
    mid: tuple                   # its outer box's middle, from the point ``_moved`` turns it about
    doors: list                  # (x, y from the box's middle, out, width, kind)
    main: tuple
    name: str = ""
    x: float = 0.0               # the outer box's middle in the plan
    y: float = 0.0

    @property
    def box(self) -> list:
        return rect(self.x - self.w / 2, self.y - self.d / 2, self.x + self.w / 2, self.y + self.d / 2)

    def ways(self) -> list:
        """What must stay free in front of its doors."""
        out = []
        for dx, dy, o, w, kind in self.doors:
            deep = 11.0 if w >= 2.4 else 2.5
            half = w / 2 + (0.8 if w >= 2.4 else 0.3)
            x, y = self.x + dx, self.y + dy
            a = (x + o[0] * deep, y + o[1] * deep)
            out.append(rect(min(x, a[0]) - half * abs(o[1]), min(y, a[1]) - half * abs(o[0]),
                            max(x, a[0]) + half * abs(o[1]), max(y, a[1]) + half * abs(o[0])))
        return out

    def door_at(self) -> tuple:
        return self.x + self.main[0], self.y + self.main[1]

    def data(self) -> dict:
        return {"kind": self.kind, "size": self.size, "number": self.number, "turn": self.turn, "name": self.name,
                "at": [r3(self.x - self.mid[0]), r3(self.y - self.mid[1])], "box": [[r3(a), r3(b)] for a, b in self.box],
                "ways": [[[r3(a), r3(b)] for a, b in q] for q in self.ways()]}


def _hall(kind: str, size: str, number: int, face: tuple, name: str) -> _Hall:
    """A generated workshop turned so that its main door looks towards ``face`` (a unit step along x or y)."""
    ws = G.make(kind, size, number, rules=1).ws
    b = max(S.buildings(ws), key=lambda q: q.area)
    big = max(d.width for d in b.doors)
    main = next(d for d in b.doors if d.width == big)
    turn = next(q for q in range(4) if _near(_rot(main.out, q), face))
    fx, fy, _t = G._frame_of(ws)
    pts = [_rot((x - fx, y - fy), turn) for p in b.polys for x, y in p]
    h = b.wall_half
    x0, x1 = min(p[0] for p in pts) - h, max(p[0] for p in pts) + h
    y0, y1 = min(p[1] for p in pts) - h, max(p[1] for p in pts) + h
    mid = ((x0 + x1) / 2, (y0 + y1) / 2)

    def door(d):
        x, y = _rot((d.centre[0] - fx, d.centre[1] - fy), turn)
        o = _rot(d.out, turn)
        return (r3(x - mid[0]), r3(y - mid[1]), (round(o[0]), round(o[1])), r3(d.width), d.kind)
    return _Hall(kind, size, number, turn * 90, r3(x1 - x0), r3(y1 - y0), mid, [door(d) for d in b.doors], door(main), name)


def _near(p, q) -> bool:
    return abs(p[0] - q[0]) < 1e-6 and abs(p[1] - q[1]) < 1e-6


def hall_workshop(d: dict, at=(0.0, 0.0, 0.0), turn: int = 0) -> W.Workshop:
    """The workshop of a plan's hall, standing where the plan says."""
    ws = G.make(d["kind"], d["size"], d["number"], rules=1).ws
    fx, fy, _t = G._frame_of(ws)
    out = G._moved(ws, (fx, fy), float(d["turn"] + turn), (d["at"][0] + at[0], d["at"][1] + at[1]))
    b = max(S.buildings(out), key=lambda q: q.area)
    if d.get("name"):
        out.room(b.id).name = d["name"] if hasattr(out.room(b.id), "name") else ""
    for q in S.buildings(out):
        S.set_level(out, q, round(at[2] + d["level"], 6))
    return out


# ----------------------------------------------------------------------------------------------------------------------
# what is laid out
# ----------------------------------------------------------------------------------------------------------------------

class _Room:
    """What stands where while a plan is laid out: everything new asks it."""

    def __init__(self, spot):
        self.spot = rect(-spot[0] / 2, -spot[1] / 2, spot[0] / 2, spot[1] / 2)
        self.taken = [("the machine's place", self.spot, 1.5)]          # what, outline, how far off
        self.lines = []                                                  # (what, points along it, half width)

    def add(self, what: str, outline, off: float = 0.5):
        self.taken.append((what, _ccw(outline), off))

    def hall(self, h: _Hall):
        self.add(f"the {h.name.lower()}", h.box, 0.8)
        for w in h.ways():
            self.add("a door's way", w, 0.3)

    def road(self, what: str, points, half: float):
        self.lines.append((what, _curve(points), half))

    def why_not(self, outline, inside=None) -> str:
        """What is in the way of an outline ("" = it is free)."""
        for what, q, off in self.taken:
            if _apart(q, outline) < off:
                return what
        mx, my = sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline)
        r = max(math.sqrt((x - mx) ** 2 + (y - my) ** 2) for x, y in outline)
        for what, P, half in self.lines:
            if _to_line(P, mx, my) < r + half + 0.5:
                return what
        if inside is not None and not _within(inside, outline, 1.0):
            return "the fence"
        return ""


def _left(out: list, code: str, text: str, asked=False, **values):
    out.append(G.Left(code, text, values, asked))


def _piece(kind: str, pid: str, **more) -> dict:
    return {"kind": kind, "id": pid, **more}


def _pts(p) -> list:
    return [[r3(a), r3(b)] for a, b in p]


def _containers(r: G.Rng, room: _Room, rows, want: int, fence, p: dict, left: list, asked: bool) -> None:
    """``want`` containers along ``rows`` ((x, y of a row's start, unit step along it, how many at most)); a second one
    may stand on one that has a neighbour. What does not fit is counted with what was in its way."""
    got, tried, why = 0, 0, {}
    for x, y, (ux, uy), most in rows:
        turn = 0.0 if ux else 90.0
        at, last = 0.0, None
        for _k in range(most):
            if got >= want:
                break
            jig, off = r.between(-1.2, 1.2), r.between(-0.12, 0.12)
            cx, cy = x + ux * (at + BOX[0] / 2) - uy * off, y + uy * (at + BOX[0] / 2) + ux * off
            step = BOX[0] + r.between(0.35, 1.1)
            tried += 1
            q = quad(cx, cy, BOX[0], BOX[1], turn + jig)
            bad = room.why_not(q, fence)
            up = r.chance(0.4)
            looks = r.pick(LOOKS), r.pick(LOOKS)
            at += step
            if bad:
                why[bad] = why.get(bad, 0) + 1
                last = None
                continue
            p["things"].append({"kind": "CONTAINER", "x": r3(cx), "y": r3(cy), "turn": r3(turn + jig), "up": 0, "look": looks[0]})
            got += 1
            if last is not None and up and got < want:
                p["things"].append({"kind": "CONTAINER", "x": r3(cx + r.between(-0.05, 0.05)), "y": r3(cy), "turn": r3(turn + jig),
                                    "up": 1, "look": looks[1]})
                got += 1
            room.add("a container", q, 0.25)
            last = q
    if got < want:
        most = max(why, key=lambda k: (why[k], k)) if why else "there is no more room"
        _left(left, "containers", "{n} of {of} containers do not fit" + (f": {most} is in the way" if why else ""), asked,
              n=(want - got, "count"), of=(want, "count"))


def _clutter(r: G.Rng, room: _Room, h: _Hall, n: int, fence, p: dict) -> None:
    """Pallets and tanks along a hall's walls, off its doors: a yard in use."""
    sides = [(0, -1), (1, 0), (-1, 0), (0, 1)]
    for _k in range(n):
        o = r.pick(sides)
        kind, L, B = r.pick((("PALLET", 1.2, 0.8), ("PALLET", 1.2, 0.8), ("IBC", 1.2, 1.0), ("GAS_RACK", 1.1, 0.5)))
        along = r.between(-0.45, 0.45) * (h.w if o[1] else h.d)
        off = (h.d if o[1] else h.w) / 2 + r.between(1.0, 1.5)
        x, y = h.x + (along if o[1] else o[0] * off), h.y + (o[1] * off if o[1] else along)
        turn = (0.0 if o[1] else 90.0) + r.between(-7.0, 7.0)
        for i in range(r.pick((1, 2, 3))):
            a = i * (L + 0.25)
            q = quad(x + (a if o[1] else 0), y + (0 if o[1] else a), L, B, turn)
            mine = [t for t in room.taken if t[1] != h.box]
            if any(_apart(t[1], q) < (0.1 if t[0] != "a door's way" else 0.3) for t in mine) or _apart(h.box, q) < 0.25 \
                    or (fence and not _within(fence, q, 0.8)):
                break
            p["things"].append({"kind": kind, "x": r3(q[0][0] / 2 + q[2][0] / 2), "y": r3(q[0][1] / 2 + q[2][1] / 2),
                                "turn": r3(turn), "up": 0, "look": ""})
            room.add("a pallet", q, 0.1)


def _stores(r: G.Rng, room: _Room, area, n: int, off: float, p: dict) -> None:
    """Goods put down in blocks along the edge of ``area``, ``off`` m inside it: rows of pallets, of tanks, of racks."""
    A0 = _ccw(area)
    for _k in range(n):
        kind, L, B, most = r.pick((("PALLET", 1.2, 0.8, (5, 3)), ("PALLET", 1.2, 0.8, (4, 2)), ("IBC", 1.2, 1.0, (4, 2)), ("IBC", 1.2, 1.0, (3, 1))))
        nx, ny = r.pick(range(2, most[0] + 1)), r.pick(range(1, most[1] + 1))
        gx, gy = L + r.between(0.16, 0.3), B + r.between(0.18, 0.4)
        W0, D0 = nx * gx, ny * gy
        for _try in range(7):
            i = r.pick(range(len(A0)))
            a, b = A0[i], A0[(i + 1) % len(A0)]
            S0 = math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2)
            f, jig = r.between(0.06, 0.94), r.between(-4.0, 4.0)
            if S0 < W0 + 4.0:
                continue
            ux, uy = (b[0] - a[0]) / S0, (b[1] - a[1]) / S0
            x, y = a[0] + ux * f * S0 - uy * (off + D0 / 2), a[1] + uy * f * S0 + ux * (off + D0 / 2)
            turn = (0.0 if abs(uy) < 1e-9 else 90.0 if abs(ux) < 1e-9 else math.degrees(math.atan2(uy, ux))) + jig
            q = quad(x, y, W0, D0, turn)
            if not _within(A0, q, 0.4) or any(_apart(t[1], q) < max(t[2], 0.9) for t in room.taken) \
                    or any(_to_line(P, x, y) < half + 0.5 for _w, P, half in room.lines for x, y in q):
                continue
            c, s = (q[1][0] - q[0][0]) / W0, (q[1][1] - q[0][1]) / W0
            for ix in range(nx):
                for iy in range(ny):
                    jx, jy, jt, gone = r.between(-0.03, 0.03), r.between(-0.03, 0.03), r.between(-1.5, 1.5), r.chance(0.12)
                    if gone:
                        continue
                    u, v = (ix + 0.5) * gx - W0 / 2 + jx, (iy + 0.5) * gy - D0 / 2 + jy
                    p["things"].append({"kind": kind, "x": r3(x + c * u - s * v), "y": r3(y + s * u + c * v), "turn": r3(turn + jt), "up": 0, "look": ""})
            room.add("goods in store", q, 0.4)
            break


def _masts(room: _Room, spots, height: float, fence, p: dict, left: list) -> None:
    lost = 0
    for x, y, face in spots:
        for dx, dy in ((0, 0), (3, 0), (-3, 0), (0, 3), (0, -3), (6, 0), (-6, 0), (0, 6), (0, -6), (9, 0), (-9, 0)):
            q = quad(x + dx, y + dy, 0.8, 0.8)
            if all(_apart(t[1], q) >= 0.6 for t in room.taken) and (not fence or _within(fence, q, 0.8)):
                x, y = x + dx, y + dy
                break
        else:
            lost += 1
            continue
        p["things"].append({"kind": "LAMP_MAST", "x": r3(x), "y": r3(y), "turn": r3(face), "up": 0, "look": "", "height": height})
        room.add("a mast", q, 0.3)
    if lost:
        _left(left, "masts", "{n} light masts would stand in the way", n=(lost, "count"))


def _blobs(p: dict, what: str, rows) -> None:
    p["plants"].setdefault(what, []).extend([r3(x), r3(y), r3(rad), r3(much)] for x, y, rad, much in rows)


def _belt(r: G.Rng, a, b, off: tuple, rad: tuple, gap: float, much: float = 1.0) -> list:
    """A row of rounded clumps from ``a`` to ``b``, ``off`` m to its right, now and then a gap in it."""
    L = math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2)
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    out, s = [], 0.0
    while s <= L:
        rr, o = r.between(*rad), r.between(*off)
        if not r.chance(gap):
            out.append((a[0] + ux * s + uy * o, a[1] + uy * s - ux * o, rr, much * r.between(0.7, 1.0)))
        s += rr * r.between(1.1, 1.6)
    return out


def _woods(r: G.Rng, p: dict, half: float, clear: float, n: int, y=None) -> None:
    """Woods and single clumps further off."""
    for _k in range(n):
        for _t in range(12):
            x, yy = r.between(-0.92, 0.92) * half, (r.between(-0.92, 0.92) if y is None else r.between(*y)) * half
            if math.sqrt(x * x + yy * yy) > clear:
                break
        else:
            continue
        kind = "conifers" if r.chance(0.3) else "trees"
        m = r.pick((1, 2, 3, 4))
        _blobs(p, kind, [(x + r.between(-16, 16), yy + r.between(-12, 12), r.between(8, 17), r.between(0.7, 1.0)) for _ in range(m)])
        _blobs(p, "bushes", [(x + r.between(-20, 20), yy + r.between(-16, 16), r.between(4, 8), r.between(0.4, 0.9)) for _ in range(m)])


def _how_many(r: G.Rng, fixed: dict, few: tuple, many: tuple) -> int:
    how = fixed.get("trees") or r.weighted((("few", 1), ("many", 2)))
    return {"none": 0, "few": r.pick(few), "many": r.pick(many)}[how]


def _country_road(r: G.Rng, half: float, y: float, sway: float, tilt: float) -> list:
    """A road from the left edge to the right one, nearly straight past the middle."""
    xs = (-1.0, -0.62, -0.22, 0.22, 0.62, 1.0)
    out = []
    for k, x in enumerate(xs):
        far = abs(x) > 0.3
        out.append([r3(x * half), r3(y + tilt * x * half * (1 if far else 0.4) + (r.between(-sway, sway) if far else r.between(-2, 2)))])
    return out


def _worn(r: G.Rng, p: dict, rows) -> None:
    """Bare and muddy patches where people drive: (x, y, radius, slot, how much)."""
    p["paint"].extend([slot, r3(x + r.between(-0.6, 0.6)), r3(y + r.between(-0.6, 0.6)), r3(rad * r.between(0.75, 1.25)), r3(much)]
                      for x, y, rad, slot, much in rows)


# ---------------------------------------------------------------------------------------------------- the three kinds

def _yard(p: dict, r: G.Rng, size: str, number: int, spot: tuple, fixed: dict, left: list) -> None:
    half = p["ground"]["width"] / 2
    lx, ly = spot
    kind = fixed.get("hall") or r.weighted({"S": (("small", 2), ("machine", 3)), "M": (("machine", 3), ("fabrication", 4), ("warehouse", 1)),
                                            "L": (("fabrication", 3), ("assembly", 3), ("warehouse", 2))}[size])
    hs = {"S": "S", "M": "S" if kind not in ("small", "shed") else "L", "L": "M" if kind not in ("assembly", "shipyard") else "S"}[size]
    main = _hall(kind, hs, number, (0, -1), "Main hall")
    side = r.pick((-1, 1))                               # the machine stands on this side of the lane from gate to door
    lane = max(main.main[3] / 2, 3.0) + 1.0
    lx0 = r3(-side * (lx / 2 + lane + r.stepped(1.5, 5, 0.5)))
    front = ly / 2 + r.stepped(9, 15, 1)
    south = -(ly / 2 + r.stepped(9, 17, 1))
    main.x, main.y = r3(lx0 - main.main[0]), r3(front + main.d / 2)
    room = _Room(spot)
    room.hall(main)
    room.add("the way to the door", rect(lx0 - lane, south - 1, lx0 + lane, front), 0.3)
    x0 = min(main.x - main.w / 2 - r.stepped(6, 13, 1), lx0 - lane - 3, -lx / 2 - 5)
    x1 = max(main.x + main.w / 2 + r.stepped(6, 13, 1), lx0 + lane + 3, lx / 2 + 5)
    north = main.y + main.d / 2 + r.stepped(5, 12, 1)
    halls = [main]
    # the store: beside the hall, or over the lane from the machine with its doors to it
    if fixed.get("store", r.chance(0.8)):
        sk = r.pick(("small", "small", "shed")) if size == "S" else r.pick(("small", "machine", "warehouse") if size == "L" else ("small", "small", "machine"))
        ss = "L" if sk == "shed" else "S" if sk in ("machine", "warehouse") else r.pick(("S", "M", "L"))
        st = _hall(sk, ss, number + 101, (side, 0), "Store")
        x = lx0 - side * (lane + 7.0 + st.w / 2)
        if st.d <= front - south - 9.0 and r.chance(0.6):
            st.x, st.y = r3(x), r3(south + 5.0 + r.between(0.0, 1.0) * (front - south - 9.0 - st.d) + st.d / 2)
        else:
            st = _hall(sk, ss, number + 101, (0, -1), "Store")
            s2 = r.pick((-1, 1))
            st.x = r3(main.x + s2 * (main.w / 2 + r.stepped(5, 9, 1) + st.w / 2))
            st.y = r3(front + r.stepped(0, 5, 1) + st.d / 2)
        halls.append(st)
        x0, x1 = min(x0, st.x - st.w / 2 - 5), max(x1, st.x + st.w / 2 + 5)
        north = max(north, st.y + st.d / 2 + 5)
        room.hall(st)
    want = fixed.get("containers", r.pick({"S": (1, 2, 3), "M": (3, 4, 5, 6), "L": (5, 6, 8, 10)}[size]))
    far = side * (lx / 2 + r.stepped(5, 8, 1))           # a block of containers beyond the machine, their ends to the lane
    if side > 0:
        x1 = max(x1, far + BOX[0] + 4)
    else:
        x0 = min(x0, -(-far + BOX[0] + 4))
    x0, x1 = r3(x0), r3(x1)
    # the fence: never a plain rectangle
    n0, n1 = north, north + r.stepped(0, 10, 2)
    if r.chance(0.5):
        n0, n1 = n1, n0
    F = [(x0, south), (x1, south), (x1, n1), (x0, n0)]
    cut = r.stepped(7, 14, 1)
    c = 1 if side > 0 else 0                             # a corner cut off at the front, on the machine's side
    if r.chance(0.6):
        F = F[:c] + ([(x1 - cut, south), (x1, south + cut * 0.8)] if c else [(x0, south + cut * 0.8), (x0 + cut, south)]) + F[c + 1:]
    F = [(r3(a), r3(b)) for a, b in F]
    x_in = x1 - 1.0 - BOX[0] if side > 0 else x0 + 1.0
    rows = [(x_in + 0.0 if side < 0 else x_in - 1.0, y, (1, 0), 1) for y in np.arange(-ly / 2 + 1, front - 2, BOX[1] + 0.35).tolist()]
    rows += [(x0 + 3.0, n0 - 3.0 if n0 <= n1 else n1 - 3.0, (1, 0), 6)]
    rows += [(lx0 + side * (lane + 2.0) if side > 0 else x0 + 2.5, south + 3.0, (1, 0), 3)]
    _containers(G.Rng(number, "yard containers"), room, rows, want, F, p, left, "containers" in fixed)
    masts = [(x0 + 2.2, south + 2.2 + (cut if c == 0 else 0), 45), (x1 - 2.2, south + 2.2 + (cut if c else 0), 135), (x1 - 2.2, n1 - 3, 225),
             (x0 + 2.2, n0 - 3, 315), (lx0 + side * (lane + 1.2), front - 2.5, 270)]
    _masts(room, masts, 10.0 if size == "S" else 12.0, F, p, left)
    for h in halls:
        _clutter(r, room, h, r.pick((2, 3, 4)), F, p)
    _stores(G.Rng(number, "yard stores"), room, F, {"S": 3, "M": 6, "L": 9}[size], 1.6, p)
    # outside: the country road, the way in
    cars = fixed.get("parking", r.chance(0.85))
    d = r.stepped(42, 52, 2) if cars else r.stepped(30, 44, 2)
    ry = south - d
    road = _country_road(r, half, ry, 14.0, r.between(-0.08, 0.08))
    ps = r.pick((-1, 1))                                 # the car park lies on this side of the way in, which bends the other way
    gx = r3(lx0 - ps * r.between(1, 14))
    at = _on(road, gx)
    site = [[gx, r3(at)], [r3(gx + (lx0 - gx) * 0.45), r3(at + (south - 14 - at) * 0.5)], [lx0, r3(south - 14)], [lx0, r3(south - 2.6)]]
    gate = r.stepped(7.0, 9.0, 0.5)
    p["halls"] = [{**h.data(), "level": FLOOR} for h in halls]
    p["pieces"].append(_piece("ground_pad", PADS, outline=_pts(grown(F, 2.0)), plane=[TOP, 0.0, 0.0], bank=3.0))
    slab = _slab_with_gate(grown(F, -1.1), lx0, gate / 2 + 0.6, south - 3.0)
    p["pieces"].append(_piece("surface", SLAB, outline=_pts(slab), surface="concrete", plane=[TOP, 0.0, 0.0], drain="channel", fall=0.0,
                              at=[0.0, r3(ly / 2 + 3.5)], axis=[1.0, 0.0], pitch=r3(ly + 9.0)))
    p["roads"] = [{"id": ROAD, "kind": "road", "points": road}, {"id": SITE, "kind": "yard", "points": site, "joins": [ROAD, ""],
                                                                "width": 6.5, "pins": [[2, TOP - 0.03], [3, TOP]]}]
    if fixed.get("fence", True):
        P = list(F)
        i = next(k for k in range(len(P)) if P[k][1] == P[(k + 1) % len(P)][1] == south)
        P = P[i:] + P[:i]
        p["pieces"].append(_piece("fence", FENCE, points=_pts(P), closed=True, style="mesh", height=2.0,
                                  gates=[[r3(lx0 - P[0][0]), gate, "slide", r.pick((1.0, 1.0, 0.85))]]))
    if cars:
        n = {"S": 8, "M": 12, "L": 18}[size]
        L = r3(n * 2.5 + 3.0)
        w = 17.0
        cx, cy = lx0 + ps * (3.25 + 0.9 + L / 2), south - 4.5 - w / 2
        q = quad(cx, cy, L, w)
        low = max(_on(road, x) for x in (cx - L / 2, cx, cx + L / 2))
        if cy - w / 2 < low + 5.0 + 3.0 or min(_to_line(_curve(site), x, y) for x, y in q) < 3.25 + 0.6:
            _left(left, "parking", "The car park does not fit between the fence and the road", "parking" in fixed)
        else:
            p["parking"] = {"x": r3(cx), "y": r3(cy), "length": L, "width": w, "way_in": [r3(cx - ps * L / 2), r3(cy)],
                            "fill": r3(r.between(0.45, 0.8)), "seed": number}
    n = _how_many(r, fixed, (1, 2, 3), (6, 8, 10))
    if n:
        ne, nw = (x1 + 3, n1 + 3), (x0 - 3, n0 + 3)
        _blobs(p, "trees", _belt(r, nw, ne, (-20, -10), (7, 12), 0.15 if n > 3 else 0.5))
        if n > 3 or r.chance(0.5):
            s = r.pick((-1, 1))
            a, b = ((x1 + 3, south), ne) if s > 0 else (nw, (x0 - 3, south))
            _blobs(p, "trees", _belt(r, a, b, (9, 17), (6, 10), 0.3))
            _blobs(p, "bushes", _belt(r, a, b, (4, 9), (2.5, 4.5), 0.35, 0.8))
        _blobs(p, "bushes", _belt(r, (-half * 0.95, ry - 9), (half * 0.95, ry - 9), (0, 4), (2.5, 5.0), 0.35, 0.9))
        _woods(r, p, half, max(x1, -x0, north, -south) + 40, n)
    _worn(r, p, [(lx0 + s * 4.6, south - 4 - k * 3.1, 1.6, r.pick((1, 6)), 0.8) for s in (-1, 1) for k in range(6)]
          + [(r.between(x0, x1), n0 + 2.5, 2.2, 1, 0.6) for _ in range(6)]
          + [(x0 - 2.2 if r.chance(0.5) else x1 + 2.2, r.between(south, north), 1.8, r.pick((1, 6)), 0.6) for _ in range(8)])
    p["outline"] = _pts(F)
    p["flat"] = r3(max(math.sqrt(x * x + y * y) for x, y in F) + 6.0)
    p["hills"] = {"amp": r3(r.between(2.0, 4.5)), "scale": r3(r.between(75, 110)), "seed": number}


def _slab_with_gate(inner, x: float, half: float, out: float) -> list:
    """The slab inside the fence with a tongue out through the gate."""
    k = max(range(len(inner)), key=lambda i: (-(inner[i][1] + inner[(i + 1) % len(inner)][1]), -abs(inner[i][1] - inner[(i + 1) % len(inner)][1])))
    y = inner[k][1]
    return inner[:k + 1] + [(x - half, y), (x - half, out), (x + half, out), (x + half, y)] + inner[k + 1:]


def _on(road, x: float) -> float:
    """The road's middle at x (its line is a graph over x)."""
    P = _curve(road, 0.5)
    return float(np.interp(x, P[:, 0], P[:, 1]))


def _quay(p: dict, r: G.Rng, size: str, number: int, spot: tuple, fixed: dict, left: list) -> None:
    """Laid out with the water to the south; ``make`` turns it so that the water lies at +y, as a beach's."""
    half = p["ground"]["width"] / 2
    lx, ly = spot
    kind = fixed.get("hall") or r.weighted({"S": (("machine", 2), ("warehouse", 2)), "M": (("fabrication", 3), ("warehouse", 3)),
                                            "L": (("fabrication", 2), ("assembly", 2), ("shipyard", 1), ("warehouse", 2))}[size])
    hs = "S" if kind != "small" else "L"
    main = _hall(kind, hs, number, (0, -1), "Quay hall")
    side = r.pick((-1, 1))
    lane = max(main.main[3] / 2, 3.0) + 1.0
    lx0 = r3(-side * (lx / 2 + lane + r.stepped(1.5, 5, 0.5)))
    yq = r3(-(ly / 2 + r.stepped(7, 11, 1)))
    front = ly / 2 + r.stepped(9, 16, 1)
    main.x, main.y = r3(lx0 - main.main[0]), r3(front + main.d / 2)
    room = _Room(spot)
    room.hall(main)
    room.add("the edge of the quay", rect(-half, yq - 1, half, yq + 5.5), 0.0)
    gs = r.pick((-1, 1))                                 # the road comes in past this end of the hall
    x0, x1 = min(main.x - main.w / 2, -lx / 2), max(main.x + main.w / 2, lx / 2)
    gx = r3(main.x + gs * (main.w / 2 + r.stepped(7, 12, 1)))
    want = fixed.get("containers", r.pick({"S": (3, 4, 5, 6), "M": (6, 8, 9, 10), "L": (9, 12, 15)}[size]))
    x0, x1 = min(x0, gx - 6) - r.stepped(8, 20, 2), max(x1, gx + 6) + r.stepped(8, 20, 2)
    x1, x0 = max(x1, lx / 2 + 9 + BOX[0] * 2), min(x0, -lx / 2 - 9 - BOX[0] * 2)
    x0, x1 = r3(max(x0, -half + 45)), r3(min(x1, half - 45))
    north = r3(main.y + main.d / 2 + r.stepped(6, 11, 1))
    room.add("the way in", rect(gx - 4.5, front - 6, gx + 4.5, north + 1), 0.3)
    F = [(x0, yq), (x1, yq), (x1, north), (x0, north)]
    rows = []
    for s in r.pick(((1, -1), (-1, 1))):
        if s > 0:
            n = int((x1 - 2.0 - (lx / 2 + 5.0)) / (BOX[0] + 1.1))
            xs = x1 - 2.0 - n * (BOX[0] + 1.1)
        else:
            n = int((-lx / 2 - 5.0 - (x0 + 2.0)) / (BOX[0] + 1.1))
            xs = x0 + 2.0
        rows += [(xs, yq + 8.0 + k * (BOX[1] + 0.5), (1, 0), min(n, 4)) for k in range(3)]
    _containers(G.Rng(number, "quay containers"), room, rows, want, None, p, left, "containers" in fixed)
    ax = np.linspace(x0 + 6, x1 - 6, max(3, int((x1 - x0) / 34))).tolist()
    _masts(room, [(x, front - 1.5, 270) for x in ax], 14.0, None, p, left)
    _clutter(r, room, main, r.pick((3, 4, 5)), None, p)
    _stores(G.Rng(number, "quay stores"), room, rect(x0, yq + 5.0, x1, north), {"S": 4, "M": 7, "L": 10}[size], 1.8, p)
    top = r.pick((1.8, 2.2, 2.6, 3.0))
    deep = top + r.pick((5.0, 6.0, 7.0))
    p["halls"] = [{**main.data(), "level": FLOOR}]
    bank = 2.0
    q0, q1 = max(x0 - 22, -half + 14), min(x1 + 22, half - 14)
    p["pieces"].append(_piece("ground_pad", PADS, outline=_pts(rect(x0 - 3, yq + 1.0, x1 + 3, north + 3)), plane=[TOP - 0.01, 0.0, 0.0], bank=3.0, margin=1.0))
    p["pieces"].append(_piece("quay", QUAY, points=[[r3(q0), yq], [r3(q1), yq]], water="right", top=QUAY_TOP, depth=r3(deep), level=r3(-top), bank=bank,
                              bollards=r.pick((15.0, 20.0, 25.0)), fenders=r.pick((7.5, 10.0)), ladders=30.0, wall=r.pick(("concrete", "concrete", "sheet"))))
    inner = rect(x0 + 1.0, yq + 1.5, x1 - 1.0, north - 1.0)
    gate = r.stepped(7.0, 9.0, 0.5)
    slab = inner[:3] + [(gx + gate / 2 + 0.6, north - 1.0), (gx + gate / 2 + 0.6, north + 3.0), (gx - gate / 2 - 0.6, north + 3.0),
                        (gx - gate / 2 - 0.6, north - 1.0)] + inner[3:]
    p["pieces"].append(_piece("surface", SLAB, outline=_pts(slab), surface="concrete", plane=[TOP, 0.0, 0.0], drain="channel", fall=0.0,
                              at=[0.0, r3(ly / 2 + 3.5)], axis=[1.0, 0.0], pitch=r3(ly + 9.0)))
    d = r.stepped(26, 40, 2)
    ry = north + d
    road = _country_road(r, half, ry, 10.0, r.between(-0.06, 0.06))
    jx = r3(gx + r.between(-0.12, 0.12) * d)
    at = _on(road, jx)
    short = max(north + 13.0 + 16.0 - at, 0.0)             # room for the way in to leave the road square and bend
    road = [[x, r3(y + short)] for x, y in road]
    ry, at = ry + short, at + short
    site = [[jx, r3(at)], [r3(jx + (gx - jx) * 0.5), r3(at + (north + 13 - at) * 0.5)], [gx, r3(north + 13)], [gx, r3(north + 2.6)]]
    p["roads"] = [{"id": ROAD, "kind": "road", "points": road}, {"id": SITE, "kind": "yard", "points": site, "joins": [ROAD, ""],
                                                                "width": 6.5, "pins": [[2, TOP - 0.03], [3, TOP]]}]
    if fixed.get("fence", True):
        P = [(x1, yq + 2.2), (x1, north), (x0, north), (x0, yq + 2.2)]
        p["pieces"].append(_piece("fence", FENCE, points=_pts(P), closed=False, style="mesh", height=2.0,
                                  gates=[[r3(north - yq - 2.2 + x1 - gx), gate, "slide", 1.0]]))
    n = _how_many(r, fixed, (1, 2, 3), (6, 8, 10))
    if n:
        _blobs(p, "trees", _belt(r, (-half * 0.9, ry + 10), (half * 0.9, ry + 10), (-14, -4), (7, 12), 0.25 if n > 3 else 0.6))
        _blobs(p, "bushes", _belt(r, (x0 - 4, north + 6), (gx - 12, north + 6), (-3, 1), (2.5, 4.5), 0.35, 0.8) if gx - 12 - x0 > 12 else [])
        _blobs(p, "bushes", _belt(r, (gx + 12, north + 6), (x1 + 4, north + 6), (-3, 1), (2.5, 4.5), 0.35, 0.8) if x1 - gx - 12 > 12 else [])
        for s in (-1, 1):
            e = x1 if s > 0 else x0
            _blobs(p, "bushes", [(e + s * r.between(10, 0.8 * (half - abs(e))), yq + r.between(9, 40), r.between(3, 6), 0.8) for _ in range(5)])
        _woods(r, p, half, 0.0, n, ((ry + 24) / half, 1.6))
    _worn(r, p, [(gx + s * 4.6, north + 4 + k * 3.1, 1.6, r.pick((1, 6)), 0.8) for s in (-1, 1) for k in range(5)]
          + [(r.pick((x0 - 2, x1 + 2)), r.between(yq + 4, north), 1.8, r.pick((1, 6)), 0.6) for _ in range(8)])
    p["outline"] = _pts(F)
    p["flat"] = 0.0
    p["shore"] = {"y": yq, "top": top, "deep": r3(deep), "x0": r3(q0), "x1": r3(q1), "inland": r3(ry + 14), "seed": number,
                  "amp": r3(r.between(3.0, 7.0)), "scale": r3(r.between(80, 120)), "half": half}


def _field(p: dict, r: G.Rng, size: str, number: int, spot: tuple, fixed: dict, left: list) -> None:
    half = p["ground"]["width"] / 2
    lx, ly = spot
    kind = fixed.get("hall") or r.weighted((("shed", 3), ("small", 2)))
    hs = {"S": "M", "M": "L", "L": "L"}[size] if kind == "shed" else {"S": "S", "M": "S", "L": "M"}[size]
    side = r.pick((-1, 1))
    shed = _hall(kind, hs, number, (0, -1), "Shed" if kind == "shed" else "Workshop")
    shed.x = r3(side * (lx / 2 + r.stepped(5, 10, 1) + shed.w / 2))
    y_front = r3(r.between(-0.1, 0.45) * ly + 2.0)
    shed.y = r3(y_front + shed.d / 2)
    room = _Room(spot)
    room.hall(shed)
    dx, dy = shed.door_at()
    if side > 0:
        x0, x1 = -lx / 2 - 4, max(shed.x + shed.w / 2 + 3, dx + 5)
    else:
        x0, x1 = min(shed.x - shed.w / 2 - 3, dx - 5), lx / 2 + 4
    y0, y1 = min(-ly / 2 - 4, dy - 10), max(ly / 2 + 4, shed.y + shed.d / 2 + 3)
    G0 = rect(x0, y0, x1, y1)
    # a gravel yard with an edge nobody drew: corners cut, sides bulging out
    ol = []
    for i in range(4):
        a, b = G0[i], G0[(i + 1) % 4]
        L = math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2)
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        for f in (0.12, 0.38, 0.64, 0.88):
            o = r.between(0.2, 1.8)
            ol.append((r3(a[0] + ux * f * L + uy * o), r3(a[1] + uy * f * L - ux * o)))
    d = r.stepped(24, 42, 2)
    ry = y0 - d
    what = r.pick(("road", "lane", "lane"))              # a road's bends are wide, a lane's follow the hills
    road = _country_road(r, half, ry, (0.05 if what == "road" else 0.11) * half, r.between(-0.14, 0.14))
    jx = r3(dx + r.between(-0.3, 0.3) * d)
    at = _on(road, jx)
    end = r3(y0 + 3.0)
    track = [[jx, r3(at)], [r3(jx + (dx - jx) * 0.4), r3(at + (y0 - 8 - at) * 0.5)], [dx, r3(y0 - 6)], [dx, end]]
    p["halls"] = [{**shed.data(), "level": S.STEP_DOWN}]
    p["pieces"].append(_piece("ground_pad", PADS, outline=_pts(grown(G0, 1.5)), plane=[0.0, 0.0, 0.0], bank=3.0, margin=2.0, slot=-1))
    p["pieces"].append(_piece("surface", GRAVEL, outline=_pts(ol), surface="gravel", plane=[0.0, 0.0, 0.0], drain="channel", fall=0.0, at=[0.0, 0.0],
                              axis=[1.0, 0.0], ragged=1.2))
    p["roads"] = [{"id": ROAD, "kind": what, "points": road},
                  {"id": TRACK, "kind": r.pick(("farm", "track")), "points": track, "joins": [ROAD, ""], "pins": [[2, -0.02], [3, 0.0]]}]
    _clutter(r, room, shed, r.pick((1, 2, 3)), None, p)
    room.road("the track", track, 2.0)
    _stores(G.Rng(number, "field stores"), room, G0, {"S": 1, "M": 2, "L": 3}[size], 0.6, p)
    p["hills"] = {"amp": r3(r.between(9.0, 15.0)), "scale": r3(r.between(75, 115)), "seed": int(r.between(1, 999999))}
    p["flat"] = r3(max(max(math.sqrt(x * x + y * y) for x, y in G0) * 0.9, 0.75 * math.sqrt(jx * jx + at * at)))   # (the track stays gentle)
    clear = [(*grown(G0, 6.0),)]
    if fixed.get("pond", r.chance(0.65)):
        got = _pond_place(p, r, half, clear, road, track)
        if got is None:
            _left(left, "pond", "There is no level place for a pond", "pond" in fixed)
        else:
            p["pond"] = got
    n = _how_many(r, fixed, (3, 4, 5), (12, 15, 18))
    if n:
        _woods(r, p, half, max(-x0, x1, y1, -y0) + 26, n)
        _blobs(p, "trees", _belt(r, (x1 + 2, y1 + 8), (x0 - 2, y1 + 8), (6, 14), (5, 9), 0.4))
        _blobs(p, "bushes", _belt(r, (-half * 0.95, ry + 9), (half * 0.95, ry + 9), (0, 3), (2.0, 4.0), 0.5, 0.9))
        _blobs(p, "bushes", [(shed.x + side * (shed.w / 2 + r.between(4, 8)), shed.y + r.between(-4, 8), r.between(2.5, 4), 0.9) for _ in range(3)])
        if p.get("pond"):
            px, py, pr = p["pond"]["x"], p["pond"]["y"], p["pond"]["r"]
            _blobs(p, "bushes", [(px + (pr + 5) * c, py + (pr + 5) * s, 3.5, 0.9) for c, s in ((0.8, 0.6), (-0.6, 0.8), (-0.96, -0.28))])
    _blobs(p, "rocks", [(r.between(-0.7, 0.7) * half, r.between(-0.7, 0.7) * half, r.between(4, 9), r.between(0.3, 0.6)) for _ in range(r.pick((3, 4, 5)))])
    _worn(r, p, [(r.between(x0, x1), r.pick((y0 - 1, y1 + 1)), 1.9, r.pick((1, 6)), 0.6) for _ in range(9)] + [(dx + r.between(-4, 4), y0 - 3 - k * 2.5, 1.4, 6, 0.6) for k in range(5)])
    p["outline"] = _pts(G0)


def _hills_at(p: dict, x, y):
    h = p["hills"]
    x, y = np.asarray(x, float), np.asarray(y, float)
    return h["amp"] * T.fbm(x, y, h["scale"], 4, h["seed"])


def _pond_place(p, r, half, clear, road, track) -> dict | None:
    """The lowest and flattest of some places off the roads and the yard, or None."""
    rp, tp = _curve(road, 2.0), _curve(track, 2.0)
    best = None
    for _k in range(40):
        x, y, rad = r.between(-0.75, 0.75) * half, r.between(-0.75, 0.75) * half, r.between(9, 15)
        if any(_apart(_ccw(q), quad(x, y, 2 * rad, 2 * rad)) < 8 for q in clear) or min(_to_line(rp, x, y), _to_line(tp, x, y)) < rad + 16:
            continue
        a = np.arange(8) * (math.pi / 4)
        z = _hills_at(p, x + rad * 1.2 * np.round(np.cos(a), 6), y + rad * 1.2 * np.round(np.sin(a), 6))
        slope = float(z.max() - z.min())
        key = round(slope, 2)
        if key < 1.8 and (best is None or key < best[0]):
            best = (key, x, y, rad)
    if best is None:
        return None
    _s, x, y, rad = best
    ol = []
    for k in range(14):
        a = 2 * math.pi * k / 14
        q = rad * r.between(0.78, 1.18)
        ol.append([r3(x + 1.25 * q * math.cos(a)), r3(y + 0.85 * q * math.sin(a))])
    return {"x": r3(x), "y": r3(y), "r": r3(rad), "outline": ol, "depth": r3(r.between(1.0, 1.8))}


_MAKERS = {"yard": _yard, "quay": _quay, "field": _field}


# ----------------------------------------------------------------------------------------------------------------------
# make, and what is wrong with a plan
# ----------------------------------------------------------------------------------------------------------------------

def read_fixed(kind: str, fixed: dict | None) -> dict:
    """What the user holds, checked: unknown things and things of another kind are left away, wrong values refused."""
    out = {}
    for w in wishes(kind):
        v = (fixed or {}).get(w.key)
        if v is None:
            continue
        if w.what == "tick":
            out[w.key] = bool(v)
        elif w.what == "count":
            if isinstance(v, bool) or not isinstance(v, int) or not w.lo <= v <= w.hi:
                raise AreaGenError(f"{w.words}: a whole number from {w.lo} to {w.hi}.")
            out[w.key] = v
        else:
            allowed = _HALL[kind] if w.key == "hall" else [c[0] for c in w.choices]
            if v not in allowed:
                raise AreaGenError(f"{w.words}: this choice does not go with {WORDS[kind].lower()}.")
            out[w.key] = v
    return out


def halls_for(kind: str) -> tuple:
    return _HALL[kind]


def spot_for(size: str, machine=None) -> tuple:
    """The free place's length and width: the size's own, longer where the machine (length, width) needs it."""
    a, b = SPOT[size]
    if machine:
        a, b = (max(s, math.ceil(float(m) + 2 * AROUND)) for s, m in zip((a, b), machine))
    if a > SPOT_MOST[0] or b > SPOT_MOST[1]:
        raise AreaGenError(f"This machine is too big for a generated area: its free place would be more than {SPOT_MOST[0]:.0f} x "
                           f"{SPOT_MOST[1]:.0f} m.")
    return float(a), float(b)


def make(kind: str = "yard", size: str = "M", number: int = 1, spot=None, fixed: dict | None = None, rules: int = RULES) -> Plan:
    """The plan of ``kind`` and ``size`` from its number round a free place of ``spot`` (length, width; None = the size's)."""
    if not isinstance(rules, int) or isinstance(rules, bool) or not 1 <= rules <= RULES:
        raise AreaGenError("This area was generated by a newer version of Fresing Render: update the app to generate it again.")
    if kind not in KINDS:
        raise AreaGenError("Pick a yard, a quay or a field.")
    if size not in SIZES:
        raise AreaGenError("An area is small, medium or large.")
    if isinstance(number, bool) or not isinstance(number, int) or not NUMBERS[0] <= number <= NUMBERS[1]:
        raise AreaGenError(f"An area's number is a whole number from {NUMBERS[0]} to {NUMBERS[1]}.")
    spot = spot_for(size) if spot is None else (float(spot[0]), float(spot[1]))
    keep = read_fixed(kind, fixed)
    wide = max(GROUND[size], 64.0 * math.ceil((max(spot) * 1.6 + 190.0) / 64.0))
    why = []
    for k in range(TRIES):
        p = {"rules": rules, "kind": kind, "size": size, "number": number, "spot": [r3(v) for v in spot], "fixed": keep,
             "ground": {"width": wide, "step": STEP if wide <= 512 else 1.0}, "hills": None, "flat": 0.0, "halls": [], "pieces": [], "roads": [],
             "things": [], "plants": {}, "paint": [], "pond": None, "parking": None, "shore": None, "outline": []}
        left: list = []
        _MAKERS[kind](p, G.Rng(number, f"{kind} {size}" + (f" {k}" if k else "")), size, number, spot, keep, left)
        why = faults(p)
        if not why:
            break
    else:
        raise AreaGenError(f"No {WORDS[kind].lower()} with these settings holds together ({why[0]}): take another number or let go of something.")
    if kind == "quay":
        turned(p, 2)
    p["left_out"] = [[e.code, e.sentence(), e.asked] for e in left]
    return Plan(json.loads(json.dumps(p)), left)


def turned(p: dict, q: int) -> None:
    """The plan turned ``q`` quarter turns about the machine's place, in place."""
    def go(pt):
        a, b = _rot(pt, q)
        return [r3(a), r3(b)]

    def all_of(ps):
        return [go(v) for v in ps]
    for h in p["halls"]:
        h["at"], h["box"], h["turn"] = go(h["at"]), all_of(h["box"]), (h["turn"] + 90 * q) % 360
        h["ways"] = [all_of(w) for w in h["ways"]]
    for s in p["pieces"]:
        for k in ("outline", "points"):
            if k in s:
                s[k] = all_of(s[k])
        for k in ("at", "axis"):
            if k in s:
                s[k] = go(s[k])
    for r in p["roads"]:
        r["points"] = all_of(r["points"])
    for t in p["things"]:
        (t["x"], t["y"]), t["turn"] = go((t["x"], t["y"])), r3((t["turn"] + 90 * q) % 360)
    p["plants"] = {k: [[*go(b[:2]), *b[2:]] for b in rows] for k, rows in p["plants"].items()}
    p["paint"] = [[b[0], *go(b[1:3]), *b[3:]] for b in p["paint"]]
    p["outline"] = all_of(p["outline"])
    if p["parking"]:
        c = p["parking"]
        (c["x"], c["y"]), c["way_in"] = go((c["x"], c["y"])), go(c["way_in"])
        if q % 2:
            raise AreaGenError("A car park is not turned by a quarter")
    s = p["shore"]
    if s:
        if q % 4 != 2:
            raise AreaGenError("A quay's water lies at +y")
        s["y"], s["x0"], s["x1"], s["inland"] = -s["y"], -s["x1"], -s["x0"], -s["inland"]


def faults(p: dict) -> list:
    """What is wrong in a plan, in words (``[]``: nothing). The layouts ask it, the tests ask it a thousand times a kind."""
    out = []
    half = p["ground"]["width"] / 2
    lx, ly = p["spot"]
    spot = rect(-lx / 2, -ly / 2, lx / 2, ly / 2)
    boxes = [("the machine's place", spot)] + [(h["name"], _ccw([tuple(q) for q in h["box"]])) for h in p["halls"]]
    ways = [_ccw([tuple(q) for q in w]) for h in p["halls"] for w in h["ways"]]
    for i, (a, q) in enumerate(boxes):
        if any(abs(x) > half - 8 or abs(y) > half - 8 for x, y in q):
            out.append(f"{a} stands outside the ground")
        for b, o in boxes[i + 1:]:
            if _apart(q, o) < (1.0 if i == 0 else 2.0):
                out.append(f"{a} and {b} stand in each other")
    main = [w for h in p["halls"][:1] for w in h["ways"][:1]]
    for w in main:
        if _apart(_ccw([tuple(q) for q in w]), spot) < -1.0:
            out.append("the machine's place lies in front of the main door")
    for h in p["halls"]:
        for w in h["ways"]:
            for o in p["halls"]:
                if o is not h and _apart(_ccw([tuple(q) for q in w]), _ccw([tuple(q) for q in o["box"]])) < 0:
                    out.append(f"{o['name']} stands in front of a door of {h['name']}")
    lines = {r["id"]: (_curve(r["points"]), (r.get("width") or R.KINDS[r["kind"]].width) / 2) for r in p["roads"]}
    for rid, (P, w) in lines.items():
        for a, q in boxes:
            if any(_seg_in(q, P, w + 0.5)):
                out.append(f"{rid} runs through {a}")
    for r in p["roads"]:                                    # bends a lorry can take, a track one can drive up
        ln = R.new(r["kind"], r["points"]).line()
        if ln.tightest() < R.KINDS[r["kind"]].r_min:
            out.append(f"a bend in {r['id']} is too tight")
        if r["id"] == TRACK and p["hills"]:
            x, y = r["points"][0]
            z = float(_hills_at(p, x, y)) * float(T.smoothstep(p["flat"], p["flat"] + 30.0, math.sqrt(x * x + y * y)))
            if abs(z) > 0.07 * (math.dist(r["points"][0], r["points"][2]) - 3.5):
                out.append("the track is too steep")
    fence = next((s for s in p["pieces"] if s["kind"] == "fence"), None)
    if fence is not None:
        F = [tuple(q) for q in fence["points"]]
        along = A.along(F, fence["closed"])
        segs = list(zip(F, F[1:] + F[:1])) if fence["closed"] else list(zip(F, F[1:]))
        gates = [(g[0] - g[1] / 2, g[0] + g[1] / 2) for g in fence["gates"]]
        for i, (a, b) in enumerate(segs):
            L = along[i + 1] - along[i]
            for what, q in boxes:
                if _apart(q, [a, b, b]) < 1.0:
                    out.append(f"the fence runs through {what}")
            n = max(2, int(L * 4))
            f = np.linspace(0.0, 1.0, n)
            X, Y = a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])
            s = along[i] + f * L
            shut = np.ones(n, bool)
            for g0, g1 in gates:
                shut &= (s < g0) | (s > g1)
            for rid, (P, w) in lines.items():
                d = np.sqrt((X[:, None] - P[None, :, 0]) ** 2 + (Y[:, None] - P[None, :, 1]) ** 2).min(1)
                near = P[np.abs(P[:, 1] - a[1]).argmin()] if a[1] == b[1] else None
                lim = w if near is None else w - 0.01
                if (d[shut] < lim).any() and not (rid == SITE and abs(d[shut].min()) >= lim - 0.3):
                    out.append(f"the fence stands on {rid}")
        g = fence["gates"][0]
        i = min(max(int(np.searchsorted(along, g[0], side="right")) - 1, 0), len(segs) - 1)
        if g[0] - g[1] / 2 < along[i] + 0.5 or g[0] + g[1] / 2 > along[i + 1] - 0.5:
            out.append("the gate does not fit between two corners of the fence")
    low = {}
    for t in p["things"]:
        size = {"CONTAINER": BOX[:2], "LAMP_MAST": (0.5, 0.5), "PALLET": (1.2, 0.8), "IBC": (1.2, 1.0), "GAS_RACK": (1.1, 0.5)}[t["kind"]]
        q = quad(t["x"], t["y"], *size, t["turn"])
        name = t["kind"].lower().replace("_", " ")
        if _apart(spot, q) < 0.5:
            out.append(f"a {name} stands on the machine's place")
        if any(_apart(b, q) < 0.05 for _a, b in boxes[1:]):
            out.append(f"a {name} stands in a hall")
        if any(_apart(w, q) < 0.0 for w in ways):
            out.append(f"a {name} stands in a door's way")
        if any(_to_line(P, x, y) < w for P, w in lines.values() for x, y in q):
            out.append(f"a {name} stands on a road")
        if fence is not None and any(_apart(q, [a, b, b]) < 0.1 for a, b in segs):
            out.append(f"a {name} stands in the fence")
        if p["shore"] and any((y < p["shore"]["y"] + 2) if p["shore"]["y"] < 0 else (y > p["shore"]["y"] - 2) for _x, y in q):
            out.append(f"a {name} stands in the water")
        if t["up"]:
            if not any(_apart(o, q) < -2.0 for o in low.get(0, [])):
                out.append(f"a {name} stands on nothing")
        else:
            if any(_apart(o, q) < 0.05 for o in low.get(0, [])):
                out.append(f"a {name} stands in another thing")
            low.setdefault(0, []).append(q)
    if p["shore"]:
        s = p["shore"]
        if s["x1"] - s["x0"] < 4.4 * s["deep"]:
            out.append("the quay is too short")
        if s["x0"] < -half + 10 or s["x1"] > half - 10:
            out.append("the quay runs out of the ground")
    if p["pond"] and any(_to_line(P, p["pond"]["x"], p["pond"]["y"]) < p["pond"]["r"] + w for P, w in lines.values()):
        out.append("the pond lies on a road")
    c = p["parking"]
    if c:
        q = quad(c["x"], c["y"], c["length"], c["width"])
        if fence is not None and any(_apart(q, [a, b, b]) < 1.0 for a, b in segs) or any(_apart(q, b) < 2 for _a, b in boxes):
            out.append("the car park stands in something")
        if any(_seg_in(q, P, w - 0.2)[0] for P, w in lines.values()):
            out.append("the car park stands on a road")
    return out


def _seg_in(q, P, off: float) -> list:
    """[does a line of points come nearer than ``off`` to a convex outline]."""
    d = np.full(len(P), -np.inf)
    for i in range(len(q)):
        (ax, ay), (bx, by) = q[i - 1], q[i]
        L = math.sqrt((bx - ax) ** 2 + (by - ay) ** 2)
        d = np.maximum(d, (P[:, 0] - ax) * (by - ay) / L - (P[:, 1] - ay) * (bx - ax) / L)
    return [bool((d < off).any())]


# ----------------------------------------------------------------------------------------------------------------------
# the shore beside and beyond a quay
# ----------------------------------------------------------------------------------------------------------------------

BANK = 2.2                       # the stone bank's slope 1 : 2.2


@dataclass
class Shore:
    """The coast a quay stands in: land, a stone bank, the bed – on the terrain and beyond it (``coast.beyond`` asks
    ``height`` and ``grounds``). The water lies at +y."""
    data: dict
    at: tuple = (0.0, 0.0, 0.0)
    beyond = True

    @property
    def edge_depth(self) -> float:
        """With ``sea_level`` as ``coast.Coast`` says them: the two together are the water's depth."""
        return self.data["deep"]

    @property
    def sea_level(self) -> float:
        return -self.data["top"]

    def wet_at(self, x, y, z):
        return np.zeros(np.shape(x))

    def _own(self, x, y):
        return np.asarray(x, float) - self.at[0], np.asarray(y, float) - self.at[1]

    def _crest(self, x):
        """Where the bank begins: on the quay's line along the quay, wandering inland away from it."""
        s = self.data
        off = np.maximum(np.maximum(s["x0"] - x, x - s["x1"]), 0.0)
        n = T.fbm(x, 0.0 * x + 3.0, 60.0, 4, s["seed"] + 5)
        return s["y"] - T.smoothstep(0.0, 60.0, off) * (6.0 + 9.0 * n) - 0.004 * np.minimum(off, 2000.0)

    def height(self, x, y):
        x, y = self._own(x, y)
        s = self.data
        d = y - self._crest(x)                                        # metres out from the crest
        bed = -(s["deep"])
        bank = np.maximum(-np.maximum(d, 0.0) / BANK, bed)
        land = np.maximum(-d, 0.0)
        far = T.smoothstep(-s["inland"] - 6.0, -s["inland"] + 70.0, -y)
        side = T.smoothstep(18.0, 70.0, np.maximum(np.maximum(s["x0"] - x, x - s["x1"]), 0.0)) * T.smoothstep(5.0, 40.0, land)
        hill = s["amp"] * (0.35 + T.fbm(x, y, s["scale"], 4, s["seed"]))
        up = np.clip(far + 0.35 * side * (1.0 - far), 0.0, 1.0)
        far_down = T.smoothstep(900.0, 1800.0, np.maximum(np.abs(x), -y))
        rough = 0.22 * T.fbm(x, y, 2.3, 3, s["seed"] + 9) * T.smoothstep(0.2, 1.5, d) * T.smoothstep(-0.98 * s["deep"], -0.8 * s["deep"], bank)
        return np.where(d > 0, bank + rough, hill * up * (1.0 - 0.7 * far_down)) + self.at[2]

    def grounds(self, x, y):
        x, y = self._own(x, y)
        d = y - self._crest(x)
        out = np.zeros((T.SLOTS,) + np.shape(d))
        n = T.fbm(x, y, 5.0, 3, self.data["seed"] + 21)
        out[5] = T.smoothstep(-1.6, 0.0, d + 1.2 * n)
        out[1] = (1.0 - out[5]) * T.smoothstep(-5.0, -1.5, d + 2.0 * n) * 0.8
        deep = T.smoothstep(BANK * self.data["deep"] - 1.0, BANK * self.data["deep"] + 3.0, d)
        out[2] = deep
        out[5], out[1] = out[5] * (1.0 - deep), out[1] * (1.0 - deep)
        out[0] = np.maximum(1.0 - out.sum(0), 0.0)
        return out

    def world(self) -> float:
        """The scene's z of the water."""
        return self.at[2] - self.data["top"]

    @property
    def depth(self) -> float:
        """m of water over the bed."""
        return self.data["deep"] - self.data["top"]


# ----------------------------------------------------------------------------------------------------------------------
# the plan as what the app has
# ----------------------------------------------------------------------------------------------------------------------

@dataclass
class Built:
    t: T.Terrain
    ws: W.Workshop
    plants: dict                 # what (``PLANTS``) -> 0 … 1 per point of the terrain
    things: list                 # as the plan's, in the scene's metres, with "z"
    parking: dict | None         # the car park's settings
    shore: Shore | None
    said: list                   # what could not be put down on this ground, in words


def build(p: dict, at=(0.0, 0.0, 0.0), workshop: bool = True) -> Built:
    """The plan on its ground with the machine's place at ``at`` (its middle, the height of its feet)."""
    ax, ay, az = (float(v) for v in at)
    said = []

    def go(q):
        return (q[0] + ax, q[1] + ay)
    w = p["ground"]["width"]
    y_mid = 0.0
    shore = Shore(p["shore"], (ax, ay, az)) if p["shore"] else None
    if shore is not None:                                # less sea, more land
        y_mid = p["shore"]["y"] + 60.0 - w / 2
    t = T.Terrain.new(w, w, p["ground"]["step"], centre=(ax, ay + y_mid))
    X, Y = t.grid(t.whole())
    if shore is not None:
        t.base[...] = shore.height(X, Y)
        t.paint[...] = shore.grounds(X, Y)
    else:
        h = p["hills"]
        flat = T.smoothstep(p["flat"], p["flat"] + 30.0, np.sqrt((X - ax) ** 2 + (Y - ay) ** 2))
        t.base[...] = _hills_at(p, X - ax, Y - ay) * flat + az
    t.refresh_all()
    for slot, x, y, rad, much in p["paint"]:
        t.paint_dab(int(slot), x + ax, y + ay, rad, much, edge_noise=0.6, hardness=0.3)
    rows = []
    for s in p["pieces"]:
        s = copy.deepcopy(s)
        for k in ("outline", "points"):
            if k in s:
                s[k] = [list(go(q)) for q in s[k]]
        if "at" in s:
            s["at"] = list(go(s["at"]))
        if "plane" in s:
            s["plane"] = [s["plane"][0] + az, 0.0, 0.0]
        for k in ("top", "level"):
            if s["kind"] == "quay":
                s[k] += az
        rows.append(s)
    A.write(t, rows)
    if p["pond"]:
        ol = [go(q) for q in p["pond"]["outline"]]
        try:
            WA.add_body(t, WA.Pond(outline=tuple(ol), level=WA.pond_level(t, ol), depth=p["pond"]["depth"], id=POND))
        except T.TerrainError as e:
            said.append(f"There is no pond: {e}")
    for q in p["roads"]:
        more = {k: v for k, v in q.items() if k not in ("id", "kind", "points", "pins")}
        if "joins" in more:
            more["joins"] = tuple(more["joins"])
        if q.get("pins"):
            more.update(pins=tuple((int(i), float(z) + az) for i, z in q["pins"]), follow=False)
        try:
            R.add(t, R.new(q["kind"], [go(v) for v in q["points"]], id=q["id"], **more))
        except T.TerrainError as e:
            said.append(f"A road was left out: {e}")
    ws = W.Workshop()
    if workshop:
        for k, d in enumerate(p["halls"]):
            one = hall_workshop(d, (ax, ay, az))
            ws = one if k == 0 else H.put(ws, one)[0]
        S.sync(t, ws)
    plants = {}
    keep = t.keep(X, Y)
    for what, blobs in p["plants"].items():
        a = np.zeros(t.shape, np.float32)
        for x, y, rad, much in blobs:
            win = t.window(x + ax - rad, y + ay - rad, x + ax + rad, y + ay + rad)
            if win is None:
                continue
            d = np.sqrt((X[win] - x - ax) ** 2 + (Y[win] - y - ay) ** 2)
            a[win] = np.maximum(a[win], much * T.smoothstep(rad, 0.6 * rad, d))
        plants[what] = (a * keep).astype(np.float32)          # nothing grows on a slab, a road, in a wall
    grass = np.ones(t.shape, np.float32)
    if shore is not None:
        grass *= T.smoothstep(0.3, 1.2, t.h - shore.world()).astype(np.float32)
        for a in plants.values():
            a *= T.smoothstep(0.8, 1.6, t.h - shore.world()).astype(np.float32)
    plants["grass"] = (grass * keep).astype(np.float32)
    things = [{**q, "x": r3(q["x"] + ax), "y": r3(q["y"] + ay), "z": r3(az + q["up"] * BOX[2])} for q in p["things"]]
    if p["kind"] == "field":
        for q in things:
            q["z"] = r3(float(t.height(q["x"], q["y"])))
    park = None
    if p["parking"]:
        c = p["parking"]
        park = {**c, "x": c["x"] + ax, "y": c["y"] + ay, "way_in": list(go(c["way_in"]))}
    return Built(t, ws, plants, things, park, shore, said)


# ----------------------------------------------------------------------------------------------------------------------
# a road to a workshop that is there already ("Put this workshop on my terrain")
# ----------------------------------------------------------------------------------------------------------------------

def main_door(building: S.Building):
    """The apron of the widest door to the outside (``workshop_site.Apron``), or None: no door."""
    rows = [a for a in S.aprons(building) if not a.back]
    return max(rows, key=lambda a: (a.half_w, a.depth), default=None)


def way_to_door(t: T.Terrain, building: S.Building, rid: str = "", keep_off=()) -> dict:
    """The road from the nearest road (none: the nearest edge of the terrain) to the main door, round the building when the
    door faces away, and round what stands in the way (``keep_off``: outlines of car parks, other buildings, machines):
    {"kind", "points", "joins", "pins"} for ``roads.new`` – its last point on the apron's height."""
    a = main_door(building)
    if a is None:
        raise AreaGenError(f"{building.name} has no door to the outside: give it one first.")
    (ox, oy), (ux, uy) = a.origin, a.out
    end = (ox + ux * (a.depth - 0.3), oy + uy * (a.depth - 0.3))
    before = (ox + ux * (a.depth + 9.0), oy + uy * (a.depth + 9.0))
    turn = (ox + ux * (a.depth + 18.0), oy + uy * (a.depth + 18.0))
    x0, y0, x1, y1 = t.rect
    pts = [p for poly in building.polys for p in poly]
    bx = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
    wall = rect(bx[0] - 5.0, bx[1] - 5.0, bx[2] + 5.0, bx[3] + 5.0)
    round_ = rect(bx[0] - 16.0, bx[1] - 16.0, bx[2] + 16.0, bx[3] + 16.0)

    boxes = []                                            # (each outline's box with 4 m round it, half a road and a kerb)
    for ol in keep_off:
        xs, ys = [p[0] for p in ol], [p[1] for p in ol]
        b = rect(min(xs) - 4.0, min(ys) - 4.0, max(xs) + 4.0, max(ys) + 4.0)
        if any(_seg_in(b, np.array([p, q]), 0.0)[0] for p, q in ((end, before), (before, turn))):
            raise AreaGenError(f"There is no room for a road before the door of {building.name}: something stands there.")
        boxes.append(b)

    def free(p, q):
        f = np.linspace(0.0, 1.0, max(60, int(math.dist(p, q))))[:, None]
        P = np.asarray(p, float)[None] * (1 - f) + np.asarray(q, float)[None] * f
        return not any(_seg_in(w, P, 0.0)[0] for w in (wall, *boxes))

    starts = []
    for road in R.roads(t):
        if road.id == rid:
            continue
        P = _curve([q[:2] for q in road.points], 2.0)
        for q in P[::4]:
            starts.append((q[0], q[1], road))
    joined = bool(starts)
    if not joined:
        starts = [(x0 + 1, turn[1], None), (x1 - 1, turn[1], None), (turn[0], y0 + 1, None), (turn[0], y1 - 1, None)]
        starts = [s for s in starts if x0 < s[0] < x1 and y0 < s[1] < y1]
    if len(starts) > 60:                                  # the nearest ones: the way starts there anyway
        starts = sorted(starts, key=lambda s: (s[0] - turn[0]) ** 2 + (s[1] - turn[1]) ** 2)[:60]
    best = None
    round_ = [*round_, *(c for b in boxes for c in rect(b[0][0] - 7.0, b[0][1] - 7.0, b[2][0] + 7.0, b[2][1] + 7.0))]
    corners = [c for c in round_ if x0 + 5 < c[0] < x1 - 5 and y0 + 5 < c[1] < y1 - 5]
    ways = [[]] + [[c] for c in corners] + [[c, d] for c in corners for d in corners if c != d]
    for via in ways:                                      # nearest first round no corner, then round one, then two
        for sx, sy, road in starts:
            line = [(sx, sy), *via, turn]
            L = sum(math.dist(p, q) for p, q in zip(line[:-1], line[1:]))
            if (best is None or L < best[0]) and L > 6.0 and all(free(p, q) for p, q in zip(line[:-1], line[1:])):
                best = (L, line, road)
    if best is None:
        raise AreaGenError(f"There is no way for a road to the door of {building.name}: something is in front of it.")
    _L, line, road = best
    kind = "yard" if road is None or road.kind in ("road", "yard") else "track"
    line = [(r3(p[0]), r3(p[1])) for p in [*line, before, end]]
    n = len(line)
    z = float(a.z1)
    return {"kind": kind, "points": line, "joins": (road.id if road is not None else "", ""), "pins": ((n - 2, z - 0.02), (n - 1, z))}
