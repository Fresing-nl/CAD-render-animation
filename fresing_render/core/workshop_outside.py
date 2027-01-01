"""What hangs on and stands against a workshop's outer walls (task 0820a). Pure Python, no Blender.

Each is a choice of an **opening**, kept in ``Opening.more`` like the door choices of task 0622 (so it moves with its
door, its wall and its building; an older version keeps the keys):

* ``canopy``  – ``"none"``, ``"flat"`` (a steel canopy on tie rods) or ``"glass"``: over a door that leads outdoors;
* ``dock``    – ``"none"``, ``"ramp"`` or ``"yard"``: a loading dock at a roller or sectional door – a leveller plate in
  the floor, two rubber bumpers, a shelter with curtains, wheel guides, and in the place of the door's apron the
  truck's side:
  ``"ramp"`` = a sunk ramp between two walls, 1.20 m deep at the building and level with the ground 12 m out;
  ``"yard"`` = a yard 1.20 m under the floor along the whole wall. Docks closer than 2.5 m share one ramp. The ground is
  lowered by the building's terrain stamp – without a terrain the ground is flat and hides the ramp;
* ``steps``   – ``"none"``, ``"front"``, ``"left"`` or ``"right"`` (seen from outside, facing the door): a landing with
  steps down to the ground at a personnel or double door whose sill is raised (an upper floor's way out), or that
  opens onto a loading yard;
* ``style`` of a window – ``"window"``, ``"band"`` (a strip of windows with a vent row) or ``"front"`` (a glass front:
  posts and rails): drawn by ``core/workshop.py``.

``along(ws, wall, style)`` puts a band or a glass front in the longest free stretch of a wall; ``add_annex(ws, wall)``
builds a low annex against it, out of ordinary walls and an ordinary room.

Sizes (22 Dec 2026, read as search summaries – the pages themselves were not opened): a dock 1.25 m high as the most
common, at most 10 % ramp (Stertil, "How to design"); shelters 3.4 x 3.4 m as the most common (Stertil / Loading
Systems); bumpers 450 x 250 x 100 mm (Polymax); levellers 2.0 m wide, 2.0 to 3.5 m long (Fortress, Prodok); a canopy
over a personnel door 0.9 to 1.5 m deep (Alumasc, Abberton). The 3 m of a goods door's canopy is a choice of ours.
"""

from __future__ import annotations

import copy
import math

from . import workshop as W
from . import workshop_mezz as MZ

ABSOLUTE = True                 # the parts here stand at their own heights (their wall's building's level)
CANOPIES = ("none", "flat", "glass")
DOCKS = ("none", "ramp", "yard")
STEPS = ("none", "front", "left", "right")
STYLES = ("window", "band", "front")
CHOICES = {"canopy": CANOPIES, "dock": DOCKS, "steps": STEPS}
WORDS = {"canopy": "canopy", "dock": "loading dock", "steps": "outside steps"}
CANOPY = {"door": 1.2, "double": 1.5, "roller": 3.0, "sectional": 3.0, "gate": 3.0}     # how far each reaches out
CANOPY_THICK = 0.14
GOODS = ("roller", "sectional")
PEOPLE = ("door", "double")
DOCK = 1.20                     # the truck's side lies this far under the floor
RAMP = 12.0                     # a ramp's length (8.75 %)
RAMP_SIDE = 0.8                 # it is this much wider than the door, each side
RAMP_WALL = 0.20
BESIDE = 0.8                    # the ground dips this far beside a ramp's walls
SHARE = 2.5                     # docks closer than this share one ramp
BACK = 1.0                      # the ground is lowered this far in under the floor, so none shows at the dock's face
SHELTER = (0.60, 0.55, 0.50, 0.60, 0.90)    # out from the wall, wider each side, higher, curtain width, head curtain
PLATE = (2.0, 2.5)              # a leveller's plate
BUMPER = (0.25, 0.10, 0.45)
GUIDE = (1.38, 0.8, 3.2, 3.8)   # wheel guides: from the middle, where they start, where they flare, where they end
STEPS_WIDE = 1.0
STEPS_LEAST = 0.30              # under this rise a door needs no steps
LAND = 1.2


def choice(o, key: str) -> str:
    v = (o.more or {}).get(key, "none") if isinstance(o.more, dict) else "none"
    return v if isinstance(v, str) and v in CHOICES[key] else "none"


def style_of(o) -> str:
    """How a window is made: ``STYLES``."""
    v = (o.more or {}).get("style", "window") if isinstance(o.more, dict) else "window"
    return v if isinstance(v, str) and v in STYLES else "window"


class Place:
    """A door in its outer wall: a frame with u along the wall and v out from its outer face, z up from ``z0``."""

    class _Rails:
        rail_kind = "tubes"

    def __init__(self, T, o, s, out):
        self.o, self.seg, self.out = o, s, out
        self.v, self.u = out, (out[1], -out[0])
        self.m = Place._Rails
        half = s.wall.thickness / 2
        self.thick = s.wall.thickness
        self.x, self.y = s.ax + s.dx * o.at + out[0] * half, s.ay + s.dy * o.at + out[1] * half
        self.level = T.wall_level.get(o.wall, 0.0)
        self.top = T.H[o.wall]
        self.sill = max(o.sill, 0.0)
        self.high = max(0.2, min(o.height, self.top - self.sill))

    @staticmethod
    def across(T, o) -> tuple:
        """The way u runs for the door (as ``place``'s, for a door that leads outdoors)."""
        return place(T, o).u

    def p(self, a: float, b: float, z: float = 0.0) -> tuple:
        return (self.x + self.u[0] * a + self.v[0] * b, self.y + self.u[1] * a + self.v[1] * b, z)


