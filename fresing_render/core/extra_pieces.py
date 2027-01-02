"""The pieces that make a real place look lived in (task 1015a): bridge, tunnel mouth, wall / hedge, garden – and what each
looks like. No Blender. ``core/place_extras.py`` puts them down from a map; quays and wire fences are ``core/area_pieces.py``'s.

Each is a stamp of the terrain (``area_pieces.Piece``), so it is saved with it, can be changed or taken away one by one, and
"what you changed" (``place_fit.changed``) sees it. ``shape(t, piece)`` gives what is drawn, for the quays and fences too:
``Shape`` – points, faces, uv in metres, a look per face (``LOOKS`` or ``area_shapes.KINDS``). A bridge brings a road of its
own (``road``) for its ribbon: the same asphalt, kerbs and lines as the street it carries on."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import area_pieces as A
from . import area_shapes as AS
from . import barrier_kinds as BK
from . import place_seams as seams
from . import road_decks as D
from . import road_look as RL
from . import roads as R
from . import terrain as T

# look: id, words, colour. The first three are a street's own (``roads.MAT_ASPHALT`` …)
LOOKS = (
    ("road", "asphalt", (0.06, 0.06, 0.06)),
    ("road_kerb", "kerb stones", (0.36, 0.35, 0.33)),
    ("road_walk", "pavement", (0.29, 0.28, 0.265)),
    ("deck", "concrete of a bridge", (0.36, 0.355, 0.34)),
    ("steel", "railing, galvanised steel", (0.45, 0.46, 0.46)),
    ("stone", "stone pitching under the bridge", (0.33, 0.31, 0.27)),
    ("planks", "planks of a jetty or a footbridge", (0.30, 0.25, 0.20)),
    ("wood", "wooden fence or shed", (0.27, 0.19, 0.12)),
    ("hedge", "hedge", (0.055, 0.10, 0.028)),              # a project from before 1015f
    ("cement", "wall, concrete", (0.42, 0.41, 0.39)),
    ("coping", "coping of a wall", (0.47, 0.46, 0.43)),
    ("slabs", "garden path", (0.40, 0.385, 0.355)),
    ("felt", "roof of a shed", (0.075, 0.075, 0.08)),
    ("dark", "the dark in a tunnel", (0.004, 0.004, 0.005)),
    *BK.looks(),                                             # … and what the kinds of fences, walls and hedges are made of (1015f)
)
LOOK_IDS = tuple(k[0] for k in LOOKS)
_NO = {k: 100 + i for i, k in enumerate(LOOK_IDS)}          # what ``road_decks.Mesh`` counts faces by here
_OF = {**{100 + i: k for i, k in enumerate(LOOK_IDS)}, D.MAT_CONCRETE: "deck", RL.MAT_PAINT: "steel",
       R.MAT_ASPHALT: "road", R.MAT_KERB: "road_kerb", R.MAT_WALK: "road_walk"}
STYLES = tuple(BK.kinds())                                   # task 1015f: one file a kind in ``barrier_kinds``
STYLE_WORDS = {k.id: k.name for k in BK.kinds().values()}
WIDE = {k.id: k.wide for k in BK.kinds().values()}           # m, a barrier's own when it says 0
CARRIES = ("road", "path", "jetty")
BEAM = 0.35               # m: a bridge's edge beam, outside its road
BEAM_UP = 0.16
RAMP_WALL = 0.25          # m: a cutting shallower than this has no wall
MOUTH = 2.0               # m the dark goes in
MOUTH_HIGH = 4.7          # m free height of a tunnel mouth


@dataclass
class Shape:
    """What is drawn: ``co`` (N x 3), ``uv`` (N x 2, metres), ``loops`` (faces' corners), ``total`` (corners per face), ``look``
    (per face its number in ``looks``), ``smooth`` per face. ``mark`` / ``wear`` per point and ``road`` for a bridge's ribbon. ``tint`` (N x 3, None = none): what ``barrier_kinds``' looks read per point."""
    co: np.ndarray
    uv: np.ndarray
    loops: np.ndarray
    total: np.ndarray
    look: np.ndarray
    looks: list
    smooth: np.ndarray
    road: object = None
    mark: np.ndarray | None = None
    wear: np.ndarray | None = None
    tint: np.ndarray | None = None
    level: str = BK.NORMAL


BK_LOOKS = frozenset(k for k, *_ in BK.looks())              # (their flat faces share no points: smooth shading leaves them flat)


def _shape(m: dict | None, road=None, smooth=BK_LOOKS) -> Shape | None:
    """``roads.mesh``'s / ``road_decks.Mesh.arrays``' numbers as a ``Shape``."""
    if m is None:
        return None
    q, tr = m["faces"], m.get("tris", np.zeros((0, 3), np.int64))
    mats = np.concatenate([m["mat"], m.get("tri_mat", np.zeros(0, np.int64))]).astype(np.int64)
    used = sorted(set(mats.tolist()))
    looks = [_OF[k] for k in used]
    look = np.searchsorted(used, mats)
    n = len(m["co"])
    return Shape(m["co"], m["uv"], np.concatenate([q.ravel(), tr.ravel()]).astype(np.int64),
                 np.concatenate([np.full(len(q), 4), np.full(len(tr), 3)]).astype(np.int64), look, looks,
                 np.isin(look, [i for i, k in enumerate(looks) if k in smooth]), road,
                 m.get("mark", np.zeros(n)), m.get("wear", np.zeros(n)), m["colour"] if any(k in BK_LOOKS for k in looks) else None)


# --------------------------------------------------------------------------------------------------- shared by the pieces

def _tuples(v, what: str, wide: int, least: int = 0) -> tuple:
    try:
        out = tuple(tuple(A._num(c, what, -1e6, 1e6) for c in p) for p in v)
    except TypeError:
        raise A.AreaError(f"{what}: numbers are missing") from None
    if len(out) < least or any(len(p) != wide for p in out):
        raise A.AreaError(f"{what}: at least {least} rows of {wide} numbers")
    return out


def _seg(X, Y, a, b):
    """(metres along a-b, metres to its left, its length)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = max(math.hypot(dx, dy), 1e-9)
    dx, dy = dx / L, dy / L
    return (X - a[0]) * dx + (Y - a[1]) * dy, (Y - a[1]) * dx - (X - a[0]) * dy, L


def _to_line(X, Y, pts, far: float):
    """Metres from the points to a line of straight pieces (inf beyond ``far``)."""
    X, Y = np.asarray(X, float), np.asarray(Y, float)
    d = np.full(X.shape, np.inf)
    for a, b in zip(pts[:-1], pts[1:]):
        near = (X >= min(a[0], b[0]) - far) & (X <= max(a[0], b[0]) + far) & (Y >= min(a[1], b[1]) - far) \
            & (Y <= max(a[1], b[1]) + far)
        if near.any():
            u, v, L = _seg(X[near], Y[near], a, b)
            d[near] = np.minimum(d[near], np.hypot(u - np.clip(u, 0.0, L), v))
    return d


def _bbox(pts, by: float) -> tuple:
    q = np.asarray(pts, float).reshape(-1, 2)
    return (float(q[:, 0].min()) - by, float(q[:, 1].min()) - by, float(q[:, 0].max()) + by, float(q[:, 1].max()) + by)


class _OnRoad(A.Piece):
    """A piece along a line with heights: it asks a road of its own (never on the terrain) for places and heights."""

    def joins(self) -> bool:
        t = self._on() if self._on is not None else None
        return getattr(t, "detail_seams", True)

    def road(self) -> R.Road:
        key = (self.points, self.levels, self.dirs, self.look)
        if getattr(self, "_road_key", None) != key:
            look = dict(self.look)
            kind = look.pop("kind", "road")
            r = R.Road(points=self.points, id=self.id, **{**R.kind_settings(kind), **look, "kind": kind, "surface": "ribbon"})
            r.levels, r.dirs = self.levels, tuple((*d[:2], 0.0) if d else () for d in self.dirs)
            r.reach = 0.0
            T._checked(r)
            self._road, self._road_key = r, key
        return self._road

    def _check_line(self, what: str) -> None:
        self.points = _tuples(self.points, f"{what}'s line", 2, 2)
        self.levels = tuple(A._num(v, f"{what}'s height", -T.HEIGHT_MAX, T.HEIGHT_MAX) for v in self.levels)
        if len(self.levels) < 2:
            raise A.AreaError(f"{what} needs its heights")
        if len(tuple(self.dirs)) != 2:
            raise A.AreaError(f"{what} has two ends")
        self.dirs = tuple(tuple(A._num(v, f"{what}'s direction", -1.0, 1.0) for v in d) for d in self.dirs)
        self.look = tuple((str(k), v) for k, v in self.look)
        try:
            self.road()
        except TypeError:
            raise A.AreaError(f"{what} has a street this version of the app does not know") from None

    def areas(self):
        ln = self.road().line()
        n = max(1, int(math.ceil(ln.length / 24.0)))
        cut = np.linspace(0, len(ln.xy) - 1, n + 1).astype(int)
        return [_bbox(ln.xy[a:b + 1], self.reach_out) for a, b in zip(cut[:-1], cut[1:])]

    def bounds(self):
        return _bbox(self.road().line().xy, self.reach_out)


# ------------------------------------------------------------------------------------------------------------- the bridge

@T.stamp_kind("bridge")
@dataclass
class Bridge(_OnRoad):
    """A bridge along ``points`` with its road's surface at ``levels`` (evenly along it), ``depth`` m deep, piers at ``piers``
    (metres along it). ``carries`` "road" (a ribbon with ``look`` = the settings of the street it carries on), "path" (a
    footbridge) or "jetty" (planks on piles over the water, no railing). ``side`` m between the road's edge and the beam.
    The ground is only taken away where it would come through the deck; the road underneath keeps its own level.
    ``free`` = ((metres along it, how high its underside must stay there), …): what the place found under it. A change that
    hangs the deck lower is refused."""
    points: tuple = ()
    levels: tuple = ()
    carries: str = "road"
    look: tuple = ()
    dirs: tuple = ((), ())
    depth: float = 1.0
    piers: tuple = ()
    side: float = 0.4
    railing: bool = True
    name: str = ""
    over: str = ""
    free: tuple = ()
    id: str = "bridge 1"
    WORDS = "bridge"

    @property
    def order(self):
        # The old cut preceded the streets. New approaches trim their banks afterwards.
        return 35 if self.joins() else 25

    @property
    def half(self) -> float:
        """To the outside of its beams."""
        return self.road().edge + self.side + BEAM

    @property
    def reach_out(self) -> float:
        return self.half + 3.0

    def check(self):
        self.carries = A._choice(self.carries, "What a bridge carries", CARRIES)
        self.depth = A._num(self.depth, "A bridge's depth", 0.1, 5.0)
        self.side = A._num(self.side, "A bridge's edge", 0.0, 5.0)
        if not isinstance(self.railing, bool):
            raise A.AreaError("A bridge has a railing or not")
        self._check_line("A bridge")
        L = self.road().line().length
        self.piers = tuple(sorted(A._num(v, "A pier's place", 0.0, L) for v in self.piers))
        self.free = _tuples(self.free, "The way under a bridge", 2)
        if self.free:
            s, z = np.array(self.free).T
            low = float((self.underside(s) - z).min())
            if low < -0.05:
                raise A.AreaError(f"The deck would hang {-low:.1f} m too low over {self.over or 'what passes under it'}: "
                                  "make it less deep")

    def underside(self, s):
        """The height of the deck's underside at metres ``s``, at the lowest place across it."""
        r, s = self.road(), np.asarray(s, float)
        top = np.min([r.section(s, np.full(s.shape, o)) for o in (-r.edge, 0.0, r.edge)], axis=0)
        return top - self.deep(s)

    def deep(self, s):
        """How deep the deck is at metres ``s``: a long span is deeper over its piers."""
        s = np.asarray(s, float)
        at = np.array([0.0, *self.piers, self.road().line().length])
        i = np.clip(np.searchsorted(at, s, side="right") - 1, 0, len(at) - 2)
        span = np.maximum(at[i + 1] - at[i], 1e-6)
        u = 2.0 * (s - at[i]) / span - 1.0
        u = np.where(i == 0, np.maximum(u, 0.0), np.where(i == len(at) - 2, np.minimum(u, 0.0), u))      # (not at its ends)
        k = 1.0 if self.carries == "road" else 0.7
        if len(at) == 2:
            return np.full(s.shape, max(self.depth, k * float(at[1]) / 28.0))
        mid = np.maximum(self.depth, k * span / 45.0)
        return mid + (np.maximum(mid, k * span / 22.0) - mid) * u * u

    def _gone(self, X, Y):
        """(points under or beside the deck, how high the ground may stand there)."""
        r = self.road()
        s, o, a, near = r.locate(X, Y, far=self.reach_out)
        m = near & (a <= 0.0)
        out = np.maximum(np.abs(o) - self.half - 0.7 * self._cell, 0.0)
        if not self.joins():
            return m, r.z_centre(s) - self.deep(s) - 0.12 + 1.5 * out, s, o
        # Sloping shoulders, not a vertical saw cut beside the beam. Never raise a bed.
        cut = self.deep(s) + 0.12
        d = np.minimum(s, r.line().length - s)
        if self.carries == "road":
            # The first cell lies under the bearing seat. Ease the toe of the bank into the bed.
            m &= d > 1e-4
            cut *= T.smoothstep(0, .85 * self._cell, d)
        else:
            cut *= T.smoothstep(0, 1.5 * self._cell, d)
        return m, r.z_centre(s) - cut + 1.5 * out, s, o

    def paint(self, X, Y, W):
        """Under cover only the grass becomes dry gravel. Keep paths, beds and the street underneath."""
        if self.carries == "jetty" or not self.joins():
            return W
        m, _top, _s, o = self._gone(X, Y)
        dry = m * T.smoothstep(self.half, self.half - 0.5, np.abs(o)) * W[0]
        out = W.copy()
        out[0] -= dry
        out[1] += dry
        return out

    def shape(self, X, Y, H):
        m, top, s, o = self._gone(X, Y)
        t = self._on() if self._on is not None else None
        if self.carries == "road" and t is not None and self.joins() and m.any():
            # Trim only the approach fill to the pitched apron. Never trench the natural bank into a river.
            d = np.minimum(s, self.road().line().length - s)
            base = t._bilinear(t.base, np.asarray(X), np.asarray(Y))
            pitched = top - .5 * np.clip(d - .85, 0, 3.2)
            top = np.minimum(top, np.maximum(base, pitched))
            w = T.smoothstep(self.reach_out, self.half + .7 * self._cell, np.abs(o))
            top = H + w * (top - H)
        return np.where(m, np.minimum(H, top), H)

    def keep(self, X, Y, reach: float = 0.0):
        r = self.road()
        _s, o, a, near = r.locate(X, Y, far=self.half + reach + 1.0)
        return np.where(near & (a <= reach), T.smoothstep(self.half + reach, self.half + reach + 1.0, np.abs(o)), 1.0)


def _bridge(t: T.Terrain, b: Bridge) -> Shape:
    r = b.road()
    joins = getattr(t, "detail_seams", True)
    ends = seams.approaches(t, r) if joins and b.carries == "road" else {}
    M = D.Mesh()
    L = r.line().length
    solid = b.carries == "road"
    stuff = D.MAT_CONCRETE if solid else _NO["planks"]
    at = np.unique(np.concatenate([np.linspace(0.0, L, max(3, int(math.ceil(L / 3.0)) + 1)), b.piers]))
    if joins and not solid:
        landing = min(.45, L / 6)
        at = np.unique(np.r_[at, landing, L - landing])
    at = at[np.concatenate([[True], np.diff(at) > 1e-3])]
    edge = seams.width(r, ends, at) + b.side
    deep = b.deep(at)

    def z(s, o):
        return r.section(s, np.clip(o, -r.edge, r.edge)) + (R.LIFT if solid or not joins else 0.0)
    side = max(BEAM * (1.0 if solid else 0.35), 0.1)
    up = BEAM_UP if solid else 0.0
    low = np.minimum(0.45, deep) if solid else deep
    ins = 0.9 if solid and edge.min() > 2.0 else 0.0
    # Keep the slab below the gutter, also when the pavement is higher than the road crown.
    top = -r.kerb_h - 0.06 if solid else 0.0
    if not joins:
        # Saved projects refill their original ten-sided section, including plank decks.
        up = BEAM_UP if solid else (0.10 if b.carries == "path" else 0.0)
        top = -0.03 if solid else 0.02
    ring = [(-edge - side, up), (-edge - side, -low), (-edge + ins, -deep), (edge - ins, -deep), (edge + side, -low),
            (edge + side, up), (edge, up), (edge, top), (-edge, top), (-edge, up)]
    if joins and not solid:
        ring = [(-edge - side, 0), (-edge - side, -deep), (edge + side, -deep), (edge + side, 0)]
    rings = np.empty((len(at), len(ring), 3))
    for j, (o, h) in enumerate(ring):
        rings[:, j, :2] = r.place(at, np.full(len(at), o))
        rings[:, j, 2] = z(at, np.full(len(at), o)) + h
    run = np.concatenate([[0.0], np.cumsum([float(np.max(abs(ring[j + 1][0] - ring[j][0]))) + abs(float(np.max(ring[j + 1][1] - ring[j][1])))
                                            for j in range(len(ring) - 1)])])
    uv = np.stack([np.broadcast_to(run[None], rings.shape[:2]), np.broadcast_to(at[:, None], rings.shape[:2])], -1)
    if joins and not solid:
        seams.dock(t, b, rings)
    M.sweep(rings, stuff, D.CONCRETE, uv=uv, caps=not (joins and solid))
    if solid and not joins:
        road_mesh = R.mesh(r, (), None)
        road_mesh["wear"] = np.ones(len(road_mesh["co"]))
    if solid and joins:
        # The section is concave. A triangle fan fills the opening above the asphalt.
        cap = np.array([[0, 1, 8, 9], [1, 2, 7, 8], [2, 3, 4, 7], [4, 5, 6, 7]])
        M.quads(cap[:, ::-1], stuff)
        M.quads(cap + (len(at) - 1) * len(ring), stuff)
        road_mesh = seams.ribbon(t, r, ends, _NO["steel"], _NO["felt"])
        if r.kind != R.MOTORWAY:
            # Close the shoulder from the actual outer walk to the inner face of the beam.
            rows = np.unique(road_mesh["uv"][:, 1])
            road_rows = road_mesh["co"].reshape(len(rows), -1, 3)
            for sg in (-1, 1):
                walk = road_rows[:, 0 if sg < 0 else -1]
                q = np.column_stack([r.place(at, sg * edge), z(at, sg * edge)])
                # Use the same longitudinal samples as the road, including the movement joint.
                dist = np.r_[0., np.cumsum(np.linalg.norm(np.diff(walk[:, :2], axis=0), axis=1))]
                beam = np.column_stack([np.interp(dist / dist[-1] * L, at, v) for v in q.T])
                start = M.points(np.stack([walk, beam], 1))
                a = start + 2 * np.arange(len(walk) - 1)
                faces = np.column_stack([a, a + 1, a + 3, a + 2])
                M.quads(faces if sg < 0 else faces[:, ::-1], D.MAT_CONCRETE)
    if b.railing:
        for sg in (1.0, -1.0):
            o = sg * (edge + side / 2)
            line = np.column_stack([r.place(at, o), z(at, o) + up])
            if joins and not solid:
                line[:, 2] = rings[:, 0 if sg < 0 else -1, 2]
            D.railing(M, seams.rail_ends(t, r, line, ends, sg, b.side + side / 2) if joins else line)
    if joins and b.carries != "jetty":
        for i in (0, 1):
            seams.abutment(M, t, b, i, edge[-i] + side, _NO["steel"], _NO["stone"])
    edge = r.edge + b.side
    if not joins:
        # its ends: a block of concrete down into the ground
        for s, way in ((0.0, 1.0), (L, -1.0)):
            if b.carries == "jetty":
                continue
            ss = np.array([s + way * 0.02, s + way * (1.1 if solid else 0.6)])
            q = [r.place(ss[k:k + 1], np.array([o]))[0] for k, o in ((0, -edge - side), (0, edge + side), (1, edge + side),
                                                                     (1, -edge - side))]
            zt = float(z(ss[:1], np.zeros(1))[0]) - 0.04
            foot = min(float(np.min(t.height(np.array([p[0] for p in q]), np.array([p[1] for p in q])))), zt - float(deep[0])) - 0.6
            D._block(M, q, foot, [zt - 0.02 if solid else zt] * 4)
    # piers: a wall each, narrower than the deck; under a jetty two piles
    for s in b.piers:
        zt = float(z(np.array([s]), np.zeros(1))[0]) - float(b.deep(np.array([s]))[0]) + 0.05
        if b.carries == "jetty":
            for o in (-edge + 0.12, edge - 0.12):
                p = r.place(np.array([s]), np.array([o]))[0]
                _pile(M, p, float(t.height(p[0], p[1])) - 1.0, zt + 0.1, 0.13)
            continue
        wide = edge * 0.72
        long = min(0.45 + 0.03 * float(b.deep(np.array([s]))[0]) * 10, 1.1) / 2 if solid else 0.18
        ss = np.clip(np.array([s - long, s + long]), 0.0, L)
        q = [r.place(ss[k:k + 1], np.array([o]))[0] for k, o in ((0, -wide), (0, wide), (1, wide), (1, -wide))]
        foot = float(np.min(t.height(np.array([p[0] for p in q]), np.array([p[1] for p in q])))) - 0.8
        if foot < zt - 0.3:
            D._block(M, q, foot, [zt] * 4)
    own = M.arrays()
    if not solid:
        return _shape(own)
    return _shape(D.merged([road_mesh, own]), r)


def _pile(M, p, lo, hi, rr) -> None:
    a = np.arange(8) * (math.pi / 4)
    ring = np.array([[(p[0] + rr * math.cos(-v), p[1] + rr * math.sin(-v), h) for v in a] for h in (lo, hi)])
    M.sweep(ring, _NO["planks"], uv=np.array([[(v * rr, h) for v in a] for h in (lo, hi)]))


# -------------------------------------------------------------------------------------------------------- the tunnel mouth

@T.stamp_kind("tunnel_mouth")
@dataclass
class TunnelMouth(_OnRoad):
    """Where a street goes under the ground: ``points`` along the street, the last one at the mouth, ``levels`` its heights.
    Where the street lies deeper than ``RAMP_WALL`` the ground beside it stands up again behind walls; past the mouth it is
    the ground there was."""
    points: tuple = ()
    levels: tuple = ()
    look: tuple = ()
    dirs: tuple = ((), ())
    name: str = ""
    id: str = "tunnel mouth 1"
    order = 36                                  # after the streets and their crossings
    WORDS = "tunnel mouth"

    def check(self):
        self._check_line("A tunnel mouth")

    @property
    def face(self) -> float:
        """The walls' inner side, from the street's middle."""
        return self.road().edge + 0.5

    @property
    def body(self) -> float:
        return A.BODY_CELLS * self._cell

    @property
    def reach_out(self) -> float:
        return self.face + self.body + 14.0

    def _was(self, X, Y):
        """The user's own ground (the street's cutting taken away again)."""
        t = self._on() if self._on is not None else None
        return None if t is None else t._bilinear(t.base, np.asarray(X, float), np.asarray(Y, float)).astype(float)

    def shape(self, X, Y, H):
        r = self.road()
        s, o, a, near = r.locate(X, Y, far=self.reach_out)
        L = r.line().length
        past = (s >= L) & (a > 0.0)
        near = near & (past | (a <= 0.0))
        if not near.any():
            return H
        base = self._was(X, Y)
        if base is None:
            return H
        d = np.abs(o)
        z = r.z_centre(s)
        held = self.face + 1.45 * self._cell
        goes = T.smoothstep(0.0, 6.0, np.where(past, 6.0, s))                       # (the walls begin softly)
        up = np.maximum(H, base)
        inside = (d <= held) & (a <= MOUTH + 1.45 * self._cell)
        # Outside the ribbon the terrain grid straddles the gutter. Extending
        # the crown here lifts alternate triangles through the painted line.
        if self.joins():
            shoulder = r.section(s, np.copysign(r.edge, o))
            bed = np.where(past & (a > 1e-5), z - .36, H)
        else:
            shoulder = z
            bed = np.where(past, z, H)
        out = np.where(inside, np.where(d <= r.edge, bed, shoulder), H + (up - H) * goes)
        return np.where(near, out, H)

    def keep(self, X, Y, reach: float = 0.0):
        r = self.road()
        _s, o, a, near = r.locate(X, Y, far=self.face + self.body + reach + MOUTH + 6.0)
        w = self.face + self.body + reach
        return np.where(near & (a <= MOUTH + self.body + reach), T.smoothstep(w, w + 1.0, np.abs(o)), 1.0)


def _mouth(t: T.Terrain, b: TunnelMouth) -> Shape | None:
    r = b.road()
    L = r.line().length
    M = D.Mesh()
    f, body = b.face, b.body

    def ground(P):
        return np.asarray(t._bilinear(t.base, P[:, 0], P[:, 1]), float)
    end = np.array([L])
    zt = float(r.z_centre(end)[0])
    c, tg, _k = r.line().at(end)
    d, nl = tg[0], np.array([-tg[0][1], tg[0][0]])

    def spot(along, side):
        return c[0] + d * along + nl * side
    back = np.array([spot(a, o) for a in np.linspace(0.0, MOUTH + body, 5) for o in np.linspace(-f - body, f + body, 9)])
    crown = float(ground(back).max())
    top = max(crown + 0.25, zt + MOUTH_HIGH + 0.8)
    s = np.unique(np.concatenate([np.arange(0.0, L, 2.0), [L]]))
    for sg in (1.0, -1.0):
        offs = [f + body * k for k in (0.0, 0.34, 0.67, 1.0)]
        G = np.array([ground(r.place(s, np.full(len(s), sg * o))) for o in offs])
        z = r.z_centre(s)
        high = G.max(0) + 0.12
        for i0, i1 in D._runs(high - z > RAMP_WALL):
            q = s[i0:i1 + 1]
            n = len(q)
            rows = [(f, z[i0:i1 + 1] - 0.6), (f, high[i0:i1 + 1] + 0.25), (f + 0.4, high[i0:i1 + 1] + 0.25),
                    (f + 0.4, high[i0:i1 + 1]), (f + body, high[i0:i1 + 1] - 0.02), (f + body, z[i0:i1 + 1] - 0.6)]
            rings = np.empty((n, 6, 3))
            for j, (o, h) in enumerate(rows):
                rings[:, j, :2] = r.place(q, np.full(n, sg * o))
                rings[:, j, 2] = h
            uv = np.empty((n, 6, 2))
            uv[..., 0], uv[..., 1] = q[:, None], rings[..., 2]
            uv[:, 2:5, 1] += np.array([0.4, 0.6, body])[None]
            M.sweep(rings if sg < 0 else rings[:, ::-1], _NO["cement"], uv=uv if sg < 0 else uv[:, ::-1])
            deep = high[i0:i1 + 1] - z[i0:i1 + 1] > 1.0
            for a, e in D._runs(deep):
                P = r.place(q[a:e + 1], np.full(e + 1 - a, sg * (f + 0.2)))
                D.railing(M, np.column_stack([P, high[i0:i1 + 1][a:e + 1] + 0.25]))
    inner = min(zt + MOUTH_HIGH, top - 0.6)
    w = f + body

    def box(a0, a1, o0, o1, lo, hi, look):
        q = [spot(a0, o0), spot(a0, o1), spot(a1, o1), spot(a1, o0)]
        n0 = len(M.QM)
        D._block(M, q, lo, [hi] * 4)
        for k in range(n0, len(M.QM)):
            M.QM[k] = np.full(len(M.QM[k]), _NO[look], np.int64)
    box(-0.05, MOUTH + body, f, w, zt - 0.6, top, "cement")
    box(-0.05, MOUTH + body, -w, -f, zt - 0.6, top, "cement")
    box(-0.05, MOUTH + body, -f, f, inner, top, "cement")
    box(MOUTH, MOUTH + 0.2, -f, f, zt - 0.6, inner, "dark")
    for o in (f - 0.03, -f):                                 # the sides and the roof inside: dark from half a metre in
        box(0.6, MOUTH, o, o + 0.03, zt - 0.6, inner, "dark")
    box(0.6, MOUTH, -f, f, inner - 0.03, inner, "dark")
    floor = seams.tunnel_floor(t, b, MOUTH) if getattr(t, "detail_seams", True) else None
    if floor is None:
        box(0.6, MOUTH, -f, f, zt - 0.3, zt + 0.05, "dark")
    else:
        for sign in (-1, 1):
            a, right = sorted([sign * r.edge, sign * (f - .04)])
            box(0, MOUTH, a, right, zt - .36, zt - .03, "dark")
    rail = [spot(0.15, o) for o in np.linspace(-f, f, 5)]
    D.railing(M, np.column_stack([np.array(rail), np.full(5, top)]))
    return _shape(D.merged([floor, M.arrays()]), r if floor else None)


# ------------------------------------------------------------------------------------------------- walls, hedges, fences

@T.stamp_kind("barrier")
@dataclass
class Barrier(A.Piece):
    """A hedge, a wall or a fence along ``points``: ``style`` = its kind (``barrier_kinds``), ``height`` over the ground,
    ``width`` thick (0 = usual for its kind). ``gates`` as a wire fence has them (``area_pieces.Fence``). ``age``: 0 new … 1
    neglected. ``season``: summer or winter (leaves). ``number``: another one of the same kind (which board is off …)."""
    points: tuple = ()
    closed: bool = False
    style: str = "hedge"
    height: float = 1.4
    width: float = 0.0
    gates: tuple = ()
    age: float = BK.AGE
    season: str = "summer"
    number: int = 0
    id: str = "hedge 1"
    order = 96
    WORDS = "wall or hedge"

    @property
    def thick(self) -> float:
        return self.width or WIDE[self.style]

    @property
    def line(self) -> tuple:
        return self.points + (self.points[:1] if self.closed else ())

    @property
    def bank(self) -> float:
        """m the ground is raised on its left (a retaining wall), its slope down again included."""
        return 4.0 * self.height + 2.0 + 3.0 * self._cell if BK.kinds()[self.style].ground else 0.0

    def bounds(self):
        return _bbox(self.points, 1.0 + self.bank)

    def areas(self):
        return [_bbox(p, 1.0 + self.bank) for p in zip(self.line[:-1], self.line[1:])]

    def shape(self, X, Y, H):
        """A retaining wall: the ground on its left stands as high as its top, from a grid step and a half behind it on, and
        comes down again further off and towards its ends. Every other kind leaves the ground as it is."""
        far = self.bank
        if not far:
            return H
        d, s, side = _beside(X, Y, self.line, far)
        near = side > 0
        a = self.thick / 2 + 1.45 * self._cell
        flat = a + 1.0 + self.height
        up = np.where(near & (d >= a), 1.0 - T.smoothstep(flat, far, d), 0.0)
        if not self.closed:
            at = BK_line(self.line)
            L = at[-1]
            run = min(2.0 * self.height + 0.5, L / 3)
            up = up * T.smoothstep(0.0, run, np.minimum(s, L - s))
        return H + up * (self.height - 0.16)

    def keep(self, X, Y, reach: float = 0.0):
        d = _to_line(X, Y, self.line, self.thick + min(reach, 2.0) + 1.0)
        w = self.thick / 2 + min(reach, 2.0)                  # (a tree's crown may hang over a hedge)
        return T.smoothstep(w, w + 0.4, d)

    def base_changed(self, rect):
        return None

    def check(self):
        self.style = A._choice(self.style, "A wall or hedge", STYLES)
        fence = A.Fence(points=self.points, closed=self.closed, height=self.height, gates=self.gates)
        fence.check()                                         # (its line and its gates follow the same rules)
        self.points, self.height, self.gates = fence.points, fence.height, fence.gates
        self.width = A._num(self.width, "How thick it is", 0.0, 5.0)
        self.age = A._num(self.age, "How old it looks", 0.0, 1.0)
        self.season = A._choice(self.season, "The season", BK.SEASONS)
        self.number = int(A._num(self.number, "Its number", 0, 2 ** 31))


def BK_line(pts) -> np.ndarray:
    q = np.asarray(pts, float)
    return np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])


