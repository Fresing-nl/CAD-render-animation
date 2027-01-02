"""Vehicles into places and out again: which goes where, in what order, by which way (task 0895a).

No Blender. ``load(site, vehicles)`` → a ``Plan``: one list of ``Step``s – ordinary drives (``core/drive.Drive``) and moves of decks, with
their times –, who stands where, and a sentence for whoever could not be parked. ``unload`` is the way out, of all or of the ones asked for.
A ``Wish`` holds what the user set; the rest is worked out round it. Places are described in ``core/park_slots.py``, ways found by
``core/park_ways.py``; how to use it: ``tasks/0895/SLOTS-API.md``.

Everything is worked out one vehicle at a time with the others where they really stand at that moment, so nobody is locked in.
The same input gives the same result: nothing looks at the clock.
"""

from __future__ import annotations

import heapq
import itertools
import math
from dataclasses import dataclass, field, fields, replace

import numpy as np

from . import drive as D, drive_plan, park_ways as W
from .drive import length_text, wrap
from .park_slots import JOINS, Site, Vehicle, _points, along, fits

TIGHTEST = 1.12                   # x its smallest circle: the drawn line bends 13 % tighter where an arc begins
OPEN, DECK, REVERSE = 3.0, 1.2, 1.2   # m/s on open ground, on decks and ramps, backwards
BEFORE_GATE = 0.3                 # m: its nose is this far from a ramp when it stands straight before it
LEAST = 0.03                      # m: nearer than this to something is touching it
ON_DECK = 0.03                    # m kept beside a lane with edges
UNDER = 0.02                      # m kept under nose, belly and tail
WIDER = 1.15                      # x that, when the line drawn through left and right bends would still be too tight
QUICK = 700                       # steps looked for a way while others could go first
STEPS = {True: 1200, False: 3000}  # steps one vehicle's looking may take in all: while others could go first, and else
FAR = 1000.0                      # m: further away than this nobody is fetched from
KNOT = 0.5                        # m between the points of a drive in a bend
GAP = 2.0                         # s between two vehicles
SOON = -1e6                       # as a gap: each sets off as soon as it stays clear of those that still drive
NEAR = 25.0                       # m: from so near a place may be reached across the ground, past its painted lane
TRIES = 12                        # places looked at for somebody with a turn of their own
CLOSE = 4.0                       # m: somebody so near before its nose had better go first
EXACT = 9                         # up to so many places the order with the fewest deck moves is looked for among all
STAND = 0.4                       # s it stands at least between forwards and backwards


@dataclass(frozen=True)
class Wish:
    """What the user set for one vehicle; what is left out is worked out. ``slot`` = its place, ``turn`` = 1 for the first …, ``enter`` =
    "forwards" / "backwards", ``via`` = points (x, y) of the way on open ground, ``speed`` m/s, ``gap`` = s between the vehicle before it
    standing and it setting off (below 0: it sets off while the other still drives)."""
    slot: str = ""
    turn: int | None = None
    enter: str = ""
    via: tuple = ()
    speed: float | None = None
    gap: float | None = None


@dataclass
class Way:
    """One vehicle's way: rows (x, y, heading, bend, metres, gear, z, pitch, on a deck or ramp 0 / 1), 5 cm apart, of its reference point."""
    rows: np.ndarray
    slot: str
    enter: str
    via: tuple = ()
    worth: float = 0.0
    knot: tuple = ()                                              # m between the points of the drive in a bend, per stretch in one gear
    turned: bool = False                                          # those points are counted from its end: the same line as the other way round

    @property
    def length(self) -> float:
        return float(np.hypot(*np.diff(self.rows[:, :2], axis=0).T).sum())

    @property
    def changes(self) -> int:
        return int((np.diff(self.rows[:, 5]) != 0).sum())

    def back(self) -> "Way":
        """The same way the other way round, from its end to its start."""
        r = self.rows[::-1].copy()
        r[:, 5] = -r[:, 5]
        r[:, 4] = self.rows[-1, 4] - r[:, 4]
        return replace(self, rows=r, turned=not self.turned, knot=self.knot[::-1])


@dataclass
class Step:
    """``kind`` "drive": ``who`` drives ``drive`` (an ordinary drive) into ``slot`` (or out of it: ``out``). "deck": the deck ``who`` goes from
    ``was`` to ``to``. ``start``, ``seconds`` = when."""
    kind: str
    who: str
    start: float = 0.0
    seconds: float = 0.0
    slot: str = ""
    enter: str = ""
    out: bool = False
    drive: object = None
    way: Way | None = None
    model: object = None
    was: str = ""
    to: str = ""

    @property
    def end(self) -> float:
        return self.start + self.seconds

    def track(self, fps: float = 25.0):
        """Every frame of a drive (``drive_plan.Track``), from 0 at its start."""
        return drive_plan.plan(self.drive, self.model, fps)

    def lie(self, track) -> tuple:
        """(z, pitch) of the reference point at every frame of ``track``: up the ramp, on the deck."""
        r, parts = self.way.rows, _stretches(self.way.rows)
        z, p = np.zeros(len(track)), np.zeros(len(track))
        for i, (a, b) in enumerate(parts):
            on = track.piece == i
            s = r[a:b, 4] - r[a, 4]
            f = np.asarray(track.s)[on] * (s[-1] / max(self._long(i), 1e-9))
            z[on], p[on] = np.interp(f, s, r[a:b, 6]), np.interp(f, s, r[a:b, 7])
        return z, p

    def _long(self, i) -> float:
        return D.curve_of(self.drive.pieces[i], self.model).length

    @property
    def text(self) -> str:
        if self.kind == "deck":
            return f"{self.who}: {self.to}"
        return f"{self.who} {'out of' if self.out else 'into'} {self.slot}"


@dataclass
class Plan:
    site: Site
    vehicles: dict                                  # name -> Vehicle, as it stood at the beginning
    steps: list = field(default_factory=list)
    standing: dict = field(default_factory=dict)    # name -> (slot, "forwards" / "backwards"), at the end
    refused: dict = field(default_factory=dict)     # name -> why, and what would help
    notes: list = field(default_factory=list)
    states: dict = field(default_factory=dict)      # how the decks stand at the end
    wishes: dict = field(default_factory=dict)
    memo: dict = field(default_factory=dict, repr=False)

    @property
    def order(self) -> list:
        return [s.who for s in self.steps if s.kind == "drive"]

    @property
    def seconds(self) -> float:
        return max((s.end for s in self.steps), default=0.0)

    def pose(self, name: str) -> tuple:
        """(x, y, z, heading, pitch) of a vehicle's reference point at the end."""
        if name in self.standing:
            slot, enter = self.standing[name]
            return self.site.stand(slot, self.vehicles[name], enter == "backwards", self.states)
        return _ground_pose(self.vehicles[name])


def _ground_pose(v: Vehicle, z: float = 0.0) -> tuple:
    if v.at is None:
        raise ValueError(f"Say where {v.name} stands.")
    x, y, h = v.at
    return x - v.middle * math.cos(h), y - v.middle * math.sin(h), z, h, 0.0


# =====================================================================================================================
# the site as things to stay clear of
# =====================================================================================================================

def _plane(p3) -> tuple:
    """(height at (0, 0), per metre x, per metre y) of the plane through points."""
    q = np.asarray(p3, float)
    if np.ptp(q[:, 2]) < 1e-9:
        return float(q[0, 2]), 0.0, 0.0
    m = q.mean(0)
    a = np.linalg.lstsq(q[:, :2] - m[:2], q[:, 2] - m[2], rcond=None)[0]
    return float(m[2] - a @ m[:2]), float(a[0]), float(a[1])


class Scene:
    """A site with vehicles standing in it, ready for questions."""

    def __init__(self, site: Site):
        wrong = site.check()
        if wrong:
            raise ValueError(wrong[0])
        self.site = site
        self._blocks, self._lanes, self._solid, self.routers = {}, {}, {}, {}
        self._floors = {}

    def floors(self, states: dict | None = None) -> tuple:
        """(the heights one can drive at freely, the edges of the ground there) with the decks standing so; a floor that lies aslant is none."""
        st = self.site.states() if states is None else states
        k = self.key(st) if any(f.on for f in self.site.floors) else ()
        if k not in self._floors:
            by_z, t = {}, W.Things()
            for f in self.site.floors:
                move = self.site.transform(f.on, st)
                q = np.array([(*p, f.z) for p in f.outline])
                q = q if move is None else move(q)
                if np.ptp(q[:, 2]) < 0.02:
                    by_z.setdefault(round(float(q[:, 2].mean()), 3), []).append(q[:, :2])
            for z, outs in sorted(by_z.items()):
                t.add_edges(W.border(outs), z, z + 0.1, "the edge of the ground")
            self._floors[k] = sorted(by_z), t
        return self._floors[k]

    def level(self, z: float, states: dict | None = None) -> float:
        """The height of the floor a vehicle at about ``z`` stands on."""
        at = self.floors(states)[0]
        return min(at, key=lambda q: (abs(q - z), q)) if at else 0.0

    @staticmethod
    def key(states: dict) -> tuple:
        return tuple(sorted(states.items()))

    def blocks(self, states: dict, site: Site | None = None) -> W.Things:
        k = None if site is not None else self.key(states)
        if k in self._blocks:
            return self._blocks[k]
        s, t = site or self.site, W.Things()
        for b in s.blocks:
            f = s.transform(b.on, states)
            lo, hi = [(*p, b.z0) for p in b.outline], [(*p, b.z1) for p in b.outline]
            if f is not None:
                lo, hi = f(lo), f(hi)
            t.add(np.asarray(lo)[:, :2], _plane(lo), _plane(hi), b.id, True)
        if k is not None:
            self._blocks[k] = t
        return t

    def lane(self, i: str, states: dict) -> np.ndarray:
        k = (i, self.key(states))
        if k not in self._lanes:
            self._lanes[k] = self.site.points(self.site.lane(i), states)
        return self._lanes[k]

    def solid(self, v: Vehicle, pose, fine: bool) -> W.Things:
        """A standing vehicle as a thing in the way: its body and mirrors, on a deck (``fine``) in slices."""
        k = (v.name, v.key(), tuple(round(q, 6) for q in pose), fine)
        if k not in self._solid:
            t = W.Things()
            x, y, z, h, p = pose
            if fine:
                parts = W.slices(v)
            else:
                a, b = v.model.ends
                m = v.mirror_box()
                parts = [(-b, a, v.width / 2, min(v.clear, v.nose, v.tail), v.height), *([m] if m else [])]
            for x0, x1, w, lo, hi in parts:
                rise = math.tan(p)
                c = W.rect((x, y, h), x0 * math.cos(p), x1 * math.cos(p), w)
                gx, gy = rise * math.cos(h), rise * math.sin(h)
                at = z - gx * x - gy * y
                t.add(c, (at + lo, gx, gy), (at + hi, gx, gy), v.name)
            self._solid[k] = t
        return self._solid[k]


# =====================================================================================================================
# along the lanes
# =====================================================================================================================

def _lengths(p) -> np.ndarray:
    return np.r_[0.0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]


def _part(p, a: float, b: float) -> np.ndarray:
    """The points of a line from ``a`` to ``b`` metres (backwards when b < a)."""
    s = _lengths(p)
    lo, hi = min(a, b), max(a, b)
    keep = [q for q in s if lo + 1e-4 < q < hi - 1e-4]
    at = np.array([lo, *keep, hi])
    out = np.column_stack([np.interp(at, s, p[:, c]) for c in range(3)])
    return out if b >= a else out[::-1]


