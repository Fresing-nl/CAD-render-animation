"""Clearances, reach envelope, exclusion zone and ground footprint of a lift (task 0349, Lifting lane L6b) – plain
Python with NumPy, no Blender.

* **Clearance** (``Clearance``): the smallest distance between what moves in the lift – the crane's parts that turn
  with the slew (boom, superstructure, counterweight, hook block), the load and its rigging – and every obstacle (the
  project's other parts and props), at any joint values. Each moving part is points on its surface (5 cm apart) in its
  joint's frame at zero, the obstacles one set of triangles (``Triangles``; the app: Blender's BVH tree): the distance
  is from those points to the nearest triangle (the true gap, or up to ~3 cm more), looked for only where a part's
  box comes near an obstacle's box. What carries – the ground, a floor, a deck UNDER the load or the crane – is no
  obstacle to what is above it; what stands on it or beside it is, also at the pick and the set-down (task 0852l,
  ``core/lifting_around``). The row joins ``lifting_path.Checks.at`` (id
  ``CLR``): use = the clearance needed / the distance, colours like C1 (amber from the crane limit, red under the
  clearance needed).
* **Reach envelope** (``reach``, ``range_curve``): the radius out to which the chart that applies carries the gross
  load (100 %) and out to the amber limit – drawn as rings round the slew axis – and the range diagram: the hook's
  highest point over the radius as the boom luffs, with the chart's rows.
* **Exclusion zone** (``exclusion_zone``): the convex outline on the ground round the crane's tail swing (OSHA 29 CFR
  1926.1424(a): mark the swing radius of the rotating superstructure), its outriggers or tracks and the load's path,
  widened by a margin.
* **Ground footprint** (``footprint``): every outrigger pad / mat with its reaction and pressure, every crawler track
  in pieces with the pressure under each, coloured by the ground limit (C5 / C6), at one moment.
* **Plan sheet** (``plan_svg``, ``range_svg``, ``sheet_html``): the plan view, the range diagram and the checks table
  as one page to print.

Units: metres and kg (Pa for pressures, N for reactions); the crane's own frame in mm only inside ``Supports``.
"""

from __future__ import annotations

import re
import html
import math
from dataclasses import dataclass, field

import numpy as np

from . import clash
from . import lifting
from . import lifting_around as A
from . import lifting_path as P
from . import lifting_reach as LR
from . import units as U
from . import units_text as ut


def _metric(units) -> bool:
    """No units given, or the old "m" / "mm" (task 0536k): the SVGs' labels as they always were (metres, tonnes)."""
    return units is None or isinstance(units, str)


def _scale_word(units, kind: str) -> tuple:
    """(SI -> the unit's number, its word) of ``kind`` in ``units`` (a Choice); feet + inches as feet."""
    u = units.unit(kind)
    if u.key == "ft_in":
        u = U.KINDS[kind]["ft"]
    return u.scale, u.word

REQUIRED_DEFAULT = 3.05            # m – OSHA 29 CFR 1926.1408 Table A: 10 ft to power lines up to 50 kV
REQUIRED_SOURCE = "OSHA 29 CFR 1926.1408, Table A: 10 ft (3.05 m) from power lines up to 50 kV"
POWER_WORDS = re.compile(r"power\s*line|overhead\s*line|powerline|catenary|\bkv\b|\bhv\b|high.voltage|\bpylon\b", re.I)


def is_power_line(name: str) -> bool:
    """An obstacle named like a power line (the app knows no kinds: the name is all there is)."""
    return bool(POWER_WORDS.search(str(name or "")))


def required_words_kinds(required: dict, counts: dict) -> str:
    """Task 0533: what each kind's distance stands on, for the kinds the plan has obstacles of."""
    out = []
    for k in KINDS:
        if not counts.get(k) and k != "power":
            continue
        m = float(required.get(k, REQUIRED_DEFAULT))
        if k == "power":
            src = REQUIRED_SOURCE if abs(m - REQUIRED_DEFAULT) < 1e-6 else "set for this plan (a higher voltage needs more)"
            if not counts.get(k):
                continue
            out.append(f"power lines {ut.dist(m, 2)} – {src}")
        else:
            out.append(f"{KIND_PLURAL[k]} {ut.dist(m, 2)} – set for this plan (no standard gives one number)")
    return "; ".join(out) if out else "no obstacle near the lift"


def required_words(required: float, names=()) -> str:
    """What the clearance needed stands on, by kind of obstacle (0483 B7 row 9: two cranes' hook blocks were judged
    "from power lines"). Power lines keep the OSHA line; a machine, crane or structure gets plain words – the same
    number until a separate machine distance is decided."""
    names = [str(n) for n in names or ()]
    power = any(is_power_line(n) for n in names)
    other = (not names) or any(not is_power_line(n) for n in names)
    oshas = REQUIRED_SOURCE
    if abs(float(required) - REQUIRED_DEFAULT) > 1e-6:
        mine = f"{ut.dist(float(required), 2)}, set for this plan"
        return mine + ("; for power lines the default is " + oshas if power else "")
    parts = []
    if other:
        parts.append(f"{ut.dist(REQUIRED_DEFAULT, 2)}, set for this plan: for a machine, a crane or a structure no standard "
                     "distance is built in, so the default stays until you set another")
    if power:
        parts.append(("for power lines: " if other else "") + oshas)
    return "; ".join(parts)
# Task 0533 (user tests L4): three kinds of obstacle, each with its own distance needed (the plan's three numbers).
KINDS = ("power", "machine", "structure")
KIND_WORDS = {"power": "power line", "machine": "machine", "structure": "structure"}
KIND_PLURAL = {"power": "power lines", "machine": "machines", "structure": "structures"}
# OSHA 29 CFR 1926.1408 Table A: minimum clearance by the line's voltage (kV up to, m)
VOLTAGE_TABLE = ((50, 3.05), (200, 4.60), (350, 6.10), (500, 7.62), (750, 10.67), (1000, 13.72))


def voltage_line() -> str:
    """The voltage table in one line (the Clearance panel and the plan's notes)."""
    parts, lo = [], 0
    for kv, m in VOLTAGE_TABLE:
        parts.append((f"up to {kv} kV" if not lo else f"{lo}–{kv} kV") + f" {ut.dist(m, 2)}")
        lo = kv
    return "OSHA Table A: " + " · ".join(parts) + " (over 1000 kV: the line's owner says)."


def kind_of(name: str, machine: bool = False, own: str = "") -> str:
    """An obstacle's kind: its own (``own``, set by the user), else another crane's or machine's part = machine, a
    power-line name = power, else structure."""
    if own in KINDS:
        return own
    if machine:
        return "machine"
    return "power" if is_power_line(name) else "structure"


MARGIN_DEFAULT = 1.0               # m round the exclusion zone (the user's choice, no guideline)
NEED = 1.1                         # distances are searched out to this share past the amber border
SPACING = 0.05                     # m between a moving part's surface points
MOST_POINTS = 20000                # about this many surface points of one part at most (more: wider apart)
FACING = 0.999                     # a point straight below an obstacle's face, behind it: inside the obstacle
GROUP = 0.15                       # m: a moving part's points are looked at in cubes this big first …
TOP_GROUP = 1.0                    # … and those cubes in cubes this big before
FAR = 1e9
TOUCHING = 0.0005                  # m: this near is touching – no nearer one is looked for
HUNG = ("load", "rigging")         # the bodies that hang on the hook


# ---------------------------------------------------------------------------------------------------------------------
# clearance

def _moved_box(M, lo, hi):
    c = clash.transform(M, clash.corners(lo[None], hi[None])[0])
    return c.min(axis=0), c.max(axis=0)


