"""How a building meets sloping ground – STUDY 0756 PROTOTYPE (part B; never merged; see ``tasks/0756/REPORT.md``).
Pure Python + NumPy, no Blender.

ONE automatic choice per building from its kind (shed / house / hall), the ground's fall across its footprint (Δ, the
highest minus the lowest ground at its outer faces, its own stamp left out) and its size – the user may pick another;
nothing is ever refused (the owner's rule). Numbers from the sources in ``tasks/0756/SOURCES.md``:

| Method | When (automatic) | Floor | Ground | Seen |
| --- | --- | --- | --- | --- |
| ``pad`` | Δ ≤ 0.3 m; a hall or office always | cut ≈ fill (0630a) | flat round it, banks 1 : ``BANK`` | 15 cm plinth |
| ``stepped`` | a house, 0.3 < Δ ≤ ``CELLAR`` | the high side + 15 cm | only cut (never filled) | the plinth grows on the low side |
| ``cellar`` | a house, Δ > ``CELLAR`` (a walk-out: 2.1–2.4 m) | the high side + 15 cm | only cut | a storey of wall on the low side |
| ``posts`` | a shed, Δ > ``SHED_POSTS`` | the high side + ``POST_GAP`` | untouched | posts under the floor |

A hall's pad keeps its floor level and its banks at 1 : ``BANK`` (a 2 m cut = a 4 m bank, never steeper); deeper than
``WALL_AT`` it says "a retaining wall would be usual" (0630a's sentence, kept). The parts the Blender side draws
(``skirt`` = the plinth / cellar wall round the building down to the ground, ``posts``) are plain quads and boxes.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass

import numpy as np

from . import terrain as T
from . import workshop as W
from . import workshop_site as S

PAD_DELTA = 0.3        # m: a fall up to this across the footprint = a pad whatever the kind
SHED_POSTS = 0.6       # m: a shed on a fall above this stands on posts (sources: 8–15 % on posts / piers)
CELLAR = 2.1           # m: a house on a fall above this gets a storey in the slope (a walk-out needs 2.1–2.4 m)
BANK = 2.0             # a pad's bank: 1 : 2 (1 : 1.5 is the steepest in loose soil, 1 : 3 can be mown)
WALL_AT = 3.0          # m: a cut or fill deeper than this at the edge: a retaining wall would be usual (words)
POST_GAP = 0.3         # m: a shed's floor stands this far over the ground at its high side
POST_STEP = 1.5        # m: posts at most this far apart along the walls
POST_SIZE = 0.12       # m: a post's side
METHODS = ("auto", "pad", "stepped", "cellar", "posts")
WORDS = {"pad": "on a levelled pad", "stepped": "on a stepped foundation", "cellar": "with a storey in the slope",
         "posts": "on posts"}


def kind_of(b: S.Building, ws: W.Workshop | None = None) -> str:
    """shed (< 25 m²), house (≤ 250 m² and eaves ≤ 7 m) or hall – what the automatic choice goes by."""
    eaves = 0.0
    if ws is not None:
        eaves = max((r.eaves for r in ws.rooms if r.id in b.rooms), default=0.0)
    if b.area < 25.0:
        return "shed"
    if b.area <= 250.0 and eaves <= 7.0:
        return "house"
    return "hall"


def outline_ground(t: T.Terrain, b: S.Building, step: float = 0.5):
    """(points (n, 2), ground z (n,)) along the building's outer faces, every ``step`` – its own stamp left out."""
    pts = []
    for poly in b.polys:
        k = len(poly)
        for i in range(k):
            (ax, ay), (bx, by) = poly[i], poly[(i + 1) % k]
            L = math.hypot(bx - ax, by - ay)
            if L < 1e-9:
                continue
            nx, ny = (by - ay) / L * b.wall_half, -(bx - ax) / L * b.wall_half
            n = max(2, int(math.ceil(L / step)) + 1)
            for s in np.linspace(0.0, 1.0, n):
                pts.append((ax + (bx - ax) * s + nx, ay + (by - ay) * s + ny))
    P = np.array(pts, float)
    return P, ground_without(t, b, P[:, 0], P[:, 1])


def ground_without(t: T.Terrain, b: S.Building, X, Y):
    """The ground at the points with every stamp but the building's own – also when it is a member of the shared
    stamp (breaker finding 2: the shared stamp read the building's own pad back)."""
    X = np.asarray(X, float)
    Y = np.asarray(Y, float)
    H = t._bilinear(t.base, X, Y).astype(np.float64)
    for s in sorted(t.stamps, key=lambda s: s.order):
        if s.id == b.stamp_id:
            continue
        if s.KIND == "bld_group":
            others = [d for d in s.members if d.get("id") != b.stamp_id]
            if others:
                H = SharedStamp(members=tuple(others)).shape(X, Y, H)
            continue
        H = s.shape(X, Y, H)
    return H


