"""What may stand where in a real place, and what a building can wear (task 1021a): the rules every change of an AI goes through –
in the tools, at every laying and for a file. No Blender. Hand-over note: ``tasks/1021/WORLD-API.md``.

``Rules(book, gone)``: a thing stands inside the square, not in a street, a building, water, a fence or another thing, and not on the
way from a front door to the street; a fence crosses no street and no house and has a gate where it crosses such a way.
Every ``why_not…`` gives "" or one plain sentence; ``free_near`` the nearest place that is free.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import real_shapes as P
from . import world_looks as WLK
from .words import plural
from .world_names import Book, Cells, Piece, compass, to_segments

DOOR_WAY = 1.2             # m: the way from a door to the street that stays free
CLEAR = 0.15               # m between two things
SMALL = 1.0                # m: a thing no wider than this may stand on a pavement
PARTY = 0.5                # m: a wall this near another house has no windows
BAY_LEAST = 0.8            # m of wall per letter
EAVES_MOST = 60.0
LETTERS = {"W": "window", "D": "front door", "X": "back door", "S": "shop window", "G": "gate", "B": "balcony door",
           "A": "gallery door", "C": "stair window", "H": "tall window", "O": "open bay", "L": "louvre", "N": "small or blind window",
           "-": "blank wall"}
GROUND_ONLY = "DXSG"
FENCE_STYLES = ("hedge", "low wall", "wall", "iron", "timber", "mesh", "palisade")
FENCE_POINTS = 200
FENCE_LONG = 3000.0


@dataclass(frozen=True)
class What:
    """A thing the app can put somewhere: its words and its size on the ground (along, across) and height, in metres."""
    words: str
    w: float
    d: float
    h: float


# the props the app has (``core/surroundings.PROPS``) with their sizes, and single plants; other tasks add theirs with ``add_thing``
THINGS = {"PERSON": What("person", 0.6, 0.5, 1.75), "CONTAINER": What("20 ft container", 6.06, 2.44, 2.59),
          "PALLET": What("euro pallet with boxes", 1.2, 0.8, 1.2), "BARRIER": What("safety barrier", 2.0, 0.5, 1.1),
          "IBC": What("IBC tank", 1.2, 1.0, 1.16), "GAS_RACK": What("gas bottle rack", 1.1, 0.5, 1.5),
          "TOOL_TROLLEY": What("tool trolley", 0.68, 0.46, 0.96), "TREE": What("broadleaf tree", 0.8, 0.8, 9.0),
          "CONIFER": What("conifer", 0.8, 0.8, 12.0), "BUSH": What("bush", 1.0, 1.0, 1.5), "BOULDER": What("boulder", 1.2, 1.2, 0.9)}


def add_thing(id_: str, words: str, w: float, d: float, h: float) -> None:
    """A kind of thing another task brings (a bench, a street lamp, a parked car …)."""
    THINGS[id_] = What(words, float(w), float(d), float(h))


def corners(x: float, y: float, turn: float, w: float, d: float) -> np.ndarray:
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return np.array([(x + c * u - s * v, y + s * u + c * v) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))])


def gap(r: np.ndarray, closed: bool, A: np.ndarray, B: np.ndarray, far: float = 25.0) -> float:
    """The smallest distance between an outline (or a line) and straight pieces; 0 where they cross, inf beyond ``far``."""
    if not len(A) or not len(r):
        return math.inf
    lo, hi = r.min(0) - far, r.max(0) + far
    k = ((np.minimum(A, B) <= hi) & (np.maximum(A, B) >= lo)).all(1)
    if not k.any():
        return math.inf
    A, B = A[k], B[k]
    C, D = (r, np.roll(r, -1, 0)) if closed else (r[:-1], r[1:])
    if not len(C):
        return _far(r, A, B)
    if len(P.crossings(C, D, A, B)[0]):
        return 0.0
    return min(_far(r, A, B), _far(np.vstack([A, B]), C, D))


def _far(q, A, B) -> float:
    d = B - A
    v = q[:, None] - A[None]
    k = np.clip((v[..., 0] * d[:, 0] + v[..., 1] * d[:, 1]) / np.maximum(d[:, 0] ** 2 + d[:, 1] ** 2, 1e-12), 0.0, 1.0)
    return float(np.hypot(v[..., 0] - k * d[:, 0], v[..., 1] - k * d[:, 1]).min())


def front_door(p: Piece, values: dict | None = None):
    """((x, y) of the front door, (dx, dy) out of the house), or None: the ``D`` of the front wall's rows, else its middle."""
    if not p.front:
        return None
    wall = next((w for w in p.walls if w[0] == p.front[0]), None)
    if wall is None:
        return None
    _n, face, a, b = wall
    k = 0.5
    rows = ((values or {}).get("windows") or {}).get(wall[0])
    if rows and "D" in rows[0]:
        k = (rows[0].index("D") + 0.5) / len(rows[0])
    # (the letters run left to right as seen from outside; the outline runs counter-clockwise, so that is from a to b)
    return ((a[0] + k * (b[0] - a[0]), a[1] + k * (b[1] - a[1])), (math.sin(math.radians(face)), math.cos(math.radians(face))))


