"""What makes a real place look lived in (task 1015a): bridges, tunnel mouths, quays, jetties, the map's fences, walls and
hedges, and gardens behind the houses. No Blender.

``build(t, pl, gardens)`` puts them on the terrain of a ``real_place.Place`` as ordinary pieces (``extra_pieces``, and the
quays and fences of ``area_pieces``) – once, after the crossings and before the plants (``place_fit.work_out``). What the map
asks for and cannot be built is left out and named (``Extras.left``). The one rule above all: nothing stands in a street, on a
crossing or on the rails, and no pier in the water."""

from __future__ import annotations

import math
import zlib
from dataclasses import dataclass, field

import numpy as np

from . import area_pieces as A
from . import area_shapes as AS
from . import extra_pieces as X
from . import place_seams as seams
from . import barrier_kinds as BK
from . import fence_rules
from . import real_shapes as P
from . import real_tables
from . import road_junctions as J
from . import roads as R
from . import terrain as T
from . import water as W
from .words import plural

FAR = 6.0                 # m: how far beside a street its distance is known
# bridges
CLEAR = {"road": 4.2, "rail": 5.6, "path": 2.4, "water": 0.7}   # m free under a bridge (its deck not counted) at least
DEPTH = {"road": 1.0, "path": 0.35}
SPAN = {"road": 28.0, "path": 18.0}                      # m from pier to pier where nothing is in the way …
SPAN_MOST = {"road": 90.0, "path": 60.0}                 # … and the most a deck carries: wider water has no bridge without piers in it
GRADE = {"road": 0.07, "path": 0.10}                     # what a deck may rise and fall by itself
APART = 0.3               # m between two bridges side by side
# quays
QUAY_LEAST = 10.0         # m
JETTY_REACH = 6.0         # m a jetty is led on past the map's line to meet the land or a quay
QUAY_STEP = 0.6           # m the land's height may change along one quay
# gardens
HOMES = {"house", "detached", "semidetached_house", "terrace", "bungalow", "residential", "yes", "farm", "cabin", "semi"}
HOME_AREA = (32.0, 280.0)
STREET_NEAR = 38.0        # m from the house to its street
WALLS = {"retaining_wall": "concrete", "wall": "brick", "city_wall": "stone", "hedge": "hedge"}
METAL = {"chain_link", "wire", "metal", "chain", "barbed_wire", "electric", "wire_mesh", "mesh", "steel"}
BARS = {"palisade", "bars", "railing", "metal_bars", "wrought_iron", "iron", "paling"}


@dataclass
class Extras:
    """What was put up, and what was not."""
    bridges: list = field(default_factory=list)          # the pieces' names
    tunnels: list = field(default_factory=list)
    quays: list = field(default_factory=list)
    jetties: list = field(default_factory=list)
    fences: list = field(default_factory=list)
    gardens: list = field(default_factory=list)
    left: dict = field(default_factory=dict)             # what -> [(name, why)] : bridges and tunnels that stay gaps
    cut: float = 0.0                                     # m of fence that would have stood in a street, a house, water
    fence_sources: dict = field(default_factory=dict)  # fitted stamp id -> map id (one way may give many spans)
    removed_fences: set = field(default_factory=set)  # source lines actually skipped

    def leave(self, what: str, name: str, why: str) -> None:
        self.left.setdefault(what, []).append((name, why))

    def notes(self) -> list:
        out = []
        for what, rows in self.left.items():
            why: dict = {}
            for name, w in rows:
                why.setdefault(w, []).append(name)
            said = [f"{', '.join(n for n in names[:3] if n) or plural(len(names), what)}"
                    + (f" and {len(names) - 3} more" if len(names) > 3 else "") + f" ({w})" for w, names in why.items()]
            out.append(f"{plural(len(rows), what)} left open: " + "; ".join(said[:4]) + (" …" if len(said) > 4 else ""))
        if self.cut >= 20.0:
            out.append(f"{self.cut:,.0f} m of the map's fences, walls and railings not put up: a street, a house or water is in the way, "
                       "or they belong to a road")
        if self.gardens:
            out.append(f"{plural(len(self.gardens), 'garden')} behind houses: a guess, the map does not say what is there")
        return out


class _Ground:
    """What stands where, on the terrain's points: asked by every piece before it is put down."""

    def __init__(self, t: T.Terrain, pl, water):
        self.t, self.pl, self.g = t, pl, P.Grid.of(t)
        g, raw = self.g, pl.raw
        self.roads = R.roads(t)
        self.boxes = [r.bounds() for r in self.roads]
        self.street = np.full(g.shape, np.inf, np.float32)      # m to a street's edge (its pavement's), < 0 on it
        by: dict = {}
        for r in self.roads:
            q = r.line().xy
            by.setdefault(round(r.edge, 2), []).append(q[P.simplify(q, 0.03)] if len(q) > 2 else q)
        for half, lines in by.items():
            a, b = P.cut_segments(*P.segments_of(lines, False), 24.0)
            self.street = np.minimum(self.street, P.near(g, a, b, half + FAR) - half)
        for j in J.junctions(t):
            geo = j._try() if j.ribbon else None
            if geo is None:
                continue
            c, far = geo.C, geo.core + 3.0
            r0, c0 = g.cell(c[0] - far, c[1] - far)
            r1, c1 = g.cell(c[0] + far, c[1] + far)
            win = np.s_[int(r0):int(r1) + 1, int(c0):int(c1) + 1]
            Xw, Yw = t.grid(win)
            field = geo.field(Xw, Yw)
            on = geo.cover(Xw, Yw, 0.0, field=field)
            out = geo.cover(Xw, Yw, -1.5, field=field)
            self.street[win] = np.where(on, np.minimum(self.street[win], -0.5),
                                        np.where(out, np.minimum(self.street[win], 0.4), self.street[win]))
        self.path = self._lines([(q, w / 2) for q, w, rail in raw.strips if not rail and len(q) > 1])
        self.rail = self._lines([(q, h) for q, h in raw.rails if len(q) > 1])
        self.house = np.zeros(g.shape, bool)
        for h in raw.houses:
            rs, cs, k = P.fill(g, [h.ring])
            self.house[rs, cs] |= k
        self.wall = self._lines([(np.vstack([h.ring, h.ring[:1]]), 0.0) for h in raw.houses])      # m to a house's wall
        self.wall[self.house] = 0.0
        self.wet = np.zeros(g.shape, bool)
        self.level = np.zeros(g.shape, np.float32)
        if pl.sea is not None:
            sea = t.h < pl.sea
            self.wet |= sea
            self.level[sea] = pl.sea
        for b in water.bodies:
            self.wet[b.win] |= b.wet
            self.level[b.win] = np.where(b.wet, b.surface, self.level[b.win])
        self.busy = np.zeros(g.shape, bool)                     # what this module put down itself

    def _lines(self, lines) -> np.ndarray:
        out = np.full(self.g.shape, np.inf, np.float32)
        by: dict = {}
        for q, half in lines:
            by.setdefault(round(half, 2), []).append(np.asarray(q, float))
        for half, qs in by.items():
            a, b = P.cut_segments(*P.segments_of(qs, False), 24.0)
            if len(a):
                out = np.minimum(out, P.near(self.g, a, b, half + 4.0) - half)
        return out

    def at(self, field_, x, y):
        """A distance at any places (inf stays far)."""
        a = getattr(self, field_)
        i, j, u, v = self.t._fidx(np.asarray(x, float), np.asarray(y, float))
        q = np.minimum(np.stack([a[j, i], a[j, i + 1], a[j + 1, i], a[j + 1, i + 1]]), 99.0)
        return (q[0] * (1 - u) + q[1] * u) * (1 - v) + (q[2] * (1 - u) + q[3] * u) * v

    def on(self, field_, x, y):
        """A mask at any places (the nearest point's)."""
        a = getattr(self, field_)
        if a is None:
            return np.zeros(np.shape(x), bool)
        j, i = self.g.cell(np.asarray(x, float), np.asarray(y, float))
        return a[j, i]

    def inside(self, x, y, by: float = 0.5):
        x0, y0, x1, y1 = self.t.rect
        return (x >= x0 + by) & (x <= x1 - by) & (y >= y0 + by) & (y <= y1 - by)

    def take(self, lines, by: float) -> None:
        """Lines something was put on: nothing else goes there."""
        for q in lines:
            q = np.asarray(q, float)
            if len(q) > 1:
                self.busy |= np.isfinite(P.near(self.g, q[:-1], q[1:], by))


def build(t: T.Terrain, pl, gardens: bool = True, stop=None, *, country="") -> Extras | None:
    """Everything this module makes for a place, on its terrain (None: ``stop()`` said so)."""
    out = Extras()
    names = _Names(t)
    water = W.sync(t)
    g = _Ground(t, pl, water)
    g.country = country or real_tables.country_of(pl.lat, pl.lon)[0]
    new: list = []
    for step in (_tunnels, _bridges, _quays, _jetties, _fences):
        if stop is not None and stop():
            return None
        new += step(t, pl, g, names, out, [st for st in new if isinstance(st, A.Quay)]) if step is _jetties else \
            step(t, pl, g, names, out)
    if gardens:
        if stop is not None and stop():
            return None
        new += _gardens(t, pl, g, names, out)
    if new:
        with t.still():
            t.stamps += new
            for st in new:
                st.on_ground(t)
        for st in new:                                         # (each quay's banks as far as this ground needs them)
            if isinstance(st, A.Quay):
                st.reach = A._settle(t, st)
        _refresh_new(t, new)
        _hold_water(t, pl, g, new, out)
        _look_again(t, pl, new, out)
        apart = _meet([st for st in new if isinstance(st, A.Quay)])    # (one that went leaves its neighbour's end open)
        t.refresh_areas([r for st in apart for r in st.areas()])
        _mow(t, pl, new)
    if getattr(t, "detail_seams", True):
        seams.verge(t, pl.raw.works, g.wet)
    return out


