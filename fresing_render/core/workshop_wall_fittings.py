"""The small things outside that make a workshop look used (task 0860c). Pure Python, no Blender; an add-on of
``core/workshop.py`` (``ADDONS``). Hand-over note: ``tasks/0860/SMALL-API.md``.

Ridge and wall vents, extractor pipes, a roof hatch with a caged ladder, lamps over doors and flood lamps, bollards, corner
guards, door numbers, a sign board, a meter cabinet with its cable tray, a tap, an outdoor unit, the downpipes' feet, bins.
Canopies, docks and outside steps are ``workshop_outside``'s: this module only keeps clear of them.

- **The choice** is one of a building: ``put(ws, "some")`` writes ``Room.more["small"]`` into all rooms of the building
  (``{"amount": "none" | "some" | "many", "off": [kinds], "sign": {"text", "logo"}, "lamps": SWITCH}``); the biggest room's counts. No key =
  none: an older workshop builds as before.
- **One part per building**, ``"small <biggest room's id>"``: a change of a door moves its lamp, its bollards and everything
  that has to make room, and rewriting one mesh is cheap where making objects is not (1.5 s at 25,000 parts).
- **Everything stands on a free place.** ``layout(T, building)`` first collects what is there as upright boxes – doors and
  their ways, leaves that open outwards, windows, canopies, docks, steps, the gutters and downpipes as built, other roofs,
  other buildings, ``KEEP_OUT`` (a jib's slew) – and puts each thing where its own boxes meet none of them. No place: it is
  left out. Which place is taken comes from the ids (crc32), so the same workshop always looks the same.
- **Colours**: kind ``hardware`` with the choice ``""`` (galvanised) or ``"small RAL 1023"`` (painted), ``concrete`` for
  slabs; ``"small logo"`` = the sign's picture. ``blender/maker_looks_small.py`` answers them and hangs the real lamps.
"""

from __future__ import annotations

import math
import zlib
from dataclasses import dataclass, field

from . import workshop as W
from . import workshop_mezz as MZ
from . import workshop_outside as OUT

ABSOLUTE = True                     # the part lies at its building's level already
KEY = "small"
AMOUNTS = ("none", "some", "many")
SWITCH = ("dusk", "on", "off")       # all lamps of a building: on from dusk (the standard), always, never
KINDS = {                           # the ticks, in the order a page shows them
    "vents": "Vents in ridge and walls", "extract": "Extractor pipes", "hatch": "Roof hatch with ladder",
    "door_lamps": "Lamps over the doors", "floods": "Flood lamps", "bollards": "Bollards", "corners": "Corner guards",
    "plates": "Door numbers", "sign": "Sign board", "trays": "Cable tray", "meter": "Meter cabinet", "tap": "Tap",
    "unit": "Outdoor unit", "pipe_feet": "Downpipe feet", "bin": "Bins"}
NAMES = ("QUARNFIELD WORKS", "VELMARSK", "TOLMERIC", "KELVARDEN")          # invented (searched 24 Dec 2026: no company)
MOST_TRIS = 15000
KEEP_OUT: list = []                 # fn(T) -> [(outline [(x, y)], z0, z1)]: nothing small stands or hangs there (a jib's slew)

CLEAR = 0.06                        # between two things
OFF = 0.038                         # what is low on a wall stands this far off it: clear of the plinth's drip
WAY = {"door": 1.5, "double": 2.0, "roller": 6.0, "sectional": 6.0, "gate": 6.0}       # a door's way out
APRON = {"roller": (1.0, 6.0), "sectional": (1.0, 6.0), "gate": (0.5, 4.0), "double": (0.5, 2.0), "door": (0.4, 1.5)}
RUNG, FLIGHT, CAGE_FROM = 0.28, 9.0, 2.3
YELLOW, BLACK, DARK, WHITE, LIGHT = "small RAL 1023", "small RAL 9005", "small RAL 7016", "small RAL 9016", "small RAL 7035"
BOARDS = (("small RAL 5010", WHITE), ("small RAL 7016", WHITE), (WHITE, "small RAL 5010"), ("small RAL 6005", WHITE),
          (WHITE, "small RAL 3003"))
BINS = ("small RAL 7016", "small RAL 6005", "small RAL 5010")

# a stroke font of our own on a 4 x 6 grid: strokes as points "xy", a blank between two strokes
FONT = {
    "A": "00 26 40|12 32", "B": "00 06 36 45 44 33 03|33 42 41 30 00", "C": "45 36 16 05 01 10 30 41",
    "D": "00 06 26 44 42 20 00", "E": "46 06 00 40|03 33", "F": "46 06 00|03 33", "G": "45 36 16 05 01 10 30 41 43 23",
    "H": "00 06|40 46|03 43", "I": "20 26", "J": "01 10 30 41 46", "K": "00 06|46 02|13 40", "L": "06 00 40",
    "M": "00 06 23 46 40", "N": "00 06 40 46", "O": "10 01 05 16 36 45 41 30 10", "P": "00 06 36 45 44 33 03",
    "Q": "10 01 05 16 36 45 41 30 10|22 40", "R": "00 06 36 45 44 33 03|23 40", "S": "45 36 16 05 04 13 33 42 41 30 10 01",
    "T": "06 46|26 20", "U": "06 01 10 30 41 46", "V": "06 20 46", "W": "06 10 23 30 46", "X": "00 46|06 40",
    "Y": "06 23 46|23 20", "Z": "06 46 00 40", "0": "10 01 05 16 36 45 41 30 10", "1": "14 26 20", "2": "05 16 36 45 44 00 40",
    "3": "05 16 36 45 44 33 13|33 42 41 30 10 01", "4": "30 36 02 42", "5": "46 06 03 33 42 41 30 00",
    "6": "45 36 16 05 01 10 30 41 42 33 03", "7": "06 46 10", "8": "13 04 05 16 36 45 44 33 13 02 01 10 30 41 42 33",
    "9": "01 10 30 41 45 36 16 05 04 13 43", "-": "13 33", ".": "20 21", "&": "40 05 16 25 02 01 10 20 42", "/": "00 46",
}


def text_width(text: str) -> float:
    """The width of ``text`` in shares of its height."""
    return sum(0.55 if c == " " else 0.34 if c in "I." else 0.9 for c in text) - 0.2 if text else 0.0


# ----------------------------------------------------------------------------------------------------------------------
# the choice
# ----------------------------------------------------------------------------------------------------------------------

def setting(room) -> dict:
    """A room's choice made whole: {"amount", "off", "sign"}; anything that does not read = none."""
    m = room.more.get(KEY) if isinstance(room.more, dict) else None
    m = m if isinstance(m, dict) else {}
    amount = m.get("amount") if m.get("amount") in AMOUNTS else "none"
    off = m.get("off")
    off = tuple(k for k in off if k in KINDS) if isinstance(off, (list, tuple)) else ()
    s = m.get("sign") if isinstance(m.get("sign"), dict) else {}
    text = s.get("text")
    logo = s.get("logo")
    return {"amount": amount, "off": off, "lamps": m.get("lamps") if m.get("lamps") in SWITCH else SWITCH[0],
            "sign": {"text": " ".join(text.upper().split())[:24] if isinstance(text, str) else None,
                     "logo": min(max(float(logo), 0.2), 8.0) if W._is_num(logo) and logo > 0 else 0.0}}


def put(ws, amount: str | None = None, rooms=None, off=None, sign: dict | None = None,
        lamps: str | None = None) -> list:
    """Set the small fittings of the buildings that hold ``rooms`` (room ids; None = all). What is None stays as it is.
    ``off`` = the kinds not wanted; ``sign`` = {"text": the board's name ("" = the invented one), "logo": width / height of
    the picture shown instead (0 = text)}; ``lamps`` = the switch (``SWITCH``). Returns the ids of the rooms written (``changes(ws, room=…)`` for each)."""
    if amount is not None and amount not in AMOUNTS:
        raise W.WorkshopError(f"The small fittings are one of {', '.join(AMOUNTS)}, not \"{amount}\".")
    if lamps is not None and lamps not in SWITCH:
        raise W.WorkshopError(f"The lamps outside are one of {', '.join(SWITCH)}, not \"{lamps}\".")
    if off is not None:
        wrong = [k for k in off if k not in KINDS]
        if wrong:
            raise W.WorkshopError(f"There is no small fitting \"{wrong[0]}\".")
    T, out = W._Topo(ws), []
    for members in T.buildings.values():
        ids = [sh.r.id for sh in members if not sh.made]
        if rooms is not None and not set(ids) & set(rooms):
            continue
        big = _biggest(members)
        now = dict(big.room.more.get(KEY) or {}) if isinstance(big.room.more.get(KEY), dict) else {}
        if amount is not None:
            now["amount"] = amount
        if off is not None:
            now["off"] = sorted(set(off), key=list(KINDS).index)
        if sign is not None:
            now["sign"] = {k: v for k, v in sign.items() if k in ("text", "logo") and v}
        if lamps is not None:
            now["lamps"] = lamps if lamps != SWITCH[0] else ""
        now = {k: v for k, v in now.items() if v}
        for rid in ids:
            r = ws.room(rid)
            r.more = {k: v for k, v in r.more.items() if k != KEY}
            if now.get("amount", "none") != "none" or len(now) > 1:
                r.more[KEY] = dict(now)
            out.append(rid)
    return out