def _beside(X, Y, pts, far: float):
    """(metres to a line, metres along it to the nearest place, + 1 on its left / - 1 on its right); inf beyond ``far``."""
    X, Y = np.asarray(X, float), np.asarray(Y, float)
    d, s, side = np.full(X.shape, np.inf), np.zeros(X.shape), np.zeros(X.shape)
    at = BK_line(pts)
    for k, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        near = (X >= min(a[0], b[0]) - far) & (X <= max(a[0], b[0]) + far) & (Y >= min(a[1], b[1]) - far) & (Y <= max(a[1], b[1]) + far)
        if not near.any():
            continue
        u, v, L = _seg(X[near], Y[near], a, b)
        q = np.hypot(u - np.clip(u, 0.0, L), v)
        # (at a corner the nearer end is the same for both stretches: the one that looks at the point more squarely decides)
        better = (q < d[near] - 1e-9) | ((q < d[near] + 1e-9) & (np.abs(v) > np.abs(side[near])))
        for full, new in ((d, q), (s, at[k] + np.clip(u, 0.0, L)), (side, v)):
            w = full[near]
            w[better] = new[better]
            full[near] = w
    return d, s, np.sign(side)


def _along(line: AS._Line, s0: float, s1: float, every: float) -> np.ndarray:
    """Metres along a line: evenly, and at its corners."""
    n = max(1, int(math.ceil((s1 - s0) / every)))
    v = np.concatenate([np.linspace(s0, s1, n + 1), [c for c in line.at if s0 < c < s1]])
    v = np.unique(np.round(v, 4))
    return v[np.concatenate([[True], np.diff(v) > 0.02])]