def _refresh_new(t, new):
    """Banks need all earlier stamps. A fence changes no ground and the lawn
    paints whole points in the last slot pass, without changing any heights."""
    gardens = [s for s in new if isinstance(s, X.Garden)]
    banks = [s for s in new if not isinstance(s, (X.Garden, X.Barrier, A.Fence))]
    if gardens and any(s.order > X.Garden.order and type(s).paint is not T.Stamp.paint for s in t.stamps):
        # A later paint must still win, even on a previously made terrain.
        banks += gardens
        gardens = []
    t.refresh_areas([r for st in banks for r in st.areas()])
    for st in gardens:
        win = t.window(*st.bounds(), pad=1)
        if win is not None:
            shares = t.shares[:, win[0], win[1]]
            shares[:] = st.paint(*t.grid(win), shares)
            t._dirty(win)
    if not banks and not gardens:
        t.version += 1  # fences still affect scatter


def _drop(t, pl, new: list, out: Extras, st, why: str) -> None:
    """Takes a piece out of the lists again; a bridge or a tunnel is named as left open."""
    new[:] = [s for s in new if s is not st]
    if isinstance(st, A.Quay):
        out.quays.remove(st.id)
        return
    what, ids, all_ = ("tunnel", out.tunnels, pl.tunnels) if isinstance(st, X.TunnelMouth) else ("bridge", out.bridges, pl.bridges)
    ids.remove(st.id)
    end = np.array(st.points[-1])
    row = min(all_, key=lambda b: min(np.hypot(*(np.array(p) - end)) for p in (b.points[0], b.points[-1])))
    out.leave(what, row.name or f"a {what}", why)


def _look_again(t, pl, new: list, out: Extras) -> None:
    """Every bridge on the finished ground: one whose neighbour's bank comes through its deck, or with a pier in water that
    came there since, goes again."""
    decks = [st for st in new if isinstance(st, X.Bridge) and st.carries != "jetty"]
    if not decks:
        return
    wet = np.zeros(t.h.shape, bool)
    for b in W.sync(t).bodies:
        wet[b.win] |= b.wet
    gone, streets = [], R.roads(t)
    for st in decks:
        r = st.road()
        L = r.line().length
        s = np.arange(1.5, max(L - 1.5, 1.6), 0.5)
        a, o = (v.ravel() for v in np.meshgrid(s, np.linspace(-0.9, 0.9, 7) * r.edge, indexing="ij"))
        p = r.place(a, o)
        why = "the ground beside it is higher" if (t.height(p[:, 0], p[:, 1]) > r.z_centre(a) + 0.12).sum() > 2 else ""
        ends = r.place(np.array([0.0, L]), np.zeros(2))
        z = r.z_centre(np.array([0.0, L]))
        for road in streets if not why else ():
            x0, y0, x1, y1 = road.bounds()
            if not ((ends[:, 0] > x0) & (ends[:, 0] < x1) & (ends[:, 1] > y0) & (ends[:, 1] < y1)).any():
                continue
            rs, ro, ra, near = road.locate(ends[:, 0], ends[:, 1], far=road.edge + 1.0)
            if (near & (ra <= 0.5) & (np.abs(ro) < road.edge + 0.5) & (np.abs(road.z_centre(rs) - z) > 1.0)).any():
                why = "the streets at its end lie at different heights"
        if st.piers:
            a, o = (v.ravel() for v in np.meshgrid(np.array(st.piers), np.linspace(-0.7, 0.7, 5) * r.edge, indexing="ij"))
            p = r.place(a, o)
            j, i = P.Grid.of(t).cell(p[:, 0], p[:, 1])
            if wet[j, i].any():
                why = "water where its pier would stand"
        if why:
            gone.append(st)
            _drop(t, pl, new, out, st, why)
    if gone:
        with t.still():
            t.stamps = [s for s in t.stamps if not any(s is st for st in gone)]
        t.refresh_areas([r for st in gone for r in st.areas()])