def _biggest(members):
    return max(members, key=lambda sh: (sh.area, -members.index(sh)))


def _seed(*what) -> int:
    return zlib.crc32(":".join(str(w) for w in what).encode())


# ----------------------------------------------------------------------------------------------------------------------
# where things are: upright boxes, seen from each outer wall
# ----------------------------------------------------------------------------------------------------------------------

@dataclass
class Item:
    """One small thing: its kind, the boxes it takes [(outline, z0, z1)] and what draws it."""
    kind: str
    solid: list
    draw: object
    lamps: list = field(default_factory=list)        # [(lamp kind, at, aim, w, h)]
    where: str = ""                                  # the wall or room it is on
    close: tuple = ()                                # (what, its numbers): the Close-up form (``workshop_small_close.py``)


class Face:
    """A wall's outer face: k along it (to the right seen from outside), v out, z up from the building's floor."""

    def __init__(self, T, wid: str, sh, s, left: bool):
        self.T, self.wid, self.sh, self.s = T, wid, sh, s
        la, ra, lb, rb = W._ends(s)
        a, b, A, B = (la, lb, s.LA, s.LB) if left else (ra, rb, s.RA, s.RB)
        self.n = (-s.dy, s.dx) if left else (s.dy, -s.dx)
        self.u = (-self.n[1], self.n[0])                                 # (``workshop_outside.Place``'s u runs the other way)
        along = s.dx * self.u[0] + s.dy * self.u[1] > 0
        self.L = max(b - a, 0.0)
        self.o = tuple(A) if along else tuple(B)
        conv = (a < -1e-3, b > s.L + 1e-3)
        self.convex = conv if along else conv[::-1]                     # an outer corner at its start / its end
        self.level = T.wall_level.get(wid, 0.0)
        self.H = T.H[wid]
        fr = sh.frame
        reach = W._roof_reach(T, sh)
        fwd = not left                                                   # the room lies on the wall's other side
        i = next((i for i, h in enumerate(sh.hedges) if h == (s.j, fwd)), None)
        self.over = max(0.0, reach[i] - s.h) if i is not None else 0.0
        self.flat = sh.r.roof == "flat" or sh.frame is None
        self.eaves_side = abs(s.dx * fr.ux + s.dy * fr.uy) >= 0.999
        self.own_height = s.wall.height is not None
        self.foot = 0.0                                                  # the plinth's top
        self.busy: list = []                                             # (k0, k1, v0, v1, z0, z1, tag)

    def p(self, k: float, v: float) -> tuple:
        return (self.o[0] + self.u[0] * k + self.n[0] * v, self.o[1] + self.u[1] * k + self.n[1] * v)

    def k_of(self, x: float, y: float) -> tuple:
        x, y = x - self.o[0], y - self.o[1]
        return x * self.u[0] + y * self.u[1], x * self.n[0] + y * self.n[1]

    def ring(self, k0, k1, v0, v1) -> list:
        """The four corners, counter-clockwise from above."""
        return [self.p(k0, v0), self.p(k0, v1), self.p(k1, v1), self.p(k1, v0)]

    def top(self, k0: float, k1: float, v: float = 0.0) -> float:
        """How high the wall's face is free of its roof between k0 and k1."""
        if self.flat or self.own_height:
            return self.H
        fr = self.sh.frame
        ks = [k0, k1] + [k0 + (k1 - k0) * i / 4 for i in (1, 2, 3)]
        return min(fr.under_at(*self.p(k, x)) for k in ks for x in (0.0, max(v, self.over)))

    def roof(self, k: float) -> float:
        """The height of the roof's (or the parapet's) upper side over the wall at k, out to the overhang."""
        if self.flat or self.own_height:
            return self.H + (W.COPING if self.over <= 0 else self.sh.frame.th)
        return max(self.sh.frame.under_at(*self.p(q, x)) for q in (k - 0.35, k + 0.35) for x in (-0.3, self.over)) \
            + self.sh.frame.th

    def add(self, outline, z0: float, z1: float, tag: str = "") -> None:
        """Something at absolute heights: kept when it comes near this face."""
        ks, vs = zip(*(self.k_of(x, y) for x, y in outline))
        if max(ks) < -1.0 or min(ks) > self.L + 1.0 or max(vs) < 0.004 or min(vs) > 9.0:
            return
        self.busy.append((min(ks), max(ks), min(vs), max(vs), z0 - self.level, z1 - self.level, tag))

    def free(self, b, gap: float = CLEAR, skip=()) -> bool:
        k0, k1, v0, v1, z0, z1 = b
        for a0, a1, c0, c1, y0, y1, tag in self.busy:
            if tag not in skip and a0 < k1 + gap and a1 > k0 - gap and c0 < v1 + gap and c1 > v0 - gap \
                    and y0 < z1 + gap and y1 > z0 - gap:
                return False
        return True


@dataclass
class Building:
    """What is worked out once per building: its faces with everything that is in the way, its items."""
    T: object
    id: str
    members: list
    want: dict
    faces: list = field(default_factory=list)
    items: list = field(default_factory=list)
    pipes: list = field(default_factory=list)        # (face, k, v, foot height)
    roofs: dict = field(default_factory=dict)        # room id -> [(u0, u1, v0, v1)] taken

    def on(self, kind: str) -> bool:
        return kind not in self.want["off"]

    @property
    def many(self) -> bool:
        return self.want["amount"] == "many"

    @property
    def area(self) -> float:
        return sum(sh.area for sh in self.members if sh.r.roof != "open")

    def fits(self, F: Face, boxes, gap: float = CLEAR, skip=(), beyond: float = 0.0) -> bool:
        """May these boxes (k0, k1, v0, v1, z0, z1) of one thing be there?"""
        for b in boxes:
            k0, k1, v0, v1, z0, z1 = b
            if k0 < -beyond or k1 > F.L + beyond or not F.free(b, gap, skip):
                return False
            if v0 < F.over + 0.02 and z1 > F.top(k0, k1, v1) - 0.04 and v1 > 0:
                return False
            ring = F.ring(k0, k1, max(v0, 0.04), max(v1, 0.05))
            if OUT._blocked(self.T, ring):
                return False
        return True

    def take(self, kind: str, F: Face, boxes, draw, lamps=(), close=()) -> Item:
        z = F.level
        it = Item(kind, [(F.ring(*b[:4]), b[4] + z, b[5] + z) for b in boxes], draw, list(lamps), F.wid, close)
        for ring, z0, z1 in it.solid:
            for G in self.faces:
                G.add(ring, z0, z1, kind)
        self.items.append(it)
        return it

    def spot(self, F: Face, make, near: float, half: float, gap: float = CLEAR, far: float = 1e9, skip=()):
        """The free place nearest ``near``: ``make(k)`` -> the thing's boxes round k; None = none."""
        lo, hi = half + 0.12, F.L - half - 0.12
        if hi < lo:
            return None
        near = min(max(near, lo), hi)
        n = int(min(far, hi - lo) / 0.15) + 1
        for i in range(n + 1):
            for sg in (1, -1) if i else (1,):
                k = near + sg * i * 0.15
                if lo - 1e-9 <= k <= hi + 1e-9 and self.fits(F, make(k), gap, skip):
                    return k
        return None


def _doors(F: Face) -> list:
    """The openings of a face that lead out, from left to right: (k, opening, place)."""
    out = []
    for o in F.T.openings:
        if o.wall == F.wid and o.kind in WAY:
            P = OUT.place(F.T, o)
            if P is not None and o.sill <= 0.3:
                out.append((F.k_of(P.x, P.y)[0], o, P))
    return sorted(out, key=lambda r: r[0])