def fit(t: T.Terrain, b: S.Building) -> float:
    """``workshop_site.fit_level``'s level (cut ≈ fill), read with ``ground_without``."""
    reach = b.wall_half + max(S.MARGIN, 2 * t.step)
    X, Y = S._samples(b.polys, t.step, reach)
    return round(float(np.mean(ground_without(t, b, X, Y))) + S.STEP_DOWN, 3)


@dataclass
class Plan:
    method: str
    level: float
    delta: float            # m: the ground's fall across the footprint
    words: str
    bank: float = S.SLOPE   # m: the pad's bank width (pad only)


def choose(t: T.Terrain, b: S.Building, kind: str | None = None, method: str = "auto", ws=None) -> Plan:
    """The way this building meets the ground (``method`` "auto" = the automatic choice)."""
    if method not in METHODS:
        raise S.SiteError(f"A foundation is one of {', '.join(METHODS)}.")
    kind = kind or kind_of(b, ws)
    _P, z = outline_ground(t, b)
    lo, hi = float(z.min()), float(z.max())
    delta = hi - lo
    if method == "auto":
        if delta <= PAD_DELTA or kind == "hall":
            method = "pad"
        elif kind == "shed":
            method = "posts" if delta > SHED_POSTS else "pad"
        else:
            method = "cellar" if delta > CELLAR else "stepped"
    if method == "pad":
        level = fit(t, b)
        deep = max(abs(level - S.STEP_DOWN - lo), abs(hi - (level - S.STEP_DOWN)))
        bank = max(S.SLOPE, BANK * deep)
        words = f"{_k(kind)} {WORDS['pad']}: floor at {level:.2f} m."
        if deep > WALL_AT:
            words += f" Up to {deep:.1f} m at its edge: a retaining wall would be usual."
        return Plan("pad", level, delta, words, bank)
    if method == "posts":
        level = hi + POST_GAP
        return Plan("posts", level, delta, f"{_k(kind)} {WORDS['posts']}: up to {level - lo:.1f} m over the ground.")
    level = hi + S.STEP_DOWN
    seen = level - lo
    what = "a storey" if method == "cellar" else "the plinth"
    return Plan(method, level, delta, f"{_k(kind)} {WORDS[method]}: {what} shows {seen:.1f} m on its low side.")


def _k(kind: str) -> str:
    return {"shed": "The shed", "house": "The house", "hall": "The hall"}.get(kind, "The building")


# ------------------------------------------------------------------------------------------- the stamps

@T.stamp_kind("bld_cut")
class CutStamp(S.BuildingStamp):
    """A building that only cuts: the ground round it is taken down to its pad, never filled up (stepped / cellar) –
    except under its aprons, which are filled up to their slab (a door's way out stands on the ground, never hangs)."""

    def shape(self, X, Y, H):
        full = S.BuildingStamp.shape(self, X, Y, H)
        out = np.minimum(H, full)
        for a in self.aprons:
            _z, w, _dd = S._under_apron(a, X, Y)
            out = out * (1.0 - w) + full * w
        return out


@T.stamp_kind("bld_posts")
class PostStamp(S.BuildingStamp):
    """A building on posts: the ground stays as it is (no plants under it, no gravel)."""

    def shape(self, X, Y, H):
        return H

    def paint(self, X, Y, W_):
        return None


def stamp_for(plan: Plan, b: S.Building, step: float = 0.5) -> S.BuildingStamp:
    base = S.building_stamp(b, step)
    d = base.to_data()
    d.pop("kind", None)
    cls = {"pad": S.BuildingStamp, "stepped": CutStamp, "cellar": CutStamp, "posts": PostStamp}[plan.method]
    st = cls(**d)
    if plan.method == "pad":
        st.slope = plan.bank
    return st