def place(T, o):
    """The door's ``Place`` when it leads outdoors, else None (an inside door, a wall on its own, a curved wall)."""
    mine = T.of_wall.get(o.wall, ())
    if len(mine) != 1 or o.kind not in W.OPENINGS or not (W._is_num(o.at) and W._is_num(o.width)):
        return None
    s = T.segs[mine[0]]
    left, right = T.cover((s.j, True)), T.cover((s.j, False))
    if (left is None) == (right is None):
        return None
    n = (-s.dy, s.dx) if left is None else (s.dy, -s.dx)
    return Place(T, o, s, n)


def _docks(T, wall: str | None = None) -> list:
    """The places with a loading dock (of one wall)."""
    kept = T.__dict__.get("_docks")                   # task 0820c: once per ``_Topo`` – every building of a site asks
    if kept is None:
        kept = T.__dict__["_docks"] = []
        for o in T.openings:
            if o.kind in GOODS and choice(o, "dock") != "none" and o.sill <= 0.05:
                P = place(T, o)
                if P is not None:
                    kept.append(P)
    return [P for P in kept if wall is None or P.o.wall == wall]


def bays(T, walls=None) -> list:
    """The docks' truck sides: (kind, the places on it from left to right, their span along the wall (a0, a1) from the
    first one's middle). Docks that stand close share one; a yard takes the whole wall."""
    by = {}
    for P in _docks(T):
        if walls is None or P.o.wall in walls:
            by.setdefault(P.o.wall, []).append(P)
    out = []
    for wid in sorted(by):
        Ps = by[wid]
        s = Ps[0].seg
        sg = 1.0 if s.dx * Ps[0].u[0] + s.dy * Ps[0].u[1] > 0 else -1.0     # is u the wall's own direction?
        Ps.sort(key=lambda P: P.o.at * sg)
        if any(choice(P.o, "dock") == "yard" for P in Ps):
            first = Ps[0].o.at
            ends = sorted(((0.0 - first) * sg, (s.L - first) * sg))
            out.append(("yard", Ps, (ends[0], ends[1])))
            continue
        run = []
        for P in Ps:
            a = (P.o.at - Ps[0].o.at) * sg
            lo, hi = a - P.o.width / 2 - RAMP_SIDE, a + P.o.width / 2 + RAMP_SIDE
            if run and lo - run[-1][2] < SHARE:
                run[-1][1].append(P)
                run[-1][2] = max(run[-1][2], hi)
            else:
                run.append([lo, [P], hi, a])
        for lo, ps, hi, a in run:
            out.append(("ramp", ps, (lo - a, hi - a)))
    return out


def _bays_of(T, wall: str) -> list:
    """The truck sides at one wall in metres along it: [(kind, from, to, the places on it)] (kept on ``T``)."""
    kept = getattr(T, "_outside_bays", None)
    if kept is None:
        kept = T._outside_bays = {}
        for kind, ps, (a0, a1) in bays(T):
            o, s = ps[0].o, ps[0].seg
            sg = 1.0 if s.dx * ps[0].u[0] + s.dy * ps[0].u[1] > 0 else -1.0
            lo, hi = sorted((o.at + a0 * sg, o.at + a1 * sg))
            kept.setdefault(o.wall, []).append((kind, lo, hi, ps))
    return kept.get(wall, [])


def ramp_at(T, o, grow: float = 0.0):
    """The door whose sunk ramp lies before the opening ``o`` (within ``grow`` of it), or None."""
    for kind, lo, hi, ps in _bays_of(T, o.wall):
        if kind == "ramp" and o.at + o.width / 2 + grow > lo and o.at - o.width / 2 - grow < hi:
            return ps[0].o
    return None


def clear_beside(T, o, half: float) -> float:
    """Half the width a door's slab may have so it ends before a ramp beside it and the ground that dips there."""
    for kind, lo, hi, _ps in _bays_of(T, o.wall):
        if kind == "ramp":
            half = min(half, max(lo - BESIDE - o.at, o.at - hi - BESIDE))
    return half


def pipe_at(T, wall: str) -> tuple:
    """What a downpipe on this wall must know: (the stretches along the wall it keeps out of – canopies, shelters,
    outside steps –, the stretches where the ground lies ``DOCK`` lower)."""
    out = []
    for o in T.openings:
        if o.wall != wall or not isinstance(o.more, dict) or not o.more:
            continue
        a = []
        P = _wants(T, o, "canopy")
        if P is not None:
            a += [-_canopy_half(P), _canopy_half(P)]
        P = _wants(T, o, "dock")
        if P is not None:
            a += [-o.width / 2 - SHELTER[1], o.width / 2 + SHELTER[1]]
        P = _wants(T, o, "steps")
        if P is not None:
            _h, (a0, a1), (ta, _tb), (da, _db), _side, s = _steps_plan(T, P)
            a += [a0, a1, ta + da * s["run"]]
        if a:
            s, u = T.segs[T.of_wall[wall][0]], Place.across(T, o)
            sg = 1.0 if s.dx * u[0] + s.dy * u[1] > 0 else -1.0
            lo, hi = sorted((min(a) * sg, max(a) * sg))
            out.append((o.at + lo - 0.12, o.at + hi + 0.12))
    return out, [(lo - BESIDE, hi + BESIDE) for _k, lo, hi, _ps in _bays_of(T, wall)]


def in_yard(T, wall: str) -> bool:
    """Does the wall stand over a loading yard (1.20 m under the floor)?"""
    return any(kind == "yard" for kind, *_ in _bays_of(T, wall))