def _collect(T, key: str, members: list, want: dict) -> Building:
    from . import workshop_doors as WD
    B = Building(T, _biggest(members).r.id, members, want)
    mine = {id(sh) for sh in members}
    for wid, js in T.of_wall.items():
        if len(js) != 1:
            continue
        s = T.segs[js[0]]
        left, right = T.cover((s.j, True)), T.cover((s.j, False))
        if (left is None) == (right is None):
            continue
        sh = left if right is None else right
        if id(sh) not in mine or sh.under:
            continue
        F = Face(T, wid, sh, s, left is None)
        if F.L > 0.8:
            B.faces.append(F)
            if W._has_flashings(T, s.wall):                  # the drip on the plinth, the corner flashings
                F.foot = max(T.plinth(s.wall, F.H), 0.0)
                F.busy.append((-1.0, F.L + 1.0, 0.0, W.DRIP[0] + 0.002, F.foot - 0.01, F.foot + W.DRIP[1] + 0.01, "flash"))
                for i, convex in enumerate(F.convex):
                    k = (0.0, W.FLASHING[0]) if i == 0 else (F.L - W.FLASHING[0], F.L)
                    if convex:
                        F.busy.append((*k, 0.0, 0.01, F.foot, F.H + 9.0, "flash"))
    around = []                                              # (outline, z0, z1, tag), absolute heights
    for o in T.openings:
        if len(T.of_wall.get(o.wall, ())) != 1 or o.kind not in W.OPENINGS:
            continue
        P = OUT.place(T, o)
        if P is None:
            continue
        z, half = P.level + P.sill, o.width / 2
        def ring(a0, a1, b0, b1, P=P):
            return [P.p(a, b)[:2] for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]
        around.append((ring(-half - 0.10, half + 0.10, -0.1, 0.10), z - 0.10, z + P.high + 0.10, "opening"))
        if o.kind not in WAY:
            continue
        around.append((ring(-half - 0.05, half + 0.05, 0.0, WAY[o.kind]), z - 1.3, z + P.high, "way"))
        side, deep = APRON[o.kind]
        around.append((ring(-half - side, half + side, 0.0, deep), P.level - 0.5, P.level + 0.03, "apron"))
        try:
            spec = W.opening_spec(T.ws, o.id, T)
            rows = WD.taken_in(spec, WD.door_of(o))
        except W.WorkshopError:
            rows = []
        inner = spec["inner"] if rows else (0, 0)
        if inner[0] * P.v[0] + inner[1] * P.v[1] > 0:        # its leaf or its gear is on the outside
            around += [(pts, z0 + P.level, z1 + P.level, "leaf") for what, pts, z0, z1 in rows if what != "way"]
    for what, _o, rows in OUT._things(T):
        around += [(ring, z0, z1, what) for ring, z0, z1 in rows]
    for sh in T.shapes:                                      # every roof with its overhang, for the walls beside it
        if sh.r.roof == "open" or sh.under:
            continue
        lv, fr = T.room_level.get(sh.r.id, 0.0), sh.frame
        Q = W._tidy(W._offset(sh.poly, W._roof_reach(T, sh))[0])
        zs = [fr.under_at(x, y) for x, y in Q] + [fr.under(v) for v in fr.breaks]
        hull = (Q, min(zs) + lv - 0.12, max(zs) + lv + fr.th + 0.05, "roof")
        for F in B.faces:
            if F.sh is not sh:
                F.add(*hull)
        if sh.r.roof in W.PITCH_RANGE or sh.r.gutters != "standard":     # its gutters and downpipes as they are built
            _pipes(B, sh, W._build_roof(T, sh, True)[1], lv)
    around += [(ring, z0, z1, "keep") for fn in KEEP_OUT for ring, z0, z1 in fn(T)]
    for F in B.faces:
        for row in around:
            F.add(*row)
    B.keep = [row for row in around if row[3] == "keep"]
    return B


def _pipes(B: Building, sh, trim, lv: float) -> None:
    """Gutters and downpipes read from the roof's own trim: each face of one takes its place; the low ends = the feet."""
    low = {}
    for V, _uv, kind, _m in trim.faces():
        if kind != "gutter":
            continue
        z0, z1 = min(p[2] for p in V), max(p[2] for p in V)
        xy = [p[:2] for p in V]
        for F in B.faces:
            F.add(xy, z0 + lv, z1 + lv, "pipe")
            if F.sh is sh and z1 - z0 > 0.5:
                ks, vs = zip(*(F.k_of(*p) for p in xy))
                if -0.1 < min(ks) and max(ks) < F.L + 0.1 and 0.0 < max(vs) < 0.4 and max(ks) - min(ks) < 0.2:
                    low.setdefault((id(F), round(sum(ks) / len(ks) / 0.25)), [F, [], [], z0])
                    row = low[(id(F), round(sum(ks) / len(ks) / 0.25))]
                    row[1] += ks
                    row[2] += vs
                    row[3] = min(row[3], z0)
    rows = sorted(low.values(), key=lambda r: (r[0].wid, min(r[1])))
    for F, ks, vs, z in rows:
        k, v = (min(ks) + max(ks)) / 2, (min(vs) + max(vs)) / 2
        r = max(max(ks) - min(ks), max(vs) - min(vs)) / 2
        old = next((p for p in B.pipes if p[0] is F and abs(p[1] - k) < 0.2), None)
        if old is None and r < 0.12:
            B.pipes.append((F, k, v, z, r))


# ----------------------------------------------------------------------------------------------------------------------
# drawing helpers (on a face, heights over the floor)
# ----------------------------------------------------------------------------------------------------------------------

class Pen:
    """Draws on one face into the building's part."""

    def __init__(self, part, F: Face):
        self.part, self.F = part, F

    def box(self, k0, k1, v0, v1, z0, z1, m="", kind="hardware") -> None:
        ring = self.F.ring(k0, k1, v0, v1)
        if W._area(ring) < 0:
            ring = ring[::-1]
        z = self.F.level
        self.part.prism(ring, z0 + z, z1 + z, kind, kind, kind, m)

    def at(self, k, v, z) -> tuple:
        return (*self.F.p(k, v), z + self.F.level)

    def tube(self, a, b, r, m="", n=8, caps=True, r1=None) -> None:
        self.part.tube(self.at(*a), self.at(*b), r, "hardware", n, m, caps, r1)

    def bar(self, a, b, w, h, m="", ends=False, up=None) -> None:
        self.part.beam(self.at(*a), self.at(*b), w, h, "hardware", up or (0.0, 0.0, 1.0), m, ends)

    def quad(self, pts, m) -> None:
        """A flat piece facing out: points (k, z) counter-clockwise seen from outside, at the depth ``v`` of each."""
        self.part.auto([self.at(k, v, z) for k, z, v in pts], "hardware", m)

    def text(self, text: str, k: float, z: float, high: float, v: float, m: str) -> None:
        """``text`` centred on k, its foot at z."""
        x, w, t = k - text_width(text) * high / 2, high / 6.0, high * 0.075
        for c in text:
            if c == " ":
                x += 0.55 * high
                continue
            narrow, d = c in "I.", v
            for stroke in FONT.get(c, "03 43").split("|"):
                pts = [((int(q[0]) - (2 if narrow else 0)) * w + (0.07 * high if narrow else 0.0), int(q[1]) * w)
                       for q in stroke.split()]
                for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
                    L = math.hypot(bx - ax, by - ay)
                    dx, dy = (bx - ax) / L * t, (by - ay) / L * t
                    e = 0.75
                    d += 0.0004                              # strokes that cross never lie in one plane: they would flicker
                    ax2, ay2, bx2, by2 = ax - dx * e, ay - dy * e, bx + dx * e, by + dy * e
                    self.quad([(x + ax2 + dy, z + ay2 - dx, d), (x + bx2 + dy, z + by2 - dx, d),
                               (x + bx2 - dy, z + by2 + dx, d), (x + ax2 - dy, z + ay2 + dx, d)], m)
            x += (0.34 if narrow else 0.9) * high


# ----------------------------------------------------------------------------------------------------------------------
# the things on the walls
# ----------------------------------------------------------------------------------------------------------------------

def _door_lamps(B: Building) -> None:
    for F in B.faces:
        for k, o, P in _doors(F):
            big = o.kind in OUT.GOODS or o.kind == "gate"
            w, h, d = (0.36, 0.18, 0.20) if big else (0.24, 0.13, 0.16)
            head = P.sill + P.high

            def boxes(x, z, w=w, h=h, d=d):
                return [_lamp_box(x, z, w, h, d)]
            tries = [(k, head + 0.20 + h / 2), (k, head + 0.35 + h / 2), (k, head + 1.0)]     # over it, over a shelter
            if P.high > 0 and OUT._wants(B.T, o, "canopy") is not None:
                tries.append((k, OUT.canopy_at(P) + OUT.CANOPY_THICK + 0.35))
            side = o.width / 2 + 0.21 + w / 2
            tries += [(k + sg * side, z) for z in (min(head, 2.4) - 0.15, min(head, 2.4) - 0.4) for sg in (1, -1)]
            for x, z in tries:
                if B.fits(F, boxes(x, z)):
                    _lamp(B, F, "door_lamps", boxes(x, z), x, z, w, h, d, "work")
                    break


TIP = 0.70                          # a lamp looks this far down (rad): with its beam's own tilt it lights the wall's foot too


def _lamp_box(x, z, w, h, d) -> tuple:
    """What a lamp takes, its glass' middle at (x, d, z): it leans forward, its housing reaches back and up."""
    c, s, deep = math.cos(TIP), math.sin(TIP), 0.57 * h
    return (x - w / 2 - 0.03, x + w / 2 + 0.03, 0.0, d + 0.53 * h * s + 0.02, z - 0.53 * h * c - 0.02, z + deep * s + 0.53 * h * c + 0.02)