@dataclass
class Body:
    """A part that moves in the lift: points on its surface (``SPACING`` apart, its corners too) in its joint's frame
    at zero (m), sorted into groups of a ``GROUP`` m cube – each group a point of its own (``reps``), the furthest of
    its points ``radius`` from it, its points ``points[start[g]:start[g + 1]]`` – the joint (rig name; None: it
    stands) and its kind: "crane", "load" or "rigging"."""

    name: str
    kind: str
    joint: str | None
    points: np.ndarray
    lo: np.ndarray
    hi: np.ndarray
    reps: np.ndarray = None
    radius: np.ndarray = None
    start: np.ndarray = None
    spacing: float = 0.05              # m between its points (wider on a very large part: ``sample``)
    top: tuple = None                  # the groups grouped again in ``TOP_GROUP`` cubes: (reps, radius, members, start)

    def __post_init__(self):
        if self.reps is None:
            self.points, self.reps, self.radius, self.start = grouped(self.points)
        if self.top is None:
            self.top = regrouped(self.reps, self.radius)


def regrouped(reps, radius, size: float = None) -> tuple:
    """Groups of groups: (one group point of each, how far its groups' points reach from it, the groups' numbers
    sorted by bigger group, where each bigger group starts)."""
    size = TOP_GROUP if size is None else size
    r = np.asarray(reps, float)
    if not len(r):
        return np.zeros((0, 3)), np.zeros(0), np.zeros(0, np.int64), np.zeros(1, np.int64)
    key = np.floor(r / size).astype(np.int64)
    order = np.lexsort((key[:, 2], key[:, 1], key[:, 0]))
    k = key[order]
    new = np.ones(len(order), bool)
    new[1:] = np.any(k[1:] != k[:-1], axis=1)
    start = np.r_[np.flatnonzero(new), len(order)]
    top_reps, top_rad = [], []
    for a, b in zip(start[:-1], start[1:]):
        mem = order[a:b]
        mid = r[mem].mean(axis=0)
        rep = r[mem[int(np.argmin(np.linalg.norm(r[mem] - mid, axis=1)))]]
        top_reps.append(rep)
        top_rad.append(float(np.max(np.linalg.norm(r[mem] - rep, axis=1) + np.asarray(radius)[mem])))
    return np.array(top_reps), np.array(top_rad), order, start


def grouped(points, size: float = None):
    """(points sorted by group, one of each group's points (the nearest to its middle), how far its furthest point
    lies from it, where each group starts): groups = cubes of ``size`` m."""
    size = GROUP if size is None else size
    p = np.asarray(points, float)
    if not len(p):
        return p, np.zeros((0, 3)), np.zeros(0), np.zeros(1, np.int64)
    key = np.floor(p / size).astype(np.int64)
    order = np.lexsort((key[:, 2], key[:, 1], key[:, 0]))
    p, key = p[order], key[order]
    new = np.ones(len(p), bool)
    new[1:] = np.any(key[1:] != key[:-1], axis=1)
    start = np.r_[np.flatnonzero(new), len(p)]
    g = np.repeat(np.arange(len(start) - 1), np.diff(start))
    n = np.diff(start).astype(float)
    mid = np.zeros((len(n), 3))
    np.add.at(mid, g, p)
    mid /= n[:, None]
    d = np.linalg.norm(p - mid[g], axis=1)
    best = np.full(len(n), np.inf)
    np.minimum.at(best, g, d)
    pick = np.flatnonzero(d <= best[g] + 1e-12)
    first = np.full(len(n), -1, np.int64)
    for i in pick[::-1]:
        first[g[i]] = i
    reps = p[first]
    r = np.linalg.norm(p - reps[g], axis=1)
    radius = np.zeros(len(n))
    np.maximum.at(radius, g, r)
    return p, reps, radius, start