class Rules:
    """The rules at one place. ``gone`` = pieces taken away, ``values(name)`` = what a piece is with its changes."""

    def __init__(self, book: Book, gone=(), values=None):
        self.book, self.gone, self.values = book, set(gone), values or (lambda name: (book.pieces[name].values))
        self._ways = None
        self.things: dict = {}                             # name -> outline
        self.fences: dict = {}                             # name -> line
        self.at_things, self.at_fences = Cells(20.0), Cells(40.0)

    # ---- what is put -------------------------------------------------------------------------------------------------
    def add_thing(self, name: str, what: str, x: float, y: float, turn: float) -> None:
        t = THINGS[what]
        r = corners(x, y, turn, t.w, t.d)
        self.things[name] = r
        self.at_things.add(name, (*r.min(0), *r.max(0)))

    def add_fence(self, name: str, points, gates=()) -> None:
        q = np.array(points, float)
        self.fences[name] = _open_at(q, gates)
        self.at_fences.add(name, (*q.min(0), *q.max(0)))

    # ---- the ways to the front doors ---------------------------------------------------------------------------------
    @property
    def ways(self) -> tuple:
        """({building: ((x, y) at the door, (x, y) at the street's edge)}, their cells)."""
        if self._ways is None:
            out, cells, segs = {}, Cells(40.0), {}
            for p in self.book.pieces.values():
                if p.kind != "building" or not p.front or p.name in self.gone:
                    continue
                door = front_door(p, self.values(p.name))
                s = self.book.pieces.get(p.front[1])
                if door is None or s is None:
                    continue
                if s.name not in segs:
                    segs[s.name] = self.book.segs(s)
                a = np.array(door[0])
                d, on = to_segments(a, *segs[s.name])
                k = int(d.argmin())
                L = float(d[k]) - 0.5 * float(s.refs.get("outer", s.refs["wide"]))
                if L <= 0.3:
                    continue
                b = a + (on[k] - a) * (L / float(d[k]))
                out[p.name] = (a, b)
                cells.add(p.name, (min(a[0], b[0]) - 1, min(a[1], b[1]) - 1, max(a[0], b[0]) + 1, max(a[1], b[1]) + 1))
            self._ways = out, cells
        return self._ways

    def _said(self, p: Piece) -> str:
        return f"{p.words} ({p.name})"

    # ---- a thing -----------------------------------------------------------------------------------------------------
    def why_not_thing(self, what: str, x: float, y: float, turn: float = 0.0, ignore=()) -> str:
        t = THINGS.get(what)
        if t is None:
            return f"There is no thing '{what}': {', '.join(THINGS)}"
        x0, y0, x1, y1 = self.book.rect
        r = corners(x, y, turn, t.w, t.d)
        lo, hi = r.min(0), r.max(0)
        if lo[0] < x0 or lo[1] < y0 or hi[0] > x1 or hi[1] > y1:
            return f"A {t.words} at ({x:.0f}, {y:.0f}) would stand outside the square ({x0:.0f} … {x1:.0f}, {y0:.0f} … {y1:.0f})"
        here = f"A {t.words} at ({x:.1f}, {y:.1f})"
        if any(self.book.is_wet(*p) for p in (*r, (x, y))):
            return f"{here} would stand in water"
        box = (lo[0] - 0.5, lo[1] - 0.5, hi[0] + 0.5, hi[1] + 0.5)
        for p in self.book.in_box(*box, ("building", "street", "fence")):
            if p.name in self.gone or p.name in ignore:
                continue
            d = gap(r, True, *self.book.segs(p), 8.0)
            if p.kind == "building":
                if d < CLEAR or self.book.distance(p, x, y) == 0.0:
                    return f"{here} would stand in {self._said(p)}"
            elif p.kind == "street":
                half = 0.5 * (p.refs["wide"] if min(t.w, t.d) <= SMALL else p.refs.get("outer", p.refs["wide"]))
                if d < half + 0.1:
                    return f"{here} would stand in the street {self._said(p)}"
            elif d < CLEAR + 0.15:
                return f"{here} would stand in {self._said(p)}"
        ways, cells = self.ways
        for n in cells.near(*box):
            if n not in ignore and gap(r, True, ways[n][0][None], ways[n][1][None]) < DOOR_WAY / 2:
                return f"{here} would stand on the way to the front door of {self._said(self.book.pieces[n])}"
        for n in self.at_fences.near(*box):
            if n not in ignore and gap(r, True, *self.fences[n]) < CLEAR + 0.05:
                return f"{here} would stand in the fence {n}"
        for n in self.at_things.near(*box):
            q = self.things[n]
            if n in ignore or (q.min(0) > hi + CLEAR).any() or (q.max(0) < lo - CLEAR).any():
                continue
            if not P.apart(r, q, CLEAR):
                return f"{here} would stand in another thing ({n})"
        return ""

    def free_near(self, what: str, x: float, y: float, turn: float = 0.0, far: float = 25.0, ignore=()):
        """The nearest free place (x, y), or None."""
        t = THINGS[what]
        step = max(0.5, min(t.w, t.d) / 2)
        r = step
        while r <= far:
            n = max(8, min(int(2 * math.pi * r / max(step, 1.0)), 24))
            for k in range(n):
                q = (round(x + r * math.cos(2 * math.pi * k / n), 1), round(y + r * math.sin(2 * math.pi * k / n), 1))
                if not self.why_not_thing(what, *q, turn, ignore):
                    return q
            r += max(step, r * 0.25)
        return None

    # ---- a fence -----------------------------------------------------------------------------------------------------
    def why_not_fence(self, points, gates=(), ignore=()) -> str:
        q = np.array(points, float)
        x0, y0, x1, y1 = self.book.rect
        lo, hi = q.min(0), q.max(0)
        if lo[0] < x0 or lo[1] < y0 or hi[0] > x1 or hi[1] > y1:
            return f"The fence would run outside the square ({x0:.0f} … {x1:.0f}, {y0:.0f} … {y1:.0f})"
        d = np.hypot(*np.diff(q, axis=0).T)
        if (d < 0.2).any():
            return "Two corners of the fence lie on each other"
        if d.sum() > FENCE_LONG:
            return f"A fence is at most {FENCE_LONG / 1000:g} km long"
        at = np.concatenate([[0.0], np.cumsum(d)])
        for s, w in gates:
            i = min(max(int(np.searchsorted(at, s, side="right")) - 1, 0), len(at) - 2)
            if s - w / 2 < at[i] - 1e-6 or s + w / 2 > at[i + 1] + 1e-6:
                return f"The gate at {s:.1f} m does not fit between two corners of the fence ({at[i]:.1f} … {at[i + 1]:.1f} m)"
        A, B = _open_at(q, gates)
        for a, b in zip(*P.cut_segments(q[:-1], q[1:], 4.0)):
            if self.book.is_wet(*((a + b) / 2)):
                return f"The fence would run through water at ({a[0]:.0f}, {a[1]:.0f})"
        box = (lo[0] - 0.5, lo[1] - 0.5, hi[0] + 0.5, hi[1] + 0.5)
        for p in self.book.in_box(*box, ("building", "street")):
            if p.name in self.gone or p.name in ignore:
                continue
            C, D = self.book.segs(p)
            g = _lines_gap(A, B, C, D)
            if p.kind == "street" and g < 0.5 * p.refs["wide"]:
                return f"The fence would cross the street {self._said(p)}: end it on both sides, or leave a gate as wide as the street"
            if p.kind == "building" and (g < 0.05 or self.book.distance(p, *q[0]) == 0.0):
                return f"The fence would run through {self._said(p)}"
        ways, cells = self.ways
        for n in cells.near(*box):
            a, b = ways[n]
            _i, j, _t, u = P.crossings(a[None], b[None], q[:-1], q[1:])
            for k, v in zip(j.tolist(), u.tolist()):
                s = float(at[k] + v * d[k])
                if not any(g - w / 2 - 0.05 <= s - DOOR_WAY / 2 and s + DOOR_WAY / 2 <= g + w / 2 + 0.05 for g, w in gates):
                    return (f"The fence would close the way to the front door of {self._said(self.book.pieces[n])}: it needs a gate at "
                            f"{s:.1f} m along it, at least {DOOR_WAY:g} m wide")
        return ""

    # ---- a building --------------------------------------------------------------------------------------------------
    def roofs_of(self, p: Piece) -> tuple:
        """The roof shapes that fit a building's outline."""
        if p.refs.get("round"):
            return ("flat",)
        w = min(p.size)
        if p.refs.get("yard") or p.refs.get("fill", 1.0) < 0.7:
            return ("flat",)
        if w > 40.0:
            return ("flat", "mono")
        return WLK.ROOF_SHAPES if w <= 16.0 else ("flat", "gable", "hip", "mono", "barrel")

    def building_fault(self, p: Piece, v: dict) -> tuple | None:
        """(field, wall, sentence) of the first thing a building with the values ``v`` cannot be; None = all fits."""
        roof = v.get("roof", "flat")
        fits = self.roofs_of(p)
        if roof not in fits:
            return "roof", "", (f"A {WLK.ROOF_WORDS[roof]} roof does not fit the shape of {self._said(p)}: "
                                f"{' or '.join(WLK.ROOF_WORDS[q] for q in fits)} does")
        floor = float(p.refs.get("floor", 2.9))
        if v.get("storeys", 1) * floor + 0.3 > EAVES_MOST:
            return "storeys", "", f"{p.words} can have at most {int((EAVES_MOST - 0.3) / floor)} storeys here"
        if "pitch" in v:
            if roof == "flat":
                return "pitch", "", f"The roof of {self._said(p)} is flat: it has no pitch"
            lo, hi = pitch_range(roof)
            if not lo <= v["pitch"] <= hi:
                return "pitch", "", f"A {WLK.ROOF_WORDS[roof]} roof is {lo:g} … {hi:g}° steep, not {v['pitch']:g}°"
        look = (v.get("roof_look") or "").split()
        if look and roof == "flat" and look[0] in WLK.SLOPED_ONLY:
            return "roof_look", "", f"A covering of {WLK.words(v['roof_look'])} needs a slope: the roof of {self._said(p)} is flat (bitumen, gravel, a green roof or sheet fits)"
        if look and roof != "flat" and look[0] in WLK.FLAT_ONLY:
            return "roof_look", "", f"Gravel lies on flat roofs only: the roof of {self._said(p)} is {WLK.ROOF_WORDS[roof]}"
        for field in ("windows", "shop"):
            for wall, rows in (v.get(field) or {}).items():
                w = next((q for q in p.walls if q[0] == wall), None)
                if w is None:
                    return field, wall, f"{p.words} has no such wall: {walls_words(p)}"
                if field == "shop" and not rows:
                    continue
                L = math.dist(w[2], w[3])
                n = self.beside(p, w)
                if n is not None:
                    return field, wall, f"The wall of {self._said(p)} that looks {compass(w[1])} stands against {self._said(n)}: no windows or doors there"
                if field == "shop":
                    if L < 2.5:
                        return field, wall, f"The wall is {L:.1f} m long: too short for a shop front"
                    continue
                for k, row in enumerate(rows):
                    if len(row) * BAY_LEAST > L + 1e-6:
                        return field, wall, f"The wall is {L:.1f} m long: at most {int(L / BAY_LEAST)} letters fit in a row, not {len(row)}"
                    bad = [c for c in row if c in GROUND_ONLY] if k else []
                    if bad:
                        return field, wall, f"A {LETTERS[bad[0]]} stands on the ground floor, not on storey {k + 1} (a balcony door is B)"
                if len(rows) > v.get("storeys", 1):
                    return field, wall, (f"{self._said(p)} has {plural(v.get('storeys', 1), 'storey', 'storeys')}: give one row per storey, "
                                         f"the ground floor first, or change its storeys as well")
        return None

    def beside(self, p: Piece, wall) -> Piece | None:
        """The building a wall stands against (a party wall), or None."""
        _n, face, a, b = wall
        ox, oy = math.sin(math.radians(face)) * PARTY / 2, math.cos(math.radians(face)) * PARTY / 2
        L = math.dist(a, b)
        x0, x1, y0, y1 = min(a[0], b[0]) - 1, max(a[0], b[0]) + 1, min(a[1], b[1]) - 1, max(a[1], b[1]) + 1
        for q in self.book.in_box(x0, y0, x1, y1, ("building",)):
            if q.name == p.name or q.name in self.gone:
                continue
            hit = sum(self.book.distance(q, a[0] + k * (b[0] - a[0]) + ox, a[1] + k * (b[1] - a[1]) + oy) <= PARTY / 2 + 0.05
                      for k in (0.1, 0.3, 0.5, 0.7, 0.9))
            if hit >= 3 and L > 0.5:
                return q
        return None