def no_apron(T, o) -> bool:
    """A door without a slab in front of it (``workshop_site.aprons``): over a loading yard, or at a ramp's side."""
    return in_yard(T, o.wall) or ramp_at(T, o, BESIDE) is not None


def aprons(T, walls=None) -> list:
    """The truck sides as (door id, middle of the edge at the wall, out, half width, depth, drop at the wall, drop at
    the far end, back) – ``workshop_site`` makes its aprons and the ground under them from these."""
    out = []
    for kind, ps, (a0, a1) in bays(T, walls):
        P = ps[0]
        far = 0.15 if kind == "ramp" else DOCK + 0.01 * RAMP
        out.append((P.o.id, P.p((a0 + a1) / 2, 0.0)[:2], P.out, (a1 - a0) / 2, RAMP, DOCK, far, BACK))
    return out


def rise(T, o) -> float:
    """How far a door's sill lies over the ground in front of it."""
    return max(o.sill, 0.0) + (DOCK if in_yard(T, o.wall) else 0.15)


# ----------------------------------------------------------------------------------------------------------------------
# the parts
# ----------------------------------------------------------------------------------------------------------------------

def _solid(part: W.Part, low: list, high: list, kind: str, m: str = "") -> None:
    """A body between two rings of points (as many each, in the same order): its sides, its bottom and its top."""
    from .workshop_steel import _outward
    n = len(low)
    c = tuple(sum(p[i] for p in low + high) / (2 * n) for i in range(3))
    for i in range(n):
        j = (i + 1) % n
        part.auto(_outward([low[i], low[j], high[j], high[i]], c), kind, m)
    part.auto(_outward(list(low), c), kind, m)
    part.auto(_outward(list(high), c), kind, m)


def _box(part, P, a0, a1, b0, b1, z0, z1, kind) -> None:
    ring = ((a0, b0), (a1, b0), (a1, b1), (a0, b1))
    _solid(part, [P.p(a, b, z0) for a, b in ring], [P.p(a, b, z1) for a, b in ring], kind)


def canopy_at(P: Place) -> float:
    """The canopy's underside over the floor."""
    return P.sill + P.high + (SHELTER[2] + 0.10 if choice(P.o, "dock") != "none" else 0.20)


def _canopy_half(P: Place) -> float:
    half = P.o.width / 2 + (0.6 if P.o.kind not in PEOPLE else 0.3)
    if choice(P.o, "dock") != "none":
        half = max(half, P.o.width / 2 + SHELTER[1] + 0.2)
    return half


def _canopy(P: Place) -> W.Part:
    part = W.Part(f"canopy {P.o.id}", "openings")
    goods = P.o.kind not in PEOPLE
    deep = CANOPY.get(P.o.kind, 1.2)
    half = _canopy_half(P)
    z = canopy_at(P)
    n = max(1, int(math.ceil((2 * half - 0.2) / (2.5 if goods else 1.6))))
    arms = [-half + 0.1 + (2 * half - 0.2) * i / n for i in range(n + 1)]
    up = min(0.45 * deep, P.top - z - CANOPY_THICK - 0.10)           # the rods' height on the wall over the canopy
    if choice(P.o, "canopy") == "glass":
        fall = 0.05 * deep
        for a in arms:
            part.beam(P.p(a, 0.0, z + 0.06 + fall), P.p(a, deep - 0.05, z + 0.06), 0.03, 0.10, "steel")
        zt = z + 0.115
        part.auto((P.p(-half, 0.01, zt + fall), P.p(-half, deep, zt), P.p(half, deep, zt), P.p(half, 0.01, zt + fall))
                  [::-1], "glass")
        for b, z1 in ((deep - 0.03, z + 0.085), (0.02, z + 0.085 + fall)):     # a rail along its front and at the wall
            part.beam(P.p(-half, b, z1), P.p(half, b, z1), 0.05, 0.05, "steel")
        z_rod = z + 0.10
    else:
        _box(part, P, -half, half, 0.0, deep, z, z + CANOPY_THICK, "steel")
        z_rod = z + CANOPY_THICK
    if up > 0.25:
        for a in arms:
            part.beam(P.p(a, 0.02, z_rod + up), P.p(a, 0.8 * deep, z_rod), 0.025, 0.025, "steel", ends=False)
            _box(part, P, a - 0.05, a + 0.05, 0.0, 0.015, z_rod + up - 0.10, z_rod + up + 0.08, "steel")   # wall plate
    return part.lift(P.level)


def _foot(part, T, P: Place, a0: float, a1: float) -> None:
    """The building's concrete foot behind a truck side and 1.5 m past it, round the corner too: the ground dips there."""
    def under(s, lo, hi):
        la, ra, lb, rb = W._ends(s)
        h = s.h - 0.004
        ring = [(max(ra, lo), -h), (min(rb, hi), -h), (min(lb, hi), h), (max(la, lo), h)]
        if ring[1][0] - ring[0][0] < 0.01 or ring[2][0] - ring[3][0] < 0.01:
            return
        ring = [(s.ax + s.dx * k - s.dy * n, s.ay + s.dy * k + s.dx * n) for k, n in ring]
        _solid(part, [(x, y, -DOCK - 0.30) for x, y in ring], [(x, y, -0.005) for x, y in ring], "concrete")
    s = P.seg
    sg = 1.0 if s.dx * P.u[0] + s.dy * P.u[1] > 0 else -1.0
    lo, hi = sorted((P.o.at + a0 * sg, P.o.at + a1 * sg))
    lo, hi = lo - 1.5, hi + 1.5
    under(s, lo if lo > 0 else -9.0, hi if hi < s.L else s.L + 9.0)
    for over, x, y in ((-lo, s.ax, s.ay), (hi - s.L, s.bx, s.by)):
        if over <= 0.0:
            continue
        for q in T.segs:
            if q.wall.id == s.wall.id:
                continue
            if math.hypot(q.ax - x, q.ay - y) < 1e-6:
                under(q, -9.0, min(over + 0.5, q.L))
            elif math.hypot(q.bx - x, q.by - y) < 1e-6:
                under(q, max(q.L - over - 0.5, 0.0), q.L + 9.0)