def _lamp(B, F, kind, boxes, x, z, w, h, d, what) -> None:
    """A lamp on a short arm: the core gives the plate and the arm, the housing, the glass and the light are 0836a's."""
    c, s, deep = math.cos(TIP), math.sin(TIP), 0.5 * h

    def draw(pen):
        zb = z + deep * s
        pen.box(x - 0.05, x + 0.05, 0.0, 0.025, zb - 0.05, zb + 0.05, DARK)
        pen.box(x - 0.02, x + 0.02, 0.025, d - deep * c, zb - 0.02, zb + 0.02, DARK)
    B.take(kind, F, boxes, draw, [(what, (*F.p(x, d), z + F.level), (F.n[0] * c, F.n[1] * c, -s), w, h)],
           ("lamp", dict(x=x, z=z, w=w, h=h, d=d, what=what)))


def _floods(B: Building) -> None:
    for F in B.faces:
        if F.sh.r.eaves < 4.5 or F.L < 12.0:
            continue
        n = max(1, round(F.L / (12.0 if B.many else 24.0)))
        n = min(n, 8)
        for i in range(n):
            want = F.L * (i + 0.5) / n

            def boxes(x):
                z = min(F.top(x - 0.3, x + 0.3, 0.4), 14.0) - 0.75
                return [_lamp_box(x, z, 0.40, 0.24, 0.32)]
            x = B.spot(F, boxes, want, 0.25, far=4.0)
            if x is not None:
                b = boxes(x)
                _lamp(B, F, "floods", b, x, min(F.top(x - 0.3, x + 0.3, 0.4), 14.0) - 0.75, 0.40, 0.24, 0.32, "deck_flood")


def _bollards(B: Building) -> None:
    for F in B.faces:
        for k, o, P in _doors(F):
            if o.kind in OUT.PEOPLE or OUT._wants(B.T, o, "dock") is not None:
                continue
            for sg in (-1, 1):
                for off, v in ((0.32, 0.75), (0.32, 0.45), (0.22, 0.45)):
                    x = k + sg * (o.width / 2 + off)
                    b = [(x - 0.085, x + 0.085, v - 0.085, v + 0.085, -0.4, 1.06)]
                    if B.fits(F, b, 0.04, skip=("apron",), beyond=0.6):
                        break
                else:
                    continue

                def draw(pen, x=x, v=v):
                    z = -0.4
                    for z1, m in ((0.30, YELLOW), (0.48, BLACK), (0.66, YELLOW), (0.84, BLACK), (1.0, YELLOW)):
                        pen.tube((x, v, z), (x, v, z1), 0.08, m, 12, caps=False)
                        z = z1
                    pen.tube((x, v, 1.0), (x, v, 1.05), 0.08, YELLOW, 12, True, 0.045)
                B.take("bollards", F, b, draw, close=("bollard", dict(x=x, v=v)))


def _corners(B: Building) -> None:
    near = {F.wid for F in B.faces if any(o.kind not in OUT.PEOPLE for _k, o, _P in _doors(F))}
    for F in B.faces:
        if OUT.in_yard(B.T, F.wid) or F.H < 1.6:
            continue
        for i, convex in enumerate(F.convex):
            if not convex or not (B.many or F.wid in near):
                continue
            k0, k1 = (-0.012, 0.12) if i == 0 else (F.L - 0.12, F.L)
            b = [(k0, k1, 0.0, 0.045, 0.02, 1.3)]
            if not B.fits(F, b, 0.0, skip=("apron", "corners", "flash"), beyond=0.02):
                continue

            def draw(pen, k0=k0, k1=k1):
                n = 5
                for j in range(n):
                    z0, z1 = 0.02 + 1.28 * j / n, 0.02 + 1.28 * (j + 1) / n
                    pen.box(k0, k1, 0.0, 0.040, z0, z1, BLACK if j % 2 else YELLOW)
            B.take("corners", F, b, draw, close=("corner", dict(k0=k0, k1=k1)))


def _plates(B: Building) -> None:
    number = 0
    for F in B.faces:
        for k, o, P in _doors(F):
            big = o.kind in OUT.GOODS or o.kind == "gate"
            if not big and not B.many:
                continue
            number += 1
            a = 0.55 if big else 0.22
            text, half = str(number), o.width / 2
            head = P.sill + P.high
            side = half + 0.18 + a / 2
            rows = [(k + sg * side, min(head - a / 2, 3.2 if big else 1.75)) for sg in (-1, 1)]
            rows += [(k - half + a / 2, head + 0.2 + a / 2), (k + half - a / 2, head + 0.2 + a / 2)]
            for x, z in rows:
                b = [(x - a / 2, x + a / 2, 0.0, 0.035, z - a / 2, z + a / 2)]
                if B.fits(F, b):
                    def draw(pen, x=x, z=z, a=a, text=text):
                        pen.box(x - a / 2, x + a / 2, 0.0, 0.02, z - a / 2, z + a / 2, WHITE)
                        pen.text(text, x, z - a * 0.32, a * (0.64 if len(text) < 2 else 0.5), 0.024, BLACK)
                    B.take("plates", F, b, draw, close=("plate", dict(x=x, z=z, a=a, text=text)))
                    break


def _sign(B: Building) -> None:
    if B.area < 50.0 or not B.faces:
        return
    s = B.want["sign"]
    text = s["text"] or NAMES[_seed(B.id, round(B.area)) % len(NAMES)]
    face, ink = BOARDS[_seed(B.id, "board", round(B.area)) % len(BOARDS)]
    ratio = s["logo"] or (text_width(text) + 1.1) / 1.75         # board width per height

    def rank(F):                                             # the front: most and biggest doors, then the longest
        return (-sum(o.width for _k, o, _P in _doors(F)), -F.L, F.wid)
    for F in sorted(B.faces, key=rank)[:3]:
        done = False
        for high in (1.6, 1.3, 1.0, 0.75, 0.55):
            w = high * ratio
            if w > 0.6 * F.L or w > 16.0 or high > 0.22 * F.H:
                continue

            def boxes(x, w=w, high=high):
                z1 = min(F.top(x - w / 2, x + w / 2, 0.1), 16.0) - 0.45
                return [(x - w / 2, x + w / 2, 0.0, 0.12, z1 - high, z1)]
            x = B.spot(F, boxes, F.L / 2, w / 2)
            if x is None:
                continue
            b = boxes(x)
            if b[0][4] < 2.0:
                continue

            def draw(pen, x=x, w=w, high=high, z=b[0][4]):
                pen.box(x - w / 2, x + w / 2, 0.05, 0.10, z, z + high, WHITE if s["logo"] else face)
                for sg in (-1, 1):
                    pen.box(x + sg * w * 0.35 - 0.03, x + sg * w * 0.35 + 0.03, 0.0, 0.05, z + 0.06, z + high - 0.06)
                if s["logo"]:
                    pts = [pen.at(k, 0.106, q) for k, q in ((x - w / 2 + 0.02, z + 0.02), (x + w / 2 - 0.02, z + 0.02),
                                                            (x + w / 2 - 0.02, z + high - 0.02), (x - w / 2 + 0.02, z + high - 0.02))]
                    pen.part.poly(pts, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], "hardware", "small logo")
                else:
                    pen.text(text, x, z + high * 0.215, high * 0.57, 0.106, ink)
            B.take("sign", F, b, draw, close=("sign", dict(x=x, w=w, high=high, z=b[0][4], text=text, logo=bool(s["logo"]),
                                                           face=WHITE if s["logo"] else face, ink=ink)))
            done = True
            break
        if done:
            break
    for F in B.faces:                                        # a small plate beside the entrance
        for k, o, _P in _doors(F):
            if o.kind != "double":
                continue
            for sg in (1, -1):
                w, h = 0.60, 0.36
                x = k + sg * (o.width / 2 + 0.25 + w / 2)
                b = [(x - w / 2, x + w / 2, 0.0, 0.04, 1.35, 1.35 + h)]
                if B.fits(F, b):
                    def draw(pen, x=x):
                        pen.box(x - w / 2, x + w / 2, 0.0, 0.02, 1.35, 1.35 + h, face)
                        pen.text(text, x, 1.35 + 0.20, min(0.09, 0.5 / max(text_width(text), 1.0)), 0.024, ink)
                        for i in range(2):
                            pen.quad([(x - 0.2, 1.42 + i * 0.05, 0.024), (x + 0.2, 1.42 + i * 0.05, 0.024),
                                      (x + 0.2, 1.432 + i * 0.05, 0.024), (x - 0.2, 1.432 + i * 0.05, 0.024)], ink)
                    B.take("sign", F, b, draw, close=("entrance", dict(x=x, w=w, h=h, text=text, face=face, ink=ink)))
                    return


def _ranked(B: Building, what: str, least: float = 0.0) -> list:
    """The faces in a mixed but fixed order for one kind of thing."""
    return sorted((F for F in B.faces if F.L >= least), key=lambda F: _seed(B.id, what, F.wid))