def _open_at(q: np.ndarray, gates) -> tuple:
    """The straight pieces of a fence without its gates."""
    A, B, s = [], [], 0.0
    for a, b in zip(q[:-1], q[1:]):
        L = float(np.hypot(*(b - a))) or 1e-9
        cuts = sorted((max(g - w / 2 - s, 0.0), min(g + w / 2 - s, L)) for g, w in gates if g + w / 2 > s and g - w / 2 < s + L)
        at = 0.0
        for c0, c1 in (*cuts, (L, L)):
            if c0 - at > 0.01:
                A.append(a + (b - a) * at / L)
                B.append(a + (b - a) * c0 / L)
            at = max(at, c1)
        s += L
    return np.array(A).reshape(-1, 2), np.array(B).reshape(-1, 2)


def _lines_gap(A, B, C, D) -> float:
    if not len(A) or not len(C):
        return math.inf
    i, _j, _t, _u = P.crossings(A, B, C, D)
    return 0.0 if len(i) else min(_far(A, C, D), _far(B, C, D), _far(C, A, B), _far(D, A, B))


def pitch_range(roof: str) -> tuple:
    from .workshop import PITCH_RANGE
    lo, hi = PITCH_RANGE.get(WLK.ROOF_AS.get(roof, ("pitched",))[0], (2.0, 45.0))
    return max(lo, 1.0), min(hi, 60.0)


def walls_words(p: Piece) -> str:
    """The walls of a building in words: "174 (south, 8.7 m, to street/w1), 84 (east, 8.5 m)"."""
    if not p.walls:
        return "it is round, without walls of its own"
    front = p.front[0] if p.front else None
    return ", ".join(f"{n} ({compass(f)}, {math.dist(a, b):.1f} m{', to ' + p.front[1] if n == front else ''})" for n, f, a, b in p.walls[:12])