def _dock(T, P: Place) -> W.Part:
    """The leveller, the bumpers and the shelter of one door, and with the first door of a ramp its walls."""
    part = W.Part(f"dock {P.o.id}", "openings")
    half = P.o.width / 2
    w = min(PLATE[0], 2 * half - 0.2)
    if w > 0.3:                                               # the leveller's plate, level with the floor
        _box(part, P, -w / 2, w / 2, -P.thick - PLATE[1], 0.10, -0.03, 0.004, "deck")
    bw, bd, bh = BUMPER
    for sg in (-1.0, 1.0):
        a = sg * max(min(half - bw / 2 - 0.05, 1.1), bw / 2 + 0.02)
        _box(part, P, a - bw / 2, a + bw / 2, 0.10, 0.10 + bd, -0.06 - bh, -0.06, "rubber")
    out, wide, over, curtain, head = SHELTER
    A, z1 = half + wide, P.high + over
    curtain = min(curtain, 0.45 * A)
    head = min(head, 0.5 * z1)
    for sg in (-1.0, 1.0):                                    # its two sides, its top, and the curtains in front
        lo, hi = sorted((sg * A, sg * (A - 0.04)))
        _box(part, P, lo, hi, 0.0, out, 0.0, z1, "rubber")
        lo, hi = sorted((sg * A, sg * (A - curtain)))
        _box(part, P, lo, hi, out, out + 0.01, 0.0, z1 - head, "rubber")
        lo, hi = sorted((sg * (A - curtain + 0.05), sg * (A - curtain + 0.17)))              # the driver's yellow stripe
        _box(part, P, lo, hi, out + 0.01, out + 0.014, 0.05, z1 - head - 0.05, "handrail")
    _box(part, P, -A, A, 0.0, out, z1 - 0.04, z1, "rubber")
    _box(part, P, -A, A, out, out + 0.01, z1 - head, z1, "rubber")
    truck = min(GUIDE[0], half + RAMP_SIDE - 0.35)            # wheel guides on the ground, their ends flared
    slope = -0.01 if in_yard(T, P.o.wall) else (DOCK - 0.15) / RAMP
    gz = lambda y: -DOCK + slope * y + 0.07                                              # noqa: E731
    for sg in (-1.0, 1.0):
        b0, b1, b2 = GUIDE[1:]
        part.tube(P.p(sg * truck, b0, gz(b0)), P.p(sg * truck, b1, gz(b1)), 0.07, "handrail", 8)
        part.tube(P.p(sg * truck, b1, gz(b1)), P.p(sg * (truck + 0.22), b2, gz(b2)), 0.07, "handrail", 8)
    for kind, ps, (a0, a1) in bays(T, {P.o.wall}):
        if ps[0].o.id != P.o.id:
            continue
        _box(part, P, a0, a1, 0.0, 0.10, -DOCK - 0.30, -0.005, "concrete")           # the dock's face
        _foot(part, T, P, a0, a1)
        if kind != "ramp":
            continue
        for a, b in ((a0 - RAMP_WALL, a0), (a1, a1 + RAMP_WALL)):                    # the ramp's side walls
            ring = ((a, 0.0), (b, 0.0), (b, RAMP), (a, RAMP))
            _solid(part, [P.p(x, y, -DOCK - 0.30 + (DOCK - 0.15) * y / RAMP) for x, y in ring],
                   [P.p(x, y, -0.02 - 0.10 * y / RAMP) for x, y in ring], "concrete")
    return part.lift(P.level)


def _steps_plan(T, P: Place) -> tuple:
    """(how high the landing is over the ground, its corners (a0, a1), the flight's top middle, the way down, the way
    across, ``workshop_mezz.stair_steps``)."""
    h = rise(T, P.o) - 0.02
    half = max(P.o.width / 2 + 0.25, STEPS_WIDE / 2)
    way = choice(P.o, "steps")
    s = MZ.stair_steps(h, STEPS_WIDE)
    if way == "front":
        return h, (-half, half), (0.0, LAND), (0.0, 1.0), (1.0, 0.0), s
    # seen from outside, facing the door, u (= out turned to the right of it) points to the left hand
    sg = 1.0 if way == "left" else -1.0
    sg *= _left(P)
    return h, (-half, half), (sg * half, LAND - STEPS_WIDE / 2), (sg, 0.0), (0.0, 1.0), s


def _left(P: Place) -> float:
    """+1 when the frame's u points to the left hand of someone outside who faces the door."""
    fx, fy = -P.out[0], -P.out[1]                             # the way they look; their left = that turned by +90 degrees
    return 1.0 if P.u[0] * -fy + P.u[1] * fx > 0 else -1.0