def _hold_water(t, pl, g: _Ground, new: list, out: Extras) -> None:
    """A quay, a bridge's end or a tunnel's way down whose digging lets water out over the land goes again (the bank stays)."""
    dug = [st for st in new if isinstance(st, (A.Quay, X.TunnelMouth))
           or isinstance(st, X.Bridge) and st.carries != "jetty"]
    if not dug:
        return
    beside = np.isfinite(P.near(g.g, *P.cut_segments(*P.segments_of(
        [np.array([*st.points, st.points[0]] if st.closed else st.points) for st in dug if isinstance(st, A.Quay)]
        or [np.full((2, 2), 1e6) + [[0.0], [1.0]]], False), 24.0), 6.0))

    def out_of_it() -> bool:
        wet = np.zeros(g.wet.shape, bool)
        for b in W.sync(t).bodies:
            wet[b.win] |= b.wet
        return float((wet & ~g.wet & ~beside).sum()) * t.step ** 2 > 60.0

    def put(rows: list, there: bool) -> None:
        with t.still():
            t.stamps = t.stamps + rows if there else [s for s in t.stamps if not any(s is st for st in rows)]
        t.refresh_areas([r for st in rows for r in st.areas()])

    def keep(rows: list) -> None:
        """Puts back what of ``rows`` holds the water (half by half: a few tries, not one per quay)."""
        put(rows, True)
        if not out_of_it():
            return
        put(rows, False)
        if len(rows) == 1:
            _drop(t, pl, new, out, rows[0], "water would run out through the ground it needs")
            return
        keep(rows[:len(rows) // 2])
        keep(rows[len(rows) // 2:])
    if out_of_it():
        put(dug, False)
        for rows in ([s for s in dug if not isinstance(s, A.Quay)], [s for s in dug if isinstance(s, A.Quay)]):
            if rows:
                keep(rows)


def _mow(t, pl, new: list) -> None:
    """No blade of tall grass through a quay's paving, a garden's path or a hedge; the lawn is mown up to the hedge. (The grass
    near the camera is made from the ground's own paint: no stamp keeps it off.)"""
    for ly in pl.scatter.layers:
        a = t.channels.get(ly.channel) if ly.kind == "grass" else None
        if a is None:
            continue
        for st in new:
            win = t.window(*st.bounds(), pad=1)
            if win is None:
                continue
            x, y = t.grid(win)
            k = st.keep(x, y, 0.0)
            if k is not None:
                a[win] *= (np.asarray(k) > 0.5)
            if isinstance(st, X.Garden):
                a[win] *= ~X._inside(x, y, st.outline)


class _Names:
    def __init__(self, t):
        self.used, self.next = {s.id for s in t.stamps}, {}

    def __call__(self, kind: str) -> str:
        n = self.next.get(kind, 1)
        while f"{kind} {n}" in self.used:
            n += 1
        self.next[kind] = n + 1
        self.used.add(f"{kind} {n}")
        return f"{kind} {n}"


def _made(st, out_list: list, new: list) -> bool:
    """A piece checked as the user's own would be; False: it cannot stand."""
    try:
        T._checked(st)
        for b in st.bounds():
            if not math.isfinite(b):
                return False
    except (T.TerrainError, ValueError, ZeroDivisionError):
        return False
    new.append(st)
    out_list.append(st.id)
    return True


# ----------------------------------------------------------------------------------------------------------------- bridges

STREET_LOOK = ("kind", "width", "lanes", "camber", "kerb_h", "walk", "shoulder", "markings", "drive", "country", "cycle")


def _joined(bridges: list) -> list:
    """Bridges that carry on in each other as one: [(points, bridges)]."""
    rows = [[[np.array(p, float) for p in b.points], [b]] for b in bridges]
    k = 0
    while k < len(rows):
        q, bs = rows[k]
        for i in range(len(rows)):
            if i == k or rows[i][1][0].path != bs[0].path:
                continue
            p = rows[i][0]
            hit = None
            for a, b in ((-1, 0), (-1, -1), (0, -1), (0, 0)):
                if np.hypot(*(q[a] - p[b])) < 0.05 and sum(
                        np.hypot(*(q[a] - o[0][e])) < 0.05 for o in rows for e in (0, -1)) == 2:
                    hit = (a, b)
                    break
            if hit is None:
                continue
            a, b = hit
            q = q if a == -1 else q[::-1]
            p = p if b == 0 else p[::-1]
            rows[k] = [q + p[1:], bs + rows[i][1]]
            del rows[i]
            k = -1
            break
        k += 1
    return [(np.array(q), bs) for q, bs in rows]


def _bridges(t, pl, g: _Ground, names, out: Extras) -> list:
    new: list = []
    rows = _joined([b for b in pl.bridges if not b.rail])
    for b in pl.bridges:
        if b.rail:
            out.leave("bridge", b.name or "a railway bridge", "railway bridges come later")
    rows.sort(key=lambda e: (max(max(b.levels) for b in e[1]), -max(b.width for b in e[1]), e[1][0].id))
    decks: list = []
    for q, bs in rows:
        st, why = _one_bridge(t, g, q, bs, decks, names)
        if st is not None and _made(st, out.bridges, new):
            decks.append(st)
            st.on_ground(t)
        else:
            for said in dict.fromkeys(b.name or ("a footbridge" if b.path else "a bridge") for b in bs):
                out.leave("bridge", said, why or "its line folds")
    for st in decks:
        ln = st.road().line()
        q = np.vstack([ln.xy[:-1:4], ln.xy[-1:]])
        g.busy |= np.isfinite(P.near(g.g, q[:-1], q[1:], st.half + 0.75))
    return new


def _end(t, g: _Ground, q, e: int, path: bool, b):
    """How a bridge's end meets what is there: (point, height, direction out of the street or (), the street or None, points to
    leave off the line in metres). None: nothing leads to it."""
    p = q[0] if e == 0 else q[-1]
    for r, box in zip(g.roads, g.boxes):
        if not (box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3]):
            continue
        for k in (0, 1):
            o = np.array(r.points[-k])
            if not r.joins[k] and np.hypot(*(o - p)) < 0.8:                 # the street that carries on: end on end
                ln = r.line()
                tg = -ln.t[0] if k == 0 else ln.t[-1]
                s = 0.0 if k == 0 else ln.length
                return o, float(r.z_centre(np.array([s]))[0]), tuple(float(v) for v in tg), r, 0.0
    if g.at("street", p[0], p[1]) < 0.3:                                    # it ends on a through street or a crossing
        line = q if e == 0 else q[::-1]
        at = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
        s = np.arange(0.0, min(at[-1] * 0.45, 40.0), 0.25)
        x, y = np.interp(s, at, line[:, 0]), np.interp(s, at, line[:, 1])
        d = np.gradient(np.stack([x, y], 1), axis=0) if len(s) > 1 else np.zeros((len(s), 2))
        d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None]
        half = b.width / 2 + 0.5                                             # (its corners too, where it comes in at a slant)
        free = np.min([g.at("street", x - d[:, 1] * o, y + d[:, 0] * o) for o in (-half, -half / 2, 0.0, half / 2, half)], axis=0)
        clear = np.nonzero(free >= 0.05)[0]
        if not len(clear):
            return None
        k = int(clear[0])
        o = np.array([x[k], y[k]])
        return o, float(t.height(o[0], o[1])) + 0.02, (), None, float(s[k])
    if path:
        return p, float(t.height(p[0], p[1])), (), None, 0.0
    if not g.inside(p[0], p[1], 3.0):                                       # it runs out of the square
        return p, float(b.levels[e]), (), None, 0.0
    z = float(t.height(p[0], p[1]))
    return (p, z, (), None, 0.0) if b.levels[e] - z < 0.8 else None


def _one_bridge(t, g: _Ground, q, bs, decks, names):
    b = max(bs, key=lambda b: b.width)
    path = bs[0].path
    kind = "path" if path else "road"
    ends = []
    for e in (0, 1):
        at = bs[0] if e == 0 else bs[-1]
        got = _end(t, g, q, e, path, at)
        if got is None:
            return None, "no street leads to it"
        ends.append(got)
    run = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    keep = (run > ends[0][4] + 1.0) & (run < run[-1] - ends[1][4] - 1.0)
    pts = np.vstack([ends[0][0], q[keep], ends[1][0]])
    if len(pts) > 2:
        pts = pts[P.simplify(pts, 0.05)]
    if np.hypot(*(pts[-1] - pts[0])) < 2.0:
        return None, "it is too short"
    street = max((e[3] for e in ends if e[3] is not None), key=lambda r: r.edge, default=None)
    if path:
        look = {"kind": "lane", "width": round(max(b.width, 1.5), 2), "shoulder": 0.0, "camber": 0.0}
    elif street is not None:
        look = {k: getattr(street, k) for k in STREET_LOOK}
    else:
        look = {"kind": "lane" if b.width < 5 else "road", "width": round(b.width, 2)}
    d0, d1 = ends[0][2], tuple(-v for v in ends[1][2])
    st = X.Bridge(points=tuple(map(tuple, pts.tolist())), levels=(ends[0][1], ends[1][1]), carries=kind,
                  look=tuple(look.items()), dirs=(d0, d1), depth=DEPTH[kind], side=0.4 if not path else 0.1, name=b.name,
                  over=", ".join(dict.fromkeys(b.over for b in bs)))
    try:
        T._checked(st)
    except (T.TerrainError, ValueError):
        st.dirs = ((), ())
        try:
            T._checked(st)
        except (T.TerrainError, ValueError):
            return None, "its line folds"
    fits = _beside(st, decks)
    if fits is not None:
        if not fits:
            return None, "another bridge is in its place"
        st = fits
    st.on_ground(t)
    r = st.road()
    L = r.line().length
    s = np.unique(np.concatenate([np.arange(0.0, L, 1.0), [L]]))
    edge = r.edge + st.side
    O = np.array([-edge, -edge / 2, 0.0, edge / 2, edge])
    S_, O_ = np.meshgrid(s, O, indexing="ij")
    Q = r.place(S_.ravel(), O_.ravel()).reshape(len(s), len(O), 2)
    x, y = Q[..., 0], Q[..., 1]
    if (g.on("house", x, y) & g.inside(x, y)).any():
        return None, "a building stands in its way"
    if (~g.inside(x, y, 0.0) & (np.minimum(s, L - s)[:, None] > 4.0)).any():
        return None, "it reaches out of the square"
    wet = g.on("wet", x, y).any(1)
    ground = np.asarray(t.height(x, y), float)
    # what passes under it: per metre the height the deck's underside needs there
    need = np.full(len(s), -np.inf)
    block = np.zeros(len(s), bool)                        # no pier there
    mine = {e[3].id for e in ends if e[3] is not None}
    for road, box in zip(g.roads, g.boxes):
        if box[0] > x.max() or box[2] < x.min() or box[1] > y.max() or box[3] < y.min():
            continue
        rs, ro, ra, _n = road.locate(x, y, far=1e9)
        on = (np.abs(ro) <= road.edge + 0.6) & (ra <= 0.0)
        if road.id in mine:
            on &= np.minimum(s, L - s)[:, None] > 4.0     # (its own street, where they meet)
        if ends[0][4] or ends[1][4]:
            on &= np.minimum(np.where(ends[0][4] > 0, s, 1e9), np.where(ends[1][4] > 0, L - s, 1e9))[:, None] > 2.0
        k = on.any(1)
        block |= k
        if k.any():
            z = np.where(on, road.section(rs, ro), -np.inf).max(1)
            need = np.maximum(need, z + CLEAR["road"])
    for name, what in (("rail", "rail"), ("path", "path")):
        d = g.at(name, x, y)
        on = d < 0.4
        if what == "path":
            on &= np.minimum(s, L - s)[:, None] > 4.0
        k = on.any(1)
        block |= k
        need = np.where(k, np.maximum(need, np.where(on, ground, -np.inf).max(1) + CLEAR[what]), need)
    lv = np.where(g.on("wet", x, y), g.on("level", x, y), -np.inf).max(1)
    u = s / L
    hump = 4.0 * u * (1.0 - u)
    need = np.where(wet, np.maximum(need, lv + np.where(hump < 0.35, 0.2, CLEAR["water"])), need)   # (less at the bank itself)
    block |= wet
    for d in decks:                                       # another bridge below it
        rs, ro, ra, near = d.road().locate(x, y, far=d.half + 1.0)
        on = near & (ra <= 0.0) & (np.abs(ro) <= d.half + 0.3)
        k = on.any(1)
        if k.any():
            z = np.where(on, d.road().z_centre(rs), -np.inf).max(1)
            need = np.maximum(need, z + CLEAR["road" if d.carries == "road" else "path"])
            block |= k
    # piers where there is room, as few as carry it; the deck is deeper over them, so what needs height is asked last
    piers = _piers(s, block, L, SPAN[kind], SPAN_MOST[kind])
    if piers is None:
        return None, "too wide for a bridge without piers in the way below"
    st.piers = tuple(piers)
    z0, z1 = ends[0][1], ends[1][1]
    line = z0 + (z1 - z0) * u
    camber = r.z_centre(s) - np.minimum(r.section(s, np.full(len(s), r.edge)), r.section(s, np.full(len(s), -r.edge)))
    if abs(z1 - z0) / L > 0.16:
        return None, "its two ends lie too far apart in height"
    while True:                                            # a pier that would be no more than a step goes, and the deck over it
        at = [0.0, *st.piers, L]                           # gets deeper: then all of it is asked again
        if max(b - a for a, b in zip(at, at[1:])) > SPAN_MOST[kind]:
            return None, "too wide for a bridge without piers in the way below"
        miss = need + st.deep(s) + np.maximum(camber, 0.0) - line
        crest = 0.0
        k = miss > 0.0
        if k.any():
            if (hump[k] < 0.05).any() and float(miss[k & (hump < 0.05)].max()) > 0.25:
                return None, "its ramps do not reach over what passes below"
            k &= hump >= 0.05
            crest = float((miss[k] / hump[k]).max()) if k.any() else 0.0
        if 4.0 * crest / L + abs(z1 - z0) / L > max(GRADE[kind], abs(z1 - z0) / L + 0.005) and crest > 0.25:
            return None, "its ramps do not reach over what passes below"
        stand = tuple(p for p in st.piers if float(np.interp(p, s, line + crest * hump - ground.min(1))) > 1.2)
        if len(stand) == len(st.piers):
            break
        st.piers = stand
    joins = seams.approaches(t, r) if not path else {}
    st.levels = seams.profile(L, z0, z1, crest, joins)
    gap = st.underside(s) - need                           # as it will be drawn
    if gap[hump >= 0.05].min(initial=0.0) < -0.05:
        return None, "its ramps do not reach over what passes below"
    st.free = tuple((round(float(a), 2), round(float(z), 3)) for a, z, w in zip(s, need, gap) if np.isfinite(z) and w >= -0.05)
    st.id = names("footbridge" if path else "bridge")
    return st, ""


def _piers(s, block, L: float, span: float, most: float):
    """Metres along a bridge where its piers stand: the farthest free place within ``span``, else the next one, never
    ``most`` or more apart. None: it cannot be carried."""
    free = s[~block & (s > 2.5) & (s < L - 2.5)]
    if L <= span:
        return []
    out, at = [], 0.0
    n = max(1, int(math.ceil(L / span)))
    want = L / n
    while L - at > span * 1.15:
        f = free[free > at + 3.0]
        near = f[f <= at + span * 1.15]
        if len(near):
            p = float(near[np.abs(near - (at + want)).argmin()])
        elif len(f) and f[0] - at <= most and L - at > f[0] - at + 3.0:
            p = float(f[0])
        else:
            break
        out.append(p)
        at = p
    return out if L - at <= most and all(b - a <= most for a, b in zip([0.0, *out], [*out, L])) else None


def _beside(st, decks):
    """A bridge next to others on one level: None = it stands free, a narrower one that does, or () = there is no room."""
    r = st.road()
    q = r.line().xy[::4]
    worst = None
    for d in decks:
        o = d.road()
        rs, ro, ra, near = o.locate(q[:, 0], q[:, 1], far=st.half + d.half + APART)
        k = near & (ra <= 0.0)
        if not k.any():
            continue
        my = np.interp(np.arange(len(q))[k] / max(len(q) - 1, 1), np.linspace(0, 1, len(st.levels)), st.levels)
        k[k] = np.abs(o.z_centre(rs[k]) - my) < 3.0
        if k.any():
            room = float(np.abs(ro[k]).min()) - d.half - APART
            worst = room if worst is None else min(worst, room)
    if worst is None or worst >= st.half:
        return None
    over = st.half - worst
    look = dict(st.look)
    kind = R.kind_settings(look.get("kind", "road"))
    walk = float(look.get("walk", kind.get("walk", 0.0))) if float(look.get("kerb_h", kind.get("kerb_h", 0.0))) > 0 else 0.0
    side = max(st.side - over, 0.05)
    over -= st.side - side
    if over > 0 and walk > 0:
        less = min(over, walk - 0.4)
        look["walk"] = round(walk - max(less, 0.0), 3)
        over -= max(less, 0.0)
    if over > 1e-6:
        wide = float(look.get("width", 6.0))
        if 2 * over > 0.25 * wide:
            return ()
        look["width"] = round(wide - 2 * over - 0.01, 3)
    new = X.Bridge(**{**{k: getattr(st, k) for k in st.settings()}, "look": tuple(look.items()), "side": side})
    T._checked(new)
    return new


# ----------------------------------------------------------------------------------------------------------------- tunnels

def _tunnels(t, pl, g: _Ground, names, out: Extras) -> list:
    new: list = []
    done: dict = {}
    for n, e, _down in pl.raw.tunnels:
        tun = pl.tunnels[n]
        q = np.array(tun.points)
        p = q[0] if e == 0 else q[-1]
        for r in g.roads:
            for k in (0, 1):
                if r.joins[k] or np.hypot(*(np.array(r.points[-k]) - p)) > 0.8:
                    continue
                st = _one_mouth(t, g, r, k)
                if st is not None:
                    st.id = names("tunnel mouth")
                    if _made(st, out.tunnels, new):
                        st.on_ground(t)
                        done[n] = done.get(n, 0) + 1
                        c = np.array(st.points)
                        g.take([c], st.face + st.body + 1.0)
    for n, tun in enumerate(pl.tunnels):
        if tun.rail:
            out.leave("tunnel", tun.name or "a railway tunnel", "railway tunnels come later")
        elif not done.get(n):
            out.leave("tunnel", tun.name or "a tunnel", "a footpath" if tun.width < 3.0 else "no room for a way down to it")
        elif done[n] < sum(bool(g.inside(p[0], p[1], 4.0)) for p in (tun.points[0], tun.points[-1])):
            out.leave("tunnel", tun.name or "a tunnel", "one end has its mouth, at the other there is no room for a way down")
    return new


def _one_mouth(t, g: _Ground, r, k: int):
    ln = r.line()
    L = ln.length
    first = max([0.0, *(R._pin_s(r, int(i)) + ahead if k == 1 else L - R._pin_s(r, int(i)) + back
                        for i, _z, _x, _y, back, ahead, _f, _a in r.nodes)]) if r.nodes else 0.0
    if r.joins[1 - k]:
        first = max(first, 14.0)
    long = min(L - first - 2.0, 120.0)
    if long < 8.0:
        return None
    m = max(3, int(math.ceil(long / 6.0)) + 1)
    s = np.linspace(L - long, L, m) if k == 1 else np.linspace(long, 0.0, m)
    c, tg, _ = ln.at(s)
    z = r.z_centre(s)
    sg = 1.0 if k == 1 else -1.0
    end, d = c[-1], tg[-1] * sg
    beyond = end[None] + d[None] * np.arange(2.0, 9.0)[:, None]
    if not g.inside(beyond[:, 0], beyond[:, 1], 1.0).all():
        return None
    crown = np.asarray(t._bilinear(t.base, beyond[:, 0], beyond[:, 1]), float)
    if float(crown.max()) - float(z[-1]) < 3.2:
        return None                                        # nothing to go under: it would be a box on the ground
    look = {a: getattr(r, a) for a in STREET_LOOK}
    fine = max(3, int(math.ceil(long / 3.0)) + 1)
    lv = r.z_centre(np.linspace(s[0], s[-1], fine))
    st = X.TunnelMouth(points=tuple(map(tuple, c.tolist())), levels=tuple(float(v) for v in lv), look=tuple(look.items()),
                       dirs=(tuple(float(v) * sg for v in tg[0]), tuple(float(v) for v in d)), name=r.id)
    try:
        T._checked(st)
    except (T.TerrainError, ValueError):
        return None
    st.on_ground(t)
    # its walls stand beside this street only
    q = np.linspace(0.0, st.road().line().length, max(25, int(long)))
    for side in (1.0, -1.0):
        for o in (st.face + 0.3, st.face + st.body):
            w = st.road().place(q, np.full(len(q), side * o))
            down = np.maximum(np.asarray(t._bilinear(t.base, w[:, 0], w[:, 1]), float), t.height(w[:, 0], w[:, 1])) \
                - st.road().z_centre(q)
            deep = down > X.RAMP_WALL
            if (deep & ((g.at("street", w[:, 0], w[:, 1]) < 0.15) | g.on("house", w[:, 0], w[:, 1])
                        | (g.at("rail", w[:, 0], w[:, 1]) < 0.3) | g.on("wet", w[:, 0], w[:, 1]))).any():
                return None
            if ((down > 0.1) & (g.at("path", w[:, 0], w[:, 1]) < 0.3)).any():
                return None
    # … and so does the block over the dark
    a, o = np.meshgrid(np.arange(0.0, X.MOUTH + st.body + 1.0, 0.5), np.linspace(-1.0, 1.0, 15) * (st.face + st.body + 0.3))
    w = end[None] + d[None] * a.ravel()[:, None] + np.array([-d[1], d[0]])[None] * o.ravel()[:, None]
    x, y = w[:, 0], w[:, 1]
    if (g.on("house", x, y) | (g.at("rail", x, y) < 0.3) | g.on("wet", x, y) | (g.at("path", x, y) < 0.1)).any():
        return None
    for road, box in zip(g.roads, g.boxes):
        if road is r or box[0] > x.max() or box[2] < x.min() or box[1] > y.max() or box[3] < y.min():
            continue
        _s, ro, ra, near = road.locate(x, y, far=road.edge + 1.0)
        if (near & (ra <= 0.0) & (np.abs(ro) < road.edge + 0.15)).any():
            return None
    return st


# ------------------------------------------------------------------------------------------------------------ on the water

def _jetty_line(t, g: _Ground, q, wide: float, quays: list):
    """(points, the height at each end or None = open water, the water's level, does it reach land or a quay) of a jetty along a
    line of the map: its feet stand on the land, or its end meets the face of a finished quay, also when the map's line stops up
    to ``JETTY_REACH`` m short of either. None: no jetty."""
    a, b = q[0] - q[1], q[-1] - q[-2]
    q = np.vstack([q[0] + a / max(np.hypot(*a), 1e-9) * JETTY_REACH, q, q[-1] + b / max(np.hypot(*b), 1e-9) * JETTY_REACH])
    run = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    s = np.arange(0.0, run[-1] + 1e-6, 0.1)
    x, y = np.interp(s, run, q[:, 0]), np.interp(s, run, q[:, 1])
    own = (s >= JETTY_REACH - 1e-6) & (s <= run[-1] - JETTY_REACH + 1e-6)
    wet = g.on("wet", x, y) & g.inside(x, y)
    face = np.full(len(s), np.inf)                             # m to the nearest quay's face, < 0 on its wall and behind it
    head = np.zeros(len(s))
    for st in quays:
        _d, _s, w, e, _l = st._where(x, y)
        near = (e <= 0.0) & (w > -st.body) & (w < face)
        face, head = np.where(near, w, face), np.where(near, st.top, head)
    free = wet & (face > 0.0)
    if (free & own).sum() < 25:
        return None
    k0, k1 = (int(v) for v in np.nonzero(free & own)[0][[0, -1]])
    lv = float(g.on("level", x[free], y[free]).max())
    room = (g.at("street", x, y) >= wide / 2 + 0.3) & (g.at("wall", x, y) >= wide / 2)
    ends, at = [], []
    for k, way, first in ((k0, -1, int(np.nonzero(own)[0][0])), (k1, 1, int(np.nonzero(own)[0][-1]))):
        stop = k
        while 0 <= stop + way < len(s) and free[stop + way] and room[stop + way]:
            stop += way
        i = stop + way
        if not 0 <= i < len(s) or not room[i] or not g.inside(x[i], y[i]):
            at.append(first if free[first] else k)             # its head in open water
            ends.append(None)
        elif face[i] <= 0.0:
            f = face[stop] / max(face[stop] - face[i], 1e-9)
            at.append(stop + way * min(max(f, 0.0), 1.0))
            ends.append(float(head[i]))
        else:                                                  # its feet stand on the land
            far = 30 if (first - i) * way > 0 else 10
            while far > 0 and 0 <= i + way < len(s) and room[i + way] and not wet[i + way] and g.inside(x[i + way], y[i + way]):
                i, far = i + way, far - 1
            at.append(i)
            ends.append(float(t.height(x[i], y[i])))
    s0, s1 = (0.1 * float(v) for v in at)
    i0, i1 = int(math.ceil(s0 * 10)), int(s1 * 10)
    if s1 - s0 < 3.0 or (g.at("street", x[i0:i1 + 1], y[i0:i1 + 1]) < wide / 2 + 0.2).any():
        return None
    joined = any(z is not None for z in ends)
    ends = [None if z is None else z if z <= lv + 3.5 or face[int(round(v))] < 0.2 else lv + 3.5 for z, v in zip(ends, at)]
    k = (run > s0 + 0.5) & (run < s1 - 0.5)
    pts = np.array([[np.interp(v, run, q[:, 0]), np.interp(v, run, q[:, 1])] for v in (s0, s1)])
    return np.vstack([pts[:1], q[k], pts[1:]]), ends, lv, joined


def _jetties(t, pl, g: _Ground, names, out: Extras, quays: list = ()) -> list:
    new: list = []
    for tags, p, wide in pl.raw.jetties:
        for q, _own in P.clip_line(np.asarray(p, float), t.rect):
            if len(q) < 2 or P.length(q) < 3.0:
                continue
            got = _jetty_line(t, g, q, wide, quays)
            if got is None:
                continue
            pts, ends, lv, joined = got
            L = P.length(pts)
            high = [z for z in ends if z is not None]
            low = max(lv + 0.7, min(max(high, default=lv + 1.0), lv + 3.5))
            tops = tuple(float(z) if z is not None else float(max(low, max(high, default=low) - 0.08 * L)) for z in ends)
            if abs(tops[0] - tops[1]) > 0.16 * L or min(tops) < lv + 0.3:
                out.leave("jetty", tags.get("name") or "a jetty", "its ends lie too far apart in height")
                continue
            n = max(1, int(round(L / 5.0)))
            st = X.Bridge(points=tuple(map(tuple, pts.tolist())), levels=tops, carries="jetty", railing=False, side=0.0,
                          look=(("kind", "lane"), ("width", round(max(wide - 0.2, 1.0), 2)), ("shoulder", 0.0), ("camber", 0.0)),
                          depth=0.22, name=tags.get("name", ""), id=names("jetty"))
            try:
                T._checked(st)
            except (T.TerrainError, ValueError):
                st = None
            if st is None:
                continue
            long = st.road().line().length
            st.piers = tuple(float(v) for v in np.linspace(min(0.6, long / 4), long - min(0.6, long / 4), n + 1))
            if _made(st, out.jetties, new):
                if not joined:
                    out.leave("jetty", st.name or st.id, "made, but its ends reach no land and no quay in the map")
                st.on_ground(t)
                g.take([pts], wide / 2 + 0.5)
    return new


def _quays(t, pl, g: _Ground, names, out: Extras) -> list:
    raw = pl.raw
    new: list = []
    lines = [(np.asarray(p, float), False, True) for _g, p in raw.quays]
    lines += [(np.asarray(r, float), True, True) for _g, rings in raw.piers for r in rings]
    lines += [(np.asarray(p, float), closed, False) for p, closed in raw.shores]
    done: list = []
    runs: list = []
    body = A.BODY_CELLS * t.step
    x0, y0, x1, y1 = t.rect
    for p, closed, told in lines:
        if closed and len(p) > 2:
            p = np.vstack([p, p[:1]])
        if len(p) < 2:
            continue
        for q, _own in P.clip_line(p, (x0 + 1, y0 + 1, x1 - 1, y1 - 1)):
            if len(q) < 2 or P.length(q) < QUAY_LEAST:
                continue
            q = q[P.simplify(q, 0.3)]
            for part, side in _quay_runs(t, g, raw, q, told, done, body):
                done.append(part)
                runs.append((part if side == "right" else part[::-1], told))
    def free(line) -> bool:
        run = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
        if run[-1] < 0.1:
            return True
        x, y, nx, ny = _sides(line, np.arange(0.0, run[-1], 0.25), run)
        return bool(_wall_room(g, x, y, -nx, -ny, body).all())
    for part in _chained([q for q, _told in runs], free):
        made = list(_quay_pieces(t, g, part, "right", body))
        if len(made) == 1 and len(part) > 3 and math.hypot(*(part[0] - part[-1])) < 1.0:       # all round a pier
            made[0].closed, made[0].points = True, made[0].points[:-1]
        _meet(made)
        for st in made:
            st.id = names("quay")
            if _made(st, out.quays, new):
                st.on_ground(t)
                g.take([np.array(st.points)], body + 0.5)
    return new


def _meet(quays: list) -> list:
    """Tells every quay which other one goes on at its ends (``Quay.meets``): there its bed does not rise to a bank. The ones
    whose ends changed."""
    out = []
    rows = [st for st in quays if not st.closed]
    for st in rows:
        ends = []
        for p, k in ((st.points[0], -1), (st.points[-1], 0)):
            o = next((o for o in rows if o is not st and o.water == st.water and math.dist(o.points[k], p) < 0.05), None)
            ends.append(() if o is None else tuple(float(v) for v in o.points[-2 if k else 1]))
        if tuple(ends) != tuple(map(tuple, st.meets)):
            st.meets = tuple(ends)
            out.append(st)
    return out


def _chained(runs: list, free=lambda line: True, reach: float = 6.0) -> list:
    """Quay runs (the water to their right) whose ends all but meet, as one: at the corner where their lines cross, or straight
    across, when ``free(line)`` says that nothing stands there. (The map draws the shore and a pier each for
    itself; a gap between two walls would be a heap of sand.)"""
    runs = [np.asarray(q, float) for q in runs]
    k, no = 0, set()
    while k < len(runs):
        q = runs[k]
        best = None
        for i, p in enumerate(runs):
            if i != k and (d := math.hypot(*(p[0] - q[-1]))) <= reach and (best is None or d < best[0]) \
                    and (*q[-1], *p[0]) not in no:
                best = (d, i)
        if best is None:
            k += 1
            continue
        p = runs[best[1]]
        a, b = q[-1] - q[-2], p[1] - p[0]
        den = a[0] * b[1] - a[1] * b[0]
        mid = []
        if best[0] > 0.05 and abs(den) > 0.2 * math.hypot(*a) * math.hypot(*b):
            w = p[0] - q[-1]
            c = q[-1] + a * ((w[0] * b[1] - w[1] * b[0]) / den)
            if math.hypot(*(c - q[-1])) < reach and math.hypot(*(c - p[0])) < reach:
                mid = [c]
        if best[0] > 0.05 and not free(np.vstack([q[-1:], *[m[None] for m in mid], p[:1]])):
            no.add((*q[-1], *p[0]))
            continue
        one = np.vstack([q[:-1], *[m[None] for m in mid], p[1:]] if mid else [q, p[1:] if best[0] <= 0.05 else p])
        if min(best[1], k) == best[1]:
            runs[best[1]] = one
            del runs[k]
        else:
            runs[k] = one
            del runs[best[1]]
        k = 0
    return runs


def _sides(q, s, at):
    """Points along a line with the way to its left: (x, y, nx, ny)."""
    i = np.clip(np.searchsorted(at, s, side="right") - 1, 0, len(q) - 2)
    d = np.diff(q, axis=0)
    d = d / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None]
    f = (s - at[i])[:, None]
    p = q[i] + d[i] * f
    return p[:, 0], p[:, 1], -d[i, 1], d[i, 0]


def _quay_runs(t, g, raw, q, told: bool, done, body: float):
    """[(points, the water's side)] of the stretches of a line that are a quay: water on one side, on the other land that is a
    port's (or the map calls the line a quay), room for the wall, no street, rail or house on it."""
    at = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    s = np.arange(0.5, at[-1], 1.0)
    if len(s) < QUAY_LEAST:
        return
    x, y, nx, ny = _sides(q, s, at)
    far = max(2.5, 1.6 * t.step)
    kind = {}
    hard = {}                                                  # where something stands: such a gap is never closed
    for name, sg in (("left", 1.0), ("right", -1.0)):
        w = g.on("wet", x + sg * nx * far, y + sg * ny * far)
        lx, ly = x - sg * nx * far, y - sg * ny * far
        land = ~g.on("wet", lx, ly)
        ok = w & land
        if not told:
            paved = np.zeros(len(s), bool)
            for k in (far, far + 3.0):
                j, i = g.g.cell(x - sg * nx * k, y - sg * ny * k)
                paved |= raw.works[j, i] | raw.quay[j, i]
            ok &= paved
        hard[name] = ~_wall_room(g, x, y, sg * nx, sg * ny, body)
        ok &= ~hard[name]
        ok &= g.inside(x, y, 1.0)
        for p in done:                                          # (a line the map has twice: once)
            lo, hi = p.min(0) - 3, p.max(0) + 3
            near = (x > lo[0]) & (x < hi[0]) & (y > lo[1]) & (y < hi[1])
            if near.any():
                ok[near] &= X._to_line(x[near], y[near], p.tolist(), 3.0) > 2.0
        kind[name] = ok
    for name, ok in kind.items():
        ok = _closed(ok, 3, hard[name])
        for a, b in _runs(ok):
            if s[b] - s[a] + 1.0 < QUAY_LEAST:
                continue
            s0, s1 = max(float(s[a]) - 0.5, 0.0), min(float(s[b]) + 0.5, float(at[-1]))
            # A return projects past the end and further inland than the straight wall.
            # Check its whole footprint before keeping the last half metre by a street or rail.
            sg = 1.0 if name == "left" else -1.0
            along = np.array([-1., 1.]) * AS.RETURN_LENGTH
            while s1 - s0 >= QUAY_LEAST - .5:
                ends = np.array([s0, s1])
                ex, ey, dx, dy = _sides(q, ends, at)
                clear = _wall_room(g, ex + dy * along, ey - dx * along, sg * dx, sg * dy, (1 + AS.RETURN_BACK) * body)
                if clear.all():
                    yield _cut(q, at, s0, s1), name
                    break
                s0 += 0 if clear[0] else .75
                s1 -= 0 if clear[1] else .75


def _runs(m) -> list:
    e = np.diff(np.concatenate([[0], np.asarray(m, bool).astype(int), [0]]))
    return [(int(a), int(b) - 1) for a, b in zip(np.nonzero(e == 1)[0], np.nonzero(e == -1)[0])]


def _wall_room(g, x, y, nx, ny, body: float):
    """Per place: is the strip of the wall (the water towards ``nx, ny``) free of streets, rails, houses, other pieces?"""
    ok = np.ones(np.shape(x), bool)
    for k in np.arange(0.0, body + 0.6, 0.5):
        a, b = x - nx * k, y - ny * k
        ok &= (g.at("street", a, b) > 0.3) & (g.at("rail", a, b) > 0.2) & ~g.on("house", a, b) & ~g.on("busy", a, b)
    return ok


def _closed(m, n: int, never):
    """Gaps of up to ``n`` samples filled (a corner, a drawing slip) where nothing of ``never`` lies in them."""
    m = m.copy()
    for a, b in _runs(~m):
        if a > 0 and b < len(m) - 1 and b - a + 1 <= n and not never[a:b + 1].any():
            m[a:b + 1] = True
    return m


def _cut(q, at, s0: float, s1: float) -> np.ndarray:
    ends = [[np.interp(v, at, q[:, 0]), np.interp(v, at, q[:, 1])] for v in (s0, s1)]
    k = (at > s0 + 0.4) & (at < s1 - 0.4)
    return np.vstack([ends[0], q[k], ends[1]])


def _quay_pieces(t, g, p, side: str, body: float):
    """A quay line as pieces with one level top each."""
    at = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    if at[-1] < QUAY_LEAST - 0.5:
        return
    s = np.arange(0.5, at[-1], 1.0)
    x, y, nx, ny = _sides(p, s, at)
    sg = 1.0 if side == "left" else -1.0
    q = [(x - sg * nx * k, y - sg * ny * k) for k in (body, body + 1.5, body + 3.0)]
    land = np.stack([np.where(g.on("wet", a, b), np.nan, np.asarray(t.height(a, b), float)) for a, b in q])
    dry = np.isfinite(land).any(0)                           # (round a corner it may look into the water)
    if not dry.any():
        return
    land = np.interp(s, s[dry], np.nanmedian(land[:, dry], axis=0))
    if float(np.subtract(*np.percentile(land, (94, 6)))) > QUAY_STEP and at[-1] >= 2 * QUAY_LEAST:
        n, k = len(land), np.arange(1, len(land))                    # (where the two sides are each as level as can be)
        c1, c2 = np.cumsum(land), np.cumsum(land * land)
        off = c2[:-1] - c1[:-1] ** 2 / k + (c2[-1] - c2[:-1]) - (c1[-1] - c1[:-1]) ** 2 / (n - k)
        least = int(QUAY_LEAST)
        off[:least - 1] = off[n - least:] = np.inf
        best = int(off.argmin()) + 1
        if np.isfinite(off[best - 1]) and abs(float(land[:best].mean() - land[best:].mean())) > 0.6 * QUAY_STEP:
            yield from _quay_pieces(t, g, _cut(p, at, 0.0, float(best)), side, body)
            yield from _quay_pieces(t, g, _cut(p, at, float(best), float(at[-1])), side, body)
            return
    out = [2.5, 4.0, 6.0]
    w = [g.on("wet", x + sg * nx * k, y + sg * ny * k) for k in out]
    lv = np.where(w[0], g.on("level", x + sg * nx * out[0], y + sg * ny * out[0]), np.nan)
    if not np.isfinite(lv).any():
        return
    level = float(np.nanmedian(lv))
    bed = np.where(w[2], np.asarray(t.height(x + sg * nx * out[2], y + sg * ny * out[2]), float), np.nan)
    deep = level - float(np.nanmedian(bed)) if np.isfinite(bed).any() else 1.5
    top = max(float(np.median(land)), level + 0.6)
    deep = min(max(deep, 1.0), 12.0)
    room = 99.0                                               # m to the other bank or a pier: nothing is dug away there
    for k in np.arange(3.0, 60.0, 1.0):
        a, b = x + sg * nx * k, y + sg * ny * k
        if (g.on("wet", a, b) | ~g.inside(a, b)).mean() <= 0.95:
            room = float(k)
            break
    # the berth's far side is a slope of ``bank`` m out per metre up: all of it stays in the water
    deep = min(deep, (room - 2.5) / A.Quay.bank - (top - level))
    if deep < 0.4:
        return                                                # (a ditch: today's bank)
    berth = float(np.clip(room - 1.5 - A.Quay.bank * (top - level + deep), 1.0, 20.0))
    st = A.Quay(points=tuple(map(tuple, p.tolist())), water=side, top=round(top, 3), level=round(level, 3),
                depth=round(top - level + deep, 3), berth=berth, apron=3.0,
                bollards=20.0 if top - level < 6 else 25.0, fenders=10.0 if deep > 1.8 else 0.0, ladders=30.0,
                kerb=0.2 if deep > 1.8 else 0.0)
    try:
        T._checked(st)
    except (T.TerrainError, ValueError):
        q = p[P.simplify(p, 1.0)]
        if len(q) == len(p):
            return
        st.points = tuple(map(tuple, q.tolist()))
    yield st


# --------------------------------------------------------------------------------------------------- fences, walls, hedges

def style_of(what: str, tags: dict, works: bool) -> tuple:
    """("mesh" | "palisade" | a ``extra_pieces.STYLES``, height m, thickness m or 0) for a line the map calls ``what``."""
    from . import real_water as PW

    v = " ".join(str(tags.get(k, "")) for k in ("fence_type", "wall", "material")).lower().replace(";", " ").split()
    h = PW.metres(tags.get("height"))
    h = None if h is None or not 0.3 <= h <= 8.0 else h
    if what == "hedge":
        chosen = BK.of_map(tags, "hedge") or "hedge"
        return chosen, h or BK.kinds()[chosen].high, 0.0
    if what == "wall":
        chosen = BK.of_map(tags, "wall")
        if chosen:
            return chosen, h or BK.kinds()[chosen].high, 0.0
    if what in WALLS:
        style = "stone" if {"stone", "dry_stone", "flint", "rock"} & set(v) else \
            "concrete" if {"concrete", "concrete_block", "gabion", "noise_barrier"} & set(v) else WALLS[what]
        if what == "retaining_wall":
            return style, h or 0.6, 0.45
        return style, h or (4.0 if what == "city_wall" else 1.8), 1.2 if what == "city_wall" else 0.0
    if named := BK.of_map(tags, "fence"):
        if (BK.kinds()[named].defaults or named in ("bars", "iron_low_wall", "pales", "ranch", "boards_lying", "weld_mesh", "picket")) and "railing" not in v:
            return named, h or BK.kinds()[named].high, 0.0
    if BARS & set(v):
        return "palisade", h or 1.6, 0.0
    if METAL & set(v) or works:
        return "mesh", h or (2.0 if works else 1.4), 0.0
    return "wood", h or 1.2, 0.0


def _fences(t, pl, g: _Ground, names, out: Extras) -> list:
    raw = pl.raw
    new: list = []
    x0, y0, x1, y1 = t.rect
    rows = sorted(raw.fences, key=lambda e: -P.length(e[2]) if len(e[2]) > 1 else 0.0)
    for what, tags, p, mid in rows:
        if mid in raw.removed_fences:
            out.removed_fences.add(mid)
            continue
        p = np.asarray(p, float)
        if what not in ("fence", *WALLS):                      # (guard rails, handrails, the wall under a terrace: 0629e's …)
            out.cut += P.length(p) if len(p) > 1 else 0.0
            continue
        for q, _own in P.clip_line(p, (x0 + 1, y0 + 1, x1 - 1, y1 - 1)):
            if len(q) < 2 or P.length(q) < 1.5:
                continue
            q = _tidy_line(q)
            if len(q) < 2:
                continue
            j, i = g.g.cell(q[:, 0], q[:, 1])
            style, h, wide = style_of(what, tags, bool(raw.works[j, i].mean() > 0.4))
            number = zlib.crc32(np.round(q, 2).tobytes()) & 0x7fffffff
            district, year = fence_rules.district(tags)
            if raw.works[j, i].mean() > .4 and district == "new estate":
                district = "industry"
            side = tags.get("side")
            if side not in ("street", "side", "back", "water"):
                side = "street" if g.at("street", *q.T).min() < 3. else "back"
            choice = fence_rules.choose(tags.get("addr:country") or g.country, district, side, year, number,
                                        tags.get("addr:street", ""))
            if what == "fence" and not (tags.get("material") or tags.get("fence_type")):
                if BK.kinds()[choice["style"]].family == "fence" and (g.country or district != "new estate"):
                    style = choice["style"]
            if what != "city_wall" and not tags.get("height"):
                h = choice["height"]
            thick = wide or X.WIDE.get(style, 0.05)
            for part, gates in _open_at(g, q, thick / 2 + 0.25, out):
                pts = tuple(map(tuple, part.tolist()))
                word = {"hedge": "hedge", "brick": "wall", "stone": "wall", "concrete": "wall"}.get(style, "fence")
                st = A.Fence(points=pts, style=style, height=h, gates=gates, id=names(word)) if style in A.FENCES else \
                    X.Barrier(points=pts, style=style, height=h, width=wide, gates=gates, id=names(word),
                              number=number, season="scene", age=choice["age"],
                              details=choice["details"] if style == choice["style"] else {})
                if _made(st, out.fences, new):
                    out.fence_sources[st.id] = mid
                    g.take([part], max(thick, 0.55 + 0.45 * t.step))    # (no point of the grid may miss it)
    return new


def _tidy_line(q) -> np.ndarray:
    q = q[np.concatenate([[True], np.hypot(*np.diff(q, axis=0).T) > 0.05])]
    if len(q) > 2:
        q = q[P.simplify(q, 0.08)]
    return q


def _open_at(g: _Ground, q, clear: float, out: Extras):
    """[(points, gates)] of a fence's line: cut out where a street, a house, the rails or water lie, with a gate where a street or
    path goes straight through a straight stretch."""
    at = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    s = np.unique(np.concatenate([np.arange(0.0, at[-1], 0.25), [at[-1]]]))
    x, y = np.interp(s, at, q[:, 0]), np.interp(s, at, q[:, 1])
    way = (g.at("street", x, y) < clear) | (g.at("path", x, y) < clear)
    no = (g.at("rail", x, y) < clear) | g.on("house", x, y) | (g.at("wall", x, y) < max(clear - 0.2, 0.35)) | g.on("wet", x, y) \
        | g.on("busy", x, y)
    # Reserve both faces, including the foliage on wide hedges.
    tangent = np.column_stack([np.gradient(x), np.gradient(y)])
    normal = tangent[:, ::-1] * [-1, 1] / np.maximum(np.linalg.norm(tangent, axis=1, keepdims=True), 1.e-8)
    for sign in (-1, 1):
        u, v = (normal * sign * clear).T
        no |= g.on("house", x + u, y + v) | g.on("wet", x + u, y + v)
    parts: list = []                                           # [s0, s1, [(middle, width)]]
    bad = way | no
    runs = _runs(~bad)
    out.cut += float(bad.sum()) * 0.25
    for a, b in runs:
        s0, s1 = float(s[a]), float(s[b])
        if parts:
            last = parts[-1]
            i0, i1 = int(np.searchsorted(s, last[1])), a
            gap = s0 - last[1]
            if 0 < gap <= 14.0 and not no[i0 + 1:i1].any() and _gate_fits(at, last[1], s0):
                last[2].append((s0 - gap / 2, gap))
                last[1] = s1
                continue
        parts.append([s0, s1, []])
    while parts:
        s0, s1, gates = parts.pop(0)
        if s1 - s0 < 1.0:
            continue
        part = _cut(q, at, s0, s1)
        n = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(part, axis=0).T))])
        got = []
        for k, (m, w) in enumerate(gates):
            v = m - s0
            i = int(np.clip(np.searchsorted(n, v, side="right") - 1, 0, len(n) - 2))
            fits = v - w / 2 > n[i] + 0.01 and v + w / 2 < n[i + 1] - 0.01
            how = _leaves(g, part, n, v, w, i) if fits else None
            if how is None:                                    # no gate can stand open there: the fence has a gap
                parts[:0] = [[s0, m - w / 2, gates[:k]], [m + w / 2, s1, gates[k + 1:]]]
                break
            got.append((round(float(v), 4), round(float(w), 4), *how))
        else:
            yield part, tuple(got)