def apply(t: T.Terrain, ws: W.Workshop, kind: str | None = None, methods: dict | None = None) -> dict:
    """After ``workshop_site.sync``: each building's stamp replaced by its method's (prototype – 0630b would make
    ``site_stamps`` give the right one). Returns {building id: Plan}; the last one's in ``LAST``."""
    out = {}
    for b in S.buildings(ws):
        plan = choose(t, b, kind, (methods or {}).get(b.id, "auto"), ws)
        plan.level = b.level                       # the floor stays as it was set (set_level before the build)
        st = stamp_for(plan, b, t.step)
        LAST.update(method=plan.method, words=plan.words)
        have = t.stamp(st.id)
        if have is not None:
            if have.KIND == st.KIND and have.to_data() == st.to_data():
                out[b.id] = plan
                continue
            t.remove_stamp(st.id)
        t.add_stamp(st)
        out[b.id] = plan
    return out


LAST: dict = {}


def sync(t: T.Terrain, ws: W.Workshop, methods: dict | None = None, shared: bool = True) -> dict:
    """The prototype's sync (0630b would fold it into ``workshop_site.sync``): the plain building stamps first (the
    shared stamp and the method kinds taken off, so ``workshop_site.sync`` never meets an id it does not count –
    breaker findings 1 and 6), then each building's way, then the shared stamp when there are two or more."""
    for s in list(t.stamps):
        if s.KIND in ("bld_group", "bld_cut", "bld_posts"):
            t.remove_stamp(s.id)
    S.sync(t, ws)
    plans = apply(t, ws, methods=methods)
    if shared:
        share_banks(t)
    return plans


# ------------------------------------------------------------------------------------- what is drawn under it

def skirt(t: T.Terrain, b: S.Building, level: float, step: float = 0.5):
    """The plinth / cellar wall: (verts (n, 3), quads (m, 4)) round the outer faces from the floor's top down to
    10 cm under the ground as drawn. Only where the ground lies more than 5 cm under the floor's top."""
    verts, quads = [], []
    for poly in b.polys:
        k = len(poly)
        for i in range(k):
            (ax, ay), (bx, by) = poly[i], poly[(i + 1) % k]
            L = math.hypot(bx - ax, by - ay)
            if L < 1e-9:
                continue
            nx, ny = (by - ay) / L * b.wall_half, -(bx - ax) / L * b.wall_half
            n = max(2, int(math.ceil(L / step)) + 1)
            s = np.linspace(0.0, 1.0, n)
            X = ax + (bx - ax) * s + nx
            Y = ay + (by - ay) * s + ny
            g = t.height(X, Y) - 0.1
            base = len(verts)
            for x, y, z in zip(X, Y, g):
                verts.append((x, y, level))
                verts.append((x, y, min(float(z), level)))
            for j in range(n - 1):
                a = base + 2 * j
                quads.append((a, a + 2, a + 3, a + 1))
    return np.array(verts, float), np.array(quads, int)


def posts(t: T.Terrain, b: S.Building, level: float):
    """[(x, y, z_bottom, z_top)] posts under a building on posts: at every corner and at most ``POST_STEP`` apart
    along its walls, just inside its outer faces, from under the floor down to 5 cm into the ground."""
    out = []
    for poly in b.polys:
        k = len(poly)
        for i in range(k):
            (ax, ay), (bx, by) = poly[i], poly[(i + 1) % k]
            L = math.hypot(bx - ax, by - ay)
            n = max(1, int(math.ceil(L / POST_STEP)))
            for j in range(n):
                x, y = ax + (bx - ax) * j / n, ay + (by - ay) * j / n
                z = float(t.height(np.array([x]), np.array([y]))[0])
                out.append((x, y, z - 0.05, level - 0.1))
    return out


# ------------------------------------------------------------------------- B4: neighbours – flat ground wins, banks share

BUILDING_KINDS = ("building", "bld_cut", "bld_posts")


