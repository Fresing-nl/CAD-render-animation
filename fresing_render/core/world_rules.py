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
BACK_WAY = 1.5             # m: what stays free straight before a door that is not on the street's side
EDGE = 0.35                # m of wall kept free at its ends
STOOD_MOST = 100_000       # answers a book remembers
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


def footprints(placed):
    """Metres and degrees from world_edits.Put. Reserve only the accepted placements."""
    for p in placed:
        size = THINGS[p.what]
        yield corners(p.x, p.y, p.turn, size.w, size.d)


def rail_space(pl):
    """Reuse the fitted track samples for both planners and the final check."""
    space = getattr(getattr(pl, "raw", None), "rail_space", None)
    if space is not None and space.version == pl.terrain.version:
        return space
    return RailSpace(pl)


class RailSpace:
    """Track and crossing clearance shared by the planners, placement rules and inspection.

    Heights are local metres at the rail head. Reserve the bed below and the train
    space above. A low object can still pass beneath an elevated line.
    """
    def __init__(self, pl):
        from . import real_tables

        self.cells = Cells(12.)
        self.parts = []
        self.paths = []
        self.crossings = []
        self.version = pl.terrain.version
        self.terrain = None
        rails = getattr(pl, "rails", None)
        worked = getattr(rails, "worked", None)
        if worked is None:
            stamp = next((s for s in pl.terrain.stamps if s.KIND == "rails"), None)
            if stamp is not None:
                worked = stamp.worked()
        for crossing in getattr(rails, "level_crossings", ()):
            box = corners(*crossing.at, 0, 20, 20)
            self.crossings.append(box)
            self._add(box, -math.inf, math.inf, "level crossing", crossing.track)
        raw = getattr(pl, "raw", None)
        if not self.crossings and getattr(raw, "map", None) is not None:
            from . import geo
            loc = geo.Local(pl.lat, pl.lon)
            for node in raw.map.of("rail_point"):
                if node.what in ("level_crossing", "crossing", "tram_level_crossing", "tram_crossing") and node.points is not None:
                    x, y = loc.xy(*node.points[0])
                    box = corners(float(x), float(y), 0, 20, 20)
                    self.crossings.append(box)
                    self._add(box, -math.inf, math.inf, "level crossing", node.id)
        if worked and worked.tracks:
            self.terrain = pl.terrain
            for name, track in worked.tracks.items():
                s = np.linspace(0, track.length, max(2, math.ceil(track.length / 2) + 1))
                q = track.at(s)
                self.paths.append((q.mid[:, :2], 2.6))
                for a, b in zip(q.mid.tolist(), q.mid[1:].tolist()):
                    x, y, z = a
                    u, v, h = b
                    angle = math.degrees(math.atan2(v-y, u-x))
                    box = corners((x+u)/2, (y+v)/2, angle, math.hypot(u-x, v-y)+.2, 5.2)
                    self._add(box, min(z, h)-.6, max(z, h)+real_tables.RAIL_CLEAR["rail"], "rail", name)
        else:
            x0, y0, x1, y1 = pl.terrain.rect
            for path, half in getattr(raw, "rails", ()):
                rect = x0-half, y0-half, x1+half, y1+half
                for line, _ in P.clip_line(path, rect):
                    self.paths.append((line, half))
                    for (x, y), (u, v) in zip(*P.cut_segments(line[:-1], line[1:], 12.)):
                        box = corners((x+u)/2, (y+v)/2, math.degrees(math.atan2(v-y, u-x)),
                                      math.hypot(u-x, v-y)+2*half, 2*half)
                        self._add(box, -math.inf, math.inf, "rail", "rail bed")

    def _add(self, poly, low, high, reason, name):
        self.cells.add(len(self.parts), (*poly.min(0), *poly.max(0)))
        self.parts.append((poly, low, high, reason, name))

    def hit(self, poly, height, z=None):
        if not self.parts:
            return None
        p = np.asarray(poly, float)[:, :2]
        lo, hi = p.min(0), p.max(0)
        for i in self.cells.near(*lo, *hi):
            q, low, high, reason, name = self.parts[i]
            if (lo > q.max(0)).any() or (hi < q.min(0)).any():
                continue
            if z is None:
                z = float(self.terrain.height(*((lo + hi) / 2))) if self.terrain else 0.
            if z + height < low or z > high:
                continue
            if not P.apart(p, q):
                return reason, name
        return None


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