def _ladder(B: Building) -> None:
    """The caged ladder up to the lowest eaves of the main hall and the hatch beside its head."""
    main = _biggest(B.members)
    if main.r.roof == "open" or main.r.eaves < 2.9 or main.area < 100.0:
        return
    faces = [F for F in _ranked(B, "ladder", 3.0) if F.sh is main and not OUT.in_yard(B.T, F.wid) and F.over < 1.5]
    faces.sort(key=lambda F: not (F.eaves_side or F.flat))                   # an eaves first, else a gable's low end
    for F in faces:
        d = F.over + (0.40 if F.eaves_side and not F.flat else 0.24)         # the stiles stand clear of the gutter
        w = 0.25
        for end in (0, 1):
            flights = max(1, math.ceil(F.roof(F.L / 2) / FLIGHT))
            step = 0.95 if flights > 1 else 0.0

            def boxes(x, d=d):
                top = max(F.roof(x), F.roof(x + step))
                low = F.top(x - 1.4, x + 1.4) - 0.5 if not F.flat else F.H
                a0, a1 = x - w - 0.14, x + w + 0.14 + step                   # (the cage may pass a window's edge)
                return [(x - w - 0.03, x + w + 0.03 + step, OFF, d, -0.1, low), (a0, a1, d - 0.06, d + 0.80, -0.1, low),
                        (a0, a1, d - 0.06, d + 0.80, low, top + 1.25)] + \
                    [(c - w - 0.03, c + w + 0.03, 0.0, d, z - 0.03, z + 0.03)
                     for c, z in _brackets(F, x, top, low, flights, step)]
            x = B.spot(F, boxes, 1.6 if end == 0 else F.L - 1.6, w + 0.14 + step, far=F.L / 2)
            if x is None:
                continue
            top, b = max(F.roof(x), F.roof(x + step)), boxes(x)
            hatch = _hatch(B, F, x)
            c = x + (step if (flights - 1) % 2 else 0.0)     # the last flight's middle
            inn = _inn(F)

            def draw(pen, x=x, d=d, top=top, b=b, flights=flights, step=step):
                _draw_ladder(pen, F, x, d, w, top, b[0][5], flights, step)
            # the plate from the ladder over the edge onto the roof is part of it
            B.take("hatch", F, b + [(c - 0.28, c + 0.28, inn - 0.01, d, top + 0.03, top + 0.09)], draw,
                   close=("ladder", dict(x=x, d=d, w=w, top=top, low=b[0][5], flights=flights, step=step)))
            if hatch is not None:
                B.items.append(hatch)
            return


def _inn(F) -> float:
    """How far in the plate from the ladder reaches: just onto the roof's edge (solar panels start 0.3 m in)."""
    return F.over - 0.26 if F.over > 0 else -0.28


def _brackets(F, x, top, low, flights, step) -> list:
    """Where a ladder is held to the wall: (its flight's middle, height)."""
    out, per = [], top / flights
    for i in range(flights):
        z = per * i + (F.foot + 0.3 if i == 0 else 0.35)
        while z < min(per * (i + 1) + (0.9 if i < flights - 1 else 0.0), low - 0.08):
            out.append((x + (step if i % 2 else 0.0), z))
            z += 2.4
    return out


def _draw_ladder(pen, F, x, d, w, top, low, flights, step) -> None:
    out = (*F.n, 0.0)
    per = top / flights
    for c, z in _brackets(F, x, top, low, flights, step):
        for sg in (-1, 1):
            pen.bar((c + sg * w, 0.0, z), (c + sg * w, d, z), 0.04, 0.012)
    for i in range(flights):
        c = x + (step if i % 2 else 0.0)
        z0 = 0.10 if i == 0 else per * i
        z1 = top + 1.1 if i == flights - 1 else per * (i + 1) + 1.0
        for sg in (-1, 1):
            pen.bar((c + sg * w, d, z0), (c + sg * w, d, z1), 0.03, 0.065, up=out, ends=True)
        n = int((min(z1, per * (i + 1)) - z0) / RUNG)
        for k in range(1, n + 1):
            pen.bar((c - w, d, z0 + k * RUNG), (c + w, d, z0 + k * RUNG), 0.028, 0.028)
        base = z0 + (CAGE_FROM if i == 0 else 2.2)
        if z1 - base > 0.8:                                  # the cage: hoops and five flats
            R, m = 0.36, 6
            arc = [(c - (w + 0.10) * math.cos(math.pi * j / m), d + (0.06 if j in (0, m) else 0.0)
                    + 0.70 * math.sin(math.pi * j / m)) for j in range(m + 1)]
            hoops = max(2, int(math.ceil((z1 - 0.1 - base) / 1.1)) + 1)
            for k in range(hoops):
                z = base + (z1 - 0.1 - base) * k / (hoops - 1)
                for (a, va), (e, ve) in zip(arc[:-1], arc[1:]):
                    pen.bar((a, va, z), (e, ve, z), 0.008, 0.05)
                for sg, q in ((-1, arc[0]), (1, arc[-1])):
                    pen.bar((c + sg * w, d, z), (*q, z), 0.008, 0.05)
            for a, v in arc[1:-1]:
                pen.bar((a, v, base), (a, v, z1 - 0.1), 0.04, 0.008, up=out)
        if i < flights - 1:                                  # a landing between two flights
            z = per * (i + 1)
            pen.box(x - w - 0.02, x + w + 0.02 + step, max(OFF, d - 0.55), d - 0.05, z - 0.05, z)
    c = x + (step if (flights - 1) % 2 else 0.0)
    pen.box(c - 0.27, c + 0.27, _inn(F), d - 0.04, top + 0.04, top + 0.08)


def _fan(pen, k, v, z, r, m) -> None:
    """A round grille on something's front: a dark ring disc and a lighter hub."""
    for q, dv, mm in ((r, 0.002, BLACK), (r * 0.35, 0.004, m)):
        pts = [(k + q * math.cos(2 * math.pi * i / 12), z + q * math.sin(2 * math.pi * i / 12), v + dv) for i in range(12)]
        pen.quad(pts, mm)


def _extract(B: Building) -> None:
    if B.area < 100.0:
        return
    n = min(4, 1 + int(B.area / 900.0)) if B.many else 1
    r = 0.16 if B.area < 600 else 0.22
    for F in _ranked(B, "extract", 4.0) * 2:
        if n <= 0:
            return
        if F.sh.r.eaves < 2.9:
            continue
        d = F.over + (0.16 if F.eaves_side or F.flat else 0.04) + 2 * r + 0.06

        def boxes(x, d=d):
            low = F.top(x - r - 0.1, x + r + 0.1) - 0.4
            top = _over(F, x) + 1.1
            return [(x - r - 0.10, x + r + 0.10, 0.0, d + r + 0.06, 2.35, low),
                    (x - r - 0.10, x + r + 0.10, d - r - 0.05, d + r + 0.06, low, top)]
        x = B.spot(F, boxes, F.L * (0.25 + 0.5 * (_seed(B.id, F.wid, n) % 100) / 100), r + 0.12)
        if x is None:
            continue
        b = boxes(x)

        def draw(pen, x=x, d=d, F=F, low=b[0][5], top=b[1][5]):
            z = 2.75
            pen.box(x - r - 0.06, x + r + 0.06, 0.0, 0.03, z - r - 0.06, z + r + 0.06)
            pen.tube((x, 0.03, z), (x, d - r, z), r, "", 12, caps=False)                       # out of the wall
            pen.box(x - r - 0.04, x + r + 0.04, d - r - 0.03, d + r + 0.04, z - r - 0.08, z + r + 0.10, DARK)   # the fan
            _fan(pen, x, d + r + 0.04, z, r * 0.8, LIGHT)
            pen.tube((x, d, z + r + 0.10), (x, d, top - 0.42), r, "", 12, caps=False)           # up over the roof
            pen.tube((x, d, top - 0.42), (x, d, top - 0.26), r, "", 12, False, r * 0.8)
            for i in range(3):
                a = 2 * math.pi * i / 3
                c, s = r * 0.75 * math.cos(a), r * 0.75 * math.sin(a)
                pen.bar((x + c, d + s, top - 0.28), (x + c, d + s, top - 0.12), 0.02, 0.02)
            pen.tube((x, d, top - 0.14), (x, d, top - 0.01), r * 1.2, "", 12, True, 0.02)       # the rain cap
            q = 3.9
            while q < low - 0.06:                                 # clamps to the wall
                pen.box(x - r - 0.03, x + r + 0.03, d - r - 0.03, d + r + 0.03, q, q + 0.05)
                pen.box(x - 0.04, x + 0.04, 0.0, d - r - 0.03, q, q + 0.05)
                q += 2.5
        B.take("extract", F, b, draw, close=("extract", dict(x=x, d=d, r=r, low=b[0][5], top=b[1][5])))
        n -= 1


def _over(F: Face, k: float) -> float:
    """The roof's upper side over the wall at k as a pipe passes it."""
    return F.roof(k)


