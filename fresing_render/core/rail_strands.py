"""The rails inside turnouts and crossings (task 0904d; note ``tasks/0904/POINTS-API.md``). No Blender.

``strands(worked)`` takes every rail of every track that runs through a turnout, crossing or slip and says what of it is there:

- a **blade** begins at its tip, as thin as the room between it and its stock rail, and gets its full head behind it;
- at a **frog** the rail stops where the other track's wheel flanges pass; before it the rail bends away beside the other
  track (**wing rail**), behind it the two rails grow out of one point (each has the half on its own side);
- in the middle of a flat crossing (an **obtuse** frog) one rail bends through and the other two end in a point, a raised
  check rail lies inside;
- **check rails** beside the outer rails keep the wheels off the points;
- in a fast turnout the frog's point is a long tongue that moves with the blades (**nose**) and lies against either wing: no gap;
- in an **expansion joint** a rail's end lies as a tongue against the other one, which bends away beside it (**stock**).

Nothing here is a table of shapes: every width is measured between the running edges of the lines themselves, so it is right on
a bent track, for every angle, and where several turnouts lie through each other (a scissors crossover). A ``Piece`` is a line of
running-edge places with, at each, how wide the head may be: ``sweep`` makes the mesh from it.

Across a piece everything is measured **outwards** from the running edge (the side of the head the flange touches): the head
lies between 0 and its width, the flange's own way between -groove and 0.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from . import rail_net as N
from . import rail_points as RP
from . import rail_profiles as P

NOSE = -2                   # ``Piece.pair`` of a frog's moving point: no rods between its two halves
THIN = 0.004                # m: a blade's tip
BLUNT = 0.012               # m: a frog's point is this wide where it begins
FULL = 0.125                # m from the running edge to the foot's edge and a little more: from there on nothing is cut off
LEFT = 0.010                # m of web a cut rail keeps
RAISE = 0.024               # m a blade's foot lies above the stock rail's: it slides over its foot
CHECK_UP = 0.020            # m a check rail stands above the running rail
KNEE_UP = 0.030             # … the one inside an obtuse frog
STEEP = math.radians(26)    # crossings steeper than this have no points: the rails are only cut through
FLARE = 0.045               # m the end of a wing or check rail bends away
LIP = 0.022                 # m wide: the inner edge of a groove in the street
JOINT_AT, JOINT_SLOPE = 0.38, 1.0 / 28.0          # an expansion joint: where along it its tongues begin, how fast they widen
STREET = 3.3                # m: two tracks nearer than this share their paving


@dataclass
class Host:
    """A line rails lie along: a track, or a branch nobody has joined a track to (then it lies in the main track's plane)."""
    id: str
    line: object
    gauge: float
    laid: object                # the track itself, or the one whose plane it lies in
    own: bool = True

    def frame(self, m):
        """(middle, ahead, left, up) at metres ``m`` (any beyond the ends run on straight)."""
        m = np.atleast_1d(np.asarray(m, float))
        if self.own:
            h = self.laid.at(m)
            return h.mid, h.ahead, h.left, h.up
        p, t, _k = self.line.at(m)
        mm, o, _past = self.laid.line.locate(p[:, 0], p[:, 1])
        h = self.laid.at(mm)
        mid = h.mid + h.left * np.asarray(o)[:, None]
        a = np.concatenate([t, np.zeros((len(t), 1))], 1)
        a -= (a * h.up).sum(1)[:, None] * h.up
        a /= np.linalg.norm(a, axis=1)[:, None]
        return mid, a, np.cross(h.up, a), h.up

    def edge(self, side: int, m, off=0.0):
        """(place, outwards, up) of the running edge of rail ``side``, ``off`` metres outwards of it."""
        mid, _a, left, up = self.frame(m)
        return mid + left * (side * (0.5 * self.gauge + np.asarray(off, float)))[..., None] if np.ndim(off) else \
            mid + left * (side * (0.5 * self.gauge + off)), left * side, up

    def off(self, side: int, xy):
        """How far places lie outwards of rail ``side``'s running edge: (metres outwards, metre of the line, past its end)."""
        xy = np.asarray(xy, float).reshape(-1, xy.shape[-1])
        m, o, past = self.line.locate(xy[:, 0], xy[:, 1])
        return side * np.asarray(o) - 0.5 * self.gauge, np.asarray(m), np.asarray(past)


@dataclass
class Piece:
    """One stretch of steel. All arrays have a row per place along it. ``kind``: rail, blade, wing, check, knee, nose (half a moving frog's point), stock (the
    outer rail of an expansion joint), lip (a grooved rail's inner edge)."""
    kind: str
    rail: str                   # the row of ``rail_types.RAILS``
    track: str                  # whose look it has
    m: np.ndarray               # metres along (for the look)
    p: np.ndarray               # (n, 3) running edge, top of the rail
    out: np.ndarray             # (n, 3) unit, outwards
    up: np.ndarray
    hi: np.ndarray              # widest it may be, outwards
    lo: np.ndarray              # … and inwards (the foot)
    drop: np.ndarray            # m its top lies under the rails' (minus: above)
    tongue: np.ndarray          # 0 … 1: a blade's section
    lean: np.ndarray            # rad
    shine: np.ndarray           # 0 … 1: do wheels run on it
    go: np.ndarray              # (n, 3) how far it moves from position 0 to 1
    caps: tuple = (True, True)
    shear: tuple = (0.0, 0.0)   # m along per m outwards at its two ends
    node: str = ""
    drive: int = -1
    host: tuple = ()            # (host, side) it is the rail of ("rail", "blade")
    stock: tuple = ()           # a blade's: (host, side) it lies against
    closed: int = 0             # the position of the drive in which it lies against it
    pair: int = -1              # … the two of a pair are tied together by rods

    @property
    def n(self) -> int:
        return len(self.m)


@dataclass
class Floor:
    """The bottom of the grooves in a frog: a strip between two lines of places, ``deep`` under the rails' tops."""
    track: str
    left: np.ndarray            # (n, 3) at the rails' top
    right: np.ndarray
    up: np.ndarray
    deep: float


@dataclass
class Rails:
    """``pieces`` lie still, ``moving`` {(turnout, drive): pieces}; ``taken`` {track: [(from, to), …]}: where the plain rails are
    left out; ``ways`` {turnout: {way: (host id, metre there, ±1, length)}}."""
    pieces: list = field(default_factory=list)
    moving: dict = field(default_factory=dict)
    taken: dict = field(default_factory=dict)
    floors: list = field(default_factory=list)
    hosts: dict = field(default_factory=dict)
    ways: dict = field(default_factory=dict)

    def all(self):
        return self.pieces + [q for v in self.moving.values() for q in v]


# --------------------------------------------------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------------------------------------------------

def _join(spans) -> list:
    out = []
    for a, b in sorted(spans):
        if out and a <= out[-1][1] + 1e-6:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [tuple(v) for v in out]


def _minus(spans, holes) -> list:
    out = []
    for a, b in spans:
        at = a
        for u, v in sorted(holes):
            if v <= at or u >= b:
                continue
            if u > at:
                out.append((at, u))
            at = max(at, v)
        if b > at:
            out.append((at, b))
    return [(a, b) for a, b in out if b - a > 1e-3]


def _ease(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


class _Maker:
    def __init__(self, w: N.Worked, only=None, step: float = 0.5):
        self.w, self.step = w, step
        self.r = Rails()
        self.nodes = []
        self.gone: dict = {}        # (host, side) -> [(from, to)] where that rail is not there
        self.cut: dict = {}         # (host, side) -> [(from, to, function of places -> widest)]
        self.blades: dict = {}      # (host, side) -> [blade]
        self.split: dict = {}       # (host, side) -> [metre]: another piece begins there
        self.kink: dict = {}        # (host, side) -> [(metre, shear for the piece that ends there)]
        self.more: list = []        # wings, checks … still to be trimmed
        for i, n in w.nodes.items():
            if n.shape in ("simple", "wye", "three_way", "diamond", "single_slip", "double_slip", "gauntlet", "expansion") and (only is None or i in only):
                g = w.gear(i)
                if g.ways:
                    self.nodes.append((n, g))
        for n, g in self.nodes:
            self._ways(n, g)
        for n, g in self.nodes:
            if n.shape == "expansion":
                self._expansion(n)
                continue
            self._blades(n, g)
            for f in g.frogs:
                self._frog(n, g, f)
            self._checks(n, g)
        self._running()
        self._lips()
        self._rest()

    # ---- whose rails -------------------------------------------------------------------------------------------------
    def _ways(self, n, g):
        main = self.w.tracks[n.track]
        out = {}
        for name, v in g.ways.items():
            tid, m0, d, line = v[:4]
            if tid:
                t = self.w.tracks[tid]
                h = self.r.hosts.setdefault(tid, Host(tid, t.line, t.gauge, t))
                out[name] = (h, m0, d, line.length)
            else:
                h = self.r.hosts[f"{n.id}|{name}"] = Host(f"{n.id}|{name}", line, main.gauge, main, False)
                out[name] = (h, 0.0, 1, line.length)
            h, m0, d, long = out[name]
            a, b = sorted((m0, m0 + d * long))
            if h.own and "/" not in h.id and h.laid.type.bed == "street":
                a, b = self._shared(n, g, name, a, b)
            t = self.r.taken.setdefault(h.id, [])
            if h.own and h.laid.closed:                    # a ring: no span runs over the place where it begins
                q = math.floor(a / h.laid.length) * h.laid.length
                a, b = a - q, b - q
                if b > h.laid.length:
                    t += [(a, h.laid.length), (0.0, b - h.laid.length)]
                    continue
            t.append((a, b))
        self.r.ways[n.id] = {k: (h.id, m0, d, long) for k, (h, m0, d, long) in out.items()}
        g_ways = self.__dict__.setdefault("_w", {})
        g_ways[n.id] = out

    def _shared(self, n, g, name, a, b) -> tuple:
        """In a street the grooves are cut into one paving as far as the tracks lie close together: on to where they part."""
        tid, m0, d, line = g.ways[name][:4]
        t, far = self.w.tracks[tid], 40.0
        ends = [m for q in self.w.nodes.values() if q.id != n.id for x, m in ((q.track, q.m), (q.track, q.m2), (q.other, q.mid[1] if q.mid else None))
                if x == tid and m is not None]
        out = [a, b]
        for i, (e, way) in enumerate(((a, -1.0), (b, 1.0))):
            if n.shape in ("simple", "three_way", "wye") and (way > 0) != (d > 0):
                continue
            s = e + way * np.arange(0.0, far, 0.5)
            s = s[(s >= 0.0) & (s <= t.length)] if not t.closed else s
            for m in ends:                                 # as far as the next turnout
                s = s[(s - m) * way < 0.0] if (m - e) * way > -1e-6 else s
            if not len(s):
                continue
            p = t.line.at(s)[0]
            near = np.zeros(len(s), bool)
            for other, v in g.ways.items():
                if other != name:
                    ln = self.w.tracks[v[0]].line if v[0] else v[3]
                    _m, o, past = ln.locate(p[:, 0], p[:, 1])
                    near |= (np.abs(o) < STREET) & (np.asarray(past) < 0.5)
            k = int(np.argmin(near)) if not near.all() else len(s) - 1
            out[i] = float(s[k])
        return tuple(out)

    def _key(self, n, way: str, side: int):
        h, m0, d, _l = self._w[n.id][way]
        return (h.id, side * d), h, m0, d

    def _rail(self, h: Host):
        return h.laid.rail

    def _track(self, h: Host) -> str:
        """The track whose look a host's rails have."""
        return h.laid.id.split("/")[0] if h.own and "/" not in h.id else h.laid.id if not h.own else \
            self.w.nodes[h.id.split("/")[0]].track

    # ---- blades ------------------------------------------------------------------------------------------------------
    def _blades(self, n, g):
        for i, b in enumerate(g.blades):
            other = g.blades[i ^ 1]                        # they come in pairs: each lies against the other way's rail
            key, h, m0, d = self._key(n, b.way, b.side)
            skey, sh, _m, _d = self._key(n, other.way, b.side)
            tip, heel = m0 + d * b.tip, m0 + d * b.heel
            way = 1.0 if heel > tip else -1.0
            front = min(n.row.front, abs(heel - tip)) if n.shape in ("simple", "wye", "three_way") else 0.0
            if front > 0:
                self.gone.setdefault(key, []).append(tuple(sorted((tip - way * front, tip))))
            self.blades.setdefault(key, []).append((min(tip, heel), max(tip, heel), tip, heel, b, n.id, skey, i // 2))

            def room(p, sh=sh, side=skey[1]):              # as wide as the way to the stock rail's running edge
                q, _m, _p = sh.off(side, p)
                return np.maximum(-q, THIN)
            self.cut.setdefault(key, []).append((min(tip, heel) - 0.01, max(tip, heel) + 12.0 * (way > 0), room, "blade")
                                                if way > 0 else (heel - 12.0, tip + 0.01, room, "blade"))

    # ---- frogs -------------------------------------------------------------------------------------------------------
    def _seek(self, h, side, other, oside, m, target, slope):
        """The metre of ``h`` near ``m`` where its running edge lies ``target`` outwards of the other rail's."""
        for _ in range(12):
            p, _o, _u = h.edge(side, m)
            q = float(other.off(oside, p)[0][0]) - target
            if abs(q) < 1e-6:
                break
            m -= q / slope
        return float(m)

    def _frog(self, n, g, f):
        ka, ha, ma0, da = self._key(n, f.a, f.side_a)
        kb, hb, mb0, db = self._key(n, f.b, f.side_b)
        ma, mb = ma0 + da * f.ma, mb0 + db * f.mb
        groove = n.row.groove
        sn = math.sin(f.angle)
        pair = ((ka, ha, ma, kb, hb, mb), (kb, hb, mb, ka, ha, ma))
        if f.angle > STEEP:
            for key, h, m, k2, _h2, _m2 in pair:
                self._through(n, key, h, m, k2, sn, groove)
            return
        for key, h, m, k2, h2, m2 in pair:
            # which way along it does its edge come to lie in the other rail's head?
            q = h2.off(k2[1], h.edge(key[1], [m - 0.05, m + 0.05])[0])[0]
            into = 1.0 if q[1] > q[0] else -1.0
            if n.row.nose and not f.obtuse:
                self._swing(n, g, f.a if key == ka else f.b, key, h, m, into, k2, h2, sn, groove)
            elif not f.obtuse:
                self._point(n, key, h, m, into, k2, h2, sn, groove)
            else:
                self._nose(n, key, h, m, into, k2, h2, f.angle, groove)
        if not f.obtuse:
            self._floor(n, pair, sn, groove)
        else:
            self._knee(n, pair, sn, groove)

    def _point(self, n, key, h, m, into, k2, h2, sn, groove):
        """An acute frog for one of its rails: open between the throat and the point, a wing rail, its half of the point."""
        throat = self._seek(h, key[1], h2, k2[1], m - into * groove / sn, -groove, into * sn)
        blunt = self._seek(h, key[1], h2, k2[1], m + into * BLUNT / sn, BLUNT, into * sn)
        self.gone.setdefault(key, []).append(tuple(sorted((throat, blunt))))

        def half(p):
            return 0.5 * np.maximum(h2.off(k2[1], p)[0], 0.0)
        far = m + into * (2.0 * FULL / sn + 0.5)
        self.cut.setdefault(key, []).append((*sorted((blunt - into * 0.01, far)), half, "point"))
        self.kink.setdefault(key, []).append((throat, None, False))
        self._wing(n, key, h, throat, into, k2, h2, sn, groove)

    def _swing(self, n, g, way, key, h, m, into, k2, h2, sn, groove):
        """A frog whose point moves: a long tongue as wide as the way between the two wings, its tip against the one its way needs. Each
        of the two rails is half of it."""
        throat = self._seek(h, key[1], h2, k2[1], m - into * groove / sn, -groove, into * sn)
        long = (groove + 0.18) / sn
        heel = throat + into * long
        b = next(q for q in g.blades if q.way == way)
        tongue = RP.Blade(way, key[1], throat, heel, groove, b.drive, b.closed)
        self.blades.setdefault(key, []).append((min(throat, heel), max(throat, heel), throat, heel, tongue, n.id, k2, NOSE))

        def half(p):
            q, _m, _p = h2.off(k2[1], p)
            u = (h.off(key[1], p)[1] - throat) * into / long
            return 0.5 * np.maximum(q + groove * RP.bend(np.clip(u, 0.0, 1.0)), THIN)
        self.cut.setdefault(key, []).append((*sorted((throat - into * 0.01, m + into * (2.0 * FULL / sn + 0.5))), half, "nose"))
        self._wing(n, key, h, throat, into, k2, h2, sn, groove)

    def _expansion(self, n):
        """Both rails: one's end a tongue against the other, which bends away outside it."""
        (h, m0, d, long), = self._w[n.id].values()
        for side in (1, -1):
            key, c = (h.id, side), m0 + d * JOINT_AT * long
            self.split.setdefault(key, []).append(c)

            def wide(p, h=h, side=side, c=c):
                return np.maximum((h.off(side, p)[1] - c) * d * JOINT_SLOPE, THIN)
            self.cut.setdefault(key, []).append((*sorted((c, c + d * 0.13 / JOINT_SLOPE)), wide, "point"))
            s = np.linspace(0.0, (P.RT.RAILS[self._rail(h).id].head + 0.03) / JOINT_SLOPE, 14)
            p, o, u = h.edge(side, c + d * s, np.maximum(s * JOINT_SLOPE, THIN))
            self._add(n, "stock", h, c + d * s, p, o, u, refs=(key,), shine=1.0 - _ease((s * JOINT_SLOPE - 0.03) / 0.02), caps=(False, True), lo=-0.002, begin=0)

    def _wing(self, n, key, h, throat, into, k2, h2, sn, groove):
        """Beside the other rail, past the point."""
        p0 = h.edge(key[1], throat)[0]
        a = float(h2.off(k2[1], p0)[1][0])
        dirn = 1.0 if float((h2.frame(a)[1][0] * h.frame(throat)[1][0]).sum()) * into > 0 else -1.0
        long = groove / sn + BLUNT / sn + min(0.16 / sn, 2.6)
        s = np.unique(np.concatenate([np.arange(0.0, long - 0.42, 0.35), long - np.linspace(0.42, 0.0, 6)]))
        s = s[s >= 0]
        off = -groove - FLARE * _ease((s - (long - 0.40)) / 0.40) * 1.0
        p, o, u = h2.edge(k2[1], a + dirn * s, off)
        shine = 1.0 - _ease((s - (groove + 2.5 * BLUNT) / sn) / 0.35)
        self._add(n, "wing", h, a + dirn * s, p, -o, u, shine=shine, refs=(key, k2), caps=(False, True), begin=0,
                  lo=-0.5 * groove, turned=dirn < 0)

    def _floor(self, n, pair, sn, groove):
        (ka, ha, ma, kb, hb, mb) = pair[0]
        q = hb.off(kb[1], ha.edge(ka[1], [ma - 0.05, ma + 0.05])[0])[0]
        into = 1.0 if q[1] > q[0] else -1.0
        s = np.arange(-1.6 * groove / sn, 0.16 / sn, 0.25)
        pa, oa, u = ha.edge(ka[1], ma + into * s)
        qb = hb.off(kb[1], pa)
        pb, ob, _u = hb.edge(kb[1], qb[1])
        # from wing to wing: beyond the throat beside the other rail, before it at the rail itself
        d = qb[0]
        wide = np.where(d > -groove, groove + 0.01, 0.0)[:, None]
        left, right = np.where((d > -groove)[:, None], pb - ob * wide, pa), np.where((d > -groove)[:, None], pa - oa * wide, pb)
        self.r.floors.append(Floor(self._track(ha), left, right, u, 0.052))

    def _nose(self, n, key, h, m, into, k2, h2, angle, groove):
        """An obtuse frog for one of its rails: where its edge lies in the other's head it is the bent one and goes to the
        middle; on the other side it begins with a point beyond the other track's flange."""
        sn = math.sin(angle)
        nose = self._seek(h, key[1], h2, k2[1], m - into * (groove + BLUNT) / sn, -(groove + BLUNT), into * sn)
        self.gone.setdefault(key, []).append(tuple(sorted((m, nose))))

        def left(p):
            return np.maximum(-h2.off(k2[1], p)[0] - groove, 0.0)
        far = m - into * ((FULL + groove) / sn + 0.5)
        self.cut.setdefault(key, []).append((*sorted((nose + into * 0.01, far)), left, "point"))
        self.kink.setdefault(key, []).append((m, math.tan(0.5 * angle), False))

    def _knee(self, n, pair, sn, groove):
        """The raised check rail inside an obtuse frog, bent like the rail outside it."""
        parts = []
        long = min(0.26 / sn, 2.6)
        for key, h, m, k2, h2, _m2 in pair:
            q = h2.off(k2[1], h.edge(key[1], [m - 0.05, m + 0.05])[0])[0]
            away = -1.0 if q[1] > q[0] else 1.0            # this rail ends in a point on this side of the crossing
            s = np.concatenate([[0.0], np.arange(0.25, long - 0.41, 0.35), long - np.linspace(0.40, 0.0, 6)])
            off = -groove - FLARE * _ease((s - (long - 0.40)) / 0.40)
            p, o, u = h.edge(key[1], m + away * s, off)
            parts.append((m + away * s, p, o, u))
        (sa, pa, oa, ua), (_sb, pb, ob, ub) = parts
        p, o, u = np.vstack([pa[::-1], pb[1:]]), np.vstack([oa[::-1], ob[1:]]), np.vstack([ua[::-1], ub[1:]])
        k = len(pa) - 1
        o[k] = (oa[0] + ob[0]) / np.linalg.norm(oa[0] + ob[0])
        p[k] = pa[0]
        key, h = pair[0][0], pair[0][1]
        s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        self._add(n, "knee", h, sa[0] + s, p, -o, u, refs=(pair[0][0], pair[1][0]), lo=-0.5 * groove, up=KNEE_UP, middle=k)

    def _through(self, n, key, h, m, k2, sn, groove):
        """A steep crossing: the rail is cut where the other track's flanges pass; guard rails inside."""
        h2 = self.r.hosts[k2[0]]
        q = h2.off(k2[1], h.edge(key[1], [m - 0.05, m + 0.05])[0])[0]
        into = 1.0 if q[1] > q[0] else -1.0
        ends = (m, m - into * groove / sn)
        self.gone.setdefault(key, []).append(tuple(sorted(ends)))
        a, b = h.edge(key[1], m)[1][0], h2.off(k2[1], h.edge(key[1], m)[0])[1][0]
        b = h2.edge(k2[1], b)[1][0]
        for e in ends:                                     # the cut runs along the other track
            self.kink.setdefault(key, []).append((e, -float(a @ b) / (into * sn), True))

    # ---- check rails -------------------------------------------------------------------------------------------------
    def _checks(self, n, g):
        steep = any(f.angle > STEEP for f in g.frogs)      # then guard rails lie all along inside instead
        for c in () if steep else g.checks:
            key, h, m0, d = self._key(n, c.way, c.side)
            long = c.b - c.a
            if long < 0.5:
                continue
            bend = min(0.5, 0.3 * long)
            s = np.unique(np.concatenate([np.linspace(0.0, bend, 6), np.arange(bend, long - bend, 0.4), long - np.linspace(bend, 0.0, 6)]))
            off = -c.groove - FLARE * (_ease(1.0 - s / bend) + _ease((s - (long - bend)) / bend))
            m = m0 + d * (c.a + s)
            p, o, u = h.edge(key[1], m, off)
            self._add(n, "check", h, m, p, -o, u, refs=(key,), lo=-0.012, up=CHECK_UP)
        if steep:
            for name in g.ways:
                for side in (1, -1):
                    key, h, m0, d = self._key(n, name, side)
                    at = [f.ma if f.a == name else f.mb for f in g.frogs if name in (f.a, f.b)]
                    if not at:
                        continue
                    x0, x1 = min(at) - 0.7, max(at) + 0.7
                    s = np.arange(x0, x1, 0.02)
                    p, o, u = h.edge(key[1], m0 + d * s, -n.row.groove)
                    self._add(n, "check", h, m0 + d * s, p, -o, u, refs=(key,), lo=-0.012, all_parts=True)

    def _add(self, n, kind, h, m, p, out, up_, refs=(), shine=None, caps=(True, True), lo=-0.012, up=0.0, begin=None, middle=None,
             all_parts=False, turned=False):
        k = len(m)
        z = np.zeros(k)
        q = Piece(kind, self._rail(h).id, self._track(h), np.asarray(m, float), p, out, up_, np.full(k, 9.0), np.full(k, float(lo)),
                  np.full(k, -up), z, z.copy(), z.copy() if shine is None else np.asarray(shine, float), np.zeros((k, 3)), caps, node=n.id if n else "")
        self.more.append((q, refs, begin, middle, all_parts))

    # ---- putting it together -----------------------------------------------------------------------------------------
    def _running(self):
        for hid, spans in self.r.taken.items():
            h = self.r.hosts[hid]
            self.r.taken[hid] = spans = _join(spans)
            for side in (1, -1):
                key = (hid, side)
                holes = self.gone.get(key, [])
                if h.own and h.laid.closed:
                    holes = [(a + q * h.laid.length, b + q * h.laid.length) for a, b in holes for q in (-1, 0, 1)]
                # a rail that begins under another one (before a blade's tip) or ends in a frog
                for a, b in _minus(spans, holes):
                    marks = sorted({a, b, *(m for m in self.split.get(key, []) if a + 1e-6 < m < b - 1e-6), *(m for q in self.blades.get(key, []) for m in (q[2], q[3]) if a + 1e-6 < m < b - 1e-6)})
                    for u, v in zip(marks, marks[1:]):
                        self._one(h, side, u, v, spans)

    def _one(self, h, side, a, b, spans):
        key = (h.id, side)
        near = [c for c in self.cut.get(key, []) if c[0] < b and c[1] > a]
        blade = next((q for q in self.blades.get(key, []) if q[0] <= a + 1e-6 and q[1] >= b - 1e-6), None)
        k = np.abs(h.line.at(np.linspace(a, b, 7))[2]).max()
        step = min(self.step * (1.0 if near or blade else 2.0), math.sqrt(8 * 0.0005 / max(k, 1e-9)))
        m = np.linspace(a, b, max(2, int(math.ceil((b - a) / step)) + 1))
        fine = []
        for u, v, _f, what in near:
            if what != "blade":                            # short, and seen from close by
                fine.append(np.arange(max(u, a), min(v, b), 0.12))
        ends = [e for e in (a, b) if any(abs(e - s) < 1e-6 for q in spans for s in q)]
        for e in ends:                                     # where the plain rail goes on it still leans
            fine.append(np.clip(e + np.linspace(-1.2, 1.2, 9), a, b))
        for q in self.blades.get(key, []):
            fine.append(np.clip(np.array([q[2], q[3]]).mean() * 0 + q[3] + np.linspace(-0.6, 0.6, 7), a, b))
            fine.append(np.clip(q[2] + np.linspace(-0.4, 0.4, 9), a, b))
        m = np.unique(np.round(np.concatenate([m, *fine]), 6))
        m = np.concatenate([[a], m[(m > a + 1e-4) & (m < b - 1e-4)], [b]])
        p, out, up = h.edge(side, m)
        n = len(m)
        hi = np.full(n, 9.0)
        drop, tongue, lean, go = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros((n, 3))
        for u, v, f, what in near:
            on = (m >= u) & (m <= v)
            if on.any():
                w_ = f(p[on])
                hi[on] = np.minimum(hi[on], np.where(w_ > FULL, 9.0, w_))
        if h.own and h.laid.type.lean and "/" not in h.id:
            for e in ends:
                if (e > 1e-6 or h.laid.closed) and (e < h.laid.length - 1e-6 or h.laid.closed):
                    lean = np.maximum(lean, math.atan(1.0 / h.laid.type.lean) * _ease(1.0 - np.abs(m - e) / 1.0))
        out_piece = Piece("rail", self._rail(h).id, self._track(h), m, p, out, up, hi, np.full(n, -9.0), drop, tongue, lean, np.ones(n), go,
                          host=key)
        caps = [not any(abs(e - s) < 1e-6 for q in spans for s in q) for e in (a, b)]
        shear = [0.0, 0.0]
        for at, t, cut in self.kink.get(key, []):
            for i, e in enumerate((a, b)):
                if abs(at - e) < 1e-6:
                    caps[i] = cut
                    if t is not None:                      # two bent ones meet: each cut along the middle between them
                        shear[i] = t if cut or i == 0 else -t
        for q in self.blades.get(key, []):
            tip, heel, bl = q[2], q[3], q[4]
            way = 1.0 if heel > tip else -1.0
            u = (m - tip) * way
            long = abs(heel - tip)
            if blade is q:
                tongue = np.ones(n)
                thin = np.minimum(hi, 0.05)
                out_piece.drop = 0.015 * (1.0 - _ease((thin - THIN) / 0.034))
                x = np.clip(u / long, 0, 1)
                stand = bl.throw * RP.bend(x)
                if bl.closed == 0:
                    go = -out * stand[:, None]
                else:
                    out_piece.p = p - out * stand[:, None]
                    go = out * stand[:, None]
                for i, e in enumerate((a, b)):
                    if abs(e - heel) < 1e-6:
                        caps[i] = False
            else:                                          # behind the heel the section becomes a rail's
                on = (u >= long - 1e-6) & (u < long + 0.6)
                tongue = np.where(on, 1.0 - _ease((u - long) / 0.5), tongue)
                for i, e in enumerate((a, b)):
                    if abs(e - heel) < 1e-6:
                        caps[i] = False
        out_piece.tongue, out_piece.go, out_piece.caps, out_piece.shear = tongue, go, tuple(caps), tuple(shear)
        for u, v, f, what in near:                         # a frog's point begins a little lower than the wings
            if what == "point":
                w_ = np.where((m >= u) & (m <= v), hi, 9.0)
                out_piece.drop = np.maximum(out_piece.drop, 0.007 * (1.0 - _ease((w_ - 0.5 * BLUNT) / 0.03)))
        if blade is not None:
            out_piece.kind, out_piece.node, out_piece.drive = "nose" if blade[7] == NOSE else "blade", blade[5], blade[4].drive
            out_piece.stock, out_piece.closed, out_piece.pair = blade[6], blade[4].closed, blade[7]
            self.r.moving.setdefault((blade[5], blade[4].drive), []).append(out_piece)
        else:
            self.r.pieces.append(out_piece)

    def _lips(self):
        """In the street every rail has its groove: a steel edge beside it, open where another rail or a blade lies."""
        for hid, spans in self.r.taken.items():
            h = self.r.hosts[hid]
            if h.laid.type.bed != "street" or self._rail(h).groove <= 0:
                continue
            groove = self._rail(h).groove
            for a, b in spans:
                k = np.abs(h.line.at(np.linspace(a, b, 9))[2]).max()
                m = np.linspace(a, b, max(3, int((b - a) / min(0.12, math.sqrt(8 * 0.0005 / max(k, 1e-9)))) + 1))
                for side in (1, -1):
                    p, o, u = h.edge(side, m, -groove)
                    self._add(None, "lip", h, m, p, -o, u, refs=((hid, side),), lo=0.0, all_parts=True)

    def _rest(self):
        """Wings and check rails, each as far as nothing is in their way and they are in no wheel's."""
        boxes = {}
        for hid, spans in self.r.taken.items():
            h = self.r.hosts[hid]
            q = np.concatenate([h.line.at(np.linspace(a, b, 9))[0] for a, b in spans])
            boxes[hid] = (q.min(0) - 2.0, q.max(0) + 2.0)
        for q, refs, begin, middle, all_parts in self.more:
            head = LIP if q.kind == "lip" else P.RT.RAILS[q.rail].head
            ok = np.ones(q.n, bool)
            lo, hi = q.p[:, :2].min(0), q.p[:, :2].max(0)
            for hid, (blo, bhi) in boxes.items():
                if (lo > bhi).any() or (hi < blo).any():
                    continue
                h = self.r.hosts[hid]
                groove = 0.036
                for y in np.linspace(0.0, head, 4):
                    at = q.p[:, :2] + q.out[:, :2] * y
                    m, o, past = h.line.locate(at[:, 0], at[:, 1])
                    here = np.zeros(len(m), bool)
                    for a, b in self.r.taken[hid]:
                        here |= (m >= a - 0.02) & (m <= b + 0.02)
                    here &= np.asarray(past) < 0.02
                    for side in (1, -1):
                        e = side * np.asarray(o) - 0.5 * h.gauge
                        if q.kind in ("wing", "stock") and (hid, side) == refs[0]:
                            continue                       # it lies where its own rail would have gone on
                        ok &= ~(here & (e > -groove) & (e < P.RT.RAILS[q.rail].head + 0.002))
            if all_parts:
                runs = self._runs(ok)
            else:
                i = begin if begin is not None else middle if middle is not None else q.n // 2
                if q.kind in ("wing", "stock"):
                    ok[:2] = True
                runs = [r for r in self._runs(ok) if r[0] <= i < r[1]]
            for a, b in runs:
                if b - a < 2 or (np.linalg.norm(q.p[b - 1] - q.p[a]) < 0.12):
                    continue
                s = slice(a, b)
                self.r.pieces.append(replace(q, **{k: getattr(q, k)[s] for k in
                                                   ("m", "p", "out", "up", "hi", "lo", "drop", "tongue", "lean", "shine", "go")},
                                             caps=(q.caps[0] if a == 0 else True, q.caps[1] if b == q.n else True)))

    @staticmethod
    def _runs(ok) -> list:
        e = np.flatnonzero(np.diff(np.concatenate([[0], ok.astype(int), [0]])))
        return [(int(a), int(b)) for a, b in zip(e[::2], e[1::2])]


def strands(w: N.Worked, only=None, step: float = 0.5) -> Rails:
    """Every rail in the turnouts and crossings of ``w`` (``only``: of these)."""
    return _Maker(w, only, step).r


# --------------------------------------------------------------------------------------------------------------------
# as a mesh
# --------------------------------------------------------------------------------------------------------------------

def section(q: Piece, level: str):
    """(y (n, k) outwards from the running edge, z (n, k), band (n, k), sharp (k,)) of a piece: its rail's outline, cut and
    bent as the piece says at each place."""
    rail = P.RT.RAILS[q.rail]
    if q.kind == "lip":                                    # a flat bar on edge
        y = np.array([0.5, 1.0, 1.0, 0.0, 0.0]) * LIP
        z = np.array([0.0, 0.0, -0.07, -0.07, 0.0])
        return np.broadcast_to(y, (q.n, 5)).copy(), np.broadcast_to(z, (q.n, 5)).copy(), np.full((q.n, 5), P.LIP)
    o = P.outline(q.rail if rail.groove <= 0 else "49E1", level)
    h = 0.5 * rail.head
    x, z = o.p[:, 0], o.p[:, 1]
    if rail.groove > 0:                                    # a grooved rail's running half: a plain rail of its head's width
        x, z = x * rail.head / P.RT.RAILS["49E1"].head, z * rail.height / P.RT.RAILS["49E1"].height
    H = rail.height
    n = q.n
    t = q.tongue[:, None]
    # a blade: a thick web, its foot higher
    web = (np.abs(x) < 0.5 * rail.web + 0.004) & (z < -0.25 * H) & (z > -0.88 * H)
    X = np.broadcast_to(x, (n, len(x))) * (1.0 + 0.9 * t * web)
    Z = z + RAISE * t * np.clip((-z - 0.4 * H) / (0.35 * H), 0.0, 1.0)
    up = np.where(q.drop < 0, -q.drop, 0.0)[:, None]
    Z = Z + up * np.clip(1.0 + z / (0.45 * H), 0.0, 1.0)
    Z = Z - np.where(q.drop > 0, q.drop, 0.0)[:, None] * np.clip(1.0 + z / (0.45 * H), 0.0, 1.0)
    c, s = np.cos(q.lean)[:, None], np.sin(q.lean)[:, None]
    X, Z = X * c - Z * s, X * s + Z * c
    Y = X + h
    # what the cut takes away; below the head a web's thickness is left, or its two sides would be one face
    low = z < -0.040
    lo = np.where(low & (x > 0), np.maximum(q.lo[:, None] + LEFT, -9.0), q.lo[:, None])
    hi = np.where(low & (x < 0), q.hi[:, None] - LEFT, q.hi[:, None])
    Yc = np.clip(Y, lo, hi)
    band = np.broadcast_to(o.band, Y.shape)
    on = np.abs(band) <= 1.0
    b = np.where(on, (Yc - h) / h, band)
    w = q.shine[:, None]
    b = np.where(on, np.where(w > 0.5, b, np.copysign(P.OFF, b + 1e-9)), b)
    return Yc, Z, -b


def sweep(q: Piece, level: str = "close", sharp: float = math.radians(35)) -> dict:
    """The piece as a mesh: ``co`` (world), ``quads``, ``tris`` (its closed ends), ``place`` (n, 3) for the look, ``go``."""
    Y, Z, band = section(q, level)
    n, k = Y.shape
    left = float(np.einsum("ij,ij->i", np.cross(np.gradient(q.p, axis=0), q.out), q.up).sum()) > 0       # outwards = left?
    ahead = np.cross(q.out, q.up) if left else np.cross(q.up, q.out)
    along = np.zeros((n, 1))
    along[0], along[-1] = q.shear
    V = q.p[:, None] + q.out[:, None] * Y[..., None] + q.up[:, None] * Z[..., None] + ahead[:, None] * (Y * along)[..., None]
    # hard edges: a corner of the section gets two points
    d = np.stack([np.roll(Y, -1, 1) - Y, np.roll(Z, -1, 1) - Z], -1)
    long = np.hypot(d[..., 0], d[..., 1])
    real = long > 2e-5
    after = np.arctan2(d[..., 1], d[..., 0])
    nxt, prv = after.copy(), np.roll(after, 1, 1)
    have_n, have_p = real.copy(), np.roll(real, 1, 1)
    for j in range(1, 14):                                 # past what the cut has pressed flat
        a, r = np.roll(after, -j, 1), np.roll(real, -j, 1)
        nxt = np.where(have_n, nxt, a)
        have_n |= r
        a, r = np.roll(after, 1 + j, 1), np.roll(real, 1 + j, 1)
        prv = np.where(have_p, prv, a)
        have_p |= r
    turn = np.abs((nxt - prv + math.pi) % (2 * math.pi) - math.pi) > sharp
    idx = np.arange(n * k).reshape(n, k)
    dup = np.flatnonzero(turn.ravel())
    second = idx.copy()                                    # what the face that ends here uses
    second.ravel()[dup] = n * k + np.arange(len(dup))
    src = np.concatenate([np.arange(n * k), dup])
    i, j = np.meshgrid(np.arange(n - 1), np.arange(k), indexing="ij")
    j2 = (j + 1) % k
    keep = (long[:-1] > 1e-5) | (long[1:] > 1e-5)
    f = np.stack([idx[i, j], second[i, j2], second[i + 1, j2], idx[i + 1, j]], -1)[keep]
    if not left:
        f = f[:, ::-1]
    co = V.reshape(-1, 3)[src]
    place = np.stack([band, np.broadcast_to(q.m[:, None], band.shape), np.zeros_like(band)], -1).reshape(-1, 3)[src]
    go = np.broadcast_to(q.go[:, None], (n, k, 3)).reshape(-1, 3)[src]
    tris = []
    for end, on in ((0, q.caps[0]), (n - 1, q.caps[1])):
        if not on:
            continue
        row = np.flatnonzero(long[end] > 1e-5)
        if len(row) < 3:
            continue
        # a fan from the web's middle: every outline here is seen whole from there or nearly so
        c = len(co)
        ring = V[end]
        co = np.vstack([co, ring, ring.mean(0)])
        place = np.vstack([place, np.broadcast_to([P.OFF, q.m[end], 0.0], (k + 1, 3))])
        go = np.vstack([go, np.broadcast_to(q.go[end], (k + 1, 3))])
        t = np.stack([c + row, c + (row + 1) % k, np.full(len(row), c + k)], 1)
        if (end == 0) == left:
            t = t[:, ::-1]
        tris.append(t)
    return dict(co=co, quads=f, tris=np.concatenate(tris) if tris else np.zeros((0, 3), int), place=place, go=go)


def head_plan(q: Piece, at: float = 0.0):
    """(inner edge, outer edge) of the piece's head in plan, (n, 2) each, with its drive at ``at`` (for tests)."""
    head = LIP if q.kind == "lip" else P.RT.RAILS[q.rail].head
    p = q.p + q.go * at
    return p[:, :2] + q.out[:, :2] * np.maximum(q.lo, 0.0)[:, None], p[:, :2] + q.out[:, :2] * np.clip(q.hi, 0, head)[:, None]