def _places(line: AS._Line, s: np.ndarray, side: float) -> np.ndarray:
    return np.array([line.place(float(v), side) for v in s])


def _barrier(t: T.Terrain, b, level: str = BK.NORMAL) -> Shape | None:
    M = D.Mesh()
    BK.draw(M, _NO, t, b.points, b.closed, b.style, b.height, b.width, b.gates, b.age, b.season, b.number, level)
    return _shape(M.arrays())


# ------------------------------------------------------------------------------------------------------------ the garden

@T.stamp_kind("garden")
@dataclass
class Garden(A.Piece):
    """A house's garden: ``outline`` (its lawn), ``edges`` (the lines of its hedge or fence, ``style`` / ``height``; "none" = open),
    ``path`` from the street to the door ``path_wide`` m wide (() = none), ``shed`` = (x, y, turn in degrees, wide, deep) or ().
    ``door`` = (x, y, dx, dy): where the house's front door is and which way it looks. ``age``, ``season``: of its edge, as a
    ``Barrier`` has them."""
    outline: tuple = ()
    edges: tuple = ()
    style: str = "hedge"
    height: float = 1.4
    path: tuple = ()
    path_wide: float = 1.2
    shed: tuple = ()
    door: tuple = ()
    slot: int = 0
    age: float = BK.AGE
    season: str = "summer"
    id: str = "garden 1"
    order = 95
    WORDS = "garden"

    @property
    def thick(self) -> float:
        return WIDE.get(self.style, 0.0)

    def _all(self) -> list:
        return [*self.outline, *(p for e in self.edges for p in e), *self.path]

    def bounds(self):
        return _bbox(self._all(), 1.0)

    def base_changed(self, rect):
        return None

    def paint(self, X, Y, W):
        if self.slot < 0:
            return W
        return T._give(W, self.slot, _inside(X, Y, self.outline).astype(float))

    def keep(self, X, Y, reach: float = 0.0):
        r = min(reach, 1.5)
        out = np.ones(np.shape(X))
        if self.style != "none":
            for e in self.edges:
                w = self.thick / 2 + r
                out = np.minimum(out, T.smoothstep(w, w + 0.4, _to_line(X, Y, e, w + 1.0)))
        if len(self.path) > 1:
            w = self.path_wide / 2 + r
            out = np.minimum(out, T.smoothstep(w, w + 0.4, _to_line(X, Y, self.path, w + 1.0)))
        if self.shed:
            c, s = A.unit(self.shed[2])
            u, v = (X - self.shed[0]) * c + (Y - self.shed[1]) * s, -(X - self.shed[0]) * s + (Y - self.shed[1]) * c
            d = np.maximum(np.abs(u) - self.shed[3] / 2, np.abs(v) - self.shed[4] / 2)
            out = np.minimum(out, T.smoothstep(r + 0.2, r + 0.6, d))
        return out

    def check(self):
        self.outline = A._outline(self.outline, "A garden")
        self.edges = tuple(_tuples(e, "A garden's hedge", 2, 2) for e in self.edges)
        self.style = A._choice(self.style, "A garden's edge", (*STYLES, "none"))
        self.height = A._num(self.height, "A garden's hedge", 0.3, 5.0)
        self.age = A._num(self.age, "How old it looks", 0.0, 1.0)
        self.season = A._choice(self.season, "The season", BK.SEASONS)
        self.path = _tuples(self.path, "A garden's path", 2, 0)
        if len(self.path) == 1:
            raise A.AreaError("A garden's path needs two points")
        self.path_wide = A._num(self.path_wide, "A garden's path", 0.3, 6.0)
        for k, n in (("shed", 5), ("door", 4)):
            v = tuple(A._num(x, f"A garden's {k}", -1e6, 1e6) for x in getattr(self, k))
            if len(v) not in (0, n):
                raise A.AreaError(f"A garden's {k} is {n} numbers")
            setattr(self, k, v)
        self.slot = A._slot(self.slot, "A garden")