class Router:
    """Which lanes lead from open ground to a place. ``out`` = the way is for leaving and is planned from its end: lanes are followed
    against their points then, so that the vehicle drives along them."""

    def __init__(self, scene: Scene, states: dict, out: bool):
        self.scene, self.states, self.out, self.both = scene, states, out, False
        self.lanes = {ln.id: ln for ln in scene.site.lanes}
        self.p = {i: scene.lane(i, states) for i in self.lanes}
        self.long = {i: float(_lengths(p)[-1]) for i, p in self.p.items()}
        self.joins = {i: [] for i in self.lanes}                  # lane -> (s on it, other lane, s on that)
        ids = list(self.lanes)
        for i in ids:
            for end in (0, -1):
                x, y, z = self.p[i][end]
                for j in ids:
                    if j == i:
                        continue
                    q = self.p[j]
                    if not (q[:, 0].min() - 1 < x < q[:, 0].max() + 1 and q[:, 1].min() - 1 < y < q[:, 1].max() + 1):
                        continue
                    s, off, zz, _d = along(q, x, y)
                    if abs(off) <= JOINS and abs(zz - z) <= JOINS:
                        a = 0.0 if end == 0 else self.long[i]
                        self.joins[i].append((a, j, s))
                        self.joins[j].append((s, i, a))
        for q in self.joins.values():
            q.sort()

    def ways(self, i: str) -> tuple:
        """In which directions one may go along a lane (+1 = with its points)."""
        ln = self.lanes[i]
        if any(self.states.get(d) != q for d, q in ln.needs.items()):
            return ()
        if self.both or self.out and not ln.open:
            return (-1, 1)
        if self.out:
            return (-1,) if ln.one_way else (-1, 1)
        return (1,) if ln.one_way else (1, -1)

    def heading(self, i, s, way) -> float:
        p = self.p[i]
        k = min(max(int(np.searchsorted(_lengths(p), s, side="right" if way > 0 else "left")) - 1, 0), len(p) - 2)
        h = math.atan2(p[k + 1, 1] - p[k, 1], p[k + 1, 0] - p[k, 0])
        return h if way > 0 else h + math.pi

    def route(self, start, slot, level) -> list:
        """As ``_route``. Nothing found: out goes back the way it came, against a painted one-way lane; to a place beside a painted lane that is
        passed already it goes over the ground."""
        found = self._route(start, slot, level)
        if not found and self.out:
            self.both = True
            found = self._route(start, slot, level)
            self.both = False
        z = slot[2]
        if not found and slot[3] and self.lanes[slot[3]].open and abs(level(z) - z) < JOINS and abs(level(start[2]) - level(z)) < 1e-6:
            found = [[]]
        return found

    def _route(self, start, slot, level) -> list:
        """The best routes from ``start`` (x, y, z) to a place: lists of (lane, from s, to s); [] = free over the ground. Best first."""
        tx, ty, tz = slot[:3]
        lane, found = slot[3], []
        site_floor = abs(level(tz) - tz) < JOINS
        heap, done, tie = [], {}, itertools.count()

        def free(x, y, z, g, legs):
            """From open ground at (x, y): onto painted lanes, to the foot of ramps, or straight to the place."""
            if not lane and site_floor and abs(level(z) - level(tz)) < 1e-6:
                heapq.heappush(heap, (g + 1.2 * math.hypot(tx - x, ty - y), next(tie), None, 0.0, 0, legs))
            at = {i: along(self.p[i], x, y) for i, ln in self.lanes.items() if ln.open}
            near = min((abs(q[1]) for q in at.values() if abs(q[2] - z) < JOINS), default=0.0)

            def far(d):                                           # past a lane close by, right through a car park's rows: only if nothing else is
                return 1.5 * d + (1000.0 if near < JOINS else 2.0) * max(d - near - 10.0, 0.0)
            for i, ln in self.lanes.items():
                p = self.p[i]
                if ln.open:
                    s, off, zz, _d = at[i]
                    if abs(zz - z) < JOINS:
                        for w in self.ways(i):
                            heapq.heappush(heap, (g + far(abs(off)), next(tie), i, s, w, legs + [(i, s)]))
                else:
                    for w in self.ways(i):
                        e = p[0] if w > 0 else p[-1]
                        if abs(e[2] - z) < JOINS and abs(level(e[2]) - e[2]) < JOINS:
                            heapq.heappush(heap, (g + far(math.hypot(e[0] - x, e[1] - y)) + 2.0, next(tie), i, 0.0 if w > 0 else self.long[i], w,
                                                  legs + [(i, 0.0 if w > 0 else self.long[i])]))
        free(*start, 0.0, [])
        ts = along(self.p[lane], tx, ty)[0] if lane else 0.0
        while heap and len(found) < 3:
            g, _t, i, s, w, legs = heapq.heappop(heap)
            if i is None:
                found.append(self._legs(legs, None))
                continue
            if (i, round(s, 2), w) in done:
                continue
            done[i, round(s, 2), w] = True
            if w == 0:
                found.append(self._legs(legs, ts))
                continue
            if i == lane and ((ts - s) * w > -0.01 or (self.lanes[i].open and abs(ts - s) < 1e-6)):
                heapq.heappush(heap, (g + abs(ts - s), next(tie), i, ts + 1e-3 * w, 0, legs))
            for a, j, b in self.joins[i]:
                if (a - s) * w < -0.01:
                    continue
                for w2 in self.ways(j):
                    room = self.long[j] - b if w2 > 0 else b
                    if room < 0.05 and j != lane:
                        continue
                    turn = abs(wrap(self.heading(j, b, w2) - self.heading(i, a, w)))
                    if turn > math.radians(140.0):
                        continue
                    heapq.heappush(heap, (g + abs(a - s) + 1.0 + 2.0 * turn, next(tie), j, b, w2, legs + [(i, a, "leave"), (j, b)]))
            if not self.lanes[i].open:                            # its far end leads onto a floor
                e = self.long[i] if w > 0 else 0.0
                x, y, z = self.p[i][-1 if w > 0 else 0]
                if abs(level(z) - z) < JOINS and abs(level(z) - level(start[2])) > 1e-6:
                    free(x, y, z, g + abs(e - s) + 2.0, legs + [(i, e, "leave")])
                continue
            e = self.long[i] if w > 0 else 0.0
            x, y, z = self.p[i][-1 if w > 0 else 0]
            goes_on = any(abs(a - e) < JOINS for a, _j, _b in self.joins[i])
            if i != lane:                                         # a painted lane ends: over the ground to the foot of a ramp
                for j, ln in self.lanes.items():
                    for w2 in (self.ways(j) if not ln.open else ()):
                        f = self.p[j][0 if w2 > 0 else -1]
                        if abs(f[2] - z) < JOINS and abs(level(f[2]) - f[2]) < JOINS:
                            b, d = 0.0 if w2 > 0 else self.long[j], math.hypot(f[0] - x, f[1] - y)
                            heapq.heappush(heap, (g + abs(e - s) + 1.5 * d + 1000.0 * goes_on * max(d - 10.0, 0.0) + 2.0, next(tie), j, b, w2,
                                                  legs + [(i, e, "leave"), (j, b)]))
            if not lane and site_floor and abs(level(self.p[i][0][2]) - level(tz)) < 1e-6:
                e = along(self.p[i], tx, ty)
                if (e[0] - s) * w > 0:
                    heapq.heappush(heap, (g + abs(e[0] - s) + 1.2 * abs(e[1]), next(tie), None, 0.0, 0, legs + [(i, e[0], "leave")]))
        return found

    @staticmethod
    def _legs(legs, last) -> list:
        out = []
        for q in legs:
            if len(q) == 2:
                out.append([q[0], q[1], None])
            else:
                out[-1][2] = q[1]
        if out and out[-1][2] is None:
            out[-1][2] = last
        return [tuple(q) for q in out]


# =====================================================================================================================
# one vehicle's way
# =====================================================================================================================

class No(Exception):
    """There is no way, and why: ``kind`` for the planner, the text for the user, ``who`` stands in the way. ``better`` = a function that looks
    longer for the reason; asked only when the vehicle is refused for good."""

    def __init__(self, text: str, kind: str = "", who=(), better=None):
        super().__init__(text)
        self.kind, self.who, self.better = kind, tuple(who), better

    @property
    def why(self) -> str:
        if self.better:
            self.args, self.better = (str(self.better()),), None
        return str(self)