def _subdivide(tri: np.ndarray, longest: float, rounds: int = 12, most: int = 400_000) -> np.ndarray:
    """Triangles (N, 3, 3) cut in four (at their edges' middles) until no edge is longer than ``longest`` (or there
    would be more than ``most``)."""
    for _k in range(rounds):
        if len(tri) > most:
            break
        e = np.linalg.norm(tri - np.roll(tri, -1, axis=1), axis=2).max(axis=1)
        big = e > longest
        if not big.any():
            break
        t = tri[big]
        a, b, c = t[:, 0], t[:, 1], t[:, 2]
        ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        four = np.concatenate([np.stack(x, axis=1) for x in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
        tri = np.concatenate([tri[~big], four])
    return tri


def sample(verts, tris, spacing: float = None, most: int = None) -> tuple:
    """(points on a mesh's surface, the spacing used): its corners and points spread over its faces ``spacing`` apart
    – every face, a long or a wide one, cut first so that its points really lie that close (task 0349's tester: a
    30 m boom's faces got points 0.47 m apart). A part that would need more than about ``most`` points gets them wider
    apart; a finely meshed part (more than ``most`` / 2 faces: a lattice boom) is its own corners, as close as its
    faces' edges (the spacing reported is their typical length). Faces with a corner that is not a number are left
    out. The memory stays bounded whatever the mesh (CC-300's lattice ran out of memory before)."""
    spacing = SPACING if spacing is None else spacing
    most = MOST_POINTS if most is None else most
    v = np.asarray(verts, float)
    t = np.asarray(tris, np.int64).reshape(-1, 3)
    if not len(v):
        return np.zeros((0, 3)), spacing
    if not len(t):                                   # points only: the corners themselves
        return v[np.all(np.isfinite(v), axis=1)], spacing
    t = t[np.all(np.isfinite(v[t]), axis=(1, 2))]
    if not len(t):
        return np.zeros((0, 3)), spacing
    if len(t) > most // 2:                           # finely meshed: its corners
        used = np.unique(t.ravel())
        tri = v[t]
        e = np.linalg.norm(tri - np.roll(tri, -1, axis=1), axis=2).max(axis=1)
        sp = max(spacing, float(np.median(e)))
        return _one_per_cube(v[used], sp / 2.0), sp
    tri = v[t]
    area = 0.5 * float(np.sum(np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)))
    sp = max(spacing, math.sqrt(2.5 * area / max(most, 1)))
    for _k in range(16):
        cut = _subdivide(tri, 16.0 * sp)
        e = np.linalg.norm(cut - np.roll(cut, -1, axis=1), axis=2).max(axis=1)
        n = np.clip(np.ceil(e / sp), 1, 16)
        if float(np.sum((n + 1) * (n + 2) / 2)) <= 3 * most:
            break
        sp *= 1.4
    pts, _w = clash.triangle_points(cut, sp, max_split=16)
    return _one_per_cube(pts, sp / 2.0), sp


def _one_per_cube(pts: np.ndarray, size: float) -> np.ndarray:
    """One point of each ``size`` cube the points fall in (a dropped point lies within size·√3 of a kept one): the
    corners that faces share, and fine meshes' crowded corners, once."""
    if not len(pts):
        return pts
    key = np.floor(pts / size).astype(np.int64)
    key -= key.min(axis=0)
    span = key.max(axis=0) + 1
    flat = (key[:, 0] * span[1] + key[:, 1]) * span[2] + key[:, 2]        # one number per cube (fits: parts < km)
    _u, first = np.unique(flat, return_index=True)
    return pts[np.sort(first)]


def surface_points(verts, tris, spacing: float = None, most: int = None) -> np.ndarray:
    """The points of ``sample``."""
    return sample(verts, tris, spacing, most)[0]


def body(name: str, kind: str, joint, verts, tris) -> Body:
    pts, sp = sample(verts, tris)
    if not len(pts):
        raise ValueError("a part without triangles")
    return Body(name, kind, joint, pts, pts.min(axis=0), pts.max(axis=0), spacing=sp)


def part_closed(part) -> bool:
    _name, v, t = part
    return A.closed(np.asarray(v, float)[np.asarray(t, np.int64).reshape(-1, 3)])


class Triangles:
    """The obstacles as triangles (world, m) with their names: ``nearest(points, need)`` -> (distance, obstacle index;
    -1 when none is within ``need``), worked out exactly (closest point on every triangle near the point) in plain
    NumPy – for tests and small sets. The app hands its own (Blender's BVH tree) with the same methods."""

    def __init__(self, parts):
        """``parts`` [(name, verts (N, 3) world m, tris (T, 3))]."""
        self.parts = list(parts)
        self.names, tri, owner = [], [], []
        for k, (name, v, t) in enumerate(parts):
            v, t = np.asarray(v, float), np.asarray(t, np.int64).reshape(-1, 3)
            self.names.append(name)
            tri.append(v[t])
            owner.append(np.full(len(t), k))
        self.tri = np.concatenate(tri) if tri else np.zeros((0, 3, 3))
        self.owner = np.concatenate(owner) if owner else np.zeros(0, np.int64)
        self.lo = np.array([x.min(axis=(0, 1)) for x in tri]) if tri else np.zeros((0, 3))
        self.hi = np.array([x.max(axis=(0, 1)) for x in tri]) if tri else np.zeros((0, 3))
        self.tlo, self.thi = self.tri.min(axis=1), self.tri.max(axis=1)

    def nearest(self, points, need: float):
        pts = np.asarray(points, float)
        d = np.full(len(pts), np.inf)
        who = np.full(len(pts), -1, np.int64)
        for i, p in enumerate(pts):
            g = np.maximum(0.0, np.maximum(self.tlo - p, p - self.thi))
            near = np.flatnonzero(np.einsum("ij,ij->i", g, g) <= need * need)
            if not len(near):
                continue
            q = clash.closest_on_triangles(p, self.tri[near])
            dd = np.linalg.norm(q - p, axis=1)
            k = int(np.argmin(dd))
            if dd[k] <= need:
                t = self.tri[near[k]]
                n = np.cross(t[1] - t[0], t[2] - t[0])
                d[i], who[i] = (0.0 if behind(p - q[k], n) else dd[k]), self.owner[near[k]]
        return d, who

    def closed(self, k: int) -> bool:
        """Obstacle ``k`` has an inside (a wall or a backdrop drawn as a sheet has none)."""
        return part_closed(self.parts[k])

    def without(self, drop):
        """The same obstacles less those with the indices ``drop``: (``Triangles``, their indices here)."""
        keep = [k for k in range(len(self.parts)) if k not in drop]
        return Triangles([self.parts[k] for k in keep]), np.array(keep, np.int64)


def behind(gap, normal) -> bool:
    """A point ``gap`` from the nearest point of a face (``normal``: its outward side) lies inside the obstacle: straight
    below the face, behind it (the clash check's rule – beside a sharp edge the nearest face can point away)."""
    g, n = float(np.linalg.norm(gap)), float(np.linalg.norm(normal))
    return g > 1e-9 and n > 1e-12 and float(np.dot(gap, normal)) < -FACING * g * n


@dataclass
class Nearest:
    distance: float                    # m (FAR: nothing within the search)
    body: str = ""
    obstacle: str = ""
    kind: str = ""
    points: tuple = ()                 # (the body's point, world) – where the gap is
    spacing: float = 0.05              # m between that body's points
    kind_of: str = ""                  # task 0533: the obstacle's kind (power / machine / structure), when known


class Clearance:
    """The lift's clearance at any joint values. ``motion(joint, values)`` -> 4 x 4: the joint's frame now relative to
    its frame at zero, in the world (m). ``obstacles``: ``Triangles`` or the app's own with its methods and its
    ``names``, ``lo``, ``hi``. A distance is the nearest obstacle triangle to the body's surface points – they lie
    ``SPACING`` apart, so it is the true gap or up to about half that more."""

    def __init__(self, bodies, obstacles, motion, required: float = REQUIRED_DEFAULT,
                 limits: lifting.Limits = lifting.DEFAULT_LIMITS, carried=None, stand=()):
        self.bodies = list(bodies)
        self.obstacles = obstacles
        self.motion = motion
        self.required = max(float(required), 1e-3)
        self.limits = limits
        # task 0852l: what carries (``core/lifting_around``). ``carried`` {obstacle index: (level m, slack m)}: a floor,
        # a deck, the ground – no obstacle to what is above it, one to what is lower than its level less the slack;
        # ``stand`` {obstacle index: the load's lowest point as it stood on it} (or just the indices): the small things
        # the load stands on – no obstacle to it or its rigging while it is that high, one when it is lowered further
        self.carried = dict(carried or {})
        self.stand = dict(stand) if isinstance(stand, dict) else {k: -math.inf for k in stand}
        self._levels = sorted({(lv, sl) for lv, sl in self.carried.values()}, key=lambda x: x[0] - x[1])
        self._mid = None                   # every body's box: its middle, half its size (``_where``)
        self._subs: dict = {}              # frozenset of left-out obstacle indices -> (obstacles without them, indices)
        self.need = NEED * self.required / max(limits.crane, 1e-3)
        self.against = None                # task 0833d: a function -> 4x4 in front of every body's place (``Clearances``)
        self.kind = ""                     # task 0533: the obstacles' kind when they are of one kind ("" = any)

    def _mats(self, values) -> dict:
        out = {}
        for b in self.bodies:
            if b.joint not in out:
                out[b.joint] = np.eye(4) if b.joint is None else np.asarray(self.motion(b.joint, values), float)
        if self.against is not None:
            A_ = self.against()
            out = {j: A_ @ M for j, M in out.items()}
        return out

    def _without(self, skip):
        """(the obstacles less ``skip`` – a nearer left-out one must not hide the rest –, their original indices)."""
        if not skip:
            return self.obstacles, None
        key = frozenset(skip)
        got = self._subs.get(key)
        if got is None:
            got = self.obstacles.without(key)
            if len(self._subs) > 64:
                self._subs.clear()
            self._subs[key] = got
        return got

    def distances(self, values, need: float | None = None) -> list:
        """[(distance m, body, obstacle index, the body's point)] of the bodies that can be the nearest one within
        ``need`` (default: the amber border, a little wider) – each with its own nearest; ``nearest`` takes the
        smallest. First every body's group points (each a surface point); then only the groups that can hold a nearer
        point – a group's points lie within its radius – point by point. The answer is the same as looking at every
        point."""
        need = self.need if need is None else need
        if self.obstacles is None or not len(self.obstacles.names):
            return []
        mats = self._mats(values)
        centre, low = self._where(mats)
        skips = self._skips(mats, low)
        import heapq
        heap: list = []                                  # (lower bound, level, body number, group)
        bodies: list = []
        top = need                                       # the nearest found so far (group points are surface points)
        found: dict = {}                                 # body number -> (distance, obstacle index, point)

        def note(n, back, d, who, pts):
            """The nearest of these points. The group points too (task 0852l): a part deep inside an obstacle is at 0 m, and
            the finer search within a millimetre round it finds no face – "nothing near" for a boom through a roof."""
            i = int(np.argmin(d)) if len(d) else 0
            if len(d) and math.isfinite(d[i]) and d[i] <= need and (n not in found or d[i] < found[n][0]):
                found[n] = (float(d[i]), int(who[i]) if back is None else int(back[who[i]]), pts[i])
        # one look per body first, at the middle of its box: every point of it is at least that distance less its half
        # diagonal away. Nearest bodies first; one that cannot come nearer than what was found is not looked at
        groups: dict = {}
        for i, sk in enumerate(skips):
            groups.setdefault(sk, []).append(i)
        order = []
        for sk, idx in groups.items():
            ob, back = self._without(sk)
            if not len(ob.names):
                continue
            rad = self._size[idx]
            d, _w = ob.nearest(centre[idx], need + float(rad.max(initial=0.0)))
            order += [(float(x), i, float(dc), ob, back) for x, i, dc in zip(d - rad, idx, d) if x <= need]
            deep = [i for i, dc in zip(idx, d) if not math.isfinite(dc)
                    and np.any(np.all((ob.lo <= centre[i]) & (ob.hi >= centre[i]), axis=1))]
            if deep:                                     # no face near: outside everything, or deep inside something
                p = np.array([mats[self.bodies[i].joint][:3, :3] @ self.bodies[i].reps[0]
                              + mats[self.bodies[i].joint][:3, 3] for i in deep])
                dd, ww = ob.nearest(p, FAR)
                for i, x, w, q in zip(deep, dd, ww, p):
                    if x == 0.0 and ob.closed(int(w)):
                        bodies.append((self.bodies[i], None, ob, back))
                        note(len(bodies) - 1, back, np.zeros(1), [w], [q])
                        top = 0.0
        for lb, i, dc, ob, back in sorted(order, key=lambda x: x[:2]):
            if lb > top or top <= TOUCHING:
                break
            b, M = self.bodies[i], mats[self.bodies[i].joint]
            treps, trad, _members, _st = b.top
            tw = treps @ M[:3, :3].T + M[:3, 3]
            n = len(bodies)
            bodies.append((b, M, ob, back))
            d, who = ob.nearest(tw, top + float(trad.max(initial=0.0)))
            if dc == 0.0 and not np.isfinite(d).any():
                d[0], who[0] = (x[0] for x in ob.nearest(tw[:1], FAR))
                d[0] = 0.0 if d[0] == 0.0 and ob.closed(int(who[0])) else np.inf
            note(n, back, d, who, tw)
            top = min(top, float(d.min(initial=np.inf)))
            for k, x in enumerate(d - trad):
                if x <= top:
                    heapq.heappush(heap, (float(x), 1, n, k))
        while heap:
            lb, level, n, k = heapq.heappop(heap)
            if lb > top or top <= TOUCHING:
                break
            b, M, ob, back = bodies[n]
            if level == 1:                               # a bigger group: its groups
                _tr, _trad, members, st = b.top
                grp = members[st[k]:st[k + 1]]
                gw = b.reps[grp] @ M[:3, :3].T + M[:3, 3]
                d, who = ob.nearest(gw, top + float(b.radius[grp].max()) + 1e-3)
                note(n, back, d, who, gw)
                if np.isfinite(d).any():
                    top = min(top, float(np.min(d)))
                for gk, g_lb in zip(grp, d - b.radius[grp]):
                    if g_lb <= top:
                        heapq.heappush(heap, (float(g_lb), 0, n, int(gk)))
                continue
            pts = b.points[b.start[k]:b.start[k + 1]] @ M[:3, :3].T + M[:3, 3]
            dd, ww = ob.nearest(pts, top + 1e-3)
            note(n, back, dd, ww, pts)
            top = min([top, *(x[0] for x in (found.get(n),) if x)])
        return [(dist, bodies[n][0], w, p) for n, (dist, w, p) in found.items()]

    def nearest(self, values) -> Nearest:
        got = self.distances(values)
        if not got:
            return Nearest(FAR)
        d, b, k, p = min(got, key=lambda x: x[0])
        return Nearest(d, b.name, self.obstacles.names[k], b.kind, (tuple(map(float, p)),), b.spacing)

    def _where(self, mats) -> tuple:
        """(the middle of every body's box in the world, its lowest z – of its box: at or under its lowest point)."""
        if self._mid is None or len(self._mid) != len(self.bodies):
            lo = np.array([b.lo for b in self.bodies], float).reshape(-1, 3)
            hi = np.array([b.hi for b in self.bodies], float).reshape(-1, 3)
            self._mid, self._half = (lo + hi) / 2.0, (hi - lo) / 2.0
            self._size = np.linalg.norm(self._half, axis=1)
        if not self.bodies:
            return np.zeros((0, 3)), np.zeros(0)
        M = np.array([mats[b.joint] for b in self.bodies])
        c = np.einsum("nij,nj->ni", M[:, :3, :3], self._mid) + M[:, :3, 3]
        return c, c[:, 2] - np.einsum("nj,nj->n", np.abs(M[:, 2, :3]), self._half)

    def _skips(self, mats, low=None) -> list:
        """Per body the obstacles (indices) that do not count for it where it is: the ground, the floors and the decks
        below it, and – for the load and its rigging – the small things the load stands on. The load and its rigging
        are one here: a shackle above the deck does not see the deck until the load itself is below it."""
        if not self.carried and not self.stand:
            return [frozenset()] * len(self.bodies)
        top = max([lv - sl for lv, sl in self._levels] + [z for z in self.stand.values()])
        low = list(self._where(mats)[1] if low is None else low)
        for i in np.flatnonzero(np.array(low) < top):    # its box reaches lower than a level: its true lowest point
            b, M = self.bodies[i], mats[self.bodies[i].joint]
            low[i] = float((b.points @ M[2, :3]).min()) + float(M[2, 3])
        hung = min([z for z, b in zip(low, self.bodies) if b.kind in HUNG], default=math.inf)
        stand = frozenset(k for k, z in self.stand.items() if hung >= z - A.TOUCH)
        by: dict = {}
        out = []
        for z, b in zip(low, self.bodies):
            z = hung if b.kind in HUNG else z
            n = sum(1 for lv, sl in self._levels if z >= lv - sl)
            if n not in by:
                under = set(self._levels[:n])
                by[n] = frozenset(k for k, x in self.carried.items() if x in under)
            out.append(by[n] | stand if b.kind in HUNG else by[n])
        return out

    @staticmethod
    def who(n) -> str:
        """The moving part in words, its name once: "the load (Pump skid)", "the rigging (FR shackle …)", "BOOM 2"."""
        what = {"load": "the load", "rigging": "the rigging"}.get(n.kind)
        return f"{what} ({n.body})" if what and n.body and n.body != what else (what or n.body)

    def verdict(self, status: str) -> str:
        """The colour and the distances it stands for – in metres, never a "%" (hunt 10 row 5)."""
        req = self.required
        amber = req / self.limits.crane if self.limits.crane else req
        c = P.COLOUR[status]
        to = f" from a {KIND_WORDS[self.kind]}" if self.kind in KIND_WORDS else ""
        if status == lifting.RED:
            return f"{c}: {ut.dist(req, 2)} needed{to}"
        if amber > req + 1e-6:
            return f"{c}: {ut.dist(req, 2)} needed{to}, amber below {ut.dist(amber, 2)}"
        return f"{c}: {ut.dist(req, 2)} needed{to}"

    def row(self, values) -> P.Row:
        n = self.nearest(values)
        req = self.required
        row = P.Row("CLR", P.TITLES["CLR"], amber_at=self.limits.crane)
        row.limit = f"{ut.dist(req, 2)} needed" + (f" ({KIND_PLURAL[self.kind]})" if self.kind in KIND_PLURAL else "")
        if n.distance >= FAR / 2:
            row.status, row.use, row.measure = lifting.OK, req / self.need, -self.need
            row.value = f"more than {ut.dist(self.need, 2)}"
            row.words = (f"Nothing comes within {ut.dist(self.need, 2)} of the boom, the load or the rigging ({ut.dist(req, 2)} "
                         f"needed) – {P.COLOUR[lifting.OK]}.")
            return row
        d = n.distance
        row.use = req / max(d, 1e-6)
        row.measure = -d
        row.status = lifting.status_of(row.use, self.limits.crane)
        row.value = ut.dist(d, 2)
        kind = f" ({KIND_WORDS[self.kind]})" if self.kind in KIND_WORDS else ""
        row.words = f"Clearance {ut.dist(d, 2)}: {self.who(n)} to {n.obstacle}{kind} – {self.verdict(row.status)}."
        if n.spacing > SPACING * 1.01:
            row.words += f" (A large part: measured to about {ut.cm(0.6 * n.spacing, 0)}.)"
        return row


class Clearances:
    """Task 0533 (user tests L4): the clearance with a distance needed per kind of obstacle – one ``Clearance`` per
    kind on that kind's obstacles (``kinds``: one per obstacle, ``KINDS``; ``required``: kind -> m). The same methods
    as ``Clearance``; a moment's row is the kind whose use (distance needed / distance) is the highest."""

    def __init__(self, bodies, obstacles, motion, required: dict, kinds, limits: lifting.Limits = lifting.DEFAULT_LIMITS,
                 carried=None, stand=(), unseen=(), groups=None, against=None):
        """``carried`` / ``stand``: ``Clearance``'s, by obstacle; ``unseen``: the names of what is there and was not
        looked at – every row says them (task 0852l: never green for something not looked at). ``groups`` (one key per
        obstacle) and ``against`` {key: function -> 4x4}: what moves otherwise than the crane, as a quay beside a lift on
        a ship (task 0833d) – the matrix takes the crane's bodies into that group's own frame at the moment looked at."""
        carried = dict(carried or {})
        stand = stand if isinstance(stand, dict) else {k: -math.inf for k in stand}
        self.unseen = list(unseen)
        self.obstacles = obstacles
        self.carried, self.stand = carried, dict(stand)
        self.bodies = list(bodies)
        self.motion = motion
        self.limits = limits
        self.kinds = list(kinds)
        if len(self.kinds) != len(getattr(obstacles, "names", ())):
            raise ValueError("one kind per obstacle")
        self.required_of = {k: max(float(required.get(k, REQUIRED_DEFAULT)), 1e-3) for k in KINDS}
        self.subs = []                    # [(kind, Clearance, original obstacle indices)]
        groups = [None] * len(self.kinds) if groups is None else list(groups)
        against = against or {}

        for k, g in ((k, g) for k in KINDS for g in dict.fromkeys(groups)):
            mine = [i for i, x in enumerate(self.kinds) if x == k and groups[i] == g]
            if not mine:
                continue
            others = set(range(len(self.kinds))) - set(mine)
            sub_ob, back = obstacles.without(others) if others else (obstacles, None)
            at = {x: n for n, x in enumerate(mine)}
            c = Clearance(self.bodies, sub_ob, motion, self.required_of[k], limits,
                          {at[x]: v for x, v in carried.items() if x in at},
                          {at[x]: stand[x] for x in stand if x in at})
            c.kind = k
            c.against = against.get(g)
            self.subs.append((k, c, back))
        self.required = max([c.required for _k, c, _b in self.subs] or [self.required_of["structure"]])
        self.need = max([c.need for _k, c, _b in self.subs] or [NEED * self.required / max(limits.crane, 1e-3)])

    def moving(self, groups, against, keep=None):
        """The same lift with obstacles that move against the crane (``groups``, ``against``: ``__init__``); ``keep``: only
        the obstacles with these numbers."""
        ob, idx = self.obstacles, list(range(len(self.kinds)))
        if keep is not None:
            idx = sorted(keep)
            ob, _back = ob.without(set(range(len(self.kinds))) - set(idx))
        at = {x: n for n, x in enumerate(idx)}
        return Clearances(self.bodies, ob, self.motion, self.required_of, [self.kinds[i] for i in idx], self.limits,
                          {at[k]: v for k, v in self.carried.items() if k in at},
                          {at[k]: v for k, v in self.stand.items() if k in at}, self.unseen,
                          [groups[i] for i in idx], against)

    def counts(self) -> dict:
        return {k: self.kinds.count(k) for k in KINDS}

    def _worst(self, values):
        best, key = None, None
        for k, c, back in self.subs:
            n = c.nearest(values)
            if n.distance >= FAR / 2:
                continue
            use = c.required / max(n.distance, 1e-6)
            if key is None or use > key:
                best, key = (k, c, n), use
        return best

    def nearest(self, values) -> Nearest:
        """The obstacle that matters most at ``values`` (the highest use): its ``kind`` is the obstacle's kind."""
        got = self._worst(values)
        if got is None:
            return Nearest(FAR)
        k, _c, n = got
        n.kind_of = k
        return n

    def distances(self, values, need: float | None = None) -> list:
        out = []
        for _k, c, back in self.subs:
            for d, b, w, p in c.distances(values, need):
                out.append((d, b, int(w) if back is None else int(back[w]), p))
        return out

    def who(self, n) -> str:
        return Clearance.who(n)

    def row(self, values) -> P.Row:
        r = self._row(values)
        if self.unseen:
            r.words += " " + A.left_out_words(self.unseen)
        return r

    def _row(self, values) -> P.Row:
        if not self.subs:
            return Clearance(self.bodies, self.obstacles, self.motion, self.required, self.limits).row(values)
        rows = [(k, c.row(values)) for k, c, _b in self.subs]
        near = [(k, r) for k, r in rows if not str(r.value).startswith("more than")]
        if not near:
            r = max((r for _k, r in rows), key=lambda r: r.use or 0.0)
            here = list(dict.fromkeys(k for k, _c, _b in self.subs))
            reqs = {round(self.required_of[k], 6) for k in here}
            what = (f"{ut.dist(self.required, 2)} needed: " + ", ".join(KIND_PLURAL[k] for k in here)
                    if len(reqs) == 1 else "needed: " + ", ".join(
                f"{KIND_PLURAL[k]} {ut.dist(self.required_of[k], 2)}" for k in here))
            r.words = (f"Nothing comes within {ut.dist(self.need, 2)} of the boom, the load or the rigging ({what}) – "
                       f"{P.COLOUR[lifting.OK]}.")
            r.limit = "; ".join(f"{ut.dist(self.required_of[k], 2)} ({KIND_PLURAL[k]})" for k in here)
            return r
        rank = {lifting.OK: 0, lifting.AMBER: 1, lifting.RED: 2}
        _k, r = max(near, key=lambda kr: (rank.get(kr[1].status, -1), kr[1].use or 0.0))
        return r


# ---------------------------------------------------------------------------------------------------------------------
# reach envelope

@dataclass
class Reach:
    chart: object = None
    gross: float = 0.0                 # kg
    full: float | None = None          # m: the chart carries the gross load out to here (100 %)
    amber: float | None = None         # m: … within the amber limit
    longest: float | None = None       # m: the chart's longest row
    words: str = ""


def reach(chart, gross_kg: float, limits: lifting.Limits = lifting.DEFAULT_LIMITS) -> Reach:
    """How far out the chart carries ``gross_kg``: the longest row whose capacity is at least the gross load (the
    chart's next-longer-radius rule: every radius up to that row), and the same within the amber limit."""
    out = Reach(chart, float(gross_kg))
    if chart is None:
        out.words = "No chart applies to the crane's set-up: no reach ring."
        return out
    rows = [(float(r), c) for r, c in zip(chart.radius, chart.capacity)]
    out.longest = rows[-1][0] if rows else None

    def furthest(share):
        best = None
        for r, c in rows:
            if c is None or float(c) * share < gross_kg - 1e-9:
                break
            best = r
        return best
    out.full, out.amber = furthest(1.0), furthest(limits.crane)
    t = lifting.tonnes(gross_kg)
    lim = f"{limits.crane * 100:.0f} %"
    if out.full is None:
        out.words = f"The chart does not carry {ut.t(t, 2)} even at its shortest radius."
    else:
        out.words = (f"The chart carries {ut.t(t, 2)} out to {ut.dist(out.full)}; within your {lim} limit "
                     + (f"out to {ut.dist(out.amber)}." if out.amber is not None else "nowhere."))
    return out


def range_curve(rig: LR.Rig, values: dict, steps: int = 41) -> list:
    """The range diagram's curve: [(radius m, height m)] of the hook at the top of the hoist as the main boom luffs
    through its range, the other joints as given (telescope, jib, knuckle as they stand)."""
    luff = rig.role.get("luff")
    hoist = rig.role.get("hoist")
    if not luff:
        return []
    lo, hi = rig.limits(luff)
    lo, hi = max(lo, -90.0), min(hi, 90.0)
    v = dict(values)
    if hoist:
        v[hoist] = rig.solve_range(hoist)[0]
    out = []
    for a in np.linspace(lo, hi, steps):
        v[luff] = float(a)
        r, z = rig.radius_height(v)
        out.append((round(r, 3), round(z, 3)))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# exclusion zone

def hull(points) -> list:
    """The convex hull of 2-D points, counter-clockwise (Andrew's monotone chain)."""
    pts = sorted({(round(float(x), 6), round(float(y), 6)) for x, y in points})
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def circle(c, r: float, n: int = 48, outside: bool = False) -> list:
    """``n`` points round a circle; ``outside``: the polygon round it (its edges touch the circle: it holds the whole
    circle – the exclusion zone never falls short of a radius)."""
    if outside:
        r = r / math.cos(math.pi / n)
    return [(c[0] + r * math.cos(2 * math.pi * k / n), c[1] + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def exclusion_zone(slew_centre, tail: float, supports, path, load_r: float, margin: float = MARGIN_DEFAULT,
                   n: int = 32) -> list:
    """The ground outline round the lift (m, the plan's x-y): the tail swing circle round ``slew_centre`` (``tail``:
    the furthest point of what slews from its axis), the corners of the outriggers / tracks (``supports``), the
    hook's path widened by the load's radius, all widened by ``margin``; convex, counter-clockwise."""
    pts = list(circle(slew_centre, max(tail, 0.0), n, outside=True)) if tail > 0 else [tuple(slew_centre)]
    pts += [tuple(p) for p in supports]
    for p in path:
        pts += circle(p, max(load_r, 0.0), 12, outside=True) if load_r > 0 else [tuple(p)]
    h = hull(pts)
    if margin <= 0:
        return h
    grown = []
    for p in h:
        grown += circle(p, margin, n, outside=True)
    return hull(grown)


def polygon_area(poly) -> float:
    a = 0.0
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        a += x0 * y1 - x1 * y0
    return a / 2.0


def inside(poly, p) -> bool:
    """A point in a convex counter-clockwise polygon (on the edge counts)."""
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (x1 - x0) * (p[1] - y0) - (y1 - y0) * (p[0] - x0) < -1e-9:
            return False
    return True


# ---------------------------------------------------------------------------------------------------------------------
# ground footprint

@dataclass
class Patch:
    """One coloured piece of the ground footprint: a rectangle (corners, the crane's ground plane, m) with what it
    carries."""

    kind: str                          # "pad" | "track"
    name: str
    corners: list
    force: float = 0.0                 # N
    pressure: float | None = None      # Pa
    use: float | None = None
    status: str = lifting.NOT_CHECKED
    lifted: bool = False

    def to_dict(self) -> dict:
        return {"kind": self.kind, "name": self.name, "corners": [list(map(float, c)) for c in self.corners],
                "force": self.force, "pressure": self.pressure, "use": self.use, "status": self.status,
                "lifted": self.lifted}


PAD_NAMES = ("front left", "front right", "rear left", "rear right")


def _rect(cx, cy, w, l):
    return [(cx - w / 2, cy - l / 2), (cx + w / 2, cy - l / 2), (cx + w / 2, cy + l / 2), (cx - w / 2, cy + l / 2)]


def footprint(checks: P.Checks, values: dict, pieces: int = 8) -> list:
    """[Patch] of the crane's ground support at ``values`` (in the crane's level frame, m – with a crawler's travel):
    the four outrigger pads (the plan's mat, else the file's pad) or the two tracks in ``pieces`` each. Each with its
    share of the load and the ground pressure against the allowable entered (grey when none is)."""
    sup, plan = checks.sup, checks.plan
    lim = plan.limits
    if sup.problem:
        return []
    items = sup.items(values, checks.cw, checks.hanging_kg())
    allow = plan.allowable_pa
    shift = np.zeros(2)
    if sup.travel:
        v0 = sup.carrier_values(values)
        p0 = checks.rig.moved(sup.travel, np.zeros(3), values) - checks.rig.moved(sup.travel, np.zeros(3), v0)
        shift = P._flat(sup.up, p0) * sup.rig_m
    out = []
    if sup.outr is not None:
        o = sup.outr
        sp = LR.outrigger_spread(checks.data, values)
        if not LR._number(o.get("a")) or sp is None:
            return []
        a, b = float(o["a"]) * sup.f_m, sp / 2.0
        c = [float(x) * sup.f_m for x in (o.get("centre") or (0.0, 0.0))]
        mat = plan.mat
        if mat is None:
            pad = o.get("pad")
            mat = (float(pad[0]) * sup.f_m, float(pad[1]) * sup.f_m) if isinstance(pad, (list, tuple)) else (0.6, 0.6)
        try:
            re = lifting.outrigger_reactions(items, a, b, c)
        except ValueError:
            return []
        area = mat[0] * mat[1]
        for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
            px, py = c[0] + sx * a, c[1] + sy * b
            pt = Patch("pad", PAD_NAMES[i], _rect(px, py, mat[0], mat[1]))
            if re.reactions is None:
                pt.status = lifting.RED
                pt.lifted = True
            else:
                r = float(re.reactions[i])
                pt.force, pt.pressure = r, r / area
                pt.lifted = r <= 1e-6
                if allow:
                    pt.use = pt.pressure / allow
                    pt.status = lifting.status_of(pt.use, lim.ground)
                if re.lifted is not None and i == re.lifted and pt.status == lifting.OK:
                    pt.status = lifting.AMBER
            out.append(pt)
    elif sup.trk is not None:
        t = sup.trk
        g, L, w = (float(t[k]) * sup.f_m for k in ("gauge", "length", "width"))
        c = [float(x) * sup.f_m for x in (t.get("centre") or (0.0, 0.0))]
        try:
            pm, x, y = lifting.resultant(items)
            res = lifting.tracks(pm, x - c[0], y - c[1], g, L, w, allowable=allow, limits=lim)
        except ValueError:
            return []
        d = res.details
        e = x - c[0]
        for k, side in enumerate((1, -1)):
            ty = c[1] + side * g / 2
            for j in range(pieces):
                x0 = -L / 2 + L * j / pieces
                x1 = x0 + L / pieces
                xm = (x0 + x1) / 2
                name = f"{'left' if side > 0 else 'right'} track {j + 1}"
                pt = Patch("track", name, [(c[0] + x0, ty - w / 2), (c[0] + x1, ty - w / 2), (c[0] + x1, ty + w / 2),
                                           (c[0] + x0, ty + w / 2)])
                if not d:
                    pt.status, pt.lifted = lifting.RED, True
                    out.append(pt)
                    continue
                pmax, pmin, contact = d["p_max"][k], d["p_min"][k], d["contact"][k]
                s = 1.0 if e >= 0 else -1.0
                u = (s * xm + L / 2) / L                  # 0 at the light end, 1 at the heavy end
                if d["shape"] == "trapezoid":
                    p = pmin + (pmax - pmin) * u
                else:
                    reach_ = (s * xm + L / 2) - (L - contact)
                    p = max(0.0, pmax * reach_ / contact) if contact > 0 else 0.0
                pt.pressure = p
                pt.force = p * w * L / pieces
                pt.lifted = p <= 1e-6
                if allow:
                    pt.use = p / allow
                    pt.status = lifting.status_of(pt.use, lim.ground)
                out.append(pt)
    if np.any(shift):
        for pt in out:
            pt.corners = [(cx + shift[0], cy + shift[1]) for cx, cy in pt.corners]
    return out


# ---------------------------------------------------------------------------------------------------------------------
# the plan sheet (SVG + HTML)

RGB = {lifting.OK: "#4caf50", lifting.AMBER: "#f9a825", lifting.RED: "#e53935", lifting.NOT_CHECKED: "#9e9e9e"}


def _fit(points, w: float, h: float, pad: float = 24.0):
    pts = np.asarray([p for p in points], float).reshape(-1, 2)
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    span = np.maximum(hi - lo, 1e-6)
    s = min((w - 2 * pad) / span[0], (h - 2 * pad) / span[1])
    off = np.array([pad + (w - 2 * pad - s * span[0]) / 2, pad + (h - 2 * pad - s * span[1]) / 2])

    def to(p):
        q = (np.asarray(p, float) - lo) * s + off
        return float(q[0]), float(h - q[1])
    return to, s


def _poly(to, pts, **attr) -> str:
    a = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in attr.items())
    return '<polygon points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in (to(p) for p in pts)) + f'" {a}/>'


def _line(to, pts, **attr) -> str:
    a = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in attr.items())
    return '<polyline points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in (to(p) for p in pts)) + f'" {a}/>'


def nice(x: float) -> float:
    """The largest 1, 2 or 5 × 10^k not over ``x`` (a scale bar, a tick step)."""
    if x <= 0 or not math.isfinite(x):
        return 1.0
    k = 10 ** math.floor(math.log10(x))
    return max(m * k for m in (1, 2, 5) if m * k <= x * (1 + 1e-9))


def _sectors_svg(to, v) -> list:
    """Task 0858b: the slew range and no-go areas (``blender/lifting_deck.view``), their names and angles."""
    if not v:
        return []
    out = []
    if v.get("range"):
        out.append(_poly(to, v["range"]["outline"], fill="#9e9e9e", fill_opacity="0.20", stroke="#616161", stroke_width="1"))
    for a in v.get("areas") or ():
        out.append(_poly(to, a["outline"], fill="#e53935", fill_opacity="0.18", stroke="#c62828", stroke_width="1.2"))
    for a in v.get("areas") or ():
        pts = a["outline"][:-1]
        m, c = pts[len(pts) // 2], v["centre"]
        x, y = to((c[0] + 0.72 * (m[0] - c[0]), c[1] + 0.72 * (m[1] - c[1])))
        words = f"{a['name']} {a['first']:.0f}°–{a['last']:.0f}°"
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" fill="#b71c1c" text-anchor="middle">{html.escape(words)}</text>')
    out.append(_line(to, v["boom"], fill="none", stroke="#c62828" if v.get("blocked") else "#2e7d32", stroke_width="2.5"))
    if v.get("ship"):                                       # 0° = the stern: said where it is
        c, r, z = v["centre"], v["radius"], v["zero"]
        x, y = to((c[0] + r * math.cos(z), c[1] + r * math.sin(z)))
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" fill="#333" text-anchor="middle">0° stern</text>')
    return out


def plan_svg(view: dict, w: float = 720.0, h: float = 520.0, units=None) -> str:
    """The plan view (top, to scale): the exclusion zone, the reach rings, the crane's footprint coloured by the
    ground check, the hook's path, the pick and the set-down, a scale bar and north-up axes. ``view``: world x-y (m)
    of ``zone``, ``slew``, ``rings`` [(radius, status)], ``patches`` [Patch dicts], ``path``, ``obstacles`` [(name,
    [corners])], ``nearest`` (two points or None)."""
    pts = list(view.get("zone") or []) + [tuple(view["slew"])]
    for r, _st in view.get("rings") or []:
        pts += circle(view["slew"], r, 8)
    for pt in view.get("patches") or []:
        pts += [tuple(c) for c in pt["corners"]]
    pts += [tuple(p) for p in view.get("path") or []]
    to, s = _fit(pts, w, h)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" width="{w:.0f}" height="{h:.0f}" '
           'font-family="sans-serif" font-size="11">', f'<rect width="{w:.0f}" height="{h:.0f}" fill="#fff"/>']
    for name, corners in view.get("obstacles") or []:
        if len(corners) >= 3:
            out.append(_poly(to, corners, fill="#cfd8dc", stroke="#90a4ae", stroke_width="0.8"))
    zone = view.get("zone") or []
    if len(zone) >= 3:
        out.append(_poly(to, zone, fill="#ffebee", fill_opacity="0.6", stroke="#c62828", stroke_width="2",
                         stroke_dasharray="8 4"))
        x, y = to(max(zone, key=lambda p: p[1]))
        out.append(f'<text x="{x:.1f}" y="{y - 6:.1f}" fill="#c62828" text-anchor="middle">Exclusion zone</text>')
    for r, st in view.get("rings") or []:
        out.append(_line(to, circle(view["slew"], r, 96) + [circle(view["slew"], r, 96)[0]], fill="none",
                         stroke=RGB.get(st, "#555"), stroke_width="1.6"))
        x, y = to((view["slew"][0] + r, view["slew"][1]))
        words = f"{r:g} m" if _metric(units) else U.show(r, "distance", choice=units, trim=True)
        out.append(f'<text x="{x + 3:.1f}" y="{y - 3:.1f}" fill="{RGB.get(st, "#555")}">{html.escape(words)}</text>')
    for pt in view.get("patches") or []:
        out.append(_poly(to, pt["corners"], fill=RGB.get(pt["status"], "#999"), stroke="#333", stroke_width="0.6"))
    out += _sectors_svg(to, view.get("sectors"))
    path = [tuple(p) for p in view.get("path") or []]
    if len(path) >= 2:
        out.append(_line(to, path, fill="none", stroke="#1565c0", stroke_width="2"))
        for p, lab in ((path[0], "pick"), (path[-1], "set-down")):
            x, y = to(p)
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="#1565c0"/>'
                       f'<text x="{x + 6:.1f}" y="{y + 4:.1f}" fill="#1565c0">{lab}</text>')
    x, y = to(view["slew"])
    out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="#000"/>')
    near = view.get("nearest")
    if near:
        out.append(_line(to, near, fill="none", stroke="#6a1b9a", stroke_width="1.5", stroke_dasharray="3 2"))
    if _metric(units):
        bar = nice(100.0 / s)
        words = f"{bar:g} m"
    else:                                   # task 0536k: a round number in the output unit
        k, word = _scale_word(units, "distance")
        bar = nice(100.0 / s * k) / k
        words = f"{bar * k:g} {word}"
    out.append(f'<line x1="20" y1="{h - 14:.0f}" x2="{20 + bar * s:.1f}" y2="{h - 14:.0f}" stroke="#000" '
               f'stroke-width="2"/><text x="20" y="{h - 20:.0f}">{html.escape(words)}</text>')
    out.append(f'<text x="{w - 20:.0f}" y="30" text-anchor="middle">N</text><line x1="{w - 20:.0f}" y1="36" '
               f'x2="{w - 20:.0f}" y2="60" stroke="#000"/>')
    out.append("</svg>")
    return "\n".join(out)