def _gate_fits(at, a: float, b: float) -> bool:
    i = int(np.clip(np.searchsorted(at, a, side="right") - 1, 0, len(at) - 2))
    return a - 0.2 >= at[i] and b + 0.2 <= at[i + 1]


def _leaves(g: _Ground, p, at, m: float, w: float, i: int) -> tuple | None:
    """How a gate stands open without reaching into the way through it: a leaf pushed along the fence, else swung aside; None:
    neither has room."""
    d = (p[i + 1] - p[i]) / (at[i + 1] - at[i])

    def blocked(x, y) -> bool:
        return bool((g.at("street", x, y) < 0.05).any() or (g.at("path", x, y) < 0.05).any() or g.on("house", x, y).any()
                    or g.on("wet", x, y).any())
    after, before = at[i + 1] - m - w / 2, m - w / 2 - at[i]
    if max(after, before) >= w + 0.05:                         # (``area_shapes.gate`` pushes it to where the fence is longer)
        v = m + (w if after >= before else -w) + np.linspace(-w / 2 - 0.1, w / 2 + 0.1, max(8, int(w / 0.3))) - at[i]
        if not blocked(p[i][0] + d[0] * v + d[1] * 0.12, p[i][1] + d[1] * v - d[0] * 0.12):
            return "slide", 1.0                                # (not into the next gate's way)
    n = 2 if w > 3.0 else 1
    long = np.linspace(0.0, w / n, 8)
    for v in (m - w / 2, m + w / 2)[:n]:
        c = p[i] + d * (v - at[i])
        if blocked(c[0] - d[1] * long, c[1] + d[0] * long):
            return None
    return "swing", 1.0