class Finder:
    """The way of one vehicle from open ground into one place, with ``things`` in the way."""

    def __init__(self, scene: Scene, v: Vehicle, states: dict, others, out: bool = False, quick: bool = False):
        """``others`` = [(vehicle, pose, on a deck)] that stand."""
        self.scene, self.site, self.v, self.states, self.out = scene, scene.site, v, states, out
        self.per = W.OUT if out else W.IN
        self.least = max(v.model.limits(0.0).r_min, 0.25 * v.length if v.model.kind == "tracked" else 0.0, 0.5) * TIGHTEST
        self.things = [scene.floors(states)[1], scene.blocks(states), *(scene.solid(o, p, f) for o, p, f in others)]
        self.high = W.Things()
        for t in self.things[1:]:
            _into(self.high, t)
        self.margin = self.site.margin
        self.radius, self.last = self.least, None                 # the bends looked for; how it must arrive
        self.quick, self.again = quick, False
        self.steps = STEPS[quick]
        self.most = math.inf                                      # a way worth more is of no use
        self._worlds = {}
        k = (scene.key(states), out)
        if k not in scene.routers:
            scene.routers[k] = Router(scene, states, out)
        self.router = scene.routers[k]

    def level(self, z: float) -> float:
        return self.scene.level(z, self.states)

    def most_steps(self, n: int) -> int:
        """How long is looked: not so long while somebody else could go first, nor when a way was found and only its line did not fit."""
        return max(min(n, self.steps, QUICK if self.quick or self.again else n), 60)

    def _look(self, *a, budget: int, **kw) -> W.Found:
        """``park_ways.find``, all of one vehicle's looking counted together: a crowded yard does not take minutes."""
        f = W.find(*a, budget=self.most_steps(budget), **kw)
        self.steps -= f.steps
        return f

    def world(self, z: float) -> W.World:
        z = self.level(z)
        if z not in self._worlds:
            self._worlds[z] = W.World(self.v, self.things, z)
        return self._worlds[z]

    # ---- the whole way

    def way(self, start, slot, enter: str, via=()) -> Way:
        """From ``start`` (x, y, z, heading …) into ``slot``. ``No`` when there is none."""
        back = enter == "backwards"
        goal = self.site.stand(slot, self.v, back, self.states)
        for q, what in ((start, "it stands"), *((q, "a point of its way lies") for q in via)):
            if math.hypot(q[0] - goal[0], q[1] - goal[1]) > FAR:
                raise No(f"{what} {math.hypot(q[0] - goal[0], q[1] - goal[1]) / 1000.0:,.0f} km away: more than {FAR / 1000.0:.0f} km is too far", "far")
        world = self.world(start[2])
        hit = world.names(np.array([(start[0], start[1], start[3])]), 0.0)
        if hit:
            raise No(f"it stands against {_and(hit)}: move it a little", "start", hit)
        routes = self.router.route(start[:3], (*self.site.place(slot, self.states)[:3], slot.lane), self.level)
        if not routes:
            raise No("no lane or ramp leads there from where it stands" + (" with the decks standing so" if self.site.decks else ""), "route")
        best, why = None, None
        for r in routes:
            try:
                for i in dict.fromkeys([q[0] for q in r] + [slot.lane] * bool(slot.lane)):
                    ln = self.site.lane(i)
                    if ln.open and ln.height is not None and self.v.height > ln.height - UNDER:
                        raise No(f"its roof touches: {_lane(i)} has {length_text(ln.height)} of room, it is {length_text(self.v.height)} high", "roof")
                w = self._along(start, goal, slot, back, r, tuple(via))
            except No as e:
                why = why or e
                continue
            if best is None or w.worth < best.worth - 1e-6:
                best = w
            if slot.lane and not self.site.lane(slot.lane).open or not best.changes:
                break
        if best is None:
            raise why
        best.slot, best.enter, best.via = slot.id, enter, tuple(via)
        return best

    def _along(self, start, goal, slot, back, route, via) -> Way:
        self.last = None
        groups = []
        for i, a, b in route:
            deck = not self.site.lane(i).open
            if not groups or groups[-1][0] != deck:
                groups.append((deck, []))
            groups[-1][1].append((i, a, b))
        rows, worth, here = [], 0.0, (start[0], start[1], start[3])
        z = start[2]
        k = 0
        usual = -1.0 if self.out else 1.0
        while True:
            painted = None
            if k < len(groups) and not groups[k][0]:
                painted = groups[k][1]
                k += 1
            if k == len(groups):                                  # the last stretch over open ground, into the place
                self.last = self._last(slot, back)
                r, w = self._ground(here, (goal[0], goal[1], goal[3]), z, painted, via, None)
                rows += r
                worth += w
                return self._finish(rows, worth)
            run = groups[k][1]
            k += 1
            last = k == len(groups) and slot.lane and run[-1][0] == slot.lane
            p = self._chain(run)
            gear = usual
            if last:
                d = p[-1, :2] - p[-2, :2]
                gear = 1.0 if math.cos(math.atan2(d[1], d[0]) - goal[3]) > 0 else -1.0
            wide = min(self.site.lane(i).width for i, _a, _b in run)
            if 2.0 * self.v.wheels[2] > wide - 0.02:
                raise No(f"its wheels stand {length_text(2 * self.v.wheels[2])} wide, {_lane(run[0][0])} has room for {length_text(wide)}", "width")
            r, w = self._deck(p, run, gear, goal if last else None)
            foot = r[0]
            ground, wg = self._ground(here, (foot[0], foot[1], foot[2]), z, painted, via, gear)
            via = ()
            rows += ground + [r]
            worth += wg + w
            if last:
                return self._finish(rows, worth)
            here, z = (r[-1, 0], r[-1, 1], r[-1, 2]), p[-1, 2]

    def _last(self, slot, back):
        """Backwards means that it reverses in, not only which way its nose points – but not in a place alongside its lane."""
        if slot.lane:
            x, y, _z, h = self.site.place(slot, self.states)[:4]
            d = along(self.router.p[slot.lane], x, y)[3]
            if abs(math.sin(d - h)) < 0.35:
                return None
        return (-1.0 if back else 1.0), 0.5 * slot.length

    def _chain(self, run) -> np.ndarray:
        """The line of lanes with edges, one after another, as they are driven."""
        out = []
        for i, a, b in run:
            q = _part(self.router.p[i], a, b)
            if out and math.hypot(*(out[-1][-1, :2] - q[0, :2])) < JOINS + 1e-6:
                a, on = out[-1][-1], q[1, :2] - out[-1][-1, :2]   # the next one begins at its own height: a step, or a gap in between
                far = math.hypot(*on)
                ahead = min(max(float((q[0, :2] - a[:2]) @ on) / max(far, 1e-9), 0.02), max(far - 0.02, 0.0))
                q[0, :2] = a[:2] + on * (ahead / max(far, 1e-9))
            if len(q):
                out.append(q)
        p = np.vstack(out)
        keep = np.r_[True, np.hypot(*np.diff(p[:, :2], axis=0).T) > 1e-4]
        return p[keep]

    def _deck(self, p, run, gear, goal) -> tuple:
        """Over ramps and decks: rows from where the vehicle stands straight before the gate to the place (or with its reference point at the
        far end), and what it is worth."""
        v = self.v
        front = v.model.ends[0] if gear > 0 else v.model.ends[1]
        pose, segs, room = W.rounded(p, self.least, 3.0 * self.least)
        if room < -1e-6:
            raise No(f"{_lane(run[0][0])} bends too tightly for its turning circle", "bend")
        total = sum(q[1] for q in segs)
        r0, f0, _w = v.wheels
        end = total + (max(-r0, 0.0) if gear > 0 else f0) + 0.05      # at the far end: with all its wheels off it
        if goal is None:
            segs = [*segs, (0.0, end - total)]
        else:
            d = np.array([goal[0], goal[1]]) - W.end_of(pose, segs)[:2]
            h = W.end_of(pose, segs)[2]
            end = total + float(d[0] * math.cos(h) + d[1] * math.sin(h))
            if end > total:
                segs = [*segs, (0.0, end - total)]
        lead = front + BEFORE_GATE
        segs = [(0.0, lead), *W.cut_to(segs, 0.0, end)] if end > 0 else [(0.0, max(lead + end, 0.05))]
        h = pose[2] + (0.0 if gear > 0 else math.pi)
        pose = (pose[0] - lead * math.cos(pose[2]), pose[1] - lead * math.sin(pose[2]), h)
        segs = [(k * gear, d * gear) for k, d in segs]
        t = W.trace(pose, segs, 0.05)
        t = t[np.r_[True, np.diff(t[:, 5]) > 1e-9]]
        s = t[:, 5] - lead
        length = _lengths(p)                                      # rounded corners make it a little shorter: heights go by share
        length = length * (total / length[-1])
        on, up = self._beyond(run, p, end - total if end > total else 0.0)
        ramp = W.Ramp(np.r_[length, length[-1] + on], np.r_[p[:, 2], up], v, gear < 0)
        z, pitch = ramp.lie(s)
        rows = np.column_stack([t[:, 0], t[:, 1], t[:, 2], t[:, 3], t[:, 5], t[:, 4], z, pitch, np.ones(len(t))])
        self._ramp(ramp, s, run, p)
        high = min((q for q in (self.site.lane(i).height for i, _a, _b in run) if q is not None), default=None)
        if high is not None and ramp.head(s, high) < UNDER:
            raise No(f"its roof touches: {_lane(run[-1][0])} has {length_text(high)} of room, it is {length_text(v.height)} high "
                     f"({length_text(UNDER - ramp.head(s, high))} too much)", "roof")
        hit = W.hits_high(W.slices(v), _some(rows), self.high, ON_DECK)
        if hit:
            raise No(f"{_and(hit)} {'is' if len(hit) == 1 else 'are'} in its way on {_lane(run[-1][0])}", "deck", hit)
        return rows, W.cost(segs, self.per)

    def _beyond(self, run, p, more: float) -> tuple:
        """How the ground goes on past the end of a way: (metres on, heights). Past the lane's own end it goes on as steeply."""
        i, a, b = run[-1]
        d = 1.0 if b >= a else -1.0
        q, far = self.router.p[i], self.v.length + 2.0 + more
        stop = min(max(b + d * far, 0.0), self.router.long[i])
        r = _part(q, b, stop) if abs(stop - b) > 1e-3 else p[-1:]
        on = _lengths(r)
        e = _part(q, *((self.router.long[i] - 0.1, self.router.long[i]) if d > 0 else (0.1, 0.0)))
        rise = (e[-1, 2] - e[0, 2]) / 0.1
        rest = far - on[-1]
        z = r[:, 2]
        if rest > 1e-3:
            on, z = np.r_[on, on[-1] + rest], np.r_[z, z[-1] + rise * rest]
        return on[1:], z[1:]

    def _ramp(self, ramp, s, run, p) -> None:
        room, what, at = ramp.room(s[::2])
        if room >= UNDER:
            return
        length = _lengths(p)
        rise = np.abs(np.diff(p[:, 2])) / np.maximum(np.diff(length), 1e-9)
        k = int(np.argmax(rise))
        run_, up = float(length[k + 1] - length[k]), float(abs(p[k + 1, 2] - p[k, 2]))
        part = {"nose": "nose touches", "tail": "tail touches", "belly": "belly touches"}[what]
        text = f"its {part} at {_lane(run[0][0])}, {length_text(max(at, 0.0))} up it" if at > 0.5 else f"its {part} at {_lane(run[0][0])}"

        def fine(f):
            q = p.copy()
            L = length.copy()
            L[k + 1:] += (f - 1.0) * run_
            r = W.Ramp(L, q[:, 2], self.v, ramp.way < 0)
            return r.room(np.arange(s[0], max(s[-1], 0.0) + (f - 1.0) * run_ + 0.1, 0.1))[0] >= UNDER
        if up > 1e-3 and fine(8.0):
            a, b = 1.0, 8.0
            for _ in range(14):
                m = 0.5 * (a + b)
                a, b = (a, m) if fine(m) else (m, b)
            raise No(f"{text}: a flatter ramp of {math.ceil(10.0 * b * math.hypot(run_, up / b) - 1e-6) / 10.0:.1f} m would do", "ramp")
        raise No(f"{text}: it needs {length_text(UNDER - room)} more ground clearance", "ramp")

    # ---- over open ground

    def _ground(self, here, goal, z, painted, via, gate) -> tuple:
        """Rows from ``here`` to ``goal`` (x, y, heading) on a floor. ``painted`` = lanes to follow, ``gate`` = its gear when a
        ramp follows."""
        world = self.world(z)
        if math.hypot(goal[0] - here[0], goal[1] - here[1]) < 0.02 and abs(wrap(goal[2] - here[2])) < 0.002:
            return [], 0.0
        ahead = 0.0
        if gate:                                                  # straight before a ramp for a metre, so that the last bend can fade out
            back = (goal[0] - gate * math.cos(goal[2]), goal[1] - gate * math.sin(goal[2]), goal[2])
            if world.room(back, self.margin + 0.03) >= self.margin:
                goal, ahead = back, gate
        margin = self._margin(world, here, goal)
        last = None
        for more, wide in ((0.0, 1.0), (0.0, WIDER), (0.05, 1.0), (0.05, WIDER)):
            self.radius = wide * self.least
            try:
                segs = self._search(world, here, goal, z, painted, via, margin + 0.015 + more)
            except No as e:
                raise last or e
            finally:
                self.radius = self.least
            rows = self._rows(world, here, [*segs, (0.0, ahead)] if ahead else segs, z, margin)
            if rows is not None:
                return rows, W.cost(segs, self.per)
            last = No("the room is too tight for a flowing line", "tight")
            self.again = True
        raise last

    def _margin(self, world, here, goal) -> float:
        m = self.margin
        for pose, what in ((here, "where it stands"), (goal, "in its place")):
            r = world.room(pose, m + 0.03)
            if r < LEAST:
                hit = world.names(np.array([pose[:3]]), LEAST)
                raise No(f"{what} it touches {_and(hit)}", "place", hit)
            m = min(m, max(r - 0.02, 0.6 * r)) if r < m + 0.025 else m
        return m

    def _search(self, world, here, goal, z, painted, via, margin) -> list:
        kw = {"per": self.per, "most": self.most, "last": self.last, "budget": 2500}
        points = [(float(q[0]), float(q[1])) for q in via]
        if points:
            return self._via(world, here, goal, points, margin, kw)
        if painted:
            segs = self._painted(world, here, goal, painted, margin, kw)
            if segs is not None:
                return segs
        f = self._look(world, [here], goal, self.radius, margin, **kw)
        if not f and self.most < math.inf:
            raise No("another way is better", "worse")
        if not f:
            raise self._no(world, here, goal, f, margin)
        return f.segs

    def _painted(self, world, here, goal, lanes, margin, kw):
        """Along painted lanes: onto them from where it stands, off them near its goal. None: free over the ground instead."""
        usual = -1.0 if self.out else 1.0
        pts = np.vstack([_part(self.router.p[i], a, b) for i, a, b in lanes if abs(a - b) > 1e-3] or [np.zeros((0, 3))])
        i, a, b = lanes[-1]
        way = 1.0 if (b - a > 1e-3 or abs(b - a) <= 1e-3 and self.router.ways(i)[0] > 0) else -1.0
        to = float(_lengths(pts)[-1]) if len(pts) else 0.0
        far = self.router.long[i] if way > 0 else 0.0                  # on past the place, to back into it
        if abs(far - b) > 1e-3:
            more = _part(self.router.p[i], b, far)
            pts = np.vstack([pts, more]) if len(pts) else more
        if len(pts) < 2:
            return None
        pts = pts[np.r_[True, np.hypot(*np.diff(pts[:, :2], axis=0).T) > 1e-3]]
        if len(pts) < 2:
            return None
        pose, lane, room = W.rounded(pts, self.radius, 2.5 * self.least)
        if room < -1e-6:
            return None
        total = sum(q[1] for q in lane)
        flip = 0.0 if usual > 0 else math.pi
        line = W.trace(pose, lane, 0.25)
        poses = np.column_stack([line[:, 0], line[:, 1], line[:, 2] + flip])
        s = line[:, 5]
        to *= total / max(float(_lengths(pts)[-1]), 1e-9)
        keep = s <= to + 18.0
        poses, s = poses[keep], s[keep]
        off = np.hypot(poses[:, 0] - here[0], poses[:, 1] - here[1])
        j = int((off + 1e-3 * s).argmin())
        direct = math.hypot(goal[0] - here[0], goal[1] - here[1])
        s_goal = float(s[int((np.hypot(poses[:, 0] - goal[0], poses[:, 1] - goal[1]) + 1e3 * (s < to - 25.0)).argmin())])
        # onto the lane
        h_off = abs(wrap(poses[j, 2] - here[2]))
        dx, dy = here[0] - poses[j, 0], here[1] - poses[j, 1]
        side = abs(-math.sin(poses[j, 2]) * dx + math.cos(poses[j, 2]) * dy)
        joins = []
        if side < 0.01 and h_off < math.radians(0.3) and 0 < j < len(s) - 1:
            at = float(s[j]) + usual * (math.cos(poses[j, 2]) * dx + math.sin(poses[j, 2]) * dy)
            joins = [(at, [])]
        else:
            pick = [q for q in range(j, len(s)) if s[q] <= s[j] + max(18.0, 3.0 * self.least)][::4]
            rel = W.relative(np.tile(here, (len(pick), 1)), poses[pick])
            for r in (1.4 * self.radius, self.radius):
                w = W.words(rel[0] / r, rel[1] / r, rel[2])
                c = W.worth(w, r, self.per) - 0.98 * s[pick]
                for o in np.argsort(c, axis=None, kind="stable")[:16]:
                    f, q = divmod(int(o), len(pick))
                    if not math.isfinite(c[f, q]):
                        break
                    segs = W.segments(w[f, q], f, r)
                    if world.clear(W.trace(here, segs, 0.2)[:, :3], margin):
                        joins.append((float(s[pick[q]]), segs))
                        break
                if joins:
                    break
        for q in () if joins else sorted({min(j + n, len(s) - 1) for n in (32, 60, 100)}):      # further off, or in a corner
            f = self._look(world, [here], poses[q], self.radius, margin, budget=900, per=self.per)
            if f:
                joins.append((float(s[q]), f.segs))
                break
        if not joins:
            if direct < NEAR:
                return None
            raise self._no(world, here, poses[min(j + 60, len(s) - 1)], W.Found(why="tight"), margin)
        at, onto = joins[0]
        # off the lane, looked for from the goal
        pick = [q for q in range(len(s)) if s[q] >= at - 1e-6 and s_goal - 16.0 <= s[q] <= s_goal + 14.0][::3]
        if not pick:
            return None
        free = world.hits(poses[[q for q in range(len(s)) if s[q] >= at]], margin)
        if free.any():                                            # somebody stands on the lane: not past that
            stop = float(s[s >= at][int(free.argmax())])
            pick = [q for q in pick if s[q] < stop]
            if not pick:
                hit = world.names(poses[[q for q in range(len(s)) if s[q] >= at]], margin)[:1]
                raise No(f"{_and(hit)} stands in its way on the lane", "others", hit)
        f = self._look(world, poses[pick], goal, self.radius, margin, extra=s[pick] - at, **{**kw, "budget": 900, "most": self.most - W.cost(onto, self.per)})
        if not f:
            if self.most < math.inf:
                raise No("another way is better", "worse")
            if direct < NEAR:
                return None
            raise self._no(world, poses[min(pick, key=lambda q: abs(s[q] - s_goal + 6.0))], goal, f, margin)
        leave = float(s[pick[f.start]])
        run = [(k * usual, d * usual) for k, d in W.cut_to(lane, at, leave)]
        segs = [*onto, *run, *f.segs]
        if W.changes(segs) > 1 and direct < NEAR:                 # close by: perhaps simpler without the lane
            g = self._look(world, [here], goal, self.radius, margin, **{**kw, "budget": 300})
            if g and g.worth < W.cost(segs, self.per) - 3.0:
                return g.segs
        return segs

    def _via(self, world, here, goal, points, margin, kw) -> list:
        """Through points the user set, one after another, whatever the heading there."""
        for q in points:
            if not math.isfinite(q[0] + q[1]):
                raise No("a point of its way is not a place", "via")
        segs, at = [], here
        for k, q in enumerate(points):
            nxt = points[k + 1] if k + 1 < len(points) else goal
            tries = []
            base = math.atan2(q[1] - at[1], q[0] - at[0])
            for a in range(16):
                h = base + a * math.pi / 8
                pose = np.array([(q[0], q[1], h)])
                if world.hits(pose, margin)[0]:
                    continue
                c = 0.0
                for p0, p1 in ((np.array([at]), pose), (pose, np.array([(*nxt[:2], nxt[2] if len(nxt) > 2 else math.atan2(nxt[1] - q[1],
                                                                                                                      nxt[0] - q[0]))]))):
                    r = W.relative(p0, p1)
                    c += float(W.worth(W.words(r[0] / self.least, r[1] / self.least, r[2]), self.least, self.per).min())
                tries.append((c, a, tuple(pose[0])))
            if not tries:
                raise No(f"it cannot stand at point {k + 1} of its way without touching something", "via")
            for _c, _a, pose in sorted(tries)[:4]:
                f = self._look(world, [at], pose, self.radius, margin, **{**kw, "budget": 700, "last": None})
                if not f:
                    continue
                g = self._look(world, [pose], goal, self.radius, margin, **{**kw, "budget": 700}) if k == len(points) - 1 else None
                if g is None or g:
                    segs += f.segs + (g.segs if g else [])
                    at = pose
                    break
            else:
                raise No(f"no way was found through point {k + 1} of its way", "via")
        return segs

    def _no(self, world, here, goal, f, margin) -> No:
        """Why there is no way over the ground, and what would help."""
        only = self.things[:2]
        others = sorted({w for t in self.things[2:] for w in t.who})
        if others:
            free = W.World(self.v, only, world.z)
            q = self._look(free, [here], goal, self.radius, margin, budget=900, per=self.per, last=self.last)
            if q:
                hit = world.names(W.trace(here, q.segs, 0.2)[:, :3], margin)
                return No(f"{_and(hit)} {'stands' if len(hit) == 1 else 'stand'} in its way", "others", hit)
        no = No("there is no opening wide enough on the way to it", "shut") if f.why == "shut" else No(
            f"there is not room enough to turn into it with its turning circle of {length_text(2.0 * self.least / TIGHTEST)}", "turn")

        last = self.last

        def better():
            self.steps = max(self.steps, 800)
            for less in (0.10, 0.2, 0.4, 0.8):
                if self._look(world, [here], goal, self.radius, margin - less / 2.0, budget=500, per=self.per, last=last):
                    return f"the way to it is too narrow: {length_text(less)} more room beside it would do"
            return no
        no.better = better
        return no

    # ---- from segments to a line that can be driven

    def _rows(self, world, here, segs, z, margin) -> list | None:
        """Rows of the way over the ground, its bends drawn in; None when the drawn line touches something."""
        out, at, k = [], here, 0
        n = len(segs)
        while k < n:
            j = k
            while j < n and segs[j][1] * segs[k][1] > 0:
                j += 1
            part = W._merged(segs[k:j])
            stop = W.end_of(at, segs[k:j])
            line = self._line(world, at, part, z, margin)
            if line is None:
                return None
            out.append(line)
            at, k = stop, j
        return out

    def _line(self, world, pose, part, z, margin):
        """One stretch in one gear: with its bends drawn in as softly as the room allows."""
        gear = 1.0 if part[0][1] > 0 else -1.0
        if sum(abs(d) for _k, d in part) < 0.05:
            return None
        rate = getattr(self.v.model, "rate", 0.0) or 0.3
        r = self.v.model.limits(0.0).r_min / 1.02
        for speed in (2.0, 1.0, 0.5, 0.25, 0.0):
            if speed:
                q = W.ease(pose, part, speed / rate)
                if q is None:
                    continue
                if np.abs(q[:, 3]).max() > 0.99 / max(r, self.least / TIGHTEST):              # drawn in steadily it may use what the arcs left over
                    continue
            else:
                t = W.trace(pose, part, 0.05)
                q = np.column_stack([t[:, 0], t[:, 1], t[:, 2], t[:, 3], t[:, 5]])
                q = q[np.r_[True, np.diff(q[:, 4]) > 1e-9]]
            n = len(q)
            rows = np.column_stack([q, np.full(n, gear), np.full(n, self.level(z)), np.zeros(n), np.zeros(n)])
            if not world.clear(rows[:, :3], margin):
                continue
            line, tight = driven(rows, self.v.model, r)
            if tight == math.inf and world.clear(line, max(0.65 * margin, LEAST)):
                return rows
        return None

    def _finish(self, rows, worth) -> Way:
        rows = [r for r in rows if len(r)]
        if not rows:
            raise No("it stands there already", "there")
        out = [rows[0]]
        for r in rows[1:]:
            a, b = out[-1][-1], r[0]
            if a[5] == b[5] and math.hypot(a[0] - b[0], a[1] - b[1]) < 0.012:
                r = r[1:]
            if len(r):
                out.append(r)
        q = np.vstack(out)
        q[:, 2] = np.unwrap(q[:, 2])
        q[:, 4] = np.r_[0.0, np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))]
        r, knots = self.v.model.limits(0.0).r_min / 1.02, []      # the points through which the line bends least
        for a, b in _stretches(q):
            knot, best = KNOT, 0.0
            for k in (KNOT, 0.4, 0.65, 0.3, 0.45, 0.8):
                t = driven(q[a:b], self.v.model, r, k)[1]
                if t > best:
                    knot, best = k, t
                if t == math.inf:
                    break
            knots.append(knot)
        return Way(q, "", "", worth=worth, knot=tuple(knots))