def _inside(X, Y, ring) -> np.ndarray:
    X, Y = np.asarray(X, float), np.asarray(Y, float)
    out = np.zeros(X.shape, bool)
    for (ax, ay), (bx, by) in zip(ring, (*ring[1:], ring[0])):
        if ay != by:
            out ^= ((ay > Y) != (by > Y)) & (X < ax + (Y - ay) * (bx - ax) / (by - ay))
    return out


# Before 1015f the whole hedge had one look. Save and undo must refill the
# existing mesh without creating materials. Use the original sweep from 1015a
# while that look is still on the object, including its gate and garden.
def _hedge_run(M, t, line, h, wide, s0, s1):
    def noise(p):
        v = np.sin(p[..., 0] * 12.9898 + p[..., 1] * 78.233 + p[..., 2] * 37.719) * 43758.5453
        return 2.0 * (v - np.floor(v)) - 1.0

    s = _along(line, s0, s1, 0.55)
    if len(s) < 2:
        return
    mid = _places(line, s, 0.0)
    ground = np.asarray(t.height(mid[:, 0], mid[:, 1]), float)
    profile = [(-0.42, -0.08), (-0.5, 0.35), (-0.47, 0.80), (-0.30, 1.0),
               (0.30, 1.0), (0.47, 0.80), (0.5, 0.35), (0.42, -0.08)]
    rings = np.empty((len(s), len(profile), 3))
    for j, (offset, height) in enumerate(profile):
        rings[:, j, :2] = _places(line, s, offset * wide)
        rings[:, j, 2] = ground + height * h
    q = rings.copy()
    for k, off in enumerate((0.0, 31.7)):
        rings[..., k] += 0.045 * noise(q + off)
    rings[:, 2:6, 2] += 0.06 * noise(q[:, 2:6] + 7.3)
    up = np.concatenate([[0.0], np.cumsum(np.sqrt((np.diff(rings[0], axis=0) ** 2).sum(1)))])
    uv = np.stack(np.broadcast_arrays(s[:, None], up[None]), -1)
    M.sweep(rings, _NO["hedge"], uv=uv)