# ----------------------------------------------------------------------------------------------------------------- gardens

def _gardens(t, pl, g: _Ground, names, out: Extras) -> list:
    raw = pl.raw
    new: list = []
    homes = []
    for h in raw.houses:
        kind = str(h.thing.tags.get("building", h.thing.what)).lower()
        if kind not in HOMES or not HOME_AREA[0] <= abs(P.area(h.ring)) <= HOME_AREA[1]:
            continue
        if kind == "yes" and (h.thing.tags.get("shop") or h.thing.tags.get("amenity") or h.thing.tags.get("office")):
            continue
        homes.append(h)
    if not homes or not g.roads:
        return new
    C = np.array([h.ring.mean(0) for h in homes])
    keep = ~(raw.works[g.g.cell(C[:, 0], C[:, 1])] | raw.kept[g.g.cell(C[:, 0], C[:, 1])] | raw.quay[g.g.cell(C[:, 0], C[:, 1])])
    spots, edge = [], []
    for r in g.roads:
        if r.kind == R.MOTORWAY:
            continue
        ln = r.line()
        s = np.arange(0.0, ln.length + 2.0, 4.0).clip(0.0, ln.length)
        spots.append(ln.at(s)[0])
        edge.append(np.full(len(s), r.edge))
    if not spots:
        return new
    spots, edge = np.vstack(spots), np.concatenate(edge)
    free_of = (g.street < 0.9) | (g.path < 0.5) | (g.rail < 1.5) | (g.wall < 0.7) | g.wet | g.busy | raw.works | raw.kept | raw.quay
    g.taken = free_of
    g.edges = np.full(g.g.shape, np.inf, np.float32)         # m to a garden's hedge or fence
    for n in np.nonzero(keep)[0].tolist():
        h = homes[n]
        d = np.hypot(*(spots - C[n]).T) - edge
        k = int(d.argmin())
        if d[k] > STREET_NEAR:
            continue
        st = _one_garden(t, g, h, C[n], spots[k])
        if st is None:
            continue
        st.id = names("garden")
        if _made(st, out.gardens, new):
            rs, cs, m = P.fill(g.g, [np.array(st.outline)])
            g.taken[rs, cs] |= m
            for e in st.edges:
                e = np.array(e)
                if len(e) > 1:
                    # Only the strip around this hedge can change. Keep the
                    # original grid alignment and the same distance calculation.
                    rs, cs = g.g.window(*(e.min(0) - 3.0), *(e.max(0) + 3.0))
                    old = g.edges[rs, cs]
                    if old.size:
                        origin = (g.g.origin[0] + cs.start * g.g.step, g.g.origin[1] + rs.start * g.g.step)
                        local = P.Grid(origin, g.g.step, old.shape)
                        np.minimum(old, P.near(local, e[:-1], e[1:], 3.0), out=old)
    return new