def _some(rows) -> np.ndarray:
    """(x, y, z, heading, pitch) every 10 cm of a way, the last one too."""
    return rows[np.r_[np.arange(0, len(rows) - 1, 2), len(rows) - 1]][:, [0, 1, 6, 2, 7]]


def _and(names) -> str:
    n = [str(q) for q in names]
    if len(n) > 6:
        n = [*n[:4], f"{len(n) - 4} more"]
    return n[0] if len(n) == 1 else ", ".join(n[:-1]) + " and " + n[-1] if n else "something"


def _lane(i: str) -> str:
    return f"the lane {i}" if "ramp" not in i.lower() and "lane" not in i.lower() else i


# =====================================================================================================================
# a way as an ordinary drive
# =====================================================================================================================

def _stretches(rows) -> list:
    """(from, to) of the rows that go one way; the row where it changes belongs to both."""
    g = rows[:, 5]
    cut = [0, *(np.nonzero(np.diff(g) != 0)[0] + 1).tolist(), len(rows)]
    return [(a, b) for a, b in zip(cut, cut[1:])]


def _knots(r, knot: float) -> np.ndarray:
    """Which rows become points of the path: every ``knot`` metres in a bend, further apart where it is straight."""
    s, k = r[:, 4] - r[0, 4], np.abs(r[:, 3])
    bend = np.convolve(np.pad(k, 20, mode="edge"), np.ones(41), "valid") > 1e-3      # a metre to each side
    out, at = [0], 0.0
    for i in range(1, len(s) - 1):
        if s[i] - at >= (knot if bend[i] or bend[out[-1]] else 2.5) - 1e-6 and s[-1] - s[i] >= 0.25:
            out.append(i)
            at = s[i]
    return np.array([*out, len(s) - 1])