def range_svg(curve, chart_rows, full: float | None, amber: float | None, hook=None, path=(), w: float = 520.0,
              h: float = 360.0, units=None) -> str:
    """The range diagram: the hook's highest point over the radius as the boom luffs (``curve`` [(r, z)]), the chart's
    rows (radius, capacity t) as ticks, the reach of the gross load (100 % red line, amber limit), the hook now and
    along the path [(r, z)]."""
    pts = [tuple(p) for p in curve] + [(0.0, 0.0)] + [tuple(p) for p in path] + ([tuple(hook)] if hook else [])
    pts += [(float(r), 0.0) for r, _c in chart_rows]
    to, _s = _fit(pts, w, h, pad=36.0)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" width="{w:.0f}" height="{h:.0f}" '
           'font-family="sans-serif" font-size="10">', f'<rect width="{w:.0f}" height="{h:.0f}" fill="#fff"/>']
    x0, y0 = to((0.0, 0.0))
    xm = max([p[0] for p in pts] + [1.0])
    zm = max([p[1] for p in pts] + [1.0])
    x1, _ = to((xm, 0.0))
    _, y1 = to((0.0, zm))
    lk, lw = (1.0, "m") if _metric(units) else _scale_word(units, "distance")    # task 0536k: the axes' unit
    mk, mw = (None, "t") if _metric(units) else _scale_word(units, "mass")
    out.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y0:.1f}" stroke="#000"/>'
               f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x0:.1f}" y2="{y1:.1f}" stroke="#000"/>'
               f'<text x="{x1:.1f}" y="{y0 + 24:.1f}" text-anchor="end">radius ({lw})</text>'
               f'<text x="{x0 + 4:.1f}" y="{y1 + 4:.1f}">hook height ({lw})</text>')
    for lim, col in ((amber, RGB[lifting.AMBER]), (full, RGB[lifting.RED])):
        if lim is not None:
            xa, _ = to((lim, 0.0))
            out.append(f'<line x1="{xa:.1f}" y1="{y0:.1f}" x2="{xa:.1f}" y2="{y1:.1f}" stroke="{col}" '
                       f'stroke-width="1.5" stroke-dasharray="5 3"/>')
    if len(curve) >= 2:
        out.append(_line(to, curve, fill="none", stroke="#37474f", stroke_width="2"))
    last = -1e9
    for r, c in chart_rows:
        xr, _ = to((float(r), 0.0))
        out.append(f'<line x1="{xr:.1f}" y1="{y0:.1f}" x2="{xr:.1f}" y2="{y0 + 5:.1f}" stroke="#000"/>')
        if xr - last < 24.0:                    # rows close together: a tick only, their numbers would overlap
            continue
        last = xr
        rt = f"{float(r):g}" if lk == 1.0 else f"{float(r) * lk:.3g}"
        ct = "" if c is None else (f"{lifting.tonnes(c):.3g}" if mk is None
                                   else U.show(float(c), "mass", choice=units, word=False, sig=3))
        out.append(f'<text x="{xr:.1f}" y="{y0 + 14:.1f}" text-anchor="middle" font-size="8">{rt}</text>'
                   + (f'<text x="{xr:.1f}" y="{y0 - 4:.1f}" text-anchor="middle" font-size="8" fill="#555">'
                      f'{ct}</text>' if c is not None else ""))
    step = nice(zm * lk / 5.0) / lk
    z = step
    while z <= zm + 1e-9:
        _, yz = to((0.0, z))
        out.append(f'<line x1="{x0 - 4:.1f}" y1="{yz:.1f}" x2="{x0:.1f}" y2="{yz:.1f}" stroke="#000"/>'
                   f'<text x="{x0 - 6:.1f}" y="{yz + 3:.1f}" text-anchor="end" font-size="8">{round(z * lk, 6):g}</text>')
        z += step
    if path:
        out.append(_line(to, path, fill="none", stroke="#1565c0", stroke_width="1.5"))
    if hook:
        xh, yh = to(hook)
        out.append(f'<circle cx="{xh:.1f}" cy="{yh:.1f}" r="4" fill="#1565c0"/>')
    out.append(f'<text x="{w - 8:.0f}" y="14" text-anchor="end" fill="#555">chart capacity ({mw}) over each row</text>')
    out.append("</svg>")
    return "\n".join(out)