def _steps(T, P: Place, full: bool = True) -> W.Part:
    part = W.Part(f"steps {P.o.id}", "openings")
    h, (a0, a1), top, down, side, s = _steps_plan(T, P)
    P.posts = []
    MZ._plate(part, P, [(a0, 0.0), (a1, 0.0), (a1, LAND), (a0, LAND)], h, "" if h > 0.35 else None)
    for a in (a0 + 0.05, a1 - 0.05):
        for b in (0.05, LAND - 0.05):
            x, y, _z = P.p(a, b)
            part.box((x, y), P.u, 0.08, 0.08, 0.0, h - 0.04, "steel", bottom=None)
    MZ._leg(part, P, (top, down, side, h, s["treads"], s["run"], 0.0), STEPS_WIDE, s["rise"], full, "")
    e, w = 0.03, STEPS_WIDE / 2
    if down[1]:                                               # to the front: both sides, and beside the flight
        for sg, a in ((-1.0, a0 + e), (1.0, a1 - e)):
            pts = [(a, 0.05), (a, LAND - e)]
            if abs(a) - w > 0.10:
                pts.append((sg * w, LAND - e))
            MZ._rail_run(part, P, pts, h)
    else:
        a_in, a_out = (a1 - e, a0 + e) if down[0] < 0 else (a0 + e, a1 - e)
        MZ._rail_run(part, P, [(a_in, 0.05), (a_in, LAND - e), (a_out, LAND - e)], h)
    MZ._put_posts(part, P)
    return part.lift(P.level + max(P.o.sill, 0.0) - rise(T, P.o))


def _wants(T, o, key: str):
    """The door's ``Place`` when its choice ``key`` is made and can be built here, else None."""
    if choice(o, key) == "none" or not isinstance(o.kind, str):
        return None
    if key == "dock" and (o.kind not in GOODS or o.sill > 0.05) or key == "steps" and o.kind not in PEOPLE or \
            key == "canopy" and o.kind not in CANOPY:
        return None
    P = place(T, o)
    if P is None or not any(True for _h in W._wall_holes_of(T, T.walls[o.wall], o)):
        return None
    if key == "canopy" and canopy_at(P) + CANOPY_THICK > P.top - 0.02 or key == "steps" and (
            rise(T, o) < STEPS_LEAST or ramp_at(T, o) is not None):
        return None
    return P


# ----------------------------------------------------------------------------------------------------------------------
# what workshop.py asks (ADDONS)
# ----------------------------------------------------------------------------------------------------------------------

def plan(T, detail: str) -> dict:
    out = {}
    if detail != "full":
        return out
    for o in T.openings:
        if not isinstance(o.more, dict) or not o.more:
            continue
        for key, make in (("canopy", lambda P: _canopy(P)), ("dock", lambda P: _dock(T, P)),
                          ("steps", lambda P: _steps(T, P))):
            P = _wants(T, o, key)
            if P is not None:
                out[f"{key} {o.id}"] = lambda make=make, P=P: make(P)
    return out


def names(T, o) -> set:
    """The parts that may change with an opening: its own here, and – they share a ramp, a yard – those of the other
    openings of its wall that have any."""
    out = {f"{k} {o.id}" for k in CHOICES}
    if any(isinstance(q.more, dict) and (q.more.get("dock") or q.more.get("steps")) for q in T.openings
           if q.wall == o.wall):                              # (steps: a yard taken away makes them shorter)
        for q in T.openings:
            if q.wall == o.wall:
                out |= {f"{k} {q.id}" for k in CHOICES} | {f"apron {q.id}"}
    if any(isinstance(q.more, dict) and any(k in q.more for k in CHOICES) for q in T.openings if q.wall == o.wall):
        out |= {f"trim {sh.r.id}" for sh in T.rooms_at(o.wall)}        # the downpipes stand clear of them
    return out


def changes(T, rooms: set, **_items) -> set:
    return set()                                              # ``workshop.changes`` names them with their openings


def _footprint(T, P: Place, key: str) -> list:
    """Outlines on the floor that must stay clear of rooms: [[(x, y) …]]."""
    if key == "steps":
        _h, (a0, a1), (ta, tb), (da, db), (sa, sb), s = _steps_plan(T, P)
        w, run = STEPS_WIDE / 2, s["run"]
        return [[P.p(a, b)[:2] for a, b in ((a0, 0.1), (a1, 0.1), (a1, LAND), (a0, LAND))],
                [P.p(ta + da * t + sa * k, tb + db * t + sb * k)[:2] for t, k in ((0, -w), (run, -w), (run, w), (0, w))]]
    if key == "dock":
        for _kind, ps, (a0, a1) in bays(T, {P.o.wall}):
            if ps[0].o.id == P.o.id:
                return [[P.p(a, b)[:2] for a, b in ((a0, 0.1), (a1, 0.1), (a1, RAMP), (a0, RAMP))]]
        return []
    half, deep = P.o.width / 2 + 0.3, CANOPY.get(P.o.kind, 1.2)
    return [[P.p(a, b)[:2] for a, b in ((-half, 0.1), (half, 0.1), (half, deep), (-half, deep))]]


def _blocked(T, outline: list) -> bool:
    """Does the outline reach over a wall of any building?"""
    for s in T.segs:
        h = s.h - 0.02
        if h <= 0:
            continue
        nx, ny = -s.dy * h, s.dx * h
        if MZ._overlap(outline, [(s.ax + nx, s.ay + ny), (s.bx + nx, s.by + ny), (s.bx - nx, s.by - ny),
                                 (s.ax - nx, s.ay - ny)]):
            return True
    return False