def pieces(rows, model, speed: float | None = None, knot=KNOT, turned: bool = False) -> list:
    """The rows as pieces of a drive: one per gear, with speeds and the time to turn the wheels over while it stands. ``knot`` = m between its points
    in a bend, one number or one per stretch."""
    out, before = [], None
    rate = getattr(model, "rate", 0.0)
    lim = model.limits(0.0)
    for i, (a, b) in enumerate(_stretches(rows)):
        r, apart = rows[a:b], knot[i] if isinstance(knot, tuple) else knot
        if len(r) < 2:
            continue
        gear, idx = r[0, 5], _knots(r, apart)
        if turned:
            q = r[::-1].copy()
            q[:, 4] = r[-1, 4] - q[:, 4]
            idx = len(r) - 1 - _knots(q, apart)[::-1]
        flip = 0.0 if gear > 0 else math.pi
        d0, d1 = r[0, 2] + flip, r[-1, 2] + flip
        want = np.where(r[:, 8] > 0.5, DECK, OPEN if gear > 0 else REVERSE)
        if speed is not None:
            want = np.full(len(r), float(speed))
        want = np.minimum(want, lim.u_max if gear > 0 else lim.u_reverse)
        n = len(idx) - 1
        at = np.interp(np.arange(len(r)), idx, np.arange(n + 1))
        e = min(0.02, 0.2 * n)
        keys = [(e, want[0])]
        for i in np.nonzero(np.diff(want))[0]:
            keys += [(min(max(at[i], e + 1e-3), n - e - 1e-3), want[i]), (min(max(at[i + 1], e + 2e-3), n - e), want[i + 1])]
        wait = 0.0 if before is None else max(STAND, abs(r[0, 3] - before) / rate if rate else 0.0)
        out.append(D.Piece(points=r[idx, :2].copy(), start_dir=(math.cos(d0), math.sin(d0)), end_dir=(math.cos(d1), math.sin(d1)),
                           reverse=gear < 0, wait=round(wait, 2), speed_keys=np.array(keys)))
        before = r[-1, 3]
    return out


def driven(rows, model, r_min: float, knot: float = KNOT) -> tuple:
    """The poses along the line that will really be driven – the smooth curve through the points –, and the tightest radius where it bends tighter than
    ``r_min`` (inf: nowhere)."""
    out, tight = [], math.inf
    for p in pieces(rows, model, None, knot):
        cv = D.curve_of(p, model)
        tight = min([tight, *(q[2] for q in cv.too_tight(r_min))])
        s = np.linspace(0.0, cv.length, max(2, math.ceil(cv.length / W.CHECK)))
        out.append(np.column_stack([cv.point(s), cv.heading(s) + (math.pi if p.reverse else 0.0)]))
    return (np.vstack(out) if out else np.zeros((0, 3))), tight


def drive_of(way: Way, v: Vehicle, speed: float | None = None) -> D.Drive:
    m = v.model
    d = D.Drive(m.kind, m.name, pieces(way.rows, m, speed, way.knot, way.turned), heading=float(way.rows[0, 2]))
    D.check(d, m)
    return d


# =====================================================================================================================
# who goes where, and in what order
# =====================================================================================================================

def _hard(v: Vehicle) -> tuple:
    """The longest, highest, heaviest first."""
    return (-round(v.length, 2), -round(v.height, 2), -v.weight, v.name)


def _deck_weights(site: Site, slots: dict, cars: dict) -> str:
    """"" or which deck carries too much. ``slots`` = name -> place."""
    if site.weight is not None:
        w = sum(cars[n].weight for n in slots)
        if w > site.weight + 1e-6:
            return f"all together weigh {w - site.weight:,.0f} kg too much"
    for d in site.decks:
        if d.weight is None:
            continue
        w = 0.0
        for n, i in slots.items():
            on = site.slot(i).on
            while on:
                if on == d.id:
                    w += cars[n].weight
                    break
                on = site.deck(on).on
        if w > d.weight + 1e-6:
            return f"the deck {d.id} would carry {w - d.weight:,.0f} kg too much"
    return ""


def _takes(slot, v: Vehicle, enter: str) -> bool:
    """Whether a place takes a vehicle the way the user wants it in."""
    return not fits(slot, v) and (not enter or enter in slot.enter)


def assign(site: Site, cars: dict, held: dict, taken: dict, enter: dict) -> tuple:
    """(name -> place, name -> why not). ``held`` = name -> place set by the user, ``taken`` = name -> place already full, ``enter`` = name -> the way
    in the user set."""
    out, no = {}, {}
    full = {i: n for n, i in taken.items()}
    for n, i in held.items():
        q = site.slot(i)
        why = fits(q, cars[n])
        if why:
            no[n] = f"does not fit into {q.name}: {why}"
        elif i in full:
            no[n] = f"{q.name} is taken by {full[i]}"
        else:
            out[n], full[i] = i, n
    free = sorted((q for q in site.slots if q.id not in full), key=lambda q: q.prefer)      # equal: the order of the list
    rank = {q.id: k for k, q in enumerate(free)}
    can = {n: [q.id for q in free if _takes(q, cars[n], enter.get(n, ""))] for n in cars if n not in held and n not in taken}
    at = {}

    def give(n, seen):
        for i in can[n]:
            if i not in seen:
                seen.add(i)
                if i not in at or give(at[i], seen):
                    at[i] = n
                    return True
        return False
    for n in sorted(can, key=lambda n: _hard(cars[n])):
        if not can[n]:
            no[n] = _nowhere(site, cars[n], free, enter.get(n, ""))
        elif not give(n, set()):
            no[n] = "every place it fits into is taken"
    mine = {n: i for i, n in at.items()}
    # too much weight on a deck: the lightest change that puts it right
    while True:
        both = {**taken, **out, **mine}
        why = _deck_weights(site, both, cars)
        if not why or not mine:
            break
        best = None
        names = sorted(mine, key=lambda n: (rank[mine[n]], n))
        for a in names:
            for i in can[a]:
                b = at.get(i)
                if i == mine[a] or (b is not None and mine[a] not in can[b]):
                    continue
                t = {**mine, a: i, **({b: mine[a]} if b else {})}
                if not _deck_weights(site, {**taken, **out, **t}, cars):
                    best = t
                    break
            if best:
                break
        if best:
            mine = best
            break
        worst = max(names, key=lambda n: (cars[n].weight, n))
        no[worst] = why
        del at[mine.pop(worst)]
    out.update(mine)
    why = _deck_weights(site, {**taken, **out}, cars)
    if why and out:
        n = max(out, key=lambda n: (cars[n].weight, n))
        no[n] = why
        del out[n]
    return out, no


def _nowhere(site, v, free, enter: str) -> str:
    if not free:
        return "there is no free place"
    if any(not fits(q, v) for q in free):
        return f"no free place it fits into can be entered {enter}"
    q = min(free, key=lambda q: (max(v.length - q.length, 0) + max(v.width - q.width, 0) + max(v.height - (q.height or math.inf), 0)
                                 + max(v.weight - (q.weight or math.inf), 0) * 1e-3, q.id))
    return f"fits into no free place; the nearest is {q.name}: {fits(q, v)}"


def _behind(scene: Scene, slots: list) -> dict:
    """place -> the places that must be empty while one drives there, as far as the lanes with edges say it."""
    site, out = scene.site, {}
    now = site.states()
    ways = {}
    for i in slots:
        q = site.slot(i)
        out[i] = set(q.free)
        if not q.lane or site.lane(q.lane).open:
            continue
        lanes, st = _reach(scene, q, now)
        ways[i] = (q, lanes, st)
    spots = {i: site.slot(i) for i in slots}
    for i, (q, lanes, st) in ways.items():
        x, y, z = site.place(q, st)[:3]
        for k in lanes:
            p = scene.lane(k, st)
            end = along(p, x, y)[0] if k == q.lane else math.inf
            ln = site.lane(k)
            for j, o in spots.items():
                if j == i:
                    continue
                ox, oy, oz = site.place(o, st)[:3]
                if o.lane == k or (abs(ox - p[:, 0].mean()) < np.ptp(p[:, 0]) + 9 and abs(oy - p[:, 1].mean()) < np.ptp(p[:, 1]) + 9):
                    s, off, zz, _d = along(p, ox, oy)
                    if s < end - 1e-3 and abs(off) < 0.5 * (ln.width + o.width) - 0.2 and abs(zz - oz) < 1.0:
                        out[i].add(j)
    return out


def _reach(scene: Scene, slot, states: dict) -> tuple:
    """(the lanes with edges one drives over to reach a place – or its painted lane –, how the decks must stand for that)."""
    site, st = scene.site, dict(states)
    if not slot.lane:
        return [], {**states, **site.needs(slot, [])}
    if site.lane(slot.lane).open:
        return [slot.lane], {**states, **site.needs(slot, [site.lane(slot.lane)])}
    for _ in range(4):                                            # where a deck stands decides which ramp leads to it
        lanes = _feeding(scene, slot.lane, st)
        now = {**states, **site.needs(slot, [site.lane(k) for k in lanes])}
        if now == st:
            break
        st = now
    return lanes, st


def _feeding(scene: Scene, lane: str, states) -> list:
    """The lanes with edges one has to drive over to reach a lane, itself the last."""
    out, site = [lane], scene.site
    k = (Scene.key(states), False)
    if k not in scene.routers:
        scene.routers[k] = Router(scene, states, False)
    joins = scene.routers[k].joins
    at = lane
    while True:
        before = [j for a, j, b in joins[at] if a < 0.05 and not site.lane(j).open and j not in out and b > 0.05]
        if not before:
            return out[::-1]
        at = sorted(before)[0]
        out.append(at)


def arrange(scene: Scene, cars: dict, at: dict, standing: dict, turns: dict, states: dict, can_move, strict: bool = False):
    """The order in which ``cars`` (names) drive to their places ``at``: nobody locked in, decks moved as seldom as possible. ``turns`` = name ->
    1, 2 … held by the user. ``can_move(full, was, to)`` says whether the decks may go from one way of standing to another with those
    places full. ``strict``: None when that cannot be, else the best there is."""
    site = scene.site
    names = sorted(at, key=lambda n: ([q.id for q in site.slots].index(at[n])))
    slots = [at[n] for n in names]
    behind = _behind(scene, slots)
    n = len(names)
    first = [0] * n                                               # bits of those that must be in already
    for a in range(n):
        for b in range(n):
            if a != b and (slots[a] in behind[slots[b]] or slots[b] in site.slot(slots[a]).after):
                first[a] |= 1 << b                                # a stands in the way of b, or waits for it
    queue = _queue(scene, {q: cars[q] for q in names})
    for a in range(n):
        for b in range(n):
            if names[b] in queue.get(names[a], ()):
                first[a] |= 1 << b
    close = _ahead({q: cars[q] for q in names})
    late = [sum(1 << b for b in range(n) if names[b] in close.get(names[a], ())) for a in range(n)]
    need = []
    for q in names:
        st = _reach(scene, site.slot(at[q]), states)[0]
        need.append(site.needs(site.slot(at[q]), [site.lane(k) for k in st]))
    turn = {names.index(q): t for q, t in turns.items() if q in names}
    by_turn = {t: k for k, t in turn.items()}
    if n <= EXACT:
        got = _fewest(n, first, late, need, turn, by_turn, states, site, lambda mask, a, b: can_move(
            {**standing, **{names[k]: at[names[k]] for k in range(n) if mask >> k & 1}}, a, b))
        if got is not None or strict:
            return None if got is None else [names[k] for k in got]
    soon = [turn.get(k, n + 1) for k in range(n)]                 # by when somebody must be in, so that a held turn can be kept
    for k in sorted(turn, key=lambda k: turn[k]):
        todo = [k]
        while todo:
            m = first[todo.pop()]
            for q in range(n):
                if m >> q & 1 and soon[q] > turn[k]:
                    soon[q] = turn[k]
                    todo.append(q)
    out, mask, now = [], 0, dict(states)
    while len(out) < n:
        ok = [k for k in range(n) if not mask >> k & 1 and first[k] & ~mask == 0]
        k = by_turn.get(len(out) + 1)
        if k is None or mask >> k & 1:
            free = [q for q in ok if turn.get(q, 0) <= len(out) + 1]
            if strict and not free:
                return None
            free = free or ok or [q for q in range(n) if not mask >> q & 1]
            k = min(free, key=lambda q: (soon[q], sum(now.get(d) != s for d, s in need[q].items()), (late[q] & ~mask).bit_count(), q))
        elif strict and k not in ok:
            return None
        out.append(names[k])
        mask |= 1 << k
        now.update(need[k])
    return out