def _gate_boxes(M, C, d, w, th, lo, hi, look) -> None:
    """Upright boxes: middles ``C`` (n x 2), directions ``d`` (n x 2), ``w`` along, ``th`` across, from ``lo`` to ``hi``."""
    n = len(C)
    if not n:
        return
    a, b = d * (w / 2), np.column_stack([-d[:, 1], d[:, 0]]) * (th / 2)
    c = np.stack([-a - b, a - b, a + b, -a + b], 1) + C[:, None]
    base = np.concatenate([c, np.broadcast_to(np.asarray(lo, float).reshape(-1, 1, 1), (n, 4, 1))], -1)
    top = np.concatenate([c, np.broadcast_to(np.asarray(hi, float).reshape(-1, 1, 1), (n, 4, 1))], -1)
    side = np.array([(0, 1), (1, 2), (2, 3), (3, 0)])
    P, UV = [], []
    for i, j in side:
        P.append(np.stack([base[:, i], base[:, j], top[:, j], top[:, i]], 1))
        wide = w if i % 2 == 0 else th
        UV.append(np.stack([np.stack([np.zeros(n) + u * wide + np.arange(n) * 0.37, q[:, 0, 2]], -1)
                            for u, q in ((0, base), (1, base), (1, top), (0, top))], 1))
    P.append(top)
    UV.append(top[..., :2])
    P, UV = np.concatenate(P), np.concatenate(UV)
    k = M.points(P, UV)
    M.quads(k + np.arange(len(P) * 4).reshape(-1, 4), _NO[look])


