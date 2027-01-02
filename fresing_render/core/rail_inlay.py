"""Turnouts and crossings laid into the tracks (task 0904d; note ``tasks/0904/POINTS-API.md``). No Blender.

``Inlay(worked, look_of, chosen)`` works out, before ``rail_track`` draws the plain track, what lies where turnouts are: the rails
(``rail_strands``), long sleepers with a plate under every rail, the ballast between them, rods, machines, lanterns, heaters, paving with
its grooves, buffer stops, turntables. ``put(cells)`` hands them out; ``moving`` = what moves, one entry per drive.

- **Sleepers:** two that would lie through each other (a crossover's middle, a turnout beside another track) become one long one, as
  they do outside.
- **Ballast:** one height map per group of turnouts that touch: level between the sleepers, falling off round them all. Squares of real
  stones lie on it (``rail_ballast.patch``), each tipped as the ground under it; the bed's own surface follows the same map.
- Everything the user may choose per turnout is a ``Chosen``.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import numpy as np

from . import rail_ballast as B
from . import rail_bed as RB
from . import rail_net as N
from . import rail_points_shapes as X
from . import rail_profiles as P
from . import rail_region_shapes as XR
from . import rail_regions as RG
from . import rail_shapes as S
from . import rail_strands as ST
from . import rail_types as RT

VERSION = 2
PATCH, SEAT, THING, BARE = range(4, 8)            # kinds of points, after ``rail_track``'s own
GRID = 0.12                 # m of the height map
STEP = 0.335                # m from square to square of stones (each is ``rail_ballast.PATCH``)
APART = 3.9                 # m: sleepers of two tracks nearer than this lie in one bed
RODS = (0.07, 0.34, 0.62)   # where along a blade its cross rods are
CAST_OUT = 0.075            # m a cast frog's block reaches beyond its wings' running edges
ROD = 0.018                 # m thick
ACROSS = 0.95               # what the looks take for "metres from the middle" on a long sleeper: dusty, no oil
DRIVES = ("machine", "hand", "none")


@dataclass(frozen=True)
class Chosen:
    """What stands at a turnout, or at a track's end – the choices a project keeps. ``drive``: what moves the blades ("machine", "hand" =
    a lever with its weight, "none" = nothing to see); ``lantern``; ``heater`` = strips on the rails and a cabinet; ``stop``: which
    buffer stop; ``side``: 1 / -1 the side its machine stands on, 0 = where there is room."""
    drive: str = "machine"
    lantern: bool = False
    heater: bool = False
    stop: str = "rails"
    side: int = 0

    def __post_init__(self):
        if self.drive not in DRIVES or self.stop not in X.STOPS or self.side not in (-1, 0, 1):
            raise ValueError(f"No such choice: {self.drive}, {self.stop}, {self.side}")


def usual(w: N.Worked, i: str) -> Chosen:
    """What stands there when nobody says anything: from the track's kind and use."""
    n = w.nodes[i]
    t = w.tracks[n.track] if n.track else w.tracks[n.ports[0][0]] if n.ports else None
    if t is None:
        return Chosen()
    use, old, street = t.use.id, t.type.age == "old", t.type.bed == "street"
    hand = use in ("industry", "mountain", "rack") or (use in ("yard", "port") and old) or RT.RAILS[t.rail.id].mass < 25
    fast = use in ("main", "high_speed", "side", "metro")
    from . import rail_country
    country = t.track.style or w.net.country
    r = RG.of(country)
    return Chosen("hand" if hand and not street else "machine", hand and old and not street and r.lamp, fast and t.type.bed == "ballast" and r.heater != "none",
                  "block" if street or use == "industry" else "timber" if use == "yard" and old else rail_country.of(country).buffer if use in ("main", "metro", "high_speed") else
                  "rails", 0)


def chosen_dict(c: Chosen) -> dict:
    return asdict(c)


def _unit(h):
    return np.stack([np.cos(h), np.sin(h)], -1)


@dataclass
class _Sleepers:
    """Long sleepers of a group: middle, direction, half length each, whether concrete, which rail; ``z``: middle's (rails' tops)."""
    xy: np.ndarray
    h: np.ndarray
    half: np.ndarray
    cast: np.ndarray