def _fewest(n, first, late, need, turn, by_turn, states, site, can_move):
    """The order with the fewest deck moves, then with the fewest that must go round somebody close before them; None when no order works."""
    ids = sorted(states)
    start, road = tuple(states[i] for i in ids), tuple(site.states(True)[i] for i in ids)
    heap, done, moved = [(0, (), 0, start)], set(), {}

    def move(mask, a, b):
        k = (mask, a, b)
        if k not in moved:
            moved[k] = a == b or can_move(mask, dict(zip(ids, a)), dict(zip(ids, b)))
        return moved[k]
    while heap:
        c, seq, mask, now = heapq.heappop(heap)
        if len(seq) == n + 1:
            return seq[:-1]
        if (mask, now) in done:
            continue
        done.add((mask, now))
        if len(seq) == n:
            if move(mask, now, road):
                heapq.heappush(heap, (c + sum(a != b for a, b in zip(now, road)), (*seq, n), mask, road + ("",)))
            continue
        for k in range(n):
            if mask >> k & 1 or first[k] & ~mask:
                continue
            if by_turn.get(len(seq) + 1, k) != k or turn.get(k, len(seq) + 1) != len(seq) + 1:
                continue
            to = tuple(need[k].get(i, s) for i, s in zip(ids, now))
            if move(mask, now, to):
                heapq.heappush(heap, (c + sum(a != b for a, b in zip(now, to)) + 0.01 * (late[k] & ~mask).bit_count(), (*seq, k), mask | 1 << k, to))
    return None


def _queue(scene: Scene, cars: dict) -> dict:
    """name -> those that stand right before it and must leave first: on a painted lane everybody further on in it, elsewhere nobody
    (the search finds a way round, or says who is in the way)."""
    out = {}
    site = scene.site
    st = site.states()
    for ln in site.lanes:
        if not ln.open:
            continue
        p = scene.lane(ln.id, st)
        on = []
        for n, v in cars.items():
            if v.at is None:
                continue
            s, off, _z, d = along(p, v.at[0], v.at[1])
            if abs(off) < 0.3 and abs(wrap(d - v.at[2])) < 0.3:
                on.append((s, n))
        on.sort(key=lambda q: (-q[0], q[1]))
        for k, (_s, n) in enumerate(on):
            out.setdefault(n, set()).update(q for _s, q in on[:k])
    return out


def _ahead(cars: dict) -> dict:
    """name -> those that stand close before its nose the same way: it is less work when they go first."""
    out = {}
    for n, v in cars.items():
        x, y, h = v.at
        c, s = math.cos(h), math.sin(h)
        for m, o in cars.items():
            dx, dy = o.at[0] - x, o.at[1] - y
            gap = c * dx + s * dy - 0.5 * (v.length + o.length)
            if m != n and -0.5 < gap < CLOSE and abs(c * dy - s * dx) < 0.5 * (v.width + o.width) and abs(wrap(o.at[2] - h)) < 0.35:
                out.setdefault(n, set()).add(m)
    return out


def _swap_queue(scene: Scene, cars: dict, at: dict, fixed: set, order: list, enter: dict) -> dict:
    """Vehicles in a queue trade places with each other where both fit, so that the front of the queue goes where one must go first."""
    q, close = _queue(scene, {n: cars[n] for n in at}), _ahead({n: cars[n] for n in at})
    q = {n: q.get(n, set()) | close.get(n, set()) for n in at}
    if not any(q.values()):
        return at
    site = scene.site
    behind = _behind(scene, list(at.values()))
    seq = [at[n] for n in order]
    pos = {s: k for k, s in enumerate(seq)}
    # the places in an order in which nobody is locked in
    left, places = set(seq), []
    while left:
        ok = [s for s in left if not any(s in behind[t] for t in left if t != s)] or list(left)
        s = min(ok, key=lambda s: pos[s])
        places.append(s)
        left.remove(s)
    owner = {s: n for n, s in at.items()}
    gone = set()
    for k, s in enumerate(places):
        n = owner[s]
        if q.get(n, set()) - gone:                                # it cannot leave yet: who can, and fits, takes this place
            for m in sorted(at, key=lambda m: _hard(cars[m])):
                if m in gone or m in fixed or n in fixed or q.get(m, set()) - gone:
                    continue
                if _takes(site.slot(s), cars[m], enter.get(m, "")) and _takes(site.slot(at[m]), cars[n], enter.get(n, "")):
                    at[m], at[n] = s, at[m]
                    owner[at[n]], owner[s] = n, m
                    n = m
                    break
        gone.add(n)
    return at


def _with_turns(scene, cars, at, inside, held, taken, turns, order, notes, enter, order_of) -> tuple:
    """(places, order) with everybody at the turn the user gave them: whoever is free to go anywhere gets a place that can be filled at that
    turn, the others are given theirs anew round it. A turn that cannot be is dropped and said."""
    site, kept, fixed = scene.site, {}, dict(held)
    for n in sorted(turns, key=lambda n: turns[n]):
        t = {**kept, n: turns[n]}
        places = [at[q] for q in order]
        tries = [at[n]] + ([] if n in held else [places[k] for k in sorted(range(len(places)), key=lambda k: (abs(k - turns[n] + 1), k))])
        for i in list(dict.fromkeys(tries))[:TRIES]:
            if i == at[n]:
                new = at
            elif not _takes(site.slot(i), cars[n], enter.get(n, "")) or i in fixed.values():
                continue
            else:
                new = {q: p for q, p in assign(site, {q: cars[q] for q in (*at, *inside)}, {**fixed, n: i}, taken, enter)[0].items() if q in at}
                if len(new) < len(at):
                    continue
            seq = order_of(new, t)
            if seq is not None:
                at, order, kept = new, seq, t
                fixed[n] = i
                break
        else:
            notes.append(f"{n} cannot be number {turns[n]} without locking somebody in or out: it drives in as number {order.index(n) + 1}.")
    return at, order, kept


# =====================================================================================================================
# decks that move with vehicles on and under them
# =====================================================================================================================

MOVES_TRIED = 90                         # so many single moves of a deck are looked at before it is said that they cannot


def _deck_moves(scene: Scene, was: dict, to: dict, standing: list, who: list | None = None):
    """[(deck, from, to)] one after another so that nothing touches; None: it cannot be, and ``who`` gets the names of those that
    would touch. ``standing`` = [(vehicle, slot, backwards)]."""
    site = scene.site
    ids = [d.id for d in site.decks if was.get(d.id) != to.get(d.id)]
    if not ids:
        return []
    seen, tried = {}, [0]

    def go(now: dict, via: bool):
        """The moves from here on, one deck after the other; ``via``: a deck may stop at another of its heights on the way (up, out of the way of the rest)."""
        left = [i for i in ids if now.get(i) != to[i]]
        if not left:
            return []
        key = tuple(now.get(i) for i in ids)
        if key in been:
            return None
        been.add(key)
        for i, w in [(i, to[i]) for i in left] + ([(i, w) for i in ids for w in site.deck(i).states if w not in (now.get(i), to[i])] if via else []):
            k = (key, i, w)
            nxt = {**now, i: w}
            if k not in seen:
                if tried[0] >= MOVES_TRIED:
                    return None
                tried[0] += 1
                seen[k] = _clear_move(scene, now, nxt, i, standing) if standing else []
                if seen[k] and who is not None:
                    who.extend(n for n in seen[k] if n not in who)
            if not seen[k]:
                rest = go(nxt, via)
                if rest is not None:
                    return [(i, now[i], w), *rest]
        return None
    for via in (False, True):
        been = set()
        out = go(dict(was), via)
        if out is not None:
            return out
    return None


def _clear_move(scene: Scene, was: dict, to: dict, i: str, standing: list) -> list:
    """Who touches something while one deck moves with vehicles standing on and under it."""
    site = scene.site
    d = site.deck(i)
    a, b = d.states[was[i]], d.states[to[i]]
    for f in (0.25, 0.5, 0.75, 1.0):
        mid = type(a)(*(p + (q - p) * f for p, q in ((a.lift, b.lift), (a.tilt, b.tilt), (a.ahead, b.ahead))))
        s = replace(site, decks=tuple(replace(q, states={**q.states, "~": mid}) if q.id == i else q for q in site.decks))
        hit = _clear_stand(scene, s, {**was, i: "~"}, standing, i)
        if hit:
            return hit
    return []


def _rides(site: Site, on: str, deck: str) -> bool:
    """Whether what lies ``on`` a deck moves when ``deck`` does."""
    while on:
        if on == deck:
            return True
        on = site.deck(on).on
    return False


def _clear_stand(scene: Scene, site: Site, states: dict, standing: list, deck: str) -> list:
    """The vehicles in the way when what moves with ``deck`` touches what does not: those that do not move with it, else those that do."""
    still, moving = W.Things(), W.Things()
    for on in (False, True):
        t = scene.blocks(states, replace(site, blocks=tuple(b for b in site.blocks if _rides(site, b.on, deck) == on)))
        _into(moving if on else still, t)
    rows = []
    for v, q, back in standing:
        pose, on = site.stand(q, v, back, states), _rides(site, site.slot(q).on, deck)
        rows.append((v, np.array([pose]), on))
        _into(moving if on else still, scene.solid(v, pose, True))
    names, below, on_it = {v.name for v, _p, _on in rows}, [], []
    for v, p, on in rows:
        hit = W.hits_high(W.slices(v), p, still if on else moving, 0.0, 0.01)
        if hit:
            (on_it if on else below).append(v.name)
            below += [n for n in hit if n in names] if on else []
    return list(dict.fromkeys(below or on_it))


def _into(t: W.Things, s: W.Things) -> None:
    t.e += s.e
    t.lo += s.lo
    t.hi += s.hi
    t.who += s.who


# =====================================================================================================================
# the planner
# =====================================================================================================================

class Planner:
    """``step()`` works out one more vehicle and says whether it is done; ``share`` 0 … 1; ``plan`` at the end. For a progress bar with Stop."""

    def __init__(self, *args, unload: bool = False, **kw):
        self.share, self.plan = 0.0, None
        self._gen = (_unload if unload else _load)(self, *args, **kw)

    def step(self) -> bool:
        if self.plan is None:
            try:
                next(self._gen)
            except StopIteration as e:
                self.plan, self.share = e.value, 1.0
        return self.plan is not None


def load(site: Site, vehicles, wishes: dict | None = None, gap: float = GAP, before: Plan | None = None, standing: dict | None = None) -> Plan:
    """All ``vehicles`` (each with ``at``) into the places of ``site``. ``wishes`` = {name: Wish}. ``before`` = the plan of a moment ago: what did not
    change is taken from it. ``standing`` = vehicles already in: {name: (Vehicle, place id, "forwards" / "backwards")}."""
    p = Planner(site, vehicles, wishes, gap, before, standing)
    while not p.step():
        pass
    return p.plan


def unload(plan: Plan, only=None, to: dict | None = None, gap: float = GAP, wishes: dict | None = None, before: Plan | None = None) -> Plan:
    """The way out: all that stand in ``plan``, or ``only`` those named – then as few others as possible drive aside and back in again.
    ``to`` = {name: (x, y, heading)} where each goes to; left out: to where it came from."""
    p = Planner(plan, only, to, gap, wishes, before, unload=True)
    while not p.step():
        pass
    return p.plan


def parked(site: Site, standing: dict) -> Plan:
    """A ``Plan`` of vehicles that just stand there ({name: (Vehicle, place id, "forwards" / "backwards")}) – for ``unload``."""
    Scene(site)
    standing = _inside(site, standing)
    return Plan(site, {n: v for n, (v, _i, _e) in standing.items()}, standing={n: (i, e) for n, (_v, i, e) in standing.items()},
                states=site.states(True))