def single_look_hedge(t, b):
    """Refill a barrier or garden whose only foliage material is the original hedge."""
    if isinstance(b, Garden):
        return _garden(t, b, single_look=True)
    M = D.Mesh()
    line = AS._Line(b.points, b.closed)
    s = 0.0
    h, wide = b.height, b.thick
    for at, w, _kind, _open in b.gates:
        if at - w / 2 - s > 0.05:
            _hedge_run(M, t, line, h, wide, s, at - w / 2)
        s = at + w / 2
        d = np.array(line.dir(line.seg(at)))
        ends = np.array([line.place(at - w / 2 - 0.1), line.place(at + w / 2 + 0.1)])
        g = np.asarray(t.height(ends[:, 0], ends[:, 1]), float)
        _gate_boxes(M, ends, np.tile(d, (2, 1)), 0.12, 0.12, g - 0.3, g + h + 0.12, "wood")
        if w <= 1.8:                                          # a small gate, standing open
            leaf = ends[0] + d * 0.12 + np.array([-d[1], d[0]]) * 0.5
            n = 7
            c = leaf[None] + np.array([-d[1], d[0]])[None] * ((np.arange(n) - (n - 1) / 2) * 0.14)[:, None]
            _gate_boxes(M, c, np.tile([-d[1], d[0]], (n, 1)), 0.09, 0.02, np.full(n, g[0] + 0.08), np.full(n, g[0] + min(h, 1.0)), "wood")
    if line.length - s > 0.05:
        _hedge_run(M, t, line, h, wide, s, line.length)
    return _shape(M.arrays(), smooth=("hedge",))