def check(ws, T) -> list:
    out = []
    for o in T.openings:
        more = o.more if isinstance(o.more, dict) else {}
        if not more or o.kind not in W.OPENINGS or o.wall not in T.of_wall:
            continue
        where = ("opening", o.id)
        name = f"The {W._opening_words(ws, o)} \"{W._q(o.id)}\""
        if o.kind == "window" and more.get("style", "window") not in STYLES:
            out.append(W.Problem("number", f"{name}: its kind is {', '.join(STYLES)} – a plain window is drawn.", where,
                                 stops=False))
        for key, choices in CHOICES.items():
            v = more.get(key, "none")
            if v == "none":
                continue
            what = WORDS[key]
            if not isinstance(v, str) or v not in choices:
                out.append(W.Problem("number", f"{name}: its {what} is {', '.join(choices)} – none is drawn.", where,
                                     stops=False))
                continue
            if key == "dock" and o.kind not in GOODS:
                out.append(W.Problem("outside", f"{name} takes no loading dock – a roller or sectional door does.", where))
                continue
            if key == "steps" and o.kind not in PEOPLE:
                out.append(W.Problem("outside", f"{name} takes no outside steps – a personnel or double door does.", where))
                continue
            if key == "canopy" and o.kind not in CANOPY:
                out.append(W.Problem("outside", f"{name} takes no canopy – a door does.", where))
                continue
            P = place(T, o)
            if P is None:
                out.append(W.Problem("outside", f"{name} does not lead outdoors, so its {what} is left out.", where,
                                     stops=False))
                continue
            if key == "dock" and o.sill > 0.05:
                out.append(W.Problem("outside", f"{name}: a loading dock needs its door at the floor – it starts "
                                                f"{{sill}} up. Put its sill at 0.", where, {"sill": (o.sill, "distance")}))
                continue
            if key == "canopy" and canopy_at(P) + CANOPY_THICK > P.top - 0.02:
                out.append(W.Problem("outside", f"{name}: there is no wall left above it for a canopy – it hangs at "
                                                f"{{at}}, the wall ends at {{top}}. Make the door lower or the wall "
                                                f"higher.", where, {"at": (canopy_at(P), "distance"),
                                                                    "top": (P.top, "distance")}))
                continue
            if key == "steps" and ramp_at(T, o) is not None:
                out.append(W.Problem("outside", f"{name} stands over the loading ramp of \"{W._q(ramp_at(T, o).id)}\" – "
                                                f"steps there would stand in the trucks' way, none are drawn. Move the "
                                                f"door.", where, stops=False))
                continue
            if key == "steps" and rise(T, o) < STEPS_LEAST:
                out.append(W.Problem("outside", f"{name} stands only {{rise}} over the ground – it needs no outside "
                                                f"steps, none are drawn.", where, {"rise": (rise(T, o), "distance")},
                                     stops=False))
                continue
            if any(_blocked(T, f) for f in _footprint(T, P, key)):
                out.append(W.Problem("outside", f"{name}: its {what} {'run' if key == 'steps' else 'runs'} into a wall. Move the door, or give it "
                                                f"another side.", where))
    if any(isinstance(o.more, dict) and any(choice(o, k) != "none" for k in CHOICES) for o in T.openings):
        out += _doors_at_docks(ws, T) + _in_each_other(ws, T) + _lids(ws, T)
    return out


def _doors_at_docks(ws, T) -> list:
    """The doors that open over a loading yard or a ramp, or right beside one."""
    out = []
    for o in T.openings:
        if o.kind not in W.OPENINGS or o.kind == "window" or o.sill > 0.05 or choice(o, "dock") != "none" and \
                o.kind in GOODS or not _bays_of(T, o.wall) or place(T, o) is None:
            continue
        name = f"The {W._opening_words(ws, o)} \"{W._q(o.id)}\""
        ramp, near = ramp_at(T, o), ramp_at(T, o, BESIDE)
        if in_yard(T, o.wall):
            if choice(o, "steps") == "none" or o.kind not in PEOPLE:
                text = f"{name} opens {{drop}} over the loading yard. Give it outside steps or move it to another wall."
                out.append(W.Problem("outside", text, ("opening", o.id), {"drop": (DOCK, "distance")}, stops=False))
        elif ramp is not None and choice(o, "steps") == "none":
            out.append(W.Problem("outside", f"{name} opens {{drop}} over the loading ramp of \"{W._q(ramp.id)}\". Move it.",
                                 ("opening", o.id), {"drop": (DOCK, "distance")}, stops=False))
        elif ramp is None and near is not None:
            out.append(W.Problem("outside", f"{name} stands right beside the loading ramp of \"{W._q(near.id)}\", so there "
                                            f"is no room for a slab before it. Move it a little.", ("opening", o.id),
                                 stops=False))
    return out


def _things(T) -> list:
    """What stands outside: (what it is, the opening, [(outline, from height, to height)])."""
    out = []
    for o in T.openings:
        if o.kind not in W.OPENINGS or o.kind == "window":
            continue
        P = place(T, o)
        if P is None:
            continue

        def ring(a0, a1, b0, b1, P=P):
            return [P.p(a, b)[:2] for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]
        z, half = P.level, o.width / 2
        out.append(("front", o, [(ring(-half, half, 0.02, 0.6), z + P.sill + 0.05, z + P.sill + P.high)]))
        if _wants(T, o, "canopy") is not None:
            w, up = _canopy_half(P), z + canopy_at(P)
            out.append(("canopy", o, [(ring(-w, w, 0.02, CANOPY[o.kind]), up, up + CANOPY_THICK)]))
        if _wants(T, o, "dock") is not None:
            w = half + SHELTER[1]
            out.append(("shelter", o, [(ring(-w, w, 0.02, SHELTER[0]), z, z + P.high + SHELTER[2])]))
        if _wants(T, o, "steps") is not None:
            h, (a0, a1), (ta, tb), (da, db), (sa, sb), s = _steps_plan(T, P)
            foot = z + P.sill - rise(T, o)
            rows, w, n = [(ring(a0, a1, 0.02, LAND), foot + h - 0.2, foot + h + 1.1)], STEPS_WIDE / 2, 6
            for i in range(n):
                t0, t1 = s["run"] * i / n, s["run"] * (i + 1) / n
                rows.append(([P.p(ta + da * t + sa * k, tb + db * t + sb * k)[:2]
                              for t, k in ((t0, -w), (t1, -w), (t1, w), (t0, w))],
                             foot + h * (1 - (i + 1) / n) - 0.25, foot + h * (1 - i / n) + 1.1))
            out.append(("steps", o, rows))
    for kind, ps, (a0, a1) in bays(T):
        P = ps[0]
        out.append((kind, P.o, [([P.p(a, b)[:2] for a, b in ((a0, 0.1), (a1, 0.1), (a1, RAMP), (a0, RAMP))],
                                 P.level - DOCK - 0.3, P.level + 2.8)]))
    return out