def sheet_html(title: str, lines: list, plan: str, rng: str, rows: list, notes: list) -> str:
    """The plan sheet: a header (``lines`` of "label: value"), the plan view, the range diagram, the checks table
    (``rows``: P.Row) and notes – one page to print (A4 landscape)."""
    e = html.escape
    head = "".join(f"<div><b>{e(k)}</b> {e(v)}</div>" for k, v in lines)
    trs = "".join(
        f'<tr><td><span class="dot" style="background:{RGB.get(r.status, "#999")}"></span>{e(r.title)}</td>'
        f"<td>{e(P.COLOUR[r.status])}</td><td>{'' if r.use is None or r.id == 'CLR' else f'{r.use * 100:.0f} %'}</td>"
        f"<td>{e(r.value)}</td><td>{e(r.limit)}</td><td>{'' if r.t is None else f'{r.t:.1f}'}</td>"
        f"<td>{e(r.words)}</td></tr>" for r in rows)
    ns = "".join(f"<li>{e(n)}</li>" for n in notes)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{e(title)}</title>
<style>
@page {{ size: A4 landscape; margin: 12mm; }}
body {{ font-family: sans-serif; font-size: 11px; color: #222; margin: 16px; }}
h1 {{ font-size: 18px; margin: 0 0 6px; }}
.head {{ display: grid; grid-template-columns: repeat(3, auto); gap: 2px 18px; margin-bottom: 8px; }}
.views {{ display: flex; gap: 12px; flex-wrap: wrap; align-items: flex-start; }}
.views figure {{ margin: 0; }} figcaption {{ font-weight: bold; margin-bottom: 2px; }}
svg {{ max-width: 100%; height: auto; border: 1px solid #ccc; }}
table {{ border-collapse: collapse; width: 100%; margin-top: 10px; }}
td, th {{ border: 1px solid #ccc; padding: 3px 5px; text-align: left; vertical-align: top; }}
.dot {{ display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 5px; }}
.note {{ color: #555; }}
</style></head><body>
<h1>{e(title)}</h1>
<div class="head">{head}</div>
<div class="views"><figure><figcaption>Plan view</figcaption>{plan}</figure>
<figure><figcaption>Range diagram</figcaption>{rng}</figure></div>
<table><tr><th>Check</th><th>Status</th><th>Use</th><th>Worst value</th><th>Limit</th><th>Frame</th><th>In words</th></tr>
{trs}</table>
<ul class="note">{ns}</ul>
</body></html>
"""