def _garden(t: T.Terrain, g: Garden, level: str = BK.NORMAL, *, single_look=False) -> Shape | None:
    M = D.Mesh()
    if g.style != "none":
        for e in g.edges:
            if single_look:
                line = AS._Line(e, False)
                _hedge_run(M, t, line, g.height, g.thick, 0.0, line.length)
                continue
            BK.draw(M, _NO, t, e, False, g.style, g.height, g.thick, (), g.age, g.season, level=level)
    if len(g.path) > 1:
        line = AS._Line(g.path, False)
        s = _along(line, 0.0, line.length, 0.5)
        rows = []
        for o in (-0.5, 0.0, 0.5):
            P = _places(line, s, -o * g.path_wide)            # (left to right would face down)
            rows.append(np.column_stack([P, np.asarray(t.height(P[:, 0], P[:, 1]), float) + 0.05]))
        V = np.stack(rows, 1)
        n, m = V.shape[:2]
        k = M.points(V, np.stack(np.broadcast_arrays(s[:, None], np.array([-0.5, 0, 0.5])[None] * g.path_wide), -1))
        i, j = (v.ravel() for v in np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij"))
        M.quads(k + np.column_stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1]), _NO["slabs"])
    if g.shed:
        _shed(M, t, g.shed)
    return _shape(M.arrays(), smooth=("hedge",) if single_look else BK_LOOKS)