def _inside(site: Site, standing) -> dict:
    """Those that stand in there already, checked."""
    if not isinstance(standing, dict):
        raise ValueError("Those that stand there already are said as name, then vehicle, place and how it drove in.")
    full = {}
    for n, q in standing.items():
        if not isinstance(q, (tuple, list)) or len(q) != 3 or not isinstance(q[0], Vehicle):
            raise ValueError(f"{n} stands there already: say the vehicle, its place and how it drove in.")
        v, i, e = q
        slot = site.slot(i)
        why = fits(slot, v)
        if why:
            raise ValueError(f"{n} does not fit into {slot.name}: {why}")
        if i in full:
            raise ValueError(f"{n} and {full[i]} cannot both stand in {slot.name}.")
        if e not in ("forwards", "backwards"):
            raise ValueError(f"{n} drives in forwards or backwards.")
        full[i] = n
    return {n: tuple(q) for n, q in standing.items()}


def _wishes(site, wishes, names) -> dict:
    out = {}
    if not isinstance(wishes or {}, dict):
        raise ValueError("What the user set is said per vehicle, by its name.")
    words = {f.name for f in fields(Wish)}
    for n, w in (wishes or {}).items():
        if n not in names:
            continue                                              # of a vehicle that is no longer there
        if not isinstance(w, Wish):
            if not isinstance(w, dict) or set(w) - words:
                raise ValueError(f"What the user set for {n} is not understood.")
            w = Wish(**w)
        if w.enter and w.enter not in ("forwards", "backwards"):
            raise ValueError(f"{n} drives in forwards or backwards.")
        if w.turn is not None:
            t = D.number(w.turn, f"The turn of {n} is a number from 1.", 1.0)
            if isinstance(w.turn, bool) or int(t) != t:
                raise ValueError(f"The turn of {n} is a number from 1.")
        if w.speed is not None:
            D.number(w.speed, f"The speed of {n} is a number above 0.", 0.05)
        if w.gap is not None:
            D.number(w.gap, f"The time before {n} sets off is a number of seconds.")
        if w.slot:
            site.slot(w.slot)
        out[n] = replace(w, via=_points(w.via, 2, f"The way of {n}", 0))
    return out


# ---- worked out round the first place, so that nothing depends on where a site lies ----------------------------------

class _Home:
    """A site written round its first place and rounded (1 µm): the same numbers wherever it lies and however it is turned."""

    def __init__(self, site: Site):
        q = site.slots[0] if site.slots else None
        self.x, self.y, self.h = (q.at[0], q.at[1], q.heading) if q else (0.0, 0.0, 0.0)
        self.c, self.s = math.cos(self.h), math.sin(self.h)
        c = site.moved(-self.c * self.x - self.s * self.y, self.s * self.x - self.c * self.y, -self.h)

        def r(q):
            words = {n: v for n, v in (("at", lambda: _round(q.at)), ("points", lambda: tuple(map(_round, q.points))), ("hinge", lambda: _round(q.hinge)),
                                       ("outline", lambda: tuple(map(_round, q.outline))), ("heading", lambda: _turned(q.heading))) if hasattr(q, n)}
            return replace(q, **{n: v() for n, v in words.items()})
        self.site = replace(c, **{n: tuple(r(q) for q in getattr(c, n)) for n in ("slots", "lanes", "decks", "blocks", "floors")})

    def to(self, p) -> tuple:
        """A point, or a point and a heading, as written round the first place."""
        x, y = p[0] - self.x, p[1] - self.y
        return (*_round((self.c * x + self.s * y, self.c * y - self.s * x)), *(_turned(h - self.h) for h in p[2:3]))

    def vehicle(self, v: Vehicle) -> Vehicle:
        return v if v.at is None else replace(v, at=self.to(v.at))

    def wishes(self, wishes: dict) -> dict:
        return {n: replace(w, via=tuple(map(self.to, w.via))) for n, w in wishes.items()}

    def _out(self, xy) -> np.ndarray:
        return np.asarray(xy, float) @ np.array([[self.c, self.s], [-self.s, self.c]])

    def back(self, plan: Plan, site: Site, vehicles: dict, wishes: dict) -> Plan:
        """The finished plan where the site really lies."""
        for q in plan.steps:
            if q.way is None:
                continue
            rows = q.way.rows.copy()
            rows[:, :2] = self._out(rows[:, :2]) + (self.x, self.y)
            rows[:, 2] += self.h
            q.way = replace(q.way, rows=rows, via=wishes[q.who].via if q.way.via and q.who in wishes else ())
            q.drive = replace(q.drive, heading=q.drive.heading + self.h, pieces=[
                replace(p, points=self._out(p.points) + (self.x, self.y), start_dir=tuple(self._out(p.start_dir)), end_dir=tuple(self._out(p.end_dir)))
                for p in q.drive.pieces])
        plan.site, plan.vehicles, plan.wishes = site, vehicles, wishes
        for q in plan.memo.values():
            if isinstance(q, No):
                q.better = q.__traceback__ = None                 # what it would look through is not kept
        return plan


def _round(p) -> tuple:
    return tuple(round(v, 6) + 0.0 for v in p)


def _turned(h: float) -> float:
    h = round(wrap(h), 9)
    return h + 0.0 if h > -3.14159265 else 3.141592654


def _load(job, site: Site, vehicles, wishes=None, gap=GAP, before=None, standing=None):
    Scene(site)
    cars = {}
    if not hasattr(vehicles, "__iter__"):
        raise ValueError("Say which vehicles drive in: a list.")
    inside = _inside(site, standing or {})
    for v in vehicles:
        if not isinstance(v, Vehicle):
            raise ValueError("Say which vehicles drive in: a list of vehicles.")
        if v.name in cars or v.name in inside:
            raise ValueError(f"Two vehicles are called {v.name}.")
        cars[v.name] = v
        _ground_pose(v)
    wishes = _wishes(site, wishes, cars)
    home = _Home(site)
    memo = before.memo if isinstance(before, Plan) and before.site == site else {}
    plan = yield from _load_here(job, home.site, {n: home.vehicle(v) for n, v in cars.items()}, home.wishes(wishes), gap, memo,
                                 {n: (home.vehicle(v), i, e) for n, (v, i, e) in inside.items()})
    return home.back(plan, site, {**cars, **{n: q[0] for n, q in inside.items()}}, wishes)


def _unload(job, was: Plan, only=None, to=None, gap=GAP, wishes=None, before=None):
    if not isinstance(was, Plan):
        raise ValueError("Say which plan is driven out again.")
    site, home = was.site, _Home(was.site)
    if not isinstance(to or {}, dict) or isinstance(only, str):
        raise ValueError("Say by name who drives out, and where to.")
    if any(p is not None and (not hasattr(p, "__len__") or len(p) != 3) for p in (to or {}).values()):
        raise ValueError("Where somebody drives to is said as x, y and heading.")
    goals = {n: home.to(_points([p], 3, f"Where {n} drives to", 1)[0]) for n, p in (to or {}).items() if p is not None}
    for n in was.standing if only is None else only:
        if n not in was.standing:
            raise ValueError(f"{n} does not stand in there.")
    wishes = _wishes(site, wishes, was.standing)
    memo = before.memo if isinstance(before, Plan) and before.site == site else dict(was.memo)
    here = replace(was, site=home.site, vehicles={n: home.vehicle(v) for n, v in was.vehicles.items()}, memo={**was.memo, **memo})
    plan = yield from _unload_here(job, here, only, goals, gap, home.wishes(wishes))
    return home.back(plan, site, dict(was.vehicles), wishes)


def _ways_key(v, start, slot, enter, via, states, out) -> tuple:
    return v.key(), tuple(round(q, 5) for q in start), slot, enter, tuple(map(tuple, via)), Scene.key(states), out


def _find(scene: Scene, memo: dict, v: Vehicle, start, slot, enters, via, states, others, out=False, quick=False) -> Way:
    """The best way into a place, forwards or backwards; taken from ``memo`` where nothing on it changed."""
    f, best, why = None, None, None
    stand = tuple((o.name, o.key(), tuple(round(q, 6) for q in p), fine) for o, p, fine in others)
    for e in enters:
        k = _ways_key(v, start, slot.id, e, via, states, out)
        most = math.inf if best is None or via else best.worth - 0.5
        now = ("exactly", k, stand, quick, most)                  # the very same question gets the very same answer, a refusal as well
        w = memo.get(now)
        if w is None:
            f = f or Finder(scene, v, states, others, out, quick)
            w = memo.get(k)
            if w is None or not still_clear(f, w):
                f.most = most
                try:
                    w = f.way(start, slot, e, via)
                    memo[k] = w
                except No as q:
                    w = q
                f.most = math.inf
            memo[now] = w
        if isinstance(w, No):
            why = why or w
            continue
        if best is None or w.worth < best.worth - 0.5:
            best = w
        if slot.lane and not scene.site.lane(slot.lane).open:
            break
    if best is None and out and not via:                          # the way it drove in is a way out, too
        f = f or Finder(scene, v, states, others, out, quick)
        for e in enters:
            k = _ways_key(v, start, slot.id, e, via, states, False)
            w = next((w for q, w in memo.items() if q[0] != "exactly" and (*q[:4], *q[5:]) == (*k[:4], *k[5:])), None)
            if w is not None and still_clear(f, w):
                return w
    if best is None:
        raise why
    return best


def still_clear(f: Finder, w: Way) -> bool:
    """A way found earlier is still free with what stands there now."""
    r = w.rows
    for z in np.unique(r[r[:, 8] < 0.5, 6]):
        q = r[(r[:, 8] < 0.5) & (r[:, 6] == z)][:, :3]
        if not f.world(z).clear(q, LEAST):
            return False
    d = r[r[:, 8] > 0.5]
    return not len(d) or not W.hits_high(W.slices(f.v), _some(d), f.high, ON_DECK)


def _load_here(job, site: Site, cars: dict, wishes: dict, gap, memo: dict, inside: dict):
    scene = Scene(site)
    gap = D.number(gap, "The time between two vehicles is a number of seconds.")
    every = {**cars, **{n: q[0] for n, q in inside.items()}}
    plan = Plan(site, every, wishes=wishes, memo=memo, states=site.states())
    taken = {n: q[1] for n, q in inside.items()}
    enter = {n: w.enter for n, w in wishes.items() if w.enter}
    at, no = assign(site, every, {n: w.slot for n, w in wishes.items() if w.slot}, taken, enter) if cars else ({}, {})
    at = {n: i for n, i in at.items() if n in cars}
    plan.refused.update(no)
    for n, w in wishes.items():
        if n in at and w.enter and w.enter not in site.slot(at[n]).enter:
            plan.refused[n] = f"{site.slot(at[n]).name} cannot be entered {w.enter}"
            del at[n]
    plan.standing = {n: (i, e) for n, (_v, i, e) in inside.items()}
    yield

    def stand_list(full):
        # (one that is still to come stands as its place lets it in: a place entered only backwards holds it backwards)
        return [(every[n], i, (plan.standing[n][1] if n in plan.standing else (wishes[n].enter if n in wishes and wishes[n].enter else site.slot(i).enter[0])) == "backwards") for n, i in full.items()]

    def can_move(full, a, b):
        return _deck_moves(scene, a, b, stand_list(full)) is not None
    turns = {n: int(w.turn) for n, w in wishes.items() if w.turn is not None and n in at}
    seen = {}
    for n in sorted(turns, key=lambda n: (turns[n], n)):
        if turns[n] > len(at) or turns[n] in seen:
            plan.refused[n] = f"cannot be number {turns[n]}: " + (f"{seen[turns[n]]} is that already" if turns[n] in seen else
                                                                 f"only {len(at)} drive in")
        else:
            seen[turns[n]] = n
    for n in list(at):
        if n in plan.refused:
            del at[n]
            turns.pop(n, None)
    fixed = {n for n, w in wishes.items() if w.slot} | set(turns)
    index = {q.id: k for k, q in enumerate(site.slots)}
    at = _swap_queue(scene, cars, at, fixed, sorted(at, key=lambda n: index[at[n]]), enter)
    order = arrange(scene, cars, at, taken, {}, plan.states, can_move)
    if turns:
        at, order, turns = _with_turns(scene, every, at, inside, {n: w.slot for n, w in wishes.items() if w.slot and n in at}, taken, turns, order,
                                       plan.notes, enter, lambda a, t: arrange(scene, cars, a, taken, t, plan.states, can_move, True))
    # one after another, everybody else where they stand at that moment
    wait = {n: _ground_pose(cars[n], scene.level(0.0)) for n in cars}
    left, tried, before = list(order), {}, {}
    while left:
        n = left[0]
        slot, w = site.slot(at[n]), wishes.get(n, Wish())
        quick = any(q not in tried for q in left[1:])
        try:
            _same_as_before(before.get(n), plan, quick)
            way, moves, states = _next(scene, plan, every, n, slot, w, wait, quick=quick,
                                       coming={q: at[q] for q in left[1:]})
        except No as e:
            tried[n] = e
            before[n] = (e, _where(plan, e.who), Scene.key(plan.states))
            others = [q for q in left[1:] if q not in tried]
            if others and turns.get(n) is None:                   # somebody else first; then it is tried again
                left.remove(n)
                left.insert(left.index(others[-1]) + 1, n) if e.kind != "others" else left.insert(1 + max(
                    [left.index(q) for q in e.who if q in left] or [left.index(others[0])]), n)
                continue
            plan.refused[n] = e.why
            left.remove(n)
            tried.pop(n)
            job.share = (len(order) - len(left)) / max(len(order), 1)
            yield
            continue
        tried.clear()
        plan.steps += [Step("deck", d, was=a, to=b, seconds=site.deck(d).seconds) for d, a, b in moves]
        plan.states = states
        plan.steps.append(Step("drive", n, slot=slot.id, enter=way.enter, way=way, model=every[n].model,
                               drive=drive_of(way, every[n], w.speed)))
        plan.standing[n] = (slot.id, way.enter)
        del wait[n]
        left.remove(n)
        job.share = (len(order) - len(left)) / max(len(order), 1)
        yield
    _to_road(scene, plan, every)
    _held(plan, turns)
    yield from _times(plan, every, gap, wishes)
    return plan