def _meter(B: Building) -> None:
    """The meter cabinet near a corner, and from it a cable tray along the wall."""
    if not (B.on("meter") or B.on("trays")) or B.area < 20.0:
        return
    big = B.area >= 100.0
    w, h, dp = (0.9, 1.25, 0.32) if big else (0.5, 0.7, 0.20)
    z0 = 0.45 if big else 0.9
    places = []
    for F in _ranked(B, "meter", 2.5):
        if OUT.in_yard(B.T, F.wid):
            continue
        for right in ((1, 0) if _seed(B.id, "side", F.wid) % 2 else (0, 1)):
            x = B.spot(F, lambda x: [(x - w / 2, x + w / 2, OFF, dp + 0.05, z0, z0 + h)], F.L - 1.2 if right else 1.2, w / 2)
            if x is not None:
                ok = big and B.on("trays") and _tray_run(B, F, x, z0 + h, -1 if right else 1) is not None
                places.append((not ok, F, right, x))
    for _no, F, right, x in sorted(places, key=lambda q: q[0])[:1]:
        if B.on("meter"):
            def draw(pen, x=x):
                pen.box(x - w / 2 + 0.06, x + w / 2 - 0.06, OFF, 0.05, z0 + 0.1, z0 + h - 0.1)
                pen.box(x - w / 2, x + w / 2, 0.05, dp, z0, z0 + h - 0.03, LIGHT)
                pen.box(x - w / 2 - 0.0, x + w / 2, 0.036, dp + 0.03, z0 + h - 0.03, z0 + h, LIGHT)
                pen.box(x - 0.004, x + 0.004, dp, dp + 0.003, z0 + 0.05, z0 + h - 0.08, BLACK)
                pen.box(x + 0.04, x + 0.06, dp, dp + 0.03, z0 + h * 0.45, z0 + h * 0.6, BLACK)
                pen.quad([(x - w * 0.36, z0 + h * 0.66, dp + 0.003), (x - w * 0.16, z0 + h * 0.66, dp + 0.003),
                          (x - w * 0.26, z0 + h * 0.66 + w * 0.18, dp + 0.003)], YELLOW)
            B.take("meter", F, [(x - w / 2, x + w / 2, OFF, dp + 0.05, z0, z0 + h)], draw,
                   close=("meter", dict(x=x, w=w, h=h, dp=dp, z0=z0)))
        if B.on("trays") and big:
            _tray(B, F, x, z0 + h, -1 if right else 1)
        return


def _tray_run(B: Building, F: Face, x: float, foot: float, way: int):
    """(its height, from, to, the box of the cables going up) of the first height with 2 m of free wall, or None."""
    for z in (3.4, 2.9, 4.2, 5.0):
        if z > F.top(x - 0.3, x + 0.3) - 0.35:
            continue
        up = [(x - 0.09, x + 0.09, OFF, 0.10, foot + 0.07, z - 0.10)]
        if not B.fits(F, up):
            continue
        run, most = 0.0, 14.0 if B.many else 7.0
        while run < most:
            a, b = sorted((x - way * 0.15, x + way * (run + 0.5)))
            if not B.fits(F, [(a, b, 0.0, 0.26, z - 0.06, z + 0.10)]):
                break
            run += 0.5
        if run < 2.0:
            continue
        a, b = sorted((x - way * 0.15, x + way * run))
        return z, a, b, up
    return None


def _tray(B: Building, F: Face, x: float, foot: float, way: int) -> None:
    got = _tray_run(B, F, x, foot, way)
    if got is not None:
        z, a, b, up = got

        def draw(pen):
            for sg in (-0.045, 0.045):
                pen.tube((x + sg, 0.066, foot + 0.005), (x + sg, 0.066, z - 0.005), 0.025, BLACK, 6, caps=False)
            pen.box(a, b, 0.04, 0.24, z, z + 0.004)
            for v in (0.04, 0.236):
                pen.box(a, b, v, v + 0.004, z + 0.004, z + 0.06)
            for v in (0.09, 0.14, 0.19):
                pen.tube((a + 0.03, v, z + 0.03), (b - 0.03, v, z + 0.03), 0.02, BLACK, 6)
            n = max(2, int((b - a) / 1.5) + 1)
            for i in range(n):
                c = a + 0.12 + (b - a - 0.24) * i / (n - 1)
                pen.box(c - 0.02, c + 0.02, 0.0, 0.25, z - 0.03, z)
                pen.box(c - 0.02, c + 0.02, 0.0, 0.02, z, z + 0.09)
        B.take("trays", F, [(*up[0][:4], foot, z)] + [(a, b, 0.0, 0.26, z - 0.06, z + 0.10)], draw,
               close=("tray", dict(x=x, foot=foot, z=z, a=a, b=b, way=way)))


def _tap(B: Building) -> None:
    n = 2 if B.many and B.area > 150 else 1
    for F in _ranked(B, "tap", 1.6):
        if n <= 0:
            return
        if OUT.in_yard(B.T, F.wid):
            continue
        x = B.spot(F, lambda x: [(x - 0.11, x + 0.11, OFF, 0.2, 0.40, 0.95)], F.L * (0.2 + (_seed(F.wid, "tap") % 60) / 100), 0.11)
        if x is None:
            continue

        def draw(pen, x=x):
            pen.box(x - 0.10, x + 0.10, OFF, 0.05, 0.42, 0.93, LIGHT)
            pen.tube((x, 0.066, 0.42), (x, 0.066, 0.78), 0.014, "", 8)
            pen.tube((x, 0.05, 0.78), (x, 0.13, 0.78), 0.018, "small RAL 1036", 8)
            pen.tube((x, 0.12, 0.79), (x, 0.13, 0.68), 0.014, "small RAL 1036", 8)
            pen.tube((x, 0.08, 0.79), (x, 0.08, 0.85), 0.008, "small RAL 1036", 6)
            pen.box(x - 0.045, x + 0.045, 0.07, 0.09, 0.85, 0.865, "small RAL 3020")
        B.take("tap", F, [(x - 0.11, x + 0.11, OFF, 0.2, 0.40, 0.95)], draw, close=("tap", dict(x=x)))
        n -= 1


def _units(B: Building) -> None:
    if B.area < 50.0:
        return
    n = 1 + (min(3, int(B.area / 600)) if B.many else 0)
    faces = _ranked(B, "unit", 2.0)
    faces.sort(key=lambda F: F.sh.r.eaves > 4.5)             # the offices first
    for F in faces:
        for j in range(2):
            if n <= 0:
                return
            z = 2.7 if F.H > 4.0 else max(0.5, min(F.H - 1.35, 2.5))

            def boxes(x):
                return [(x - 0.47, x + 0.47, 0.0, 0.52, z - 0.06, z + 0.72)]
            x = B.spot(F, boxes, F.L * (0.75 if _seed(F.wid, "unit") % 2 else 0.25) + j * 1.1, 0.47)
            if x is None:
                break

            def draw(pen, x=x, z=z):
                for sg in (-0.3, 0.3):
                    pen.box(x + sg - 0.02, x + sg + 0.02, 0.0, 0.46, z - 0.04, z)
                    pen.box(x + sg - 0.02, x + sg + 0.02, 0.0, 0.03, z, z + 0.25)
                pen.box(x - 0.42, x + 0.42, 0.12, 0.46, z, z + 0.66, WHITE)
                _fan(pen, x - 0.10, 0.46, z + 0.33, 0.25, LIGHT)
                pen.box(x + 0.42, x + 0.45, 0.20, 0.30, z + 0.10, z + 0.34, LIGHT)
                pen.tube((x + 0.435, 0.0, z + 0.22), (x + 0.435, 0.20, z + 0.22), 0.02, WHITE, 6)
            B.take("unit", F, boxes(x), draw, close=("unit", dict(x=x, z=z)))
            n -= 1


def _pipe_feet(B: Building) -> None:
    for F, k, v, z, r in B.pipes:
        if z > F.level + 0.6:
            continue
        z -= F.level
        g = [(k - 0.20, k + 0.20, max(0.0, v - 0.12), v + 0.28, z - 0.30, z + 0.035)]
        slab = z > -0.3 and B.fits(F, g, 0.0, skip=("pipe", "flash"), beyond=0.3)
        sleeve = (k - r - 0.03, k + r + 0.03, max(0.0, v - r - 0.03), v + r + 0.03, z + 0.035, z + 1.0)
        if not B.fits(F, [sleeve], 0.0, skip=("pipe", "apron", "flash"), beyond=0.3):
            continue

        def draw(pen, k=k, v=v, z=z, r=r, slab=slab, g=g):
            if slab:
                pen.box(*g[0], kind="concrete")
                pen.box(k - 0.11, k + 0.11, v + 0.06, v + 0.24, z + 0.034, z + 0.045)
                for i in range(4):
                    q = k - 0.075 + 0.05 * i
                    pen.box(q - 0.008, q + 0.008, v + 0.08, v + 0.22, z + 0.045, z + 0.046, BLACK)
            pen.tube((k, v, z + 0.036), (k, v, z + 0.96), min(r + 0.012, v), DARK, 10, caps=False)
            pen.tube((k, v, z + 0.96), (k, v, z + 1.0), min(r + 0.02, v), DARK, 10)
        B.take("pipe_feet", F, ([(*g[0][:5], z + 0.05)] if slab else []) + [sleeve], draw,
               close=("foot", dict(k=k, v=v, z=z, r=r, slab=g[0] if slab else None)))