THINGS = {"front": "the way out of", "canopy": "the canopy of", "shelter": "the dock shelter of",
          "steps": "the outside steps of", "ramp": "the loading ramp of", "yard": "the loading yard of"}
APART = {frozenset(k) for k in (("steps",), ("steps", "shelter"), ("steps", "front"), ("steps", "ramp"),
                                ("steps", "yard"), ("steps", "canopy"), ("ramp",), ("ramp", "yard"), ("yard",),
                                ("shelter",), ("shelter", "front"), ("shelter", "canopy"))}


def _in_each_other(ws, T) -> list:
    """A sentence for every two things outside that stand in each other."""
    out, things = [], _things(T)
    boxes = []
    for _what, _o, rows in things:
        xs, ys = [p[0] for r in rows for p in r[0]], [p[1] for r in rows for p in r[0]]
        boxes.append((min(xs), min(ys), max(xs), max(ys)))
    for i, (what, o, rows) in enumerate(things):
        if what == "front":
            continue
        for j, (other, q, others) in enumerate(things):
            if j == i or q.id == o.id or frozenset((what, other)) not in APART or j < i and other != "front":
                continue
            A, B = boxes[i], boxes[j]
            if A[0] >= B[2] or B[0] >= A[2] or A[1] >= B[3] or B[1] >= A[3]:
                continue
            if {what, other} == {"steps", "yard"} and o.wall == q.wall:
                continue                                              # steps down into their own yard
            if any(za < zd and zc < zb and MZ._overlap(a, b) for a, za, zb in rows for b, zc, zd in others):
                (w1, o1), (w2, o2) = ((what, o), (other, q)) if what in ("steps", "canopy") else ((other, q), (what, o))
                first = THINGS[w1] + f" the {W._opening_words(ws, o1)} \"{W._q(o1.id)}\""
                out.append(W.Problem("outside", f"{first[0].upper()}{first[1:]} and {THINGS[w2]} the "
                                                f"{W._opening_words(ws, o2)} \"{W._q(o2.id)}\" stand in each other. Move one "
                                                f"of the doors.", ("opening", o1.id)))
    for what, o, rows in things:                                      # steps that leave their yard at its end
        if what == "steps" and in_yard(T, o.wall):
            s = T.segs[T.of_wall[o.wall][0]]
            ks = [(x - s.ax) * s.dx + (y - s.ay) * s.dy for r in rows for x, y in r[0]]
            if min(ks) < -0.05 or max(ks) > s.L + 0.05:
                out.append(W.Problem("outside", f"The {W._opening_words(ws, o)} \"{W._q(o.id)}\": its outside steps run past "
                                                f"the end of the loading yard into higher ground. Turn them the other "
                                                f"way or move the door.", ("opening", o.id)))
    return out


def _lids(ws, T) -> list:
    """A sentence for a paved yard that lies over a ramp or a lowered loading yard."""
    from . import workshop_site as S
    out = []
    slabs = [y for y in S.yards(ws) if y.get("surface", "concrete") in S.SLAB_SURFACES]
    if not slabs:
        return out
    for kind, ps, (a0, a1) in bays(T):
        P = ps[0]
        ring = [P.p(a, b)[:2] for a, b in ((a0, 0.1), (a1, 0.1), (a1, RAMP - 0.3), (a0, RAMP - 0.3))]
        for y in slabs:
            if any(MZ._overlap(ring, [tuple(p) for p in t]) for t in W._triangles([tuple(p) for p in y["points"]])):
                out.append(W.Problem("outside", f"The paved yard \"{W._q(y['id'])}\" lies over {THINGS[kind]} the "
                                                f"{W._opening_words(ws, P.o)} \"{W._q(P.o.id)}\" like a lid. End the yard "
                                                f"before it.", ("yard", y["id"])))
    return out


# ----------------------------------------------------------------------------------------------------------------------
# windows along a wall, a low annex
# ----------------------------------------------------------------------------------------------------------------------

def _canopies_at(T, wid: str, z0: float, z1: float) -> list:
    """The stretches of a wall where a canopy and its rods stand between the heights z0 and z1."""
    out = []
    for o in T.openings:
        P = _wants(T, o, "canopy") if o.wall == wid and isinstance(o.more, dict) and o.more else None
        if P is not None and canopy_at(P) < z1 and canopy_at(P) + 0.45 * CANOPY.get(o.kind, 1.2) + 0.2 > z0:
            out.append((o.at - _canopy_half(P) - 0.1, o.at + _canopy_half(P) + 0.1))
    return out