def bay_at(k: int, n: int, L: float) -> float:
    """Metres along a wall ``L`` m long to the middle of the ``k``-th of ``n`` letters: where its door or window is made."""
    return EDGE + (k + 0.5) * (L - 2 * EDGE) / n


def shop_row(L: float) -> str:
    """The ground floor of a shop front on a wall ``L`` m long."""
    n = max(int(L / 2.8), 1)
    return "S" if n == 1 else "S" * (n // 2) + "D" + "S" * (n - n // 2 - 1)


def wall_rows(p: Piece, values: dict) -> dict:
    """{wall: its rows of letters} with the shop fronts in."""
    rows = {k: list(v) for k, v in (values.get("windows") or {}).items()}
    for w in p.walls:
        if (values.get("shop") or {}).get(w[0]):
            rows[w[0]] = [shop_row(math.dist(w[2], w[3])), *rows.get(w[0], ())[1:]]
    return rows


def front_doors(p: Piece, values: dict | None = None) -> list:
    """[((x, y) of a door, (dx, dy) out of the house, it is on the front wall)] of the doors a building is known to have; on the front
    wall its middle when none is known. The letters run left to right as seen from outside; the outline runs counter-clockwise, so
    that is from a to b."""
    out = []
    rows = wall_rows(p, values or {})
    front = p.front[0] if p.front else None
    for n, face, a, b in p.walls:
        first = rows[n][0] if rows.get(n) else ""
        L = math.dist(a, b)
        at = [bay_at(k, len(first), L) / L for k, c in enumerate(first) if c == "D" or c == "X" and n != front]
        if n == front and not at:
            at = [0.5]
        way = math.sin(math.radians(face)), math.cos(math.radians(face))
        out += [((a[0] + k * (b[0] - a[0]), a[1] + k * (b[1] - a[1])), way, n == front) for k in at]
    return out


class Rules:
    """The rules at one place. ``gone`` = pieces taken away, ``values(name)`` = what a piece is with its changes."""

    def __init__(self, book: Book, gone=(), values=None):
        self.book, self.gone, self.values = book, set(gone), values or (lambda name: (book.pieces[name].values))
        self.rails = getattr(book, "_rails", None)
        self._ways = None
        self._key = None
        self.things: dict = {}                             # name -> outline
        self.fences: dict = {}                             # name -> line
        self.at_things, self.at_fences = Cells(5.0), Cells(40.0)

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
        """({building: [((x, y) at the door, (x, y) at the street's edge), …]}, their cells): to every front door, and a step before
        the doors at its other sides."""
        if self._ways is None:
            book = self.book
            if book._ways is None:                         # as the place is: worked out once
                book._ways = {p.name: self._ways_of(p, p.values) for p in book.pieces.values() if p.kind == "building"}
            out, other = {}, []
            for n, usual in book._ways.items():
                if n in self.gone:
                    continue
                v = self.values(n)
                if v.get("windows") or v.get("shop"):
                    usual = self._ways_of(book.pieces[n], v)
                    other.append((n, repr(usual)))
                if usual:
                    out[n] = usual
            cells = Cells(40.0)
            for n, all_ in out.items():
                for a, b in all_:
                    cells.add(n, (min(a[0], b[0]) - 1, min(a[1], b[1]) - 1, max(a[0], b[0]) + 1, max(a[1], b[1]) + 1))
            self._ways = out, cells
            self._key = hash((frozenset(n for n in self.gone if n in book.pieces), frozenset(other)))
        return self._ways

    def _ways_of(self, p: Piece, values: dict) -> list:
        out = []
        s = self.book.pieces.get(p.front[1]) if p.front else None
        for door, way, front in front_doors(p, values):
            a = np.array(door)
            if not front:
                out.append((a, a + BACK_WAY * np.array(way)))
                continue
            if s is None:
                continue
            d, on = to_segments(a, *self.book.segs(s))
            k = int(d.argmin())
            L = float(d[k]) - 0.5 * float(s.refs.get("outer", s.refs["wide"]))
            if L > 0.3:
                out.append((a, a + (on[k] - a) * (L / float(d[k]))))
        return out

    def _said(self, p: Piece) -> str:
        return f"{p.words} ({p.name})"

    # ---- a thing -----------------------------------------------------------------------------------------------------
    def why_not_thing(self, what: str, x: float, y: float, turn: float = 0.0, ignore=()) -> str:
        t = THINGS.get(what)
        if t is None:
            return f"There is no thing '{str(what)[:40]}': {', '.join(THINGS)}"
        if not all(math.isfinite(v) and abs(v) < 1e7 for v in (x, y, turn)):
            return "A place is two numbers in metres"
        _ways = self.ways
        stood = self.book._stood
        key = (self._key, what, t.w, t.d, t.h, x, y, turn)
        why = stood.get(key)
        if why is None or ignore:
            why = self._stands(t, x, y, turn, ignore)
            if not ignore:
                if len(stood) >= STOOD_MOST:
                    stood.clear()
                stood[key] = why
        if why:
            return why
        r = corners(x, y, turn, t.w, t.d)
        lo, hi = r.min(0), r.max(0)
        here = f"A {t.words} at ({x:.1f}, {y:.1f})"
        box = (lo[0] - 0.5, lo[1] - 0.5, hi[0] + 0.5, hi[1] + 0.5)
        for n in self.at_fences.near(*box):
            if n not in ignore and gap(r, True, *self.fences[n]) < CLEAR + 0.05:
                return f"{here} would stand in the fence {n}"
        for n in self.at_things.near(*box):
            q = self.things[n]
            if n in ignore or q[:, 0].min() > hi[0] + CLEAR or q[:, 0].max() < lo[0] - CLEAR or q[:, 1].min() > hi[1] + CLEAR \
                    or q[:, 1].max() < lo[1] - CLEAR:
                continue
            if not P.apart(r, q, CLEAR):
                return f"{here} would stand in another thing ({n})"
        return ""

    def _stands(self, t: What, x: float, y: float, turn: float, ignore) -> str:
        """What of the place itself is in the way of a thing."""
        x0, y0, x1, y1 = self.book.rect
        r = corners(x, y, turn, t.w, t.d)
        if self.book.outline and not self.book.covers(np.vstack((r, r[0]))):
            return f"A {t.words} here would stand outside the place"
        lo, hi = r.min(0), r.max(0)
        if lo[0] < x0 or lo[1] < y0 or hi[0] > x1 or hi[1] > y1:
            return f"A {t.words} at ({x:.0f}, {y:.0f}) would stand outside the square ({x0:.0f} … {x1:.0f}, {y0:.0f} … {y1:.0f})"
        here = f"A {t.words} at ({x:.1f}, {y:.1f})"
        blocked = self.rails and self.rails.hit(r, t.h)
        if blocked:
            return f"{here} would stand in the {blocked[0]} clearance ({blocked[1]})"
        if any(self.book.is_wet(*p) for p in (*r, (x, y))):
            return f"{here} would stand in water"
        box = (lo[0] - 0.5, lo[1] - 0.5, hi[0] + 0.5, hi[1] + 0.5)
        for p in self.book.in_box(*box, ("building", "street", "fence")):
            if p.name in self.gone or p.name in ignore:
                continue
            d = gap(r, True, *self.book.segs(p), 12.0)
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
            if n not in ignore and any(gap(r, True, a[None], b[None]) < DOOR_WAY / 2 for a, b in ways[n]):
                return f"{here} would stand on the way to the front door of {self._said(self.book.pieces[n])}"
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
        if not self.book.covers(q):
            return "The fence would run outside the place"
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
        if self.rails and self.rails.parts:
            for a, b in zip(*P.cut_segments(q[:-1], q[1:], 2.)):
                band = corners(*((a+b)/2), math.degrees(math.atan2(*(b-a)[::-1])), math.dist(a, b), .3)
                blocked = self.rails.hit(band, 2.)
                if blocked:
                    return f"The fence would cross the {blocked[0]} clearance ({blocked[1]})"
        A, B = _open_at(q, gates)
        for a, b in zip(*P.cut_segments(q[:-1], q[1:], 1.0)):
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
        if len(A):
            for n in self.at_things.near(*box):
                if gap(self.things[n], True, A, B, 2.0) < CLEAR + 0.05:
                    return f"The fence would run through a thing ({n})"
        ways, cells = self.ways
        for n in cells.near(*box):
            for a, b in ways[n]:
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

    def building_fault(self, p: Piece, v: dict, but=()) -> tuple | None:
        """(field, wall, sentence) of the first thing a building with the values ``v`` cannot be; None = all fits. ``but`` = {(field, wall)}
        not looked at: the user's own."""
        return next((q for q in self._faults(p, v) if q[:2] not in but), None)

    def _faults(self, p: Piece, v: dict):
        roof = v.get("roof", "flat")
        fits = self.roofs_of(p)
        if roof not in fits:
            yield "roof", "", (f"A {WLK.ROOF_WORDS[roof]} roof does not fit the shape of {self._said(p)}: "
                                f"{' or '.join(WLK.ROOF_WORDS[q] for q in fits)} does")
        floor = float(p.refs.get("floor", 2.9))
        if v.get("storeys", 1) * floor + 0.3 > EAVES_MOST:
            yield "storeys", "", f"{p.words} can have at most {int((EAVES_MOST - 0.3) / floor)} storeys here"
        if "pitch" in v:
            if roof == "flat":
                yield "pitch", "", f"The roof of {self._said(p)} is flat: it has no pitch"
            lo, hi = pitch_range(roof)
            if not lo <= v["pitch"] <= hi:
                yield "pitch", "", f"A {WLK.ROOF_WORDS[roof]} roof is {lo:g} … {hi:g}° steep, not {v['pitch']:g}°"
        look = (v.get("roof_look") or "").split()
        if look and roof == "flat" and look[0] in WLK.SLOPED_ONLY:
            yield "roof_look", "", f"A covering of {WLK.words(v['roof_look'])} needs a slope: the roof of {self._said(p)} is flat (bitumen, gravel, a green roof or sheet fits)"
        if look and roof != "flat" and look[0] in WLK.FLAT_ONLY:
            yield "roof_look", "", f"Gravel lies on flat roofs only: the roof of {self._said(p)} is {WLK.ROOF_WORDS[roof]}"
        for field in ("windows", "shop"):
            for wall, rows in (v.get(field) or {}).items():
                w = next((q for q in p.walls if q[0] == wall), None)
                if w is None:
                    yield field, wall, f"{p.words} has no such wall: {walls_words(p)}"
                    continue
                if field == "shop" and not rows:
                    continue
                L = math.dist(w[2], w[3])
                n = self.beside(p, w)
                if n is not None:
                    yield field, wall, f"The wall of {self._said(p)} that looks {compass(w[1])} stands against {self._said(n)}: no windows or doors there"
                if field == "shop":
                    if L < 2.5:
                        yield field, wall, f"The wall is {L:.1f} m long: too short for a shop front"
                    continue
                for k, row in enumerate(rows):
                    if len(row) * BAY_LEAST > L + 1e-6:
                        yield field, wall, f"The wall is {L:.1f} m long: at most {int(L / BAY_LEAST)} letters fit in a row, not {len(row)}"
                    bad = [c for c in row if c in GROUND_ONLY] if k else []
                    if bad:
                        yield field, wall, f"A {LETTERS[bad[0]]} stands on the ground floor, not on storey {k + 1} (a balcony door is B)"
                if len(rows) > v.get("storeys", 1):
                    yield field, wall, (f"{self._said(p)} has {plural(v.get('storeys', 1), 'storey', 'storeys')}: give one row per storey, "
                                         f"the ground floor first, or change its storeys as well")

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