def _where(plan: Plan, who) -> dict:
    return {q: plan.standing.get(q) for q in who}


def _same_as_before(was, plan: Plan, quick: bool) -> None:
    """While others can go first, somebody who found no way is not looked at again before those in its way have moved."""
    if was and quick and was[1] == _where(plan, was[0].who) and was[2] == Scene.key(plan.states):
        raise was[0]


def _held(plan: Plan, turns: dict) -> None:
    """Somebody the user gave a turn has it – or it is said."""
    order = plan.order
    for n, t in turns.items():
        if n in order and order.index(n) != t - 1:
            plan.notes.append(f"{n} drives in as number {order.index(n) + 1}, not {t}: no way was found for others before it.")


def _others(scene: Scene, plan: Plan, every, states, wait, but) -> list:
    site = scene.site
    out = [(every[n], p, False) for n, p in wait.items() if n != but]
    for n, (i, e) in plan.standing.items():
        if n != but:
            q = site.slot(i)
            out.append((every[n], site.stand(q, every[n], e == "backwards", states), bool(q.on or q.slope or (
                q.lane and not site.lane(q.lane).open))))
    return out


def _next(scene, plan, every, n, slot, wish, wait, start=None, out=False, quick=False, coming=None) -> tuple:
    """(way, deck moves before it, how the decks stand then) for the next vehicle."""
    site, v = scene.site, every[n]
    full = {i: m for m, (i, _e) in plan.standing.items() if m != n}
    hit = [full[i] for i in slot.free if i in full]
    if hit:
        raise No(f"{_and([site.slot(i).name for i in slot.free if i in full])} must be empty while it drives, and {_and(hit)} "
                 f"{'stands' if len(hit) == 1 else 'stand'} there", "others", hit)
    hit = [] if out else [m for m, i in (coming or {}).items() if i in slot.after and m != n]
    if hit:
        raise No(f"{_and([site.slot(i).name for i in slot.after if i in coming.values()])} must be filled before it", "others", hit)
    states = _reach(scene, slot, plan.states)[1]
    stand = [(every[m], i, e == "backwards") for m, (i, e) in plan.standing.items()] if site.decks else []
    who = []
    moves = _deck_moves(scene, plan.states, states, stand, who)
    if moves is None:
        raise No("the decks cannot move as it needs them: " + (f"{_and(who)} would touch" if who else "something on or under them would touch"),
                 "decks", who)
    enters = (wish.enter,) if wish.enter else slot.enter
    way = _find(scene, plan.memo, v, start or wait[n], slot, enters, wish.via, states, _others(scene, plan, every, states, wait, n), out, quick)
    return way, moves, states


def _to_road(scene, plan, every) -> None:
    site = scene.site
    if not site.decks:
        return
    road = site.states(True)
    stand = [(every[m], i, e == "backwards") for m, (i, e) in plan.standing.items()]
    who = []
    moves = _deck_moves(scene, plan.states, road, stand, who)
    if moves is None:
        plan.notes.append(f"The decks cannot go to how they stand on the road: {_and(who)} would touch. Leave one out, or put a lower one there.")
        return
    plan.steps += [Step("deck", d, was=a, to=b, seconds=site.deck(d).seconds) for d, a, b in moves]
    plan.states = {**plan.states, **road}


# ---- out again -------------------------------------------------------------------------------------------------------

def _unload_here(job, was: Plan, only, to: dict, gap, wishes: dict):
    site, scene = was.site, Scene(was.site)
    every = dict(was.vehicles)
    gap = D.number(gap, "The time between two vehicles is a number of seconds.")
    names = list(was.standing) if only is None else list(only)
    plan = Plan(site, every, standing=dict(was.standing), states=dict(was.states or site.states(True)), wishes=wishes,
                memo=was.memo)
    goal = {}
    for n in was.standing:
        p = to.get(n, every[n].at)
        goal[n] = None if p is None else _ground_pose(replace(every[n], at=(*p[:2], p[2])), scene.level(0.0))
        if goal[n] is None and n in names:
            raise ValueError(f"Say where {n} drives to.")
    came = [n for n in was.order if n in was.standing]
    last = [n for n in was.standing if n not in came]
    order = [n for n in reversed([*last, *came]) if n in names]
    turn = sorted((w.turn, n) for n, w in wishes.items() if w.turn is not None and n in names)
    for t, n in turn:
        order.remove(n)
        order.insert(min(t - 1, len(order)), n)
    held = {n for _t, n in turn}
    yield
    # out one after another; whoever stands in the way goes first
    left, aside, gone, tried, before = list(order), [], {}, {}, {}
    total = len(left)
    while left:
        n = left[0]
        quick = any(q not in tried for q in left[1:])
        try:
            _same_as_before(before.get(n), plan, quick)
            way, moves, states = _next(scene, plan, every, n, site.slot(plan.standing[n][0]), Wish(enter=plan.standing[n][1],
                                       via=wishes.get(n, Wish()).via[::-1]), gone, goal[n], True, quick)
        except No as e:
            tried[n] = e
            before[n] = (e, _where(plan, e.who), Scene.key(plan.states))
            block = [q for q in e.who if q in plan.standing and q != n]
            first = [q for q in block if q not in tried and goal[q] is not None]
            if n not in held or all(q not in names for q in block):
                if first:
                    new = [q for q in first if q not in left]
                    aside += new
                    total += len(new)
                    left = [*first, *(q for q in left if q not in first)]
                    continue
                rest = [q for q in left if q not in tried]
                if rest and n not in held:
                    left.remove(n)
                    left.insert(left.index(rest[-1]) + 1, n)
                    continue
            plan.refused[n] = e.why
            left.remove(n)
            if n in aside:
                aside.remove(n)
            yield
            continue
        tried.clear()
        _drive_out(plan, site, every, n, way, moves, states, wishes)
        gone[n] = goal[n]
        left.remove(n)
        job.share = 0.9 * (total - len(left)) / max(total, 1)
        yield
    # the others back into their places
    for n in reversed([q for q in plan.order if q in aside]):
        slot, enter = was.standing[n]
        try:
            way, moves, states = _next(scene, plan, every, n, site.slot(slot), Wish(enter=enter), gone)
        except No as e:
            plan.refused[n] = f"cannot drive back in: {e.why}"
            continue
        plan.steps += [Step("deck", d, was=a, to=b, seconds=site.deck(d).seconds) for d, a, b in moves]
        plan.states = states
        plan.steps.append(Step("drive", n, slot=slot, enter=enter, way=way, model=every[n].model, drive=drive_of(way, every[n])))
        plan.standing[n] = (slot, enter)
        del gone[n]
        yield
    aside = [n for n in aside if n in plan.standing]
    if aside:
        plan.notes.append(f"{_and(aside)} had to drive aside and back in again.")
    if plan.standing:
        _to_road(scene, plan, every)
    yield from _times(plan, every, gap, wishes)
    return plan


def _drive_out(plan, site, every, n, way, moves, states, wishes) -> None:
    plan.steps += [Step("deck", d, was=a, to=b, seconds=site.deck(d).seconds) for d, a, b in moves]
    plan.states = states
    slot, enter = plan.standing.pop(n)
    back = way.back()
    w = wishes.get(n, Wish())
    plan.steps.append(Step("drive", n, slot=slot, enter=enter, out=True, way=back, model=every[n].model, drive=drive_of(back, every[n], w.speed)))


# ---- when ------------------------------------------------------------------------------------------------------------

def _times(plan: Plan, every, gap, wishes):
    """When each step starts: one after another, ``gap`` seconds between; below 0 a vehicle sets off while the one before still drives, but
    never so early that two come near each other."""
    ready, moving, near = 0.0, [], []
    for k, s in enumerate(plan.steps):
        if s.kind == "deck":
            start = max([ready, *(m[0].end for m in moving)])
            s.start = start
            ready = s.end
            moving = []
            continue
        w = wishes.get(s.who, Wish())
        g = gap if w.gap is None else w.gap
        track = s.track(10.0)
        s.seconds = track.seconds
        prev = next((q for q in reversed(plan.steps[:k]) if q.kind == "drive"), None)
        if prev is None or plan.steps[k - 1].kind == "deck":
            s.start = ready if prev is None or plan.steps[k - 1].kind == "deck" else 0.0
        else:
            s.start = max(ready, prev.start + 0.5, prev.end + g)
        if g < 0 and moving:
            asked = s.start
            r = every[s.who]
            own = np.column_stack([track.x, track.y, track.heading])
            while any(_meet(r, own, s.start, every[m.who], other, m.start) for m, other in moving if m.end > s.start):
                s.start += 1.0
            if s.start > asked + 0.5 and g > 0.5 * SOON:
                near.append(s.who)
        moving = [m for m in moving if m[0].end > s.start]
        moving.append((s, np.column_stack([track.x, track.y, track.heading])))
        if k % 8 == 7:
            yield
    if near:
        plan.notes.append(f"{_and(near)} set{'s' if len(near) == 1 else ''} off later than asked, to stay clear of the one before.")


def _meet(a: Vehicle, pa, ta: float, b: Vehicle, pb, tb: float, room: float = 1.0) -> bool:
    """Whether ``a``, which sets off after ``b``, comes within ``room`` of it while both drive, or stands in its way once it is in its place
    (10 places a second)."""
    t = np.arange(max(ta, tb), tb + (len(pb) - 1) / 10.0 + 1e-9, 0.2)
    if not len(t):
        return False
    i, j = np.round((t - ta) * 10).astype(int), np.clip(np.round((t - tb) * 10).astype(int), 0, len(pb) - 1)
    A, B = pa[np.minimum(i, len(pa) - 1)], pb[j]
    room = np.where(i < len(pa), room, 0.1)
    close = np.hypot(A[:, 0] - B[:, 0], A[:, 1] - B[:, 1]) < a.length + b.length + room
    wide = [max(v.width / 2, (v.mirror_box() or (0, 0, 0))[2]) for v in (a, b)]
    for p, q, r in zip(A[close], B[close], room[close]):
        e = W.edges_of(W.rect(q, -b.model.ends[1], b.model.ends[0], wide[1]))
        if W.overlap(p[None], e, -a.model.ends[1], a.model.ends[0], wide[0], float(r)).any():
            return True
    return False