@T.stamp_kind("bld_group")
@dataclass
class SharedStamp(T.Stamp):
    """Every building of the site as ONE stamp, so close neighbours at different levels never undo each other's flat
    ground: a point within a building's flat reach takes THAT building's ground (two flat reaches over one point: the
    nearer building's); a point in the banks of several takes the mean of their pulls weighted by how far into each bank
    it lies. Today (one stamp each, applied in turn) the later building's bank runs over the earlier one's margin."""
    members: tuple = ()          # each building stamp's ``to_data()``
    id: str = "bld group"
    order = S.ORDER_BUILDING

    def _m(self):
        got = getattr(self, "_built", None)
        if got is None or got[0] is not self.members:
            got = (self.members, [T.stamp_from_data(dict(d)) for d in self.members])
            self._built = got
        return got[1]

    def bounds(self):
        bs = [m.bounds() for m in self._m()]
        return (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))

    def areas(self):
        return [m.bounds() for m in self._m()]

    def shape(self, X, Y, H):
        ms = self._m()
        if not ms:
            return H
        H = np.asarray(H, float)
        pull = np.zeros_like(H)
        wsum = np.zeros_like(H)
        flat_d = np.full(H.shape, np.inf)
        flat_z = H.copy()
        for m in ms:
            d = poly_dist_cached(m, X, Y)
            k = T._fall(m.reach + m.slope, m.reach, d)
            target = m.shape(X, Y, H)
            if m.KIND == "bld_posts":
                continue
            flat = (d <= m.reach) & (d < flat_d)
            flat_z = np.where(flat, target, flat_z)
            flat_d = np.where(flat, d, flat_d)
            k = np.where((k <= 0.0) & (np.abs(target - H) > 0.0), 1e-6, k)   # an apron past the bank still pulls
            pull += k * (target - H)
            wsum += k
        bank = np.where(wsum > 0.0, H + pull / np.where(wsum > 0.0, wsum, 1.0), H)   # one member: its own shape
        return np.where(np.isfinite(flat_d), flat_z, bank)

    def paint(self, X, Y, W_):
        out = None
        for m in self._m():
            w2 = m.paint(X, Y, W_ if out is None else out)
            if w2 is not None:
                out = w2
        return out

    def keep(self, X, Y, reach: float = 0.0):
        k = None
        for m in self._m():
            km = m.keep(X, Y, reach)
            if km is not None:
                k = km if k is None else k * km
        return k

    def check(self):
        self.members = tuple(json.loads(json.dumps(d)) for d in self.members)     # plain lists, as stored
        for d in self.members:
            T._checked(T.stamp_from_data(dict(d)))

    def to_data(self):
        return {"members": [dict(d) for d in self.members], "id": self.id, "kind": self.KIND}


def poly_dist_cached(m, X, Y):
    return S.poly_dist(X, Y, m.polys)


def share_banks(t: T.Terrain) -> SharedStamp | None:
    """Replace every building stamp on the terrain by one ``SharedStamp`` (the prototype of rule B4; 0630b would make
    ``sync`` write it). Returns it, or None when there are fewer than two buildings."""
    ms = [s for s in t.stamps if s.KIND in BUILDING_KINDS]
    if len(ms) < 2:
        return None
    for s in ms:
        t.remove_stamp(s.id)
    have = t.stamp("bld group")
    if have is not None:
        t.remove_stamp("bld group")
    st = SharedStamp(members=tuple(s.to_data() for s in ms))
    t.add_stamp(st)
    return st


def _own_stamp(t: T.Terrain, b: S.Building):
    for st in t.stamps:
        if st.id == b.stamp_id:
            return st
        if st.KIND == "bld_group":
            for m in st._m():
                if m.id == b.stamp_id:
                    return m
    return None


def margin_error(t: T.Terrain, b: S.Building) -> float:
    """m: the most the ground as drawn on the building's margin (its outer faces out to its flat reach, aprons left
    out) lies off what the building's OWN stamp alone would make there – what a neighbour (or anything else) undid.
    0 when nothing disturbed it."""
    reach = b.wall_half + max(S.MARGIN, 2 * t.step) - t.step
    X, Y = S._samples(b.polys, t.step / 2, reach)
    d = S.poly_dist(X, Y, b.polys)
    keep = d >= b.wall_half
    for a in S.aprons(b):                       # an apron's slab falls away from its door: not the flat margin
        _z, _w, dd = S._under_apron(a.as_tuple(), X, Y)
        keep &= dd > S.APRON_SKIRT + 0.3
    X, Y = X[keep], Y[keep]
    st = _own_stamp(t, b)
    alone = t._bilinear(t.base, X, Y).astype(np.float64)
    for o in sorted(t.stamps, key=lambda s: s.order):
        if o.order < S.ORDER_BUILDING:
            alone = o.shape(X, Y, alone)                  # roads and yards under it count as the user's ground
    alone = st.shape(X, Y, alone) if st is not None else np.full_like(alone, b.level - S.STEP_DOWN)
    return float(np.max(np.abs(t.height_fine(X, Y) - alone)))


# ------------------------------------------------------------------------------ B5: a door that must reach a road

RAMP_MAX = {"roller": 0.10, "sectional": 0.10, "gate": 0.12, "double": 0.15, "door": 0.05}   # the steepest drive
STEP_RISE, STEP_GOING = 0.17, 0.29          # a step outside (2R + G ≈ 0.63, EN ISO 14122-3 / building rules)
LANDING = 1.5                               # m: level ground in front of a person door before steps start