def _bins(B: Building) -> None:
    n = 3 if B.many and B.area > 60 else 2 if B.many else 1
    for F in sorted(_ranked(B, "bin", 1.6), key=lambda F: not any(o.kind in OUT.PEOPLE for _k, o, _P in _doors(F))):
        if OUT.in_yard(B.T, F.wid):
            continue
        doors = [k + sg * (o.width / 2 + 1.0) for k, o, _P in _doors(F) if o.kind in OUT.PEOPLE for sg in (1, -1)]
        want = doors[_seed(F.wid, "bin") % len(doors)] if doors else F.L * 0.3
        got = 0
        while got < n:
            def boxes(x):
                return [(x - 0.34, x + 0.34, 0.05, 0.95, -0.4, 1.12)]
            x = B.spot(F, boxes, want, 0.34, gap=0.02)
            if x is None:
                break
            colour = BINS[(_seed(F.wid, "bins") + got) % len(BINS)]

            def draw(pen, x=x, m=colour):
                pen.box(x - 0.34, x + 0.34, 0.05, 0.95, -0.4, 0.025, kind="concrete")
                lo, hi = pen.F.ring(x - 0.23, x + 0.23, 0.20, 0.72), pen.F.ring(x - 0.29, x + 0.29, 0.14, 0.86)
                if W._area(lo) < 0:
                    lo, hi = lo[::-1], hi[::-1]
                zl = pen.F.level
                OUT._solid(pen.part, [(*p, 0.07 + zl) for p in lo], [(*p, 1.0 + zl) for p in hi], "hardware", m)
                pen.box(x - 0.30, x + 0.30, 0.13, 0.88, 1.0, 1.05, m)
                for sg in (-0.26, 0.26):
                    pen.tube((x + sg - 0.02, 0.19, 0.125), (x + sg + 0.02, 0.19, 0.125), 0.10, BLACK, 10)
                pen.tube((x - 0.22, 0.10, 1.03), (x + 0.22, 0.10, 1.03), 0.015, BLACK, 6)
            B.take("bin", F, boxes(x), draw, close=("bin", dict(x=x, colour=colour)))
            want = x + 0.75
            got += 1
        if got:
            return


def _louvres(B: Building) -> None:
    """Louvred vents high in the gables (and in the walls of a flat roof)."""
    for F in B.faces:
        if F.sh.r.roof == "open" or (F.eaves_side and not F.flat) or F.L < 2.0:
            continue
        big = F.sh.r.eaves > 3.2
        w, h = (1.1, 0.8) if big else (0.36, 0.26)
        n = 1 if not B.many or F.L < 6 else min(4, max(2, int(F.L / 9)))
        for i in range(n):
            want = F.L * (i + 0.5) / n if n > 1 else F.L / 2

            def boxes(x):
                z = F.top(x - w / 2, x + w / 2) - (0.55 if big else 0.22) - h
                return [(x - w / 2, x + w / 2, 0.0, 0.09, z, z + h)]
            x = B.spot(F, boxes, want, w / 2, far=3.0)
            if x is None or boxes(x)[0][4] < 1.2:
                continue

            def draw(pen, x=x, b=boxes(x)[0], w=w, h=h):
                z, t = b[4], 0.05 if h > 0.5 else 0.025
                pen.box(x - w / 2 + t, x + w / 2 - t, 0.0, 0.012, z + t, z + h - t, BLACK)
                for k0, k1, z0, z1 in ((x - w / 2, x + w / 2, z, z + t), (x - w / 2, x + w / 2, z + h - t, z + h),
                                       (x - w / 2, x - w / 2 + t, z + t, z + h - t), (x + w / 2 - t, x + w / 2, z + t, z + h - t)):
                    pen.box(k0, k1, 0.0, 0.08, z0, z1)
                m = max(3, round((h - 2 * t) / 0.11))
                for j in range(m):
                    q = z + t + (h - 2 * t) * (j + 0.5) / m
                    s = (h - 2 * t) / m * 0.45
                    pen.quad([(x - w / 2 + t, q - s, 0.072), (x + w / 2 - t, q - s, 0.072),
                              (x + w / 2 - t, q + s, 0.02), (x - w / 2 + t, q + s, 0.02)], "")
            B.take("vents", F, boxes(x), draw, close=("louvre", dict(x=x, z=boxes(x)[0][4], w=w, h=h)))


# ----------------------------------------------------------------------------------------------------------------------
# the things on the roofs
# ----------------------------------------------------------------------------------------------------------------------

def _roof_taken(T, sh) -> list:
    """What is on a roof already: (u0, u1, v0, v1) of the roof lights and the solar panels."""
    from . import workshop_fittings as FIT
    fr = sh.frame
    far = (fr.umin - 5, fr.umax + 5)
    out = []
    if fr.prof is not None:
        from . import workshop_roofs as RO
        out += [(u0, u1, v0, v1) for v0, v1, u0, u1 in RO.lights(sh)]
        out += [(*far, min(g), max(g)) for g in fr.prof.glazed] + [(*far, v - 0.4, v + 0.4) for v in fr.prof.valleys]
    else:
        out += [(*far, v0, v1) for v0, v1 in W._light_bands(sh)]
    if FIT._wears(sh.r.roof_material, FIT.SOLAR_LOOK):
        for V, *_ in FIT._solar(T, sh).faces():
            us, vs = zip(*((x * fr.ux + y * fr.uy, x * fr.vx + y * fr.vy) for x, y, _z in V))
            out.append((min(us), max(us), min(vs), max(vs)))
    return out


def _roof_free(B: Building, sh, u0, u1, v0, v1, edge: float = 0.5) -> bool:
    """May a thing stand on the roof there?"""
    fr = sh.frame
    if sh.r.id not in B.roofs:
        B.roofs[sh.r.id] = _roof_taken(B.T, sh)
    if any(a < u1 + 0.1 and b > u0 - 0.1 and c < v1 + 0.02 and d > v0 - 0.02 for a, b, c, d in B.roofs[sh.r.id]):
        return False
    ring = [(u * fr.ux + v * fr.vx, u * fr.uy + v * fr.vy) for u, v in
            ((u0 - edge, v0 - edge), (u1 + edge, v0 - edge), (u1 + edge, v1 + edge), (u0 - edge, v1 + edge))]
    if not all(W._point_in(sh.poly, x, y) for x, y in ring) or any(MZ._overlap(ring, k[0]) for k in B.keep):
        return False
    n = len(sh.poly)                                         # an inner corner of the outline between its corners
    return not any(W._point_in(ring, *sh.poly[i]) for i in range(n)) and \
        not any(W._point_in(h, *ring[0]) or any(W._point_in(ring, *p) for p in h) for h in sh.holes)