def _shed(M, t, shed) -> None:
    x, y, turn, w, d = shed
    c, s = A.unit(turn)

    def at(u, v):
        return (x + u * c - v * s, y + u * s + v * c)
    q = [at(*p) for p in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    G = np.asarray(t.height(np.array([p[0] for p in q]), np.array([p[1] for p in q])), float)
    lo, z = float(G.min()) - 0.2, float(G.max()) + 0.05
    H, up = 1.95, 0.45                                       # its ridge runs along u
    wood, felt = _NO["wood"], _NO["felt"]

    def face(P, look, uv):
        k = M.points(P, uv)
        (M.quads if len(P) == 4 else M.tris)([tuple(range(k, k + len(P)))], look)
    top = [(*p, z + H) for p in q]
    low = [(*p, lo) for p in q]
    ridge = [(*at(-w / 2, 0.0), z + H + up), (*at(w / 2, 0.0), z + H + up)]
    for i in range(4):
        j = (i + 1) % 4
        W = w if i % 2 == 0 else d
        face([low[i], low[j], top[j], top[i]], wood, [(0, lo), (W, lo), (W, z + H), (0, z + H)])
    face([top[1], top[2], ridge[1]], wood, [(0, z + H), (d, z + H), (d / 2, z + H + up)])
    face([top[3], top[0], ridge[0]], wood, [(0, z + H), (d, z + H), (d / 2, z + H + up)])
    e = 0.15
    dz = up / (d / 2) * e
    a, b = w / 2 + e, d / 2 + e
    slope = math.hypot(b, up + dz)
    for sg in (-1.0, 1.0):
        P = [(*at(-a * -sg, sg * b), z + H - dz), (*at(a * -sg, sg * b), z + H - dz), (*at(a * -sg, 0.0), z + H + up),
             (*at(-a * -sg, 0.0), z + H + up)]
        uv = [(0, 0), (2 * a, 0), (2 * a, slope), (0, slope)]
        up_ = [(p[0], p[1], p[2] + 0.05) for p in P]
        face(up_, felt, uv)
        face(P[::-1], felt, uv[::-1])
        for i in range(4):
            j = (i + 1) % 4
            face([P[i], P[j], up_[j], up_[i]], felt, [(0, 0), (1, 0), (1, 0.05), (0, 0.05)])
    # a door in the long side
    p0, p1 = at(-0.42, -d / 2 - 0.02), at(0.42, -d / 2 - 0.02)
    face([(*p0, z), (*p1, z), (*p1, z + 1.8), (*p0, z + 1.8)], _NO["planks"], [(0, 0), (0.84, 0), (0.84, 1.8), (0, 1.8)])


# ------------------------------------------------------------------------------------------------------ all of them, drawn

KINDS = {c.KIND: c for c in (Bridge, TunnelMouth, Barrier, Garden)}
DRAWN = (Bridge, TunnelMouth, Barrier, Garden, A.Quay, A.Fence)


def pieces(t: T.Terrain) -> list:
    """What this module draws of a terrain, in its order."""
    return [s for s in t.stamps if isinstance(s, DRAWN)]


MOST = 6_000_000                 # triangles all fences, walls and hedges of a place may take at Normal
EACH = {"hedge": 2200.0, "wall": 400.0, "fence": 420.0}         # about how many a metre of its usual height takes (measured, 1015f)


def levels(t: T.Terrain) -> dict:
    """{id: ``barrier_kinds`` level} of the pieces with a fence, wall or hedge: Normal from the middle of the place outwards until
    ``MOST`` triangles are spent, Far beyond."""
    found = []
    for st in t.stamps:
        if isinstance(st, Barrier):
            lines = [st.line]
        elif isinstance(st, Garden) and st.style != "none":
            lines = st.edges
        else:
            continue
        k = BK.kinds()[st.style]
        x0, y0, x1, y1 = st.bounds()
        far = math.hypot((x0 + x1) / 2, (y0 + y1) / 2)
        found.append((round(far, 1), st.id, sum(float(BK_line(p)[-1]) for p in lines) * EACH[k.family] * min(2.0, max(0.5, st.height / k.high))))
    out, spent = {}, 0.0
    for _far, i, cost in sorted(found):
        spent += cost
        out[i] = BK.NORMAL if spent <= MOST else BK.FAR
    return out


def shape(t: T.Terrain, st, level: str = BK.NORMAL) -> Shape | None:
    """What a piece looks like on this ground; None when there is nothing to draw. ``level`` (``barrier_kinds.LEVELS``): how
    finely a fence, a wall, a hedge or a garden's edge is drawn; the rest has one form."""
    if isinstance(st, Bridge):
        return _bridge(t, st)
    if isinstance(st, TunnelMouth):
        return _mouth(t, st)
    if isinstance(st, (Barrier, Garden)):
        m = _barrier(t, st, level) if isinstance(st, Barrier) else _garden(t, st, level)
        if m is not None:
            m.level = level
        return m
    if isinstance(st, A.Quay) and getattr(t, "detail_seams", True):
        m = AS._quay(st, "full", *seams.dependencies(t, st))
    else:
        m = AS.mesh(t, st)
    if m is None:
        return None
    a = m.arrays()
    n = len(a["co"])
    return Shape(a["co"].astype(float), a["uv"], np.arange(n), a["loop_total"].astype(np.int64), a["slot"].astype(np.int64),
                 [k for k, _c in a["slots"]], np.zeros(len(a["loop_total"]), bool))


def words(st) -> str:
    """What a piece is, for the panel."""
    if isinstance(st, Bridge):
        return {"road": "Bridge", "path": "Footbridge", "jetty": "Jetty"}[st.carries]
    if isinstance(st, Barrier):
        return STYLE_WORDS[st.style]
    return {"quay": "Quay", "fence": "Fence", "tunnel_mouth": "Tunnel mouth", "garden": "Garden"}.get(st.KIND, st.KIND)