@dataclass
class Link:
    how: str                 # "level", "ramp", "steps", "longer"
    length: float            # m along the way out
    grade: float             # the ramp's fall (0 for steps)
    steps: int
    words: str


def door_link(door_kind: str, door_z: float, road_z: float, dist: float) -> Link:
    """How a door at ``door_z`` meets a road at ``road_z`` ``dist`` metres away – never refused: a drive too steep
    for the room gets a longer ramp (a bend) and says so; a person door takes steps after a landing."""
    if not all(map(math.isfinite, (door_z, road_z, dist))) or abs(road_z - door_z) > S.LEVEL_MOST:
        raise S.SiteError("The door's and the road's heights and the distance must be numbers.")
    dist = max(0.0, float(dist))
    dz = road_z - door_z
    g = RAMP_MAX.get(door_kind, 0.10)
    if abs(dz) < 0.03:
        return Link("level", dist, 0.0, 0, "The way out is level with the road.")
    if dist > 0 and abs(dz) / dist <= g:
        return Link("ramp", dist, abs(dz) / dist, 0,
                    f"The way out runs {'up' if dz > 0 else 'down'} {abs(dz) / dist * 100:.1f} % to the road.")
    if door_kind == "door":
        n = int(math.ceil(abs(dz) / STEP_RISE - 1e-9))
        run = LANDING + n * STEP_GOING
        w = f"{n} steps {'up' if dz > 0 else 'down'} to the road ({abs(dz):.2f} m)."
        if run > dist:
            w += f" They need {run:.1f} m; the road is {dist:.1f} m away – the steps run along the wall."
        return Link("steps", run, 0.0, n, w)
    need = abs(dz) / g
    return Link("longer", need, g, 0, f"A drive of {need:.0f} m at {g * 100:.0f} % reaches the road ({abs(dz):.1f} m "
                f"{'up' if dz > 0 else 'down'}); it is {dist:.0f} m away – the drive bends, or set the floor nearer the "
                "road's height.")


# ------------------------------------------------------------------------- B6: the ground changed under a building

REFIT_SAY = 0.25      # m: a Fit that would move the floor more than this is said


def refit_hint(t: T.Terrain, b: S.Building, method: str = "pad") -> str | None:
    """After the user changed the ground round a building (brush, a new road): the building STAYS (its stamp keeps
    its flat ground – the user's floor is never moved by a brush) and, when Fit to the ground would now put the floor
    more than ``REFIT_SAY`` elsewhere, one line says so (with the button beside it)."""
    d = choose(t, b, method=method).level - b.level        # against its own way (breaker finding 8)
    if abs(d) <= REFIT_SAY:
        return None
    return (f"The ground round {b.name or 'this building'} has changed: Fit to the ground would put its floor "
            f"{abs(d):.1f} m {'higher' if d > 0 else 'lower'}.")


# --------------------------------------------------------------- B5: what a building would stand on (said, never refused)

def under(t: T.Terrain, b: S.Building, step: float = 0.5) -> list:
    """Plain lines for what lies under the building's walls and floor: a road, water, plants. Shown while dragging
    (the outline turns red) and beside the building after the release – never a refusal: the road, the water and the
    plants stay in the project and come back as they were when it moves away (tests/test_site_move_0756.py)."""
    X, Y = S._samples(b.polys, step, b.wall_half)
    out = []
    names = {"road": "the road", "pond": "the pond", "lake": "the lake", "river": "the river"}
    for st in t.stamps:
        kind = st.KIND
        if kind not in names:
            continue
        nm = getattr(st, "name", "") or st.id
        if kind == "road":
            k = st.keep(X, Y, 0.0)
            hit = k is not None and float(np.min(k)) < 0.5
        else:
            k = st.keep(X, Y, 0.0)
            if k is not None:
                hit = float(np.min(k)) < 0.5
            else:
                hit = bool(np.any(st.wet(X, Y, t._bilinear(t.base, X, Y))))
        if hit:
            if kind == "road":
                out.append(f"It stands on {names[kind]} “{nm}”.")
            else:
                lv = float(getattr(st, "level", b.level))
                deep = lv - b.level
                w = f"It stands in {names[kind]} “{nm}”"
                out.append(w + (f": its floor is {deep:.1f} m under the water." if deep > 0 else
                                f": on piles its floor would stand {-deep:.1f} m over the water."))
    plants = 0.0
    for name, ch in t.channels.items():
        if name.startswith("pl_"):
            plants = max(plants, float(np.max(t._bilinear(ch, X, Y))))
    if plants > 0.05:
        out.append("Plants painted under it are left out while it stands here.")
    return out