def _roof_box(B: Building, kind: str, sh, u0, u1, v0, v1, up: float, draw, close=()) -> Item:
    """A thing on the roof, ``up`` over its highest point there."""
    fr, lv = sh.frame, B.T.room_level.get(sh.r.id, 0.0)
    ring = [(u * fr.ux + v * fr.vx, u * fr.uy + v * fr.vy) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    zs = [fr.under_uv(u0 + (u1 - u0) * i / 6, v0 + (v1 - v0) * j / 6) + fr.th for i in range(7) for j in range(7)]
    B.roofs[sh.r.id].append((u0, u1, v0, v1))
    return Item(kind, [(ring, min(zs) + lv - 0.03, max(zs) + lv + up)], draw, [], sh.r.id, close)


def _hatch(B: Building, F: Face, k: float):
    """The roof hatch, a step in from the ladder's head: a kerb and a lid."""
    sh = F.sh
    fr = sh.frame
    for inn in (1.6, 2.0, 2.6, 3.4, 4.5):
        for dk in (0.0, 1.2, -1.2, 2.4, -2.4):
            x, y = F.p(k + dk, -inn - F.s.h * 2)
            u, v = x * fr.ux + y * fr.uy, x * fr.vx + y * fr.vy
            a = 0.5
            if not _roof_free(B, sh, u - a, u + a, v - a, v + a, 0.3):
                continue

            def draw(part, u=u, v=v):
                _on_roof(part, B.T, sh, u - 0.42, u + 0.42, v - 0.42, v + 0.42, 0.30, LIGHT)
                _on_roof(part, B.T, sh, u - 0.48, u + 0.48, v - 0.48, v + 0.48, 0.38, "", 0.30)
            return _roof_box(B, "hatch", sh, u - a, u + a, v - a, v + a, 0.42, draw, ("lid", dict(sh=sh, u=u, v=v)))
    return None


def _on_roof(part, T, sh, u0, u1, v0, v1, up: float, m: str, low: float | None = None, kind="hardware") -> None:
    """A box standing on the roof that follows its slope, ``up`` high (from ``low`` over the roof; None = in it)."""
    fr, lv = sh.frame, T.room_level.get(sh.r.id, 0.0)
    vs = [v0] + [b for b in fr.breaks if v0 + 1e-6 < b < v1 - 1e-6] + [v1]
    for a, b in zip(vs[:-1], vs[1:]):
        def at(u, v, h):
            return (u * fr.ux + v * fr.vx, u * fr.uy + v * fr.vy, fr.under_uv(u, v) + fr.th + lv + h)
        base = -0.02 if low is None else low
        ring = ((u0, a), (u1, a), (u1, b), (u0, b))
        OUT._solid(part, [at(u, v, base) for u, v in ring], [at(u, v, up) for u, v in ring], kind, m)


def _vents(B: Building) -> None:
    """Vents along the ridge; on a flat roof round cowls in a row."""
    for sh in B.members:
        fr = sh.frame if sh.r.roof != "open" else None
        if fr is None or sh.under or sh.area < 60.0:
            continue
        ridges = [fr.vm] if fr.prof is None and sh.r.roof == "pitched" else \
            list(fr.prof.ridges) if fr.prof is not None and sh.r.roof in ("pitched", "hipped", "uneven") else []
        L = fr.umax - fr.umin
        for v in ridges:
            n = min(12, max(1, round(L / (7.0 if B.many else 14.0))))
            for i in range(n):
                c = fr.umin + L * (i + 0.5) / n
                a, w = 1.1, 0.27
                if not _roof_free(B, sh, c - a, c + a, v - w, v + w, 0.6):
                    continue

                def draw(part, c=c, v=v, a=a, w=w, sh=sh):
                    _on_roof(part, B.T, sh, c - a, c + a, v - w * 0.66, v + w * 0.66, 0.20, BLACK)      # the open throat
                    for e in (-1, 1):
                        _on_roof(part, B.T, sh, c + e * a - (0.03 if e > 0 else 0.0), c + e * a + (0.03 if e < 0 else 0.0),
                                 v - w * 0.9, v + w * 0.9, 0.21, "")
                    for j in range(2):                                                                   # its slats
                        for sg in (-1, 1):
                            q = v + sg * w * 0.78
                            _on_roof(part, B.T, sh, c - a + 0.03, c + a - 0.03, q - 0.008, q + 0.008, 0.095 + j * 0.09, "",
                                     0.045 + j * 0.09)
                    _on_roof(part, B.T, sh, c - a - 0.05, c + a + 0.05, v - w, v + w, 0.235, "", 0.21)   # its cap
                B.items.append(_roof_box(B, "vents", sh, c - a - 0.05, c + a + 0.05, v - w, v + w, 0.25, draw,
                                         ("ridge", dict(sh=sh, u=c, v=v, a=a, w=w))))
        if sh.r.roof == "flat":
            n = min(10, max(1, round(sh.area / (250.0 if B.many else 700.0))))
            for i in range(n):
                u, v = fr.umin + L * (i + 0.5) / n, fr.vm + (fr.vmax - fr.vmin) * 0.2 * (1 if i % 2 else -1)
                for dv in (0.0, 1.0, -1.0, 2.0, -2.0):
                    if _roof_free(B, sh, u - 0.3, u + 0.3, v + dv - 0.3, v + dv + 0.3, 0.8):
                        break
                else:
                    continue

                def draw(part, u=u, v=v + dv, sh=sh, fr=fr):
                    _on_roof(part, B.T, sh, u - 0.28, u + 0.28, v - 0.28, v + 0.28, 0.25, LIGHT)
                    x, y = u * fr.ux + v * fr.vx, u * fr.uy + v * fr.vy
                    z = fr.under_uv(u, v) + fr.th + B.T.room_level.get(sh.r.id, 0.0)
                    part.tube((x, y, z + 0.25), (x, y, z + 0.55), 0.16, "hardware", 12, "", False)
                    part.tube((x, y, z + 0.55), (x, y, z + 0.62), 0.26, "hardware", 12, "")
                    part.tube((x, y, z + 0.62), (x, y, z + 0.72), 0.26, "hardware", 12, "", True, 0.05)
                B.items.append(_roof_box(B, "vents", sh, u - 0.3, u + 0.3, v + dv - 0.3, v + dv + 0.3, 0.74, draw,
                                         ("cowl", dict(sh=sh, u=u, v=v + dv))))


# ----------------------------------------------------------------------------------------------------------------------
# all of it
# ----------------------------------------------------------------------------------------------------------------------

STEPS = (("door_lamps", _door_lamps), ("plates", _plates), ("bollards", _bollards), ("corners", _corners), ("sign", _sign),
         ("hatch", _ladder), ("extract", _extract), ("vents", _louvres), ("vents", _vents), ("floods", _floods),
         (("meter", "trays"), _meter), ("unit", _units), ("pipe_feet", _pipe_feet), ("tap", _tap), ("bin", _bins))
# what is left out first when a building would pass MOST_TRIS
LESS = ("plates", "vents", "trays", "corners", "extract", "bin", "floods", "unit", "hatch", "bollards", "sign", "tap",
        "meter", "pipe_feet", "door_lamps")


def layout(T, key: str) -> Building:
    """Everything small on one building (``T.buildings``' key), kept on ``T``."""
    kept = getattr(T, "_small", None)
    if kept is None:
        kept = T._small = {}
    if key not in kept:
        members = T.buildings[key]
        B = kept[key] = _collect(T, key, members, setting(_biggest(members).r))
        for kinds, step in STEPS:
            if any(B.on(k) for k in ((kinds,) if isinstance(kinds, str) else kinds)):
                step(B)
    return kept[key]


def _draw(B: Building, it: Item) -> W.Part:
    part = W.Part("", "trim")
    F = next((F for F in B.faces if F.wid == it.where), None)
    it.draw(part if F is None or it.where in {sh.r.id for sh in B.members} else Pen(part, F))
    return part


class Fittings(W.Part):
    """The item number on each face lets a picture replace one fitting at a time."""
    __slots__ = ("pieces",)


def build(T, key: str, without=()) -> W.Part:
    """The building's part; ``without`` = the numbers (in ``layout(T, key).items``) of what a Close-up form stands in for."""
    B = layout(T, key)
    part = Fittings(f"small {B.id}", "trim")
    part.pieces = []
    rows = [(it, _draw(B, it)) for it in B.items]
    total = sum(p.tris() for _it, p in rows) + LAMP_TRIS * sum(len(it.lamps) for it, _p in rows)
    for kind in LESS:                                        # a very big hall: every second one of a kind goes
        if total <= MOST_TRIS:
            break
        mine = [r for r in rows if r[0].kind == kind]
        for r in mine[1::2]:
            rows.remove(r)
            total -= r[1].tris() + LAMP_TRIS * len(r[0].lamps)
    B.items = [it for it, _p in rows]
    for i, (_it, p) in enumerate(rows):
        if i not in without:
            part.pieces.extend([i + 1] * len(p.N))
            part.add(p)
    return part


LAMP_TRIS = 34                      # a lamp's own shape (core/lamps.py, level "light")


def lamps(ws, T=None) -> dict:
    """{building's part name: [(lamp kind, at, aim, w, h)]} – the lamps to hang (``blender/maker_looks_small.py``)."""
    T = T or W._Topo(ws)
    out = {}
    for key, _rid in _wanted(T):
        part = build(T, key)
        out[part.name] = [q for it in layout(T, key).items for q in it.lamps]
    return {n: rows for n, rows in out.items() if rows}


def switches(ws, T=None) -> dict:
    """{building's part name: its lamps' switch}."""
    T = T or W._Topo(ws)
    return {f"small {rid}": setting(T.shape_of[rid].r)["lamps"] for _key, rid in _wanted(T)}


def middle(T, name: str) -> tuple:
    """The middle of a building's floor (the lamps' object stands there: their light fades with the distance to it)."""
    ps = [p for sh in T.buildings[T.building[id(T.shape_of[name.partition(" ")[2]])]] for p in sh.poly]
    xs, ys = zip(*ps)
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, T.room_level[name.partition(" ")[2]]


def _wanted(T) -> list:
    """The buildings that have small fittings: (key, biggest room's id)."""
    out = []
    for key, members in T.buildings.items():
        big = _biggest(members)
        if big.r.roof != "open" and setting(big.r)["amount"] != "none":
            out.append((key, big.r.id))
    return out


def plan(T, detail: str) -> dict:
    if detail != "full":
        return {}
    return {f"small {rid}": (lambda key=key: build(T, key)) for key, rid in _wanted(T)}


def names(T, wid: str) -> set:
    """The part a change of an opening in this wall touches – every building's: a ramp or a way reaches over to another."""
    return {f"small {rid}" for _key, rid in _wanted(T)}


def changes(T, rooms: set, **_items) -> set:
    return names(T, "") if rooms else set()


def check(ws, T) -> list:
    return []                                                # what has no place is left out: never a problem to solve