def _apart(g: _Ground, line) -> list:
    """A hedge's line without the stretches where a neighbour's stands already or a path runs."""
    q = np.array(line, float)
    if len(q) < 2:
        return []
    at = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    s = np.arange(0.0, at[-1] + 0.25, 0.25).clip(0.0, at[-1])
    x, y = np.interp(s, at, q[:, 0]), np.interp(s, at, q[:, 1])
    free = (g.at("edges", x, y) >= 0.85) & (g.at("path", x, y) >= 0.4)
    if free.all():
        return [line]
    return [[(round(float(x), 3), round(float(y), 3)) for x, y in _cut(q, at, float(s[a]), float(s[b]))]
            for a, b in _runs(free) if s[b] - s[a] >= 1.0]


def _one_garden(t, g: _Ground, h, c, street):
    """A garden for one house: behind it as deep and as wide as it is free, open to the street, a path to the door."""
    cs, sn, u0, v0, u1, v1 = P.box_of(h.ring)
    ax = np.array([[cs, sn], [-sn, cs], [-cs, -sn], [sn, -cs]])
    half = np.array([(u1 - u0) / 2, (v1 - v0) / 2, (u1 - u0) / 2, (v1 - v0) / 2])
    mid = P.turn_back([((u0 + u1) / 2, (v0 + v1) / 2)], cs, sn)[0]
    k = int((ax @ (street - mid)).argmax())
    f, hf, r, hr = ax[k], float(half[k]), ax[(k + 3) % 4], float(half[(k + 1) % 4])     # to the front, to its right
    seed = zlib.crc32(np.round(mid, 1).tobytes())
    pick = np.random.default_rng(seed).random(8)
    block = np.random.default_rng(zlib.crc32(np.floor(mid / 70.0).astype(np.int64).tobytes())).random(4)

    def free(a0, a1, b0, b1) -> bool:
        """Is the piece a0 … a1 m to the front, b0 … b1 m to the right of the house's middle free?"""
        a = np.linspace(a0, a1, max(2, int((a1 - a0) / 0.8) + 1))
        b = np.linspace(b0, b1, max(2, int((b1 - b0) / 0.8) + 1))
        q = mid[None, None] + a[:, None, None] * f + b[None, :, None] * r
        x, y = q[..., 0], q[..., 1]
        return bool(g.inside(x, y, 1.5).all()) and not g.on("taken", x, y).any()
    want = 6.0 + 9.0 * pick[0]
    off_wall = 0.8 + 0.75 * t.step                            # (the mask round the house itself reaches this far)
    deep, near = 0.0, hf + off_wall
    while deep < want and free(-near - deep - 1.0, -near - deep, -hr, hr):
        deep += 1.0
    if deep < 3.0:
        return None
    back = near + deep
    side = {}
    for sg in (1.0, -1.0):
        w = 0.0
        while w < 3.5 and free(-back, hf * 0.4, *sorted((sg * (hr + off_wall + w), sg * (hr + off_wall + 0.5 + w)))):
            w += 0.5
        side[sg] = hr + off_wall + w if w > 0 else hr
        if w == 0.0 and not free(-back, -near, *sorted((sg * hr * 0.5, sg * hr))):
            return None

    def at(a, b):
        q = mid + f * a + r * b
        return (round(float(q[0]), 3), round(float(q[1]), 3))
    R_, L_ = side[1.0] - 0.25, -side[-1.0] + 0.25
    back -= 0.25
    front = hf * 0.4
    ring = (at(-back, L_), at(-back, R_), at(front, R_), at(front, L_))
    if P.area(np.array(ring)) < 0:
        ring = ring[::-1]
    lw, rw = side[-1.0] > hr + 1.0, side[1.0] > hr + 1.0
    # its hedge: from beside the house round the back; where the neighbour's stands already, that one does for both
    def shared(b, a0, a1) -> bool:
        a = np.linspace(a0, a1, 12)
        q = mid[None] + f[None] * a[:, None] + r[None] * b
        return bool((g.at("edges", q[:, 0], q[:, 1]) < 2.2).mean() > 0.6)
    rows = []
    for b, wide, sg in ((L_, lw, -1.0), (R_, rw, 1.0)):
        if shared(b, -back, -hf):
            rows.append([])
        elif wide and abs(b) - hr > 2.2:                       # (back to the house, with a way through beside its wall)
            rows.append([at(front, sg * (hr + 1.1)), at(front, b)])
        else:
            rows.append([at(front if wide else -hf - 0.1, b)])
    b_ = np.linspace(L_, R_, 12)
    q = mid[None] - f[None] * back + r[None] * b_[:, None]
    if (g.at("edges", q[:, 0], q[:, 1]) < 1.6).mean() > 0.6:         # (back to back with another garden: its hedge does for both)
        lines = [[*row, at(-back + 0.6, b)] for row, b in ((rows[0], L_), (rows[1], R_)) if row]
    else:
        lines = [[*rows[0], at(-back, L_), at(-back, R_), *rows[1][::-1]]]
    tags = h.thing.tags
    neighbourhood, year = fence_rules.district(tags)
    street_id = tags.get("addr:street") or tuple(np.floor(mid / 70.).astype(int))
    water_side = any(g.on("wet", *(q - f * distance).T).any() for distance in (1., 2., 3.))
    choice = fence_rules.choose(tags.get("addr:country") or g.country, neighbourhood,
                                "water" if water_side else "back", year, seed, street_id)
    style = "none" if block[0] >= .8 and pick[1] >= .2 else choice["style"]
    lines = [part for e in lines for part in _apart(g, e)]
    for e in lines if style != "none" else ():
        e = np.array(e)
        n = np.linspace(0.0, 1.0, max(12, int(P.length(e) / .25)))[:, None, None]
        clear = max(.5, X.WIDE[style] / 2 + .2)
        normal = np.diff(e, axis=0)[:, ::-1] * [-1., 1.]
        normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1.e-8)
        row = e[:-1][None] * (1 - n) + e[1:][None] * n
        if any(g.on("wet", *(row + normal * sign * clear).reshape(-1, 2).T).any() for sign in (-1, 1)):
            return None
        e = row.reshape(-1, 2)
        if (g.at("street", *e.T) < clear).any() or (g.at("wall", *e.T) < clear).any() or g.on("wet", *e.T).any():
            return None
    high = choice["height"]
    # the path: from the front door straight to the pavement
    off = float((0.0, 0.3, -0.3)[int(pick[3] * 3)]) * hr
    door = (*at(hf, off), float(f[0]), float(f[1]))
    s = np.arange(0.0, 20.0, 0.1)
    q = mid[None] + f[None] * (hf + 0.05 + s)[:, None] + r[None] * off
    d = g.at("street", q[:, 0], q[:, 1])
    hit = np.nonzero(d < 0.62)[0]                            # (its corners stay off the pavement at a slant)
    path: tuple = ()
    if len(hit) and 1.0 < s[hit[0]] <= 16.0:
        n = int(hit[0])
        ok = True
        for o in (-0.7, 0.0, 0.7):
            e = q[int(1.5 / 0.1) if n > 25 else 0:n + 1] + r[None] * o
            ok &= not (g.on("house", e[10:, 0], e[10:, 1]).any() or g.on("wet", e[:, 0], e[:, 1]).any()
                       or (g.at("path", e[:, 0], e[:, 1]) < 0.0).any() or g.on("busy", e[:, 0], e[:, 1]).any()
                       or (g.at("rail", e[:, 0], e[:, 1]) < 0.3).any() or (g.at("street", e[:, 0], e[:, 1]) < 0.06).any())
        if ok:
            path = (tuple(np.round(q[0], 3).tolist()), tuple(np.round(q[n], 3).tolist()))
    shed: tuple = ()
    if pick[4] < 0.4 and deep >= 6.0 and R_ - L_ > 6.5:
        w, dp = 2.0 + pick[5], 1.6 + 0.6 * pick[6]
        sg = 1.0 if pick[7] < 0.5 else -1.0
        b = (R_ - w / 2 - 0.7) if sg > 0 else (L_ + w / 2 + 0.7)
        shed = (*at(-back + dp / 2 + 0.7, b), round(math.degrees(math.atan2(-r[1], -r[0])), 3), round(w, 2), round(dp, 2))
    return X.Garden(outline=ring, edges=tuple(map(tuple, lines)) if style != "none" else (), style=style, height=round(high, 2), path=path,
                    shed=shed, door=door, season="scene", age=choice["age"], details=choice["details"])