class Inlay:
    def __init__(self, w: N.Worked, look_of, chosen=None, level: str = "close"):
        self.w, self.look_of, self.level = w, look_of, level
        self.region = RG.of(w.net.country)                 # task 0904h: what turnouts look like there
        self.chosen = chosen or (lambda i: usual(w, i))
        self.rails = ST.strands(w, step=0.5 if level == "close" else 0.8)
        self.taken = self.rails.taken
        from . import rail_works as RW
        self.works = [s for s in RW.sites(w) if s.opens or s.kind.id == "wall"]
        self.zones: dict = {}                      # track -> [(from, to)]: its bed (or paving) is the group's
        self.ties = {i: w.own_sleepers(i) for i in w.tracks if "/" not in i}
        self.bare: dict = {}                       # track -> its sleepers that lie in a group's bed
        self.moving: dict = {}                     # (turnout, drive) -> dict (see ``_move``)
        self.groups, self.things, self.flats = [], [], []
        self.lines = {i: t for i, t in w.tracks.items() if "/" not in i}
        self.marks: dict = {}
        self.boxes = {i: self._box(t) for i, t in self.lines.items()}
        for ids in self._grouped():
            self._group(ids)
        for i, n in w.nodes.items():
            if n.shape in ("table", "traverser"):
                self._table(i, n)
            elif n.shape == "buffer":
                self._stop(i, n)
            elif n.shape == "derailer":
                self._derailer(i, n)

    # ---- helpers -----------------------------------------------------------------------------------------------------
    def _box(self, t):
        m = np.linspace(0.0, t.length, max(2, int(t.length / 5.0) + 2))
        p = t.line.at(m)[0]
        self.marks[t.id] = m, p
        return p.min(0) - 3.0, p.max(0) + 3.0

    def _piece(self, tid: str, lo, hi) -> tuple:
        """(the stretch of a track that runs through a box, the metre where it begins), or (None, 0): places near a turnout are looked up on
        the few metres there, not on a line of kilometres."""
        t = self.lines[tid]
        m, p = self.marks[tid]
        k = np.flatnonzero(((p > lo - 9.0) & (p < hi + 9.0)).all(1))
        if not len(k):
            return None, 0.0
        a, b = max(float(m[k[0]]) - 9.0, 0.0), min(float(m[k[-1]]) + 9.0, t.length)
        return (t.line, 0.0) if t.closed or b - a > 0.7 * t.length else (t.line.part(a, b), a)

    def _near(self, lo, hi) -> list:
        """The tracks that run through a box."""
        return [i for i, (a, b) in self.boxes.items() if (a < hi).all() and (b > lo).all()]

    def _grouped(self) -> list:
        """Turnouts whose sleepers or paving touch, together."""
        ids, box = [], []
        for i in self.rails.ways:
            g = self.w.gear(i)
            q = [np.array([(s.x, s.y) for s in g.sleepers]).reshape(-1, 2)]
            for hid, m0, d, long in self.rails.ways[i].values():
                h = self.rails.hosts[hid]
                street = h.laid.type.bed == "street"
                at = np.linspace(m0, m0 + d * long, 9)
                if street or not g.sleepers:
                    q.append(h.line.at(at)[0])
            q = np.concatenate(q)
            ids.append(i)
            box.append((q.min(0) - 2.2, q.max(0) + 2.2, q))
        up = list(range(len(ids)))

        def root(k):
            while up[k] != k:
                k = up[k]
            return k
        for a in range(len(ids)):
            for b in range(a):
                if (box[a][0] < box[b][1]).all() and (box[b][0] < box[a][1]).all() and root(a) != root(b):
                    pa, pb = box[a][2], box[b][2]
                    d = np.min(np.linalg.norm(pa[:, None] - pb[None], axis=2))
                    if d < 5.0:
                        up[root(a)] = root(b)
        out: dict = {}
        for k, i in enumerate(ids):
            out.setdefault(root(k), []).append(i)
        return list(out.values())

    def _hosts(self, ids) -> list:
        return list({hid for i in ids for hid, *_ in self.rails.ways[i].values() if "/" not in hid})

    def _frame(self, h: ST.Host, m):
        mid, a, left, up = h.frame(m)
        return mid, np.stack([a, left, up], -1)

    # ---- a group of turnouts -----------------------------------------------------------------------------------------
    def _group(self, ids) -> None:
        w = self.w
        first = w.tracks[w.nodes[ids[0]].track]
        g = dict(ids=ids, track=first, hosts=[self.rails.hosts[h] for h in self._hosts(ids)])
        if first.type.bed == "street":
            g["street"] = True
            for hid, spans in self.rails.taken.items():
                h = self.rails.hosts[hid]
                if any(h is k for k in g["hosts"]) and h.own:
                    self.zones[hid] = list(spans)
            self.groups.append(g)
            for i in ids:
                self._drives(i, g, None)
            return
        c = B.section(first.type)
        if c is None:                                      # on a slab: the blocks and the slab go on under it
            self.groups.append(g)
            for i in ids:
                self._drives(i, g, None)
            return
        s = self._long(ids)
        self._bare(g, s, ids)
        g["sleepers"] = s
        g["pits"] = []
        for i in ids:
            self._drives(i, g, s)
        self._seats(g, s, ids)
        self._ground(g, s)
        self.groups.append(g)

    def _long(self, ids) -> _Sleepers:
        """The long sleepers of the group's turnouts, those that would lie through each other joined, and carried on under a
        neighbouring track they reach into."""
        q, cast = [], []
        for i in ids:
            g = self.w.gear(i)
            own = [(s.x, s.y, s.h, 0.5 * s.long) for s in g.sleepers] or self._square(i)
            q += own
            cast += [RG.cast(self.region, self.w.tracks[self.w.nodes[i].track].type, g.lie)] * len(own)
        q = np.array(q, float).reshape(-1, 4)
        cast = np.array(cast, bool)
        if not len(q):
            return _Sleepers(q[:, :2], q[:, 2], q[:, 3], cast)
        xy, h, half = q[:, :2].copy(), q[:, 2].copy(), q[:, 3].copy()
        # a track beside, whose sleepers these reach into: on to its far side
        lo, hi = xy.min(0) - 6.0, xy.max(0) + 6.0
        for tid in self._near(lo, hi):
            t = self.lines[tid]
            if t.sleeper.long <= 0 or t.type.bed != "ballast":
                continue
            m, o, past = t.line.locate(xy[:, 0], xy[:, 1])
            d = _unit(h)
            p, tan, _k = t.line.at(m)
            cr = np.abs(d[:, 0] * tan[:, 0] + d[:, 1] * tan[:, 1])
            over = ((p - xy) * d).sum(1)                   # where its middle line lies along the sleeper
            e = 0.5 * t.sleeper.long
            touch = (np.asarray(past) < 0.01) & (np.abs(over) > half - e + 0.05) & (np.abs(over) < half + e - 0.10) & (cr < 0.3)
            for k in np.flatnonzero(touch):
                a, b = -half[k], half[k]
                a, b = (min(a, over[k] - e), b) if over[k] < 0 else (a, max(b, over[k] + e))
                xy[k] += d[k] * 0.5 * (a + b)
                half[k] = 0.5 * (b - a)
        # two through each other: one
        main = _unit(np.array([h[0] - 0.5 * math.pi]))[0]
        order = np.argsort(xy @ main)
        alive = np.ones(len(xy), bool)
        s = xy @ main
        for n, i in enumerate(order):
            if not alive[i]:
                continue
            for j in order[n + 1:]:
                if s[j] - s[i] > 1.4:
                    break
                if not alive[j] or abs(math.sin(h[i] - h[j])) > 0.25:
                    continue
                d = _unit(np.array([h[i]]))[0]
                r = xy[j] - xy[i]
                along = float(r @ d)
                turn = math.sin(h[j] - h[i])
                lo_, hi_ = max(-half[i], along - half[j]), min(half[i], along + half[j])
                if hi_ < lo_ - 0.15:
                    continue
                c = 0.5 * (lo_ + hi_)
                gap = float(-r[0] * d[1] + r[1] * d[0]) + turn * (c - along)
                if abs(gap) < 0.33:
                    a, b = min(-half[i], along - half[j]), max(half[i], along + half[j])
                    nrm = np.array([-d[1], d[0]])
                    xy[i] = xy[i] + d * 0.5 * (a + b) + nrm * 0.5 * gap * (half[j] / (half[i] + half[j]))
                    half[i] = 0.5 * (b - a)
                    alive[j] = False
        return _Sleepers(xy[alive], h[alive], half[alive], cast[alive])

    def _square(self, i: str) -> list:
        """Sleepers for a steep crossing, which has none in the table: square to the first track, long enough for both as long as the second is near."""
        n, ways = self.w.nodes[i], list(self.rails.ways[i].values())
        frogs = self.w.gear(i).frogs
        if n.shape != "diamond" or not frogs:
            return []
        a, b = (self.rails.hosts[v[0]] for v in (ways[0], next(v for v in ways if v[0] != ways[0][0])))
        e = 0.5 * a.laid.sleeper.long
        at = [float(a.line.locate(np.array([f.x]), np.array([f.y]))[0][0]) for f in frogs]
        k = max(2, int(round((max(at) - min(at) + 3.4) / 0.60)))
        ms = 0.5 * (max(at) + min(at)) + 0.60 * (np.arange(k) - 0.5 * (k - 1))
        out = []
        for m in ms:
            p, tan, _k = (np.asarray(v).reshape(-1)[:2] for v in a.line.at(np.array([m])))
            h = math.atan2(tan[0], -tan[1])
            d = np.array([math.cos(h), math.sin(h)])
            lo, hi = -e, e
            _m, o, _p = b.line.locate(np.array([p[0]]), np.array([p[1]]))
            _q, tb, _k = b.line.at(np.asarray(_m))
            cr = abs(float(np.asarray(tb)[0] @ tan))
            if cr > 0.5:                                   # (steeper: the second track runs nearly along them)
                g = float(np.asarray(o)[0]) / cr           # where its middle line crosses this sleeper's
                u = np.asarray(tb)[0]
                g = g if u[1] * d[0] - u[0] * d[1] > 0 else -g
                w = 1.25 / cr
                if abs(g) < 3.4:
                    lo, hi = min(lo, g - w), max(hi, g + w)
            c = p + d * 0.5 * (lo + hi)
            out.append((float(c[0]), float(c[1]), h, 0.5 * (hi - lo)))
        return out

    def _bare(self, g, s: _Sleepers, ids) -> None:
        """Which plain sleepers go, which lie in the group's bed; and as far as that reaches along each track."""
        d = _unit(s.h)
        if len(s.xy):
            lo, hi = s.xy.min(0) - 5.0, s.xy.max(0) + 5.0
        else:
            q = np.concatenate([np.array([(f.x, f.y) for f in self.w.gear(i).frogs]).reshape(-1, 2) for i in ids])
            lo, hi = (q.min(0) - 9.0, q.max(0) + 9.0) if len(q) else (np.zeros(2), np.zeros(2))
        own = {h.id for h in g["hosts"]}
        steep = not len(s.xy)
        for tid in self._near(lo, hi):
            t = self.lines[tid]
            m = self.ties.get(tid, np.zeros(0))
            if t.type.bed != "ballast" or not t.sleeper.long:
                continue
            p, tan, _k = t.line.at(m) if len(m) else (np.zeros((0, 2)), np.zeros((0, 2)), None)
            near = ((p > lo - 30.0) & (p < hi + 30.0)).all(1)
            idx = np.flatnonzero(near)
            gone = np.zeros(len(m), bool)
            e = 0.5 * t.sleeper.long
            on_m = np.zeros(0)
            if len(s.xy):
                r = p[idx][:, None] - s.xy[None]            # plain sleeper against long one
                along = (r * d[None]).sum(2)
                gap = np.abs(-r[..., 0] * d[None, :, 1] + r[..., 1] * d[None, :, 0])
                hit = (gap < 0.34) & (np.abs(along) < s.half[None] + e - 0.05)
                q = _unit(np.arctan2(tan[idx, 0], -tan[idx, 1]))   # … or by one that lies askew: its ends and its middle
                for u in (-0.92, -0.5, 0.5, 0.92):
                    r2 = r + (q * u * e)[:, None]
                    hit |= (np.abs(-r2[..., 0] * d[None, :, 1] + r2[..., 1] * d[None, :, 0]) < 0.30) & (np.abs((r2 * d[None]).sum(2)) < s.half[None] + 0.06)
                gone[idx] = hit.any(1)
                sm, so, past = t.line.locate(s.xy[:, 0], s.xy[:, 1])
                q, tq, _k = t.line.at(sm)
                over = ((q - s.xy) * d).sum(1)
                on = (np.abs(over) < s.half) & (np.asarray(past) < 0.3) & (np.abs((d * tq).sum(1)) < 0.4)
                on_m = np.asarray(sm)[on]
            bare = np.zeros(len(m), bool)
            if tid in own or steep:
                for h in g["hosts"]:
                    if h.id == tid:
                        continue
                    _q, o, past = h.line.locate(p[idx, 0], p[idx, 1])
                    close = (np.abs(o) < APART) & (np.asarray(past) < 1.0)
                    if len(s.xy):                          # only where the two part, not along a track that stays beside
                        close &= np.array([np.min(np.abs(x - on_m)) < 26.0 if len(on_m) else False for x in m[idx]], bool)
                    bare[idx] |= close
                    if steep and tid != g["track"].id and h.id == g["track"].id:      # a square crossing: the second track's sleepers give way
                        gone[idx] |= (np.abs(o) < 0.5 * h.laid.sleeper.long + 0.16) & (np.asarray(past) < 0.01)
            bare &= ~gone
            self.ties[tid] = m[~gone & ~bare]             # (the bare ones are laid by themselves: never both)
            if bare.any():
                self.bare.setdefault(tid, []).append(m[bare])
            if bare.any() or len(on_m) or gone.any():
                half = 0.5 * t.type.spacing
                at = np.sort(np.concatenate([on_m, m[bare], m[gone]]))
                if t.closed:
                    at = np.sort(at)
                cut = np.flatnonzero(np.diff(at) > 2.4 * t.type.spacing) + 1
                z = self.zones.setdefault(tid, [])
                z += [(max(float(v[0]) - half, 0.0) if not t.closed else float(v[0]) - half, float(v[-1]) + half) for v in np.split(at, cut)]
                self.zones[tid] = ST._join(z)
        g["box"] = lo, hi

    # ---- plates ------------------------------------------------------------------------------------------------------
    def _seats(self, g, s: _Sleepers, ids) -> None:
        """Under every rail on a long sleeper: plates, clamps on its free sides, chairs behind check rails."""
        rail = g["track"].rail
        d = _unit(s.h)                                     # along the sleeper
        ah = np.stack([d[:, 1], -d[:, 0]], 1)              # across it: about the way the track runs
        found = [[] for _ in range(len(s.xy))]
        hosts = {h.id for h in g["hosts"]} | {hid for i in ids for hid, *_ in self.rails.ways[i].values()}
        for q in self.rails.all():
            if q.node and q.node not in ids or not q.node and q.host and q.host[0] not in hosts or q.kind == "lip":
                continue
            half = 0.5 * P_head(q.rail)
            c = q.p + q.out * half
            lo, hi = c[:, :2].min(0) - 0.5, c[:, :2].max(0) + 0.5
            r = s.xy
            may = np.flatnonzero(((r + np.abs(d) * s.half[:, None] > lo) & (r - np.abs(d) * s.half[:, None] < hi)).all(1))
            if not len(may):
                continue
            u = ((c[:, None, :2] - s.xy[None, may]) * ah[None, may]).sum(2)
            v = ((c[:, None, :2] - s.xy[None, may]) * d[None, may]).sum(2)
            for k, i in enumerate(may):
                x = np.flatnonzero((u[:-1, k] <= 0) != (u[1:, k] <= 0))
                for j in x:
                    f = float(u[j, k] / (u[j, k] - u[j + 1, k]))
                    y = float(v[j, k] + f * (v[j + 1, k] - v[j, k]))
                    if abs(y) > s.half[i] - 0.02:
                        continue
                    pl = lambda a: a[j] + f * (a[j + 1] - a[j])        # noqa: E731, B023
                    go = float(pl(q.go)[:2] @ d[i])
                    out_ = float(np.sign(pl(q.out)[:2] @ d[i])) or 1.0
                    found[i].append((y, q.kind, pl(c), pl(q.up), c[j + 1] - c[j], out_, go))
        seats = []                                         # (place, frame, scale, variant)

        def add(at, ahead, up, var, sc=1.0):
            left = np.cross(up, ahead)
            left /= np.linalg.norm(left)
            seats.append((at, np.stack([np.cross(left, up), left, up], -1), sc, var))
        for i, row in enumerate(found):
            row.sort(key=lambda a: a[0])
            dz = np.array([d[i, 0], d[i, 1], 0.0])
            sq = np.array([ah[i, 0], ah[i, 1], 0.0])
            k = 0
            while k < len(row):
                j = k
                while j + 1 < len(row) and row[j + 1][0] - row[j][0] < 0.36:
                    j += 1
                grp = row[k:j + 1]
                wide = [0.0, 0.0]
                for e, (one, sg) in enumerate(((grp[0], -1.0), (grp[-1], 1.0))):
                    y, kind, at, up, way, out_, go = one
                    way = way / np.linalg.norm(way)
                    if kind == "check":                    # its block stands away from the rail it guards
                        if out_ * sg > 0:
                            lead = way if np.cross(up, way) @ dz * sg > 0 else -way
                            add(at - 0.5 * P_head(rail.id) * dz * sg, lead, up, 2)
                            wide[e] = 0.22
                    elif kind in ("blade", "nose"):                  # bare plate for it to slide on
                        wide[e] = 0.10 + max(go * sg, 0.0)
                    else:
                        lead = way if np.cross(up, way) @ dz * sg > 0 else -way
                        add(at, lead, up, 0)
                if j > k or wide[0] or wide[1]:
                    a, b = grp[0][0] - wide[0], grp[-1][0] + wide[1]
                    at = 0.5 * (grp[0][2] + grp[-1][2])
                    at = at + dz * (0.5 * (a + b) - 0.5 * (grp[0][0] + grp[-1][0]))
                    add(at - grp[0][3] * 0.0007, sq, grp[0][3], 1, (1.0, max(b - a, 0.1) / X.PLATE_LONG, 1.0))
                k = j + 1
        g["seats"] = seats

    # ---- the bed -----------------------------------------------------------------------------------------------------
    def _ground(self, g, s: _Sleepers) -> None:
        """The height map of the group's ballast; squares of stones on it, and its own surface."""
        t = g["track"]
        look = self.look_of(t)
        spots = [(s.xy, s.h, s.half, np.full(len(s.xy), 0.5 * t.type.spacing + 0.05))]
        for tid, ms in self.bare.items():
            tt = self.lines[tid]
            m = np.concatenate(ms)
            p, tan, _k = tt.line.at(m)
            on = ((p > g["box"][0] - 30.0) & (p < g["box"][1] + 30.0)).all(1)
            if on.any():
                spots.append((p[on], np.arctan2(tan[on, 0], -tan[on, 1]), np.full(on.sum(), 0.5 * tt.sleeper.long),
                              np.full(on.sum(), 0.5 * tt.type.spacing + 0.05)))
        xy, h, half, wide = (np.concatenate(v) for v in zip(*spots))
        if not len(xy):
            return
        c = B.section(t.type)
        pad = c.foot - c.end + 0.6
        turn = float(h[len(h) // 2]) - 0.5 * math.pi
        ax = np.array([math.cos(turn), math.sin(turn)])
        ay = np.array([-ax[1], ax[0]])
        mid = xy.mean(0)
        u, v = (xy - mid) @ ax, (xy - mid) @ ay
        du, dv = _unit(h) @ ax, _unit(h) @ ay
        ru, rv = np.abs(du) * half + np.abs(dv) * wide, np.abs(dv) * half + np.abs(du) * wide
        u0, v0 = float((u - ru).min()) - pad, float((v - rv).min()) - pad
        nu, nv = int((float((u + ru).max()) + pad - u0) / GRID) + 2, int((float((v + rv).max()) + pad - v0) / GRID) + 2
        on = np.zeros((nu, nv), bool)
        for k in range(len(xy)):                           # each sleeper's own share of the bed
            i0, i1 = max(int((u[k] - ru[k] - u0) / GRID), 0), int((u[k] + ru[k] - u0) / GRID) + 2
            j0, j1 = max(int((v[k] - rv[k] - v0) / GRID), 0), int((v[k] + rv[k] - v0) / GRID) + 2
            U, V = np.meshgrid(u0 + GRID * np.arange(i0, min(i1, nu)) - u[k], v0 + GRID * np.arange(j0, min(j1, nv)) - v[k], indexing="ij")
            along, off = U * du[k] + V * dv[k], U * dv[k] - V * du[k]
            on[i0:i1, j0:j1] |= (np.abs(along) <= half[k] + 0.5 * GRID) & (np.abs(off) <= wide[k])
        P0 = mid + ax * u0 + ay * v0
        I, J = np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij")
        G = P0 + ax * (I * GRID)[..., None] + ay * (J * GRID)[..., None]
        # only near a sleeper anything can lie: the rest of the square (a yard's is mostly empty) is not looked at
        r = int(math.ceil(pad / GRID)) + 2
        some = on.copy()
        for axis in (0, 1):
            q = np.cumsum(np.pad(some.astype(np.int32), [(r + 1, r) if k == axis else (0, 0) for k in (0, 1)]), axis)
            some = np.take(q, np.arange(2 * r + 1, q.shape[axis]), axis) - np.take(q, np.arange(0, q.shape[axis] - 2 * r - 1), axis) > 0
        X, Y = G[some].T
        # looked up at every fourth place and straight between: a bend of 150 m strays from that by 0.2 mm
        ci, cj = (np.arange(0, n + 7, 4) for n in (nu, nv))
        need = np.zeros((len(ci), len(cj)), bool)
        I4, J4 = np.nonzero(some)
        fi, fj = I4 // 4, J4 // 4
        for a, b in ((0, 0), (1, 0), (0, 1), (1, 1)):
            need[fi + a, fj + b] = True
        CX, CY = (P0 + ax * (ci[np.nonzero(need)[0]] * GRID)[:, None] + ay * (cj[np.nonzero(need)[1]] * GRID)[:, None]).T
        wu, wv = 0.25 * (I4 % 4), 0.25 * (J4 % 4)

        def locate(ln, m0):
            full = [np.full((nu, nv), v) for v in (0.0, 99.0, 99.0)]
            for f, v in zip(full, ln.locate(X, Y) if ln.closed else ln.locate(CX, CY)):
                if not ln.closed:
                    c = np.zeros(need.shape)
                    c[need] = v
                    v = (c[fi, fj] * (1 - wu) + c[fi + 1, fj] * wu) * (1 - wv) + (c[fi, fj + 1] * (1 - wu) + c[fi + 1, fj + 1] * wu) * wv
                f[some] = v
            full[0] += m0
            return full
        glo, ghi = np.array([X.min(), Y.min()]), np.array([X.max(), Y.max()])
        found = {}
        for tid in self._near(glo, ghi):
            tt = self.lines[tid]
            ln, m0 = self._piece(tid, glo, ghi)
            if ln is None:
                continue
            m, o, past = locate(ln, m0)
            inside = np.zeros((nu, nv), bool)
            for a, b in self.zones.get(tid, []):
                inside |= (m >= a) & (m <= b)
            found[tid] = tt, o, past, inside, m
            if any(h.id == tid for h in g["hosts"]):       # as far as a track's own bed is left out it is all here
                on |= inside & (past < 0.02) & (np.abs(o) <= 0.5 * tt.sleeper.long)
        # how far from there (m), up to the slope's foot
        r = int(math.ceil(pad / GRID))
        far = np.where(on, 0.0, 1e6)
        for axis in (0, 1):
            best = far.copy()
            for k in range(1, r + 1):
                add_ = (k * GRID) ** 2
                sh = np.full_like(far, 1e6)
                sl = [slice(None)] * 2
                sr = [slice(None)] * 2
                sl[axis], sr[axis] = slice(k, None), slice(None, -k)
                sh[tuple(sl)] = far[tuple(sr)]
                best = np.minimum(best, sh + add_)
                sh = np.full_like(far, 1e6)
                sh[tuple(sr)] = far[tuple(sl)]
                best = np.minimum(best, sh + add_)
            far = best
        far = np.sqrt(far)
        Z = B.height(t.type, look.age, c.end + far)
        Z = np.where(far <= 0, c.top - B.look_of(t.type, look.age).low, Z)
        if t.type.fastening not in ("plate", "spike"):     # its sleepers lie lower than those on clips; from one to the other the stones slope
            down = np.ones((nu, nv))
            for tid, (tt, o, past, inside, m) in found.items():
                for a, b in self.zones.get(tid, []) if any(h.id == tid for h in g["hosts"]) else ():
                    here = inside & (m >= a) & (m <= b) & (np.abs(o) < 2.6) & (past < 0.02)
                    ends = np.minimum(m - a if a > 0.01 else 99.0, b - m if b < tt.length - 0.01 else 99.0)
                    down = np.where(here, np.minimum(down, np.clip(ends / 1.5, 0.0, 1.0)), down)
            Z = Z - B.LOW * down
        live = far < c.foot - c.end + 0.45
        # plain track goes on: there its own bays lie
        for tid, (tt, o, past, inside, _m) in found.items():
            k = B.section(tt.type)
            here = (past < 0.02) & ~inside & ~on
            if k is not None:
                live &= ~(here & (np.abs(o) < (k.foot if tid in {h.id for h in g["hosts"]} else k.end + 0.1)))
            else:
                live &= ~(here & (np.abs(o) < 1.75))
        # the plane it is measured from: the nearest track of the group
        base, near = np.zeros((nu, nv)), np.full((nu, nv), 1e9)
        for hst in g["hosts"]:
            if hst.id in found:
                _t, o, past, _i, m = found[hst.id]
            elif hst.id in self.lines:
                continue
            else:
                m, o, past = locate(hst.line, 0.0)
            # its height along it, from a place every half metre
            mm = m[some]
            at = np.arange(float(mm.min()), float(mm.max()) + 0.5, 0.5)
            q, _a, left, _u = hst.frame(at)
            z = np.interp(m, at, q[:, 2]) + np.interp(m, at, left[:, 2]) * np.clip(o, -3.0, 3.0)
            o = np.hypot(np.abs(o), past)
            wt = np.exp(-(o / 0.9) ** 2) + 1e-9            # (soft from one to the next)
            base, near = base + wt * z, (near if near.min() < 1e9 else np.zeros((nu, nv))) + wt
        H = base / near + Z
        for at, way, n0, n1 in g["pits"]:                  # room for the rods: a hollow between two sleepers
            r = G - at
            a, b = np.abs(r @ np.array([way[1], -way[0]])), r @ way
            deep = np.clip((0.26 - a) / 0.09, 0.0, 1.0) * np.clip((b - n0 + 0.1) / 0.1, 0, 1) * np.clip((n1 + 0.1 - b) / 0.1, 0, 1)
            H = H - 0.105 * deep * (far <= 0.4)
        H = H - 0.9 * np.clip(far - (c.foot - c.end), 0.0, 0.6)             # past the slope's foot into the ground, as plain track's
        pull = np.zeros((nu, nv, 2))
        held = np.zeros((nu, nv), bool)                    # on a bridge, in a tunnel, between walls: no further than plain track's stones there
        for site in self.works:
            on_it, off, top = (np.zeros((nu, nv)) for _ in range(3))
            on_it[some], off[some], top[some], out = site.beyond(X, Y)
            pull[some] -= (on_it[some] * np.maximum(off[some] - site.foot - 0.10, 0.0))[:, None] * out
            on_it = on_it > 0.5
            live &= ~(on_it & (off > site.foot + 0.10))
            H = np.where(on_it, np.maximum(H, top - site.sec.down - 0.10), H)
            held |= on_it
        # squares of stones
        qu, qv = np.arange(0.5 * STEP, (nu - 1) * GRID, STEP), np.arange(0.5 * STEP, (nv - 1) * GRID, STEP)
        U, V = np.meshgrid(qu, qv, indexing="ij")
        U, V = U.ravel(), V.ravel()
        fi, fj = U / GRID, V / GRID
        i, j = np.minimum(fi.astype(int), nu - 2), np.minimum(fj.astype(int), nv - 2)
        # (its middle counts: whole squares only would leave a crack where plain track goes on)
        good = live[np.minimum(np.round(fi).astype(int), nu - 1), np.minimum(np.round(fj).astype(int), nv - 1)]
        U, V = U[good], V[good]

        def ground(du_, dv_):
            fi, fj = np.clip((U + du_) / GRID, 0, nu - 1.001), np.clip((V + dv_) / GRID, 0, nv - 1.001)
            i, j = fi.astype(int), fj.astype(int)
            a, b = fi - i, fj - j
            return H[i, j] * (1 - a) * (1 - b) + H[i + 1, j] * a * (1 - b) + H[i, j + 1] * (1 - a) * b + H[i + 1, j + 1] * a * b
        # each square lies as the ground from edge to edge of it: over a crest halfway tipped
        r = 0.5 * B.PATCH
        hu0, hu1, hv0, hv1 = ground(-r, 0), ground(r, 0), ground(0, -r), ground(0, r)
        z = (2 * ground(0, 0) + hu0 + hu1 + hv0 + hv1) / 6
        sx, sy = np.clip((hu1 - hu0) / (2 * r), -0.8, 0.8), np.clip((hv1 - hv0) / (2 * r), -0.8, 0.8)
        flat = P0 + ax * U[:, None] + ay * V[:, None]
        nrm = np.stack([-(ax[0] * sx + ay[0] * sy), -(ax[1] * sx + ay[1] * sy), np.ones(len(U))], 1)
        nrm /= np.linalg.norm(nrm, axis=1)[:, None]
        rng = np.random.default_rng(L_seed(g["ids"][0]))
        quarter = rng.integers(0, 4, len(U)) * 0.5 * math.pi + turn
        fwd = np.stack([np.cos(quarter), np.sin(quarter), np.zeros(len(U))], 1)
        fwd -= (fwd * nrm).sum(1)[:, None] * nrm
        fwd /= np.linalg.norm(fwd, axis=1)[:, None]
        g["patch"] = dict(at=np.concatenate([flat, z[:, None]], 1), F=np.stack([fwd, np.cross(nrm, fwd), nrm], -1),
                          scale=(1.02 / np.maximum(nrm[:, 2], 0.7))[:, None] * np.ones(3), variant=rng.integers(0, S.VARIANTS, len(U)), tone=rng.random(len(U)),
                          across=self._across(g, flat))
        # its own surface, coarser
        k = 3
        iu, iv = np.unique(np.append(np.arange(0, nu, k), nu - 1)), np.unique(np.append(np.arange(0, nv, k), nv - 1))
        co = np.concatenate([(G + pull)[np.ix_(iu, iv)], (H - 0.012)[np.ix_(iu, iv)][..., None]], -1)
        lv = live | (far <= 0) & ~held
        q = lv[np.ix_(iu, iv)]
        f = q[:-1, :-1] | q[1:, :-1] | q[1:, 1:] | q[:-1, 1:]         # (reaches a little under the plain track's own)
        x, y = np.nonzero(f)
        n = len(iv)
        F = np.stack([x * n + y, (x + 1) * n + y, (x + 1) * n + y + 1, x * n + y + 1], 1)
        used, F = np.unique(F, return_inverse=True)
        ends = held[np.ix_(iu, iv)].reshape(-1)[used]
        co = co.reshape(-1, 3)[used]
        pl = np.stack([self._across(g, co[:, :2]), np.zeros(len(co)), np.zeros(len(co))], 1)
        sink = np.full(len(co), B.FLOOR - 0.012)
        co, F, pl, sink = _run_out(co, F.reshape(-1, 4), pl, sink, ends)
        g["surface"] = dict(co=co, F=F, place=pl, sink=sink)

    def _across(self, g, xy) -> np.ndarray:
        """How far places lie from the middle of the nearest track (for dust and oil)."""
        best = np.full(len(xy), 9.0)
        for h in g["hosts"] if len(xy) else ():
            ln = self._piece(h.id, xy.min(0), xy.max(0))[0] if h.id in self.lines else h.line
            if ln is None:
                continue
            _m, o, past = ln.locate(xy[:, 0], xy[:, 1])
            best = np.minimum(best, np.hypot(np.abs(np.asarray(o)), np.asarray(past)))
        return np.maximum(best, 0.02)

    # ---- what moves the blades ----------------------------------------------------------------------------------------
    def _room(self, xy, but=()) -> float:
        """m from a place to the nearest track's middle that is not one of ``but``."""
        best = 99.0
        for tid in self._near(np.asarray(xy) - 12.0, np.asarray(xy) + 12.0):
            if tid not in but:
                _m, o, past = self.lines[tid].line.locate(np.array([xy[0]]), np.array([xy[1]]))
                best = min(best, math.hypot(float(o[0]), float(past[0])))
        return best

    def _drives(self, i: str, g, s) -> None:
        w, n, gear, c = self.w, self.w.nodes[i], self.w.gear(i), self.chosen(i)
        if not gear.blades:
            return
        rail = g["track"].rail
        base = self.rails.hosts[self.rails.ways[i][next(iter(gear.ways))][0]]
        for k in sorted({b.drive for b in gear.blades}):
            pieces = self.rails.moving.get((i, k), [])
            noses, pieces = [q for q in pieces if q.kind == "nose"], [q for q in pieces if q.kind == "blade"]
            if not pieces:
                continue
            tips = [self._tip(q) for q in pieces]
            p0 = np.mean([t[0] for t in tips], 0)
            m0 = float(base.line.locate(p0[None, 0], p0[None, 1])[0][0])
            heel = np.mean([q.p[-1 if t[1] > 0 else 0] for q, t in zip(pieces, tips)], 0)
            m1 = float(base.line.locate(heel[None, 0], heel[None, 1])[0][0])
            way = 1.0 if m1 > m0 else -1.0
            mid, F = (q[0] for q in self._frame(base, m0))
            parts = _Moving(mid)
            for q in pieces:
                a = ST.sweep(q, self.level)
                parts.sweep(a)
            # rods between two sleepers
            pairs = {}
            for q in pieces:
                pairs.setdefault(q.pair, []).append(q)
            cribs = []
            for share in RODS:
                m = m0 + way * (0.10 + share * abs(m1 - m0))
                cribs.append(self._crib(base, m, s))
            first = cribs[0]
            hand = c.side or self._side(base, first, gear, m0)
            for r, m in enumerate(cribs):
                here, FF = (q[0] for q in self._frame(base, m))
                ends = []
                for e, two in enumerate(pairs.values()):
                    got = [v for v in (self._cross(q, here, FF) for q in two) if v is not None]
                    if len(got) < 2:
                        continue
                    y = [v[0] for v in got]
                    go = np.mean([v[1] for v in got], 0)
                    parts.rod(here, FF, min(y), max(y), rail, go, 0.055 * (e - 0.5 * (len(pairs) - 1)), g.get("street", False))
                    ends.append((min(y), max(y), go))
                if not ends:
                    continue
                reach = [min(v[0] for v in ends), max(v[1] for v in ends)]
                if r == 0 and c.drive != "none" and not g.get("street"):       # on to the machine
                    y = reach[1] if hand > 0 else reach[0]
                    go = ends[0][2]
                    for dx, thick in ((0.0, 1.0), (0.075, 0.55)) if c.drive == "machine" else ((0.0, 1.0),):
                        parts.bar(here, FF, dx, y - hand * 0.04, hand * XR.bar_to(self.region, c.drive), rail, go, thick)
                    reach[0 if hand < 0 else 1] = hand * (XR.bar_to(self.region, c.drive) + 0.09)
                    if c.drive == "machine" and self.region.machine == "hollow":      # it lies there from one side to the other
                        reach = [min(reach[0], -1.35), max(reach[1], 1.35)]
                if s is not None:
                    g["pits"].append((here[:2], FF[:2, 1] / np.linalg.norm(FF[:2, 1]), reach[0] - 0.15, reach[1] + 0.15))
            self._stand(i, k, g, s, base, first, hand, way, c, rail, parts, m0, m1)
            if noses:
                self._nose(noses, g, s, base, c, rail, parts)
            self.moving[i, k] = dict(at=mid, track=pieces[0].track, **parts.arrays())

    def _nose(self, noses, g, s, base, c, rail, parts) -> None:
        """A moving frog's point, its rod and a machine of its own, on the side away from the branch."""
        for q in noses:
            parts.sweep(ST.sweep(q, self.level))
        tip, way = self._tip(noses[0])
        m = self._crib(base, float(base.line.locate(tip[None, 0], tip[None, 1])[0][0]) + way * 0.9, s)
        at, F = (q[0] for q in self._frame(base, m))
        got = [v for v in (self._cross(q, at, F) for q in noses) if v is not None]
        if len(got) < 2:
            return
        y, go = [v[0] for v in got], np.mean([v[1] for v in got], 0)
        side = -1 if np.mean(y) > 0 else 1
        if self._room(base.line.side(m, side * 1.8), (base.id,)) < 1.75:
            side = -side
        parts.rod(at, F, min(y) - 0.02, max(y) + 0.02, rail, go, 0.0, False)
        if c.drive == "none":
            return
        far = side * 1.36
        parts.bar(at, F, 0.0, min(y) if side < 0 else max(y), far, rail, go, 1.0)
        self._longer(s, base, m, side, XR.far(self.region, "machine"))
        self._put("machine", g["track"], at, F, side)
        if s is not None:
            lo, hi = min(*y, far), max(*y, far)
            g["pits"].append((at[:2], F[:2, 1] / np.linalg.norm(F[:2, 1]), lo - 0.25, hi + 0.25))

    def _tip(self, q: ST.Piece):
        """(place, which end is the tip: 1 the first, -1 the last) of a blade."""
        a = np.linalg.norm(q.go[0]) > np.linalg.norm(q.go[-1])
        return (q.p[0], 1) if a else (q.p[-1], -1)

    def _crib(self, base, m, s) -> float:
        """The metre of the middle between two long sleepers near ``m``."""
        if s is None or not len(s.xy):
            return m
        q, o, past = base.line.locate(s.xy[:, 0], s.xy[:, 1])
        q = np.sort(np.asarray(q)[(np.abs(o) < s.half) & (np.asarray(past) < 0.3)])
        if len(q) < 2:
            return m
        mid = 0.5 * (q[1:] + q[:-1])[np.diff(q) > 0.3]
        return float(mid[np.abs(mid - m).argmin()]) if len(mid) else m

    def _side(self, base, m, gear, m0) -> int:
        """Which side a machine stands on: the row's own, or the other one when there is another track."""
        side = 1
        if gear.machine:
            side = 1 if float(base.line.locate(np.array([gear.machine[0]]), np.array([gear.machine[1]]))[1][0]) > 0 else -1
        own = {v[0] for v in gear.ways.values()} | {base.id}    # (its own branch is still one with it here)
        room = [self._room(base.line.side(m, sg * 1.8), own) for sg in (side, -side)]
        return side if room[0] > 2.15 or room[0] >= room[1] else -side

    def _cross(self, q: ST.Piece, at, F):
        """(metres to the left of ``at``, how it moves there) where a blade crosses the line square to the track."""
        c = q.p + q.out * 0.5 * P_head(q.rail)
        u, v = (c - at) @ F[:, 0], (c - at) @ F[:, 1]
        x = np.flatnonzero((u[:-1] <= 0) != (u[1:] <= 0))
        if not len(x):
            return None
        j = int(x[0])
        f = float(u[j] / (u[j] - u[j + 1]))
        return float(v[j] + f * (v[j + 1] - v[j])), q.go[j] + f * (q.go[j + 1] - q.go[j])

    def _longer(self, s, base, m, side, far, reach=0.5) -> None:
        """The long sleepers beside metre ``m`` carried on to ``far`` m on one side: something stands on them."""
        if s is None or not len(s.xy):
            return
        q, o, past = base.line.locate(s.xy[:, 0], s.xy[:, 1])
        for k in np.flatnonzero((np.abs(np.asarray(q) - m) < reach) & (np.asarray(past) < 0.3) & (np.abs(o) < s.half + 0.3)):
            d = _unit(np.array([s.h[k]]))[0]
            left = base.frame(q[k])[2][0][:2]
            sg = side if d @ left > 0 else -side           # which end of it
            end = (float(o[k]) * (1.0 if d @ left > 0 else -1.0) + sg * s.half[k])
            more = far - abs(end) if end * sg > 0 else 0.0
            if more > 0:
                s.xy[k] += d * sg * 0.5 * more
                s.half[k] += 0.5 * more

    def _put(self, which, track, at, F, side=1, scale=1.0):
        F = F * np.array([-1.0, -1.0, 1.0]) if side < 0 else F
        self.things.append((which, track, np.asarray(at, float), F, scale))

    def _stand(self, i, k, g, s, base, m, side, way, c, rail, parts, m0, m1) -> None:
        """The machine or the lever, the lantern, the heater of one drive."""
        track = g["track"]
        at, F = (q[0] for q in self._frame(base, m))
        flip = np.diag([-1.0, -1.0, 1.0]) if side < 0 else np.eye(3)
        street = g.get("street", False)
        if street:
            if c.drive == "machine":
                self._put("lid", track, at, F)
            return
        if c.drive != "none":
            self._longer(s, base, m, side, XR.far(self.region, c.drive))
            self._put("machine" if c.drive == "machine" else "lever", track, at, F, side)
        if c.drive == "hand":
            self._lever(rail, at, F @ flip, parts, c.lantern)
        if c.lantern and not (c.drive == "hand" and self.region.lever == "stand"):         # (a stand carries its own)
            m2 = self._crib(base, m + way * 0.9, s) - way * 0.3
            at2, F2 = (q[0] for q in self._frame(base, m2))
            self._longer(s, base, m2, side, 2.30, 0.2)
            self._put("post", track, at2, F2, side)
            a = XR.sign(self.region, self.level)
            FF = F2 @ flip
            top = at2 + FF @ np.array([0.0, X.POST_AT, X.HIGH_LAMP])
            parts.turned(a["co"] @ FF.T + top, a, top, FF[:, 2] * 0.5 * math.pi)
        if c.heater:
            for q in [q for q in self.rails.moving[i, k] if q.kind == "blade"]:      # a flat strip on the foot of each stock rail
                h, sd = self.rails.hosts[q.stock[0]], q.stock[1]
                p = q.p[:: 1 if self._tip(q)[1] > 0 else -1]
                p = p[:max(2, int(0.72 * len(p)))]
                mm = h.off(sd, p)[1]
                mm = np.linspace(float(mm[0]), float(mm[-1]), max(2, int(abs(mm[-1] - mm[0]) / 0.8) + 2))
                e, out, up = h.edge(sd, mm)
                if self.region.heater == "blower":         # hot air: a duct along the rail's outer side, on the sleepers
                    if c.drive != "none" and sd == side and q.stock[0] == base.id:      # it begins past the machine
                        mm = np.linspace(float(m + way * 0.75), float(mm[-1]), max(2, int(abs(mm[-1] - m) / 0.8) + 2))
                        e, out, up = h.edge(sd, mm)
                    self.flats.append((track, _tube(e + out * 0.34 - up * (rail.height + S.PLATE + 0.003), out, up, 0.040, 0.060), "box"))
                    continue
                self.flats.append((track, _tube(e - out * 0.030 - up * (rail.height - 0.021), out, up, 0.016, 0.006), "pad"))
            if k == 0:                                     # one cabinet, where there is room
                cm = m0 - way * 2.4
                for sd, far in ((-side, 2.9), (side, 2.9), (-side, 3.6), (side, 3.6)):
                    xy = base.line.side(cm, sd * far)
                    if self._room(xy) > 2.4:
                        at3, F3 = (q[0] for q in self._frame(base, cm))
                        self._put("cabinet", track, at3 + F3[:, 1] * sd * far, F3, 1 if sd > 0 else -1)
                        break

    def _lever(self, rail, at, F, parts, lamp: bool) -> None:
        """What somebody pulls, where it stands at 0; it comes over with the blades."""
        a, pin, axis, q, reach = XR.hand(rail.id, self.region, self.level, lamp)
        c, s = math.cos(q), math.sin(q)
        R = np.array([[1, 0, 0], [0, c, -s], [0, s, c]]) if axis == 0 else np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
        parts.turned(a["co"] @ R.T @ F.T + at + F @ pin, a, at + F @ pin, F[:, axis] * reach)

    def _castings(self):
        """(track, mesh) of every frog that is one block of cast steel: what fills the room between its rails, a little wider than their feet."""
        for q in self.rails.floors if self.region.frog == "cast" else ():
            t = self.w.tracks[q.track]
            if t.type.bed != "ballast":
                continue
            d = q.right - q.left
            d /= np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None]
            a, b = q.left - d * CAST_OUT, q.right + d * CAST_OUT
            hi, lo = q.up * q.deep, q.up * 0.93 * t.rail.height
            n = len(a)
            ring = np.stack([a - lo, b - lo, b - hi - d * 0.02, a - hi + d * 0.02], 1)
            i, j = np.meshgrid(np.arange(n - 1), np.arange(4), indexing="ij")
            u, v = (i * 4 + j).ravel(), (i * 4 + (j + 1) % 4).ravel()
            F = np.concatenate([np.stack([u, v, v + 4, u + 4], 1), [[3, 2, 1, 0], [4 * n - 4, 4 * n - 3, 4 * n - 2, 4 * n - 1]]])
            ahead = (a[-1] - a[0]) @ np.cross(q.up[0], d[0])                # which way round: faces look outwards
            yield t, ring.reshape(-1, 3), F if ahead < 0 else F[:, ::-1]

    # ---- ends, derailers, turntables -----------------------------------------------------------------------------------
    def _stop(self, i, n) -> None:
        t = self.w.tracks[n.track]
        end = n.way >= 0
        h = ST.Host(t.id, t.line, t.gauge, t)
        long = {"rails": 2.9, "timber": 2.4, "frame": 3.7, "block": 0.35, "sand": 2.4, "shoes": 0.7}[self.chosen(i).stop]
        long = min(long, 0.6 * t.length)
        at, F = (q[0] for q in self._frame(h, t.length - long if end else long))
        self._put(f"stop_{self.chosen(i).stop}", t, at, F, 1 if end else -1)

    def _derailer(self, i, n) -> None:
        t = self.w.tracks[n.track]
        h = ST.Host(t.id, t.line, t.gauge, t)
        m = self.ties.get(t.id, np.zeros(0))
        at_m = n.m
        if len(m) > 1:
            q = 0.5 * (m[1:] + m[:-1])
            at_m = float(q[np.abs(q - n.m).argmin()])
        at, F = (q[0] for q in self._frame(h, at_m))
        side = self.chosen(i).side or 1
        flip = np.diag([-1.0, -1.0, 1.0]) if side < 0 else np.eye(3)
        FF = F @ flip
        self._put("derailer", t, at, F, side)
        parts = _Moving(at)
        a = X.shoe(t.rail.id, t.gauge).arrays()
        pin = at + FF @ X.shoe_pin(t.rail.id, t.gauge)
        parts.turned(a["co"] @ FF.T + pin, a, pin, FF[:, 0] * math.radians(168))       # 0: on the rail, 1: folded in between the rails
        c = self.chosen(i)
        if c.drive == "hand":
            stand = self.region.lever == "stand"           # (it turns upright; a lever is laid over along the track here: no long sleepers to stand on)
            G = FF if stand else FF @ np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
            here = at if stand else at + FF[:, 1] * 1.80 - G[:, 1] * X.LEVER_AT
            self._put("lever", t, here, G)
            self._lever(t.rail, here, G, parts, False)
        elif c.drive == "machine":
            self._put("machine", t, at, F, side)
        self.moving[i, 0] = dict(at=at, track=t.id, **parts.arrays())

    def _table(self, i, n) -> None:
        w = self.w
        q = next((q for q in RB.tables(w) if q.id == i), None)
        if q is None:
            return
        t = w.tracks[f"{i}/0"]
        own = w.tracks[n.ports[0][0]]
        stand = min(int(w.net.point(i).set[0]), len(n.ports) - 1)
        c, s = math.cos(q.h), math.sin(q.h)
        F, mid = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]), np.array([q.x, q.y, q.z])
        kind, where = q.kind, list(q.where)
        pit = X.pit(kind, q.long, max(where) - min(where), self.level).arrays()
        base = mid + (F[:, 1] * min(where) if kind == "traverser" else 0.0)
        self.flats.append((own, dict(pit, co=pit["co"] @ F.T + base), None))
        parts = _Moving(np.zeros(3))
        b = X.bridge(kind, t.rail.id, n.row.long, t.gauge, self.level).arrays()
        parts.turned(b["co"], b, np.zeros(3), 0.0)
        e = 0.5 * n.row.long - 0.01
        o = P.outline(t.rail.id if t.rail.groove <= 0 else "49E1", "near" if self.level != "close" else "close")
        k = len(o.p)
        a = np.arange(k)
        for sg in (1, -1):                                 # its rails
            co = np.concatenate([np.stack([np.full(k, x_), sg * 0.5 * t.apart + o.p[:, 0], o.p[:, 1]], 1) for x_ in (-e, e)])
            place = np.stack([np.tile(-sg * o.band, 2), np.repeat((50.0, 50.0 + 2 * e), k), np.zeros(2 * k)], 1)
            parts.sweep(dict(co=co, quads=np.stack([a, (a + 1) % k, (a + 1) % k + k, a + k], 1), tris=np.zeros((0, 3), int), go=np.zeros(3), place=place))
        self.moving[i, 0] = dict(at=mid, frame=F, track=own.id, bridge=kind, where=where, stand=stand, **parts.arrays())

    # ---- into the cells ------------------------------------------------------------------------------------------------
    def put(self, cells, by_cell) -> None:
        """Everything still, into ``rail_track``'s cells: ``cells(key, type, look)`` -> Cell, ``by_cell(places)`` -> (key, which)."""
        w = self.w
        for q in self.rails.pieces:
            t = w.tracks[q.track]
            c = cells(next(by_cell(q.p[len(q.p) // 2][None]))[0], t.type.id, self.look_of(t))
            a = ST.sweep(q, self.level)
            c.add(a["co"], a["quads"], "rail", True, a["place"])
            if len(a["tris"]):
                c.add(a["co"], a["tris"], "rail", False, a["place"])
        for t, co, F in self._castings():
            place = np.tile([P.OFF, 0.0, 0.0], (len(co), 1))
            cells(next(by_cell(co.mean(0)[None]))[0], t.type.id, self.look_of(t)).add(co, F, "rail", False, place)
        for g in self.groups:
            t = g["track"]
            look = self.look_of(t)

            def points(at, F, scale, kind, variant, tone, across, t=t, look=look):
                for key, on in by_cell(at):
                    cells(key, t.type.id, look).put(at[on], F[on], scale[on] if np.ndim(scale) > 1 else scale, kind, variant[on], tone[on], across[on])
            if "sleepers" in g:
                s = g["sleepers"]
                n = len(s.xy)
                rng = np.random.default_rng(L_seed(g["ids"][0]) + 1)
                if n:
                    at, up = self._plane(g, s.xy)
                    d = np.concatenate([_unit(s.h), np.zeros((n, 1))], 1)
                    # (measured along the sleeper itself: its two ends' heights)
                    d -= (d * up).sum(1)[:, None] * up
                    d /= np.linalg.norm(d, axis=1)[:, None]
                    F = np.stack([np.cross(d, up), d, up], -1)
                    sc = np.stack([np.ones(n), 2 * s.half / S.BEARER, np.ones(n)], 1)
                    var = np.where(s.cast, X.BEAMS, rng.integers(0, X.BEAMS, n))
                    points(at, F, sc, 2, var, rng.random(n), np.full(n, ACROSS))
                if g.get("seats"):
                    at = np.array([q[0] for q in g["seats"]])
                    F = np.array([q[1] for q in g["seats"]])
                    sc = np.array([np.broadcast_to(q[2], 3) for q in g["seats"]], float)
                    points(at, F, sc, SEAT, np.array([q[3] for q in g["seats"]]), rng.random(len(at)), np.full(len(at), ACROSS))
                if "patch" in g:
                    q = g["patch"]
                    points(q["at"], q["F"], q["scale"], PATCH, q["variant"], q["tone"], q["across"])
                    f = g["surface"]
                    for key, on in by_cell(f["co"][f["F"][:, 0]]):
                        used, F = np.unique(f["F"][on], return_inverse=True)
                        cells(key, t.type.id, look).add(f["co"][used], F.reshape(-1, 4), "bed", True, f["place"][used], f["sink"][used])
            if g.get("street"):
                self._street(g, cells, by_cell, look)
        rng = np.random.default_rng(5)
        for which, t, at, F, scale in self.things:
            key = next(by_cell(at[None]))[0]
            cells(key, t.type.id, self.look_of(t)).put(at[None], F[None], scale, THING, np.array([X.THINGS.index(which)]), rng.random(1),
                                                       np.array([ACROSS]))
        for t, a, mat in self.flats:
            c = cells(next(by_cell(a["co"].mean(0)[None]))[0], t.type.id, self.look_of(t))
            if mat is not None:
                c.add(a["co"], a["F"], mat, False, np.full((len(a["co"]), 3), (0.9, 0.0, 0.0)))
            else:
                c.shape(a)

    def _plane(self, g, xy):
        """(place on the rails' tops, up) at ``xy``: the nearest track's."""
        best, at, up = np.full(len(xy), 1e9), np.zeros((len(xy), 3)), np.tile([0.0, 0.0, 1.0], (len(xy), 1))
        for h in g["hosts"]:
            m, o, past = h.line.locate(xy[:, 0], xy[:, 1])
            q, _a, left, u = h.frame(m)
            d = np.hypot(np.abs(np.asarray(o)), np.asarray(past))
            on = d < best - 0.3
            at[on] = (q + left * np.asarray(o)[:, None])[on]
            at[on, :2] = xy[on]
            up[on], best[on] = u[on], d[on]
        return at, up

    # ---- in the street -------------------------------------------------------------------------------------------------
    def _street(self, g, cells, by_cell, look) -> None:
        """One paving round all rails of the group: what the tracks' strips cover, less every rail with its groove."""
        import manifold3d as M

        from . import rail_track as T
        t = g["track"]
        hosts = [(h, self.rails.taken[h.id]) for h in g["hosts"]]
        ids = {h.id for h in g["hosts"]} | {hid for i in g["ids"] for hid, *_ in self.rails.ways[i].values()}
        o = g["hosts"][0].line.at(0.5 * sum(hosts[0][1][0]))[0]
        o = np.asarray(o, float).reshape(-1)[:2]

        def poly(a, b):
            """The band between two lines of places, as squares laid end to end."""
            a, b = a[:, :2] - o, b[:, :2] - o
            out = []
            for k in range(len(a) - 1):
                q = np.array([a[k], a[k + 1], b[k + 1], b[k]])
                area = 0.5 * np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])
                if abs(area) > 1e-9:
                    out.append(M.CrossSection([q if area > 0 else q[::-1]], M.FillRule.Positive))
            return out
        ground = []
        for h, spans in hosts:
            for a, b in spans:
                k = np.abs(h.line.at(np.linspace(a, b, 9))[2]).max()
                m = np.linspace(a, b, max(3, int((b - a) / min(1.5, math.sqrt(8 * 0.002 / max(k, 1e-9)))) + 1))
                ground += poly(h.line.side(m, T.PAVED), h.line.side(m, -T.PAVED))
        whole = M.CrossSection.batch_boolean(ground, M.OpType.Add)
        cut = []
        groove = max(t.rail.groove, self.w.nodes[g["ids"][0]].row.groove)
        plain = t.rail.groove <= 0
        for q in self.rails.all():
            if (q.node and q.node not in g["ids"]) or (q.host and q.host[0] not in ids) or (not q.node and not q.host and not self._on(q, hosts)):
                continue
            head = P_head(q.rail)
            hi = np.minimum(q.hi, head) + 0.006
            for at in ((0.0, 1.0) if q.kind == "blade" else (0.0,)):
                p = q.p + q.go * at
                wide = 0.0 if q.kind in ("lip", "check", "wing", "knee") else groove + (0.018 if plain else 0.004)
                hh = np.full(q.n, ST.LIP + 0.003) if q.kind == "lip" else hi
                cut += poly(p + q.out * hh[:, None], p - q.out * wide)
        # rails that lie in neighbouring groups' or plain track's strips are cut there by their own
        body = whole - M.CrossSection.batch_boolean(cut, M.OpType.Add)
        mat = "paving" if look.surface == "panels" else "asphalt"
        z = -T.PAVE_LOW
        base = g["hosts"][0]
        for cs, up, deep, what in ((body, z, 0.16, mat), (whole, -0.047, 0.0, "rubber")):
            if deep:
                me = cs.simplify(1e-4).extrude(deep).to_mesh()
                V, F = np.array(me.vert_properties, float)[:, :3], np.array(me.tri_verts, np.int64)
                V[:, 2] -= deep
            else:
                loops = cs.simplify(1e-3).to_polygons()
                F = np.asarray(M.triangulate(loops), np.int64)
                V = np.concatenate(loops)
                V = np.concatenate([V, np.zeros((len(V), 1))], 1)
            xy = V[:, :2] + o
            at, _u = self._plane(g, xy)
            co = np.concatenate([xy, (at[:, 2] + V[:, 2] + up)[:, None]], 1)
            m, off, _p = base.line.locate(xy[:, 0], xy[:, 1])
            place = np.stack([self._across(g, xy), np.asarray(m), np.full(len(xy), 0.5)], 1)
            for key, on in by_cell(co[F[:, 0]]):
                used, FF = np.unique(F[on], return_inverse=True)
                cells(key, t.type.id, look).add(co[used], FF.reshape(-1, 3), what, False, place[used])

    def _on(self, q, hosts) -> bool:
        for h, spans in hosts:
            m, o, past = h.line.locate(q.p[:, 0], q.p[:, 1])
            if (np.abs(np.abs(o) - 0.5 * h.gauge) < 0.10).any() and (np.asarray(past) < 0.1).any():
                return True
        return False


def L_seed(i: str) -> int:
    import zlib
    return zlib.crc32(i.encode())


def P_head(rail: str) -> float:
    return RT.RAILS[rail].head


def _tube(p, out, up, half, high) -> dict:
    """A flat strip along places ``p``: ``half`` to either side, ``high`` up."""
    n = len(p)
    ring = np.stack([p - out * half, p + out * half, p + out * half + up * high, p - out * half + up * high], 1)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(4), indexing="ij")
    a, b = (i * 4 + j).ravel(), (i * 4 + (j + 1) % 4).ravel()
    return dict(co=ring.reshape(-1, 3), F=np.stack([a, b, b + 4, a + 4], 1))


OUT, DEEP = 0.55, 0.85                                     # m the stones run on past their edge, and how far down there


def _run_out(co, F, place, sink, held) -> tuple:
    """The surface with its rim drawn on outwards and down into the ground: beside a dam the ground falls away, and a terrain's points lie a
    metre apart: without it the edge hangs in the air. ``held``: not where it lies in a trough."""
    n = len(co)
    a, b = np.stack([F, np.roll(F, -1, 1)], -1).reshape(-1, 2).T                     # (every side as its face goes round it)
    one = ~np.isin(a * n + b, b * n + a)
    a, b = a[one], b[one]
    d = co[b, :2] - co[a, :2]
    out = np.zeros((n, 2))
    for k in (a, b):
        np.add.at(out, k, np.stack([d[:, 1], -d[:, 0]], 1))
    rim, at = np.unique(np.concatenate([a, b]), return_inverse=True)
    o = out[rim] / np.maximum(np.linalg.norm(out[rim], axis=1), 1e-9)[:, None]
    free = ~held[rim, None]
    foot = np.concatenate([co[rim, :2] + OUT * free * o, co[rim, 2:] - np.where(free, DEEP, 0.02)], 1)
    at = n + at.reshape(2, -1)
    return (np.concatenate([co, foot]), np.concatenate([F, np.stack([b, a, at[0], at[1]], 1)]), np.concatenate([place, place[rim] + [[OUT, 0.0, 0.0]]]),
            np.concatenate([sink, np.zeros(len(rim))]))



class _Moving:
    """A mesh whose parts move with one drive. Every point has ``go`` (m from position 0 to 1) and turns about ``pin`` by the length of
    ``turn`` (radians, along its axis) from 0 to 1. Places are measured from ``at``."""

    def __init__(self, at):
        self.at = np.asarray(at, float)
        self.s = S.Shape()
        self.go, self.pin, self.turn, self.place = [], [], [], []

    def _more(self, n, go=0.0, pin=0.0, turn=0.0, place=(9.0, 0.0, 0.0)):
        for lst, v in ((self.go, go), (self.pin, pin), (self.turn, turn), (self.place, place)):
            lst.append(np.broadcast_to(np.asarray(v, float), (n, 3)))

    def sweep(self, a):
        self.s.add(a["co"] - self.at, a["quads"], "rail", True)
        self._more(len(a["co"]), a["go"], place=a["place"])
        if len(a["tris"]):
            self.s.add(a["co"] - self.at, a["tris"], "rail", False)
            self._more(len(a["co"]), a["go"], place=a["place"])

    def _solid(self, V, F, mat, go, smooth=True):
        self.s.add(V - self.at, F, mat, smooth)
        self._more(len(V), go)

    def rod(self, at, F, y0, y1, rail, go, dx, flat):
        """A cross rod between two blades at ``y0`` and ``y1``, its ends bolted under them."""
        z = -(rail.height + 0.036) if not flat else -0.75 * rail.height
        w = lambda q: at + np.asarray(q) @ F.T                                  # noqa: E731
        V, G = S._wire([(dx, y0 - 0.05, z), (dx, y1 + 0.05, z)], ROD, 12)
        self._solid(w(V), G, "steel", go)
        for y in (y0, y1):                                 # a lug up to the blade's foot
            V, G = S._box(dx - 0.030, dx + 0.030, y - 0.035, y + 0.035, z - 0.026, z + 0.036 + ST.RAISE * 0.6, 0.005)
            self._solid(w(V), G, "steel", go, False)

    def bar(self, at, F, dx, y0, y1, rail, go, thick):
        z = -(rail.height + 0.036)
        V, G = S._wire([(dx, y0, z), (dx, y1, z)], ROD * thick, 12)
        self._solid(at + V @ F.T, G, "steel", go)

    def turned(self, V, a, pin, turn):
        self.s.join(_Arrays(dict(a, co=V - self.at)))
        self._more(len(V), 0.0, np.asarray(pin) - self.at, turn)

    def arrays(self) -> dict:
        a = self.s.arrays()
        return dict(shape=a, go=np.concatenate(self.go), pin=np.concatenate(self.pin), turn=np.concatenate(self.turn), place=np.concatenate(self.place))


class _Arrays:
    def __init__(self, a):
        self.a = a

    def arrays(self):
        return self.a