def along(ws, wid: str, style: str = "band", height: float | None = None, sill: float | None = None) -> str:
    """A window strip (``"band"``) or a glass front (``"front"``) in the longest free stretch of a wall; its id."""
    if style not in STYLES[1:]:
        raise W.WorkshopError(f"A wall takes {' or '.join(STYLES[1:])}, not \"{style}\".")
    if any(v is not None and not W._is_num(v) for v in (height, sill)) or height is not None and height < 0.3 or \
            sill is not None and sill < 0.0:
        raise W.WorkshopError("The windows' height is a number of at least 0.30 m, their sill one of at least 0.")
    T = W._Topo(ws)
    if wid not in T.walls:
        raise W.WorkshopError(f"There is no wall \"{wid}\".")
    if len(T.of_wall.get(wid, ())) != 1:
        raise W.WorkshopError("A curved wall takes no windows yet – make it straight.")
    s = T.segs[T.of_wall[wid][0]]
    la, ra, lb, rb = W._ends(s)
    H = T.H[wid]
    ht = height if height is not None else (1.2 if style == "band" else max(min(H - 0.8, 6.0), 0.5))
    lo = sill if sill is not None else (max(min(H - ht - 0.8, 0.6 * H), 0.0) if style == "band" else 0.0)
    margin = 0.4
    cuts = sorted((o.at - o.width / 2 - margin, o.at + o.width / 2 + margin) for o in ws.openings if o.wall == wid
                  and o.sill < lo + ht and o.sill + o.height > lo)
    cuts = sorted(cuts + _canopies_at(T, wid, lo, lo + ht))
    a, best = max(la, ra) + margin, (0.0, 0.0)
    for c0, c1 in cuts + [(min(lb, rb) - margin, math.inf)]:
        if c0 - a > best[1] - best[0]:
            best = (a, c0)
        a = max(a, c1)
    if best[1] - best[0] < 1.0 or lo + ht > H - 0.05:
        raise W.WorkshopError("There is no free stretch of 1 m in this wall for windows of that height.")
    o = ws.add_opening(wid, (best[0] + best[1]) / 2, "window", width=best[1] - best[0], height=ht, sill=lo)
    o.more["style"] = style
    return o.id


def add_annex(ws, wid: str, depth: float = 5.0, height: float = 3.0, pitch: float = 5.0, door: bool = True) -> str:
    """A low annex along an outer wall: two corners, three walls and a room with a mono-pitch roof that falls away from
    the hall. ``height`` = its eaves (low) side. Returns the room's id; raises ``WorkshopError`` with a sentence."""
    T = W._Topo(ws)
    w = ws.wall(wid)
    mine = T.of_wall.get(wid, ())
    if len(mine) != 1:
        raise W.WorkshopError("An annex stands against a straight wall.")
    s = T.segs[mine[0]]
    left, right = T.cover((s.j, True)), T.cover((s.j, False))
    if (left is None) == (right is None):
        raise W.WorkshopError("An annex stands against an outer wall – this one has rooms on both sides, or none.")
    if not (W._is_num(depth) and W._is_num(height) and depth >= 1.5 and height >= 2.2):
        raise W.WorkshopError("An annex is at least 1.50 m deep and 2.20 m high.")
    lo, hi = W.PITCH_RANGE["mono"]
    if not (W._is_num(pitch) and lo <= pitch <= hi):
        raise W.WorkshopError(f"An annex's roof slopes {lo:g} to {hi:g} degrees.")
    hall = left or right
    top = height + depth * math.tan(math.radians(pitch)) + 0.3
    low = min(T.H[wid], hall.r.eaves)
    if top > low:
        raise W.WorkshopError(f"The annex would reach {top:.2f} m up the hall's wall, which is {low:.2f} m high. Make "
                              f"it lower or less deep.")
    ox, oy = (-s.dy, s.dx) if left is None else (s.dy, -s.dx)
    probe = [(s.ax + s.dx * a + ox * b, s.ay + s.dy * a + oy * b)
             for a, b in ((0.3, s.h + 0.3), (s.L - 0.3, s.h + 0.3), (s.L - 0.3, depth), (0.3, depth))]
    if _blocked(T, probe) or any(W._point_in(sh.poly, x, y) for sh in T.shapes for x, y in probe):
        raise W.WorkshopError("There is no room for an annex: another wall stands there.")
    for o in ws.openings:
        if o.wall == wid and W._is_num(o.sill) and W._is_num(o.height) and o.sill < top and o.sill + o.height > top - 0.6:
            raise W.WorkshopError(f"The annex's roof would meet the wall at {top:.2f} m, in the {W._opening_words(ws, o)} "
                                  f"\"{W._q(o.id)}\". Make the annex lower, or move that one.")
    kept = copy.deepcopy((ws.nodes, ws.walls, ws.rooms, ws.openings))
    have = {r.id for r in ws.rooms}
    t = min(w.thickness, 0.3)
    a = ws.add_node(s.ax + ox * depth, s.ay + oy * depth)
    b = ws.add_node(s.bx + ox * depth, s.by + oy * depth)
    ends = (w.a, w.b) if math.hypot(ws.nodes[w.a][0] - s.ax, ws.nodes[w.a][1] - s.ay) < 1e-6 else (w.b, w.a)
    ws.add_wall(ends[0], a, t, sync=False)
    front = ws.add_wall(a, b, t, sync=False)
    ws.add_wall(b, ends[1], t, sync=False)
    ws.sync_rooms()
    new = [r for r in ws.rooms if r.id not in have]
    if len(new) != 1:
        ws.nodes, ws.walls, ws.rooms, ws.openings = kept
        raise W.WorkshopError("There is no room for an annex here.")
    r = new[0]
    r.name, r.eaves, r.roof, r.pitch = "Annex", height, "mono", pitch
    r.ridge = math.degrees(math.atan2(ox, -oy))               # its low side away from the hall: v = towards the hall
    r.level, r.roof_lights = hall.r.level, 0
    W.furnish(ws, r.id)
    if door:
        ws.add_opening(front.id, min(1.5, s.L / 2), "door")
    return r.id
