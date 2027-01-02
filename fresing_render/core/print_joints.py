"""Joints that work in the printed model (task 0871, point 6). NumPy + manifold3d, no Blender; mm on the print.

The joints of a CAD machine are drawn for steel: an eye of 80 mm is 0.8 mm at 1 : 100. So the app does not print the
CAD's own joint, it **builds one that a printer can make** at the same axis, and takes away what is in its way:

* ``hinge`` – a **tongue** on one body turns between two **cheeks** on the other, on a bought pin (an M2 screw with nut,
  1.75 mm filament, a 2 mm rod) or on two printed cones ("in place"). The room for the tongue is the way the tongue
  itself goes from its lowest to its highest angle, one gap wider: **where the way ends, the wall is the stop**.
  ``side`` > 0 makes a loose one: the hole in the tongue is wider at both ends (a waist in the middle) and the cheeks
  stand further off, so a track set also tilts sideways and follows the ground by itself.
* ``turntable`` – two round faces with a screw or pin in the middle; a small nose under the upper one runs in a groove
  whose ends are the stops.
* ``slide`` – a rib on the moving body in a slot of the other one, held by a screw whose head runs in a channel on the
  outside; the slot's ends are the stops.
* ``thread`` – a hook: an eye above and an eye below for a thread.

* ``axle`` – a wheel between two plates: it turns all the way round on a screw or a glued 2 mm axle (task 1010).

Each returns a ``Made``: per side what to take away first (``clear``), what to add (``add``) and what to take away last
(``holes``), the bought parts, and the numbers for the list. ``free`` then turns the finished pieces through the whole
range and measures the smallest distance: nothing is believed, everything is tried. A joint that does not fit the
machine at this scale is refused with the scale at which it would (``TooSmall``).

Task 1010: what is bought has a body too (``print_fit``). A joint knows several ways to be fastened (``Option``); ``make``
takes the first one whose head, nut and screwdriver have room beside **every** finished part, then pulls the two sides
apart along a straight way: what does not come out does not go in.

All of it is worked out in the joint's own frame: z = the axis, the origin on it.
"""

from __future__ import annotations

import math
from dataclasses import astuple, dataclass, field, replace

import numpy as np

from . import print_fit as pf
from .print_solid import _mf, as_mesh, box_of, cut_to, moved, union  # noqa: F401 – cut_to, moved: used from here too

STEP = math.radians(5.0)           # a way round is made of hulls this far apart
ARC = 0.6                          # mm between two poses that are tried


@dataclass
class Sizes:
    """What the small joints are made of (mm)."""

    gap: float = 0.2               # between faces that move past each other (from the gap test)
    pin: str = "SCREW"             # SCREW (M2 + nut), FILAMENT (1.75), ROD (2.0), PLACE (printed in place)
    eye: float = 1.4               # material round a hole
    tongue: float = 2.0            # a tongue's smallest width
    cheek: float = 1.6             # a cheek's thickness

    @property
    def d(self) -> float:
        return {"FILAMENT": 1.75}.get(self.pin, 2.0)

    @property
    def screw(self) -> bool:
        return self.pin == "SCREW"


# M2: head ISO 4762 (3.8 x 2.0), ISO 7045 (4.0 x 1.6), nut ISO 4032 (4.0 across flats, 4.32 across corners, 1.6)
HEAD_R, HEAD_H, NUT_H = 2.5, 2.2, 1.6
TAP_R = 0.85                       # an M2 screw cuts its own thread in a hole of 1.7
SCREWS = (4, 5, 6, 8, 10, 12, 16, 20)


@dataclass
class Link:
    """A joint that has to work in the print: child turns about (or slides along) the axis against parent."""

    name: str
    kind: str                      # TURN or SLIDE
    origin: tuple
    axis: tuple
    parent: int                    # numbers of the two bodies
    child: int
    lo: float | None = None        # from the pose shown: rad or mm; None = turns without end
    hi: float | None = None
    style: str = "AUTO"            # AUTO, HINGE, LOOSE, TURNTABLE, SLIDE, THREAD, AXLE
    side: float = 0.0              # rad: how far a loose one tilts sideways
    thicken: bool = False          # allow a wider eye on the print, never shorten the attachment


@dataclass
class Option:
    """One way to fasten a joint: what to drill, what to buy, where that sits."""

    name: str
    holes: dict                    # body -> Manifold
    hard: list = field(default_factory=list)         # [pf.Hard]
    bought: list = field(default_factory=list)
    how: str = ""
    add: dict = field(default_factory=dict)          # body -> Manifold added for this one only
    note: str = ""


@dataclass
class Made:
    link: Link
    style: str = ""
    clear: dict = field(default_factory=dict)        # body -> Manifold taken away first
    add: dict = field(default_factory=dict)          # body -> Manifold added
    holes: dict = field(default_factory=dict)        # body -> Manifold taken away last
    bought: list = field(default_factory=list)       # [(what, how many)]
    eye: float = 0.0                                 # the eye's or disc's diameter
    was: float = 0.0                                 # … and what the CAD has there at this scale (0 = nothing)
    lie: tuple = (0.0, 0.0, 1.0)                     # lay the pieces with this direction upright
    stops: bool = True
    note: str = ""
    how: str = ""                                    # how to put it together
    least: float = 0.0                               # the smallest distance found over the range
    neck: float = 0.0                                # rad: which way the tongue points, in the joint's frame
    place: bool = False                              # printed in place: the two sides are printed together
    options: list = field(default_factory=list)      # [Option], the best one first
    option: str = ""                                 # the one taken
    hard: list = field(default_factory=list)         # the bought parts' bodies, in the joint's frame
    ways: list = field(default_factory=list)         # [(direction the moving side comes out, its pose)]
    way: tuple = (1.0, None, 0)                      # (room on the way in – 0 = there is none –, direction, which of ``ways``): ``goes_in`` of the finished pieces
    hold: tuple = ()                                 # a slide's head on its lips: (mm², the same with the printer 0.15 off)
    first: set = field(default_factory=set)          # bodies that may only be put on when its screw is in
    warn: str = ""                                   # what the user must know before he prints
    no: list = field(default_factory=list)           # options that have no room between the finished parts
    part_turn: bool = False                          # no limits in the app, yet a full turn has no room: 45° each way


class TooSmall(Exception):
    """This joint does not work at this scale; ``factor``: so much bigger it would (0 = at no scale, see the text)."""

    def __init__(self, why: str, factor: float = 0.0):
        super().__init__(why)
        self.factor = factor


# ---- small solids in the joint's frame ----------------------------------------------------------------------------

def frame(origin, axis, x=None) -> np.ndarray:
    """4 x 4: the joint's frame in the model (z along the axis)."""
    z = np.asarray(axis, float) / np.linalg.norm(axis)
    if x is None or np.linalg.norm(np.cross(z, x)) < 1e-6:
        x = (1.0, 0, 0) if abs(z[0]) < 0.8 else (0, 1.0, 0)
    x = np.asarray(x, float)
    x = x - z * (x @ z)
    x /= np.linalg.norm(x)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(z, x), z, np.asarray(origin, float)
    return M


def turned(m, a: float):
    return m.rotate((0.0, 0.0, math.degrees(a)))


def turned_by(d, a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([c * d[0] - s * d[1], s * d[0] + c * d[1], d[2]])


def disc(r: float, z0: float, z1: float, n: int = 0):
    n = n or max(24, int(math.ceil(2 * math.pi * r / 0.35 / 4)) * 4)
    return _mf().Manifold.cylinder(z1 - z0, r, r, n).translate((0, 0, z0))


def bar(a: float, x0: float, x1: float, half: float, z0: float, z1: float):
    """A block in direction ``a`` (rad), from ``x0`` to ``x1`` away from the axis."""
    m = _mf().Manifold.cube((x1 - x0, 2 * half, z1 - z0)).translate((x0, -half, z0))
    return m.rotate((0.0, 0.0, math.degrees(a)))


def _hull(ms):
    return _mf().Manifold.batch_hull(list(ms))


def _angles(lo: float, hi: float, step: float = STEP) -> np.ndarray:
    return np.linspace(lo, hi, max(2, int(math.ceil((hi - lo) / step)) + 1))


def way(solids: list, lo: float, hi: float, tilt=((np.eye(4)),)):
    """Where convex solids go when they turn from ``lo`` to ``hi`` about z (with every pose of ``tilt`` on the way)."""
    out = []
    for m in solids:
        first = [moved(m, t) for t in tilt]
        poses = [[turned(q, a) for q in first] for a in _angles(lo, hi)]
        out += [_hull(p + q) for p, q in zip(poses[:-1], poses[1:])]
    return union(out)


def _tilt(u: float, b: float) -> np.ndarray:
    """A turn by ``b`` about the direction square to the axis and to the direction ``u``."""
    ax = np.array([-math.sin(u), math.cos(u), 0.0])
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    M = np.eye(4)
    M[:3, :3] = np.eye(3) + math.sin(b) * K + (1 - math.cos(b)) * K @ K
    return M


def spans(m, r: float) -> list:
    """The stretches [z0, z1] along the axis where the body has material within ``r`` of it."""
    if m.is_empty():
        return []
    lo, hi = box_of(m)
    core = m ^ disc(r, lo[2] - 1, hi[2] + 1)
    if core.is_empty():
        return []
    s = sorted((box_of(c)[0][2], box_of(c)[1][2]) for c in core.decompose())
    out = [list(s[0])]
    for a, b in s[1:]:
        if a <= out[-1][1] + 0.05:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def _reach(m, z: float, a: float, far: float) -> tuple:
    """(how far from the axis the body begins in direction ``a`` at height ``z``, how thick it is there)."""
    d = np.array([math.cos(a), math.sin(a), 0.0]) * far
    hits = m.ray_cast((0.0, 0.0, z), (d[0], d[1], z))
    enter = None
    for h in hits:
        going_in = h.normal[0] * d[0] + h.normal[1] * d[1] < 0
        if going_in and enter is None:
            enter = h.distance * far
        elif not going_in:
            if enter is None:                                  # the axis lies in the body here
                return 0.0, h.distance * far
            return enter, h.distance * far - enter
    return (enter, 0.0) if enter is not None else (math.inf, 0.0)


def _eye_now(m, z: float) -> float:
    """The diameter of the CAD's own eye round the axis at this scale (the median way out over 16 directions)."""
    r = [sum(_reach(m, z, a, 60.0)) for a in np.arange(16) * math.pi / 8]
    r = [x for x in r if math.isfinite(x)]
    return 2.0 * float(np.median(r)) if len(r) >= 10 else 0.0


# ---- taking away what is in the way ------------------------------------------------------------------------------

_SIX = [np.array(v, float) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
_MORE = _SIX + [np.array((x, y, z)) * 0.7 for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]


def swell(m, g: float):
    """A body at least ``g`` bigger along x, y and z (up to 2.4 g over its corners): three short steps instead of
    fourteen copies at once, for bodies with many faces; what the smoothing may take is added first."""
    m = tidy(m)                                                 # (faces left without a body between them: task 1010)
    if m.is_empty():
        return m
    s = 1.2 * g
    if m.num_tri() > 60:
        n = m.simplify(0.3 * g)
        if not n.is_empty():
            m, s = n.as_original(), 1.4 * g
    h = m.hull()
    if h.volume() < 1.0005 * m.volume():                       # a plain block or bar: exact, and at once
        return _mf().Manifold.batch_hull([h.translate((x * s, y * s, z * s)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)])
    first, most = m, max(6000, 10 * m.num_tri())
    for k in range(3):
        v = [0.0, 0.0, 0.0]
        v[k] = s
        w = [-x for x in v]
        m = union([m, m.translate(tuple(v)), m.translate(tuple(w))]).simplify(0.1 * g).as_original()
        if m.num_tri() > most:                                  # its copies cut each other to shreds: the next step may never end
            return _swell_each(first, s, 0.1 * g)
    return m


def _swell_each(m, s: float, fine: float):
    """``swell`` face by face: every triangle with a block round it, put on one after the other."""
    V, T = as_mesh(m)
    block = np.array([[x, y, z] for x in (-s, s) for y in (-s, s) for z in (-s, s)])
    for f in T:
        m = (m + _mf().Manifold.hull_points((V[f][:, None] + block[None]).reshape(-1, 3))).simplify(fine).as_original()
    return m


def _poses_turn(X, Y, lo: float, hi: float) -> list:
    """Angles to try: as far apart as ``ARC`` at the furthest place where the two could meet."""
    def far(m):
        a, b = box_of(m)
        c = np.maximum(np.abs(a), np.abs(b))
        return float(math.hypot(c[0], c[1]))
    r = max(1.0, min(far(X), far(Y)))
    n = int(min(180, max(2, math.ceil((hi - lo) * r / ARC))))
    return list(np.linspace(lo, hi, n + 1))


def _levels(X, z0: float, z1: float, most: int = 28) -> np.ndarray:
    """Where to cut a body into slabs along z: at its own steps first (CAD parts are mostly straight that way)."""
    V, T = as_mesh(X)
    P = V[T]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    A = np.linalg.norm(n, axis=1)
    flat = np.abs(n[:, 2]) > 0.98 * np.maximum(A, 1e-12)
    z, w = np.round(P[flat, :, 2].mean(1), 2), A[flat]
    z, inv = np.unique(z, return_inverse=True)
    w = np.bincount(inv, w, minlength=len(z)) if len(z) else np.zeros(0)
    ok = (z > z0 + 0.05) & (z < z1 - 0.05)
    z, w = z[ok], w[ok]
    cuts = [z0, z1]
    for i in np.argsort(-w)[:most - 8]:
        if min(abs(z[i] - c) for c in cuts) > 0.05:
            cuts.append(float(z[i]))
    cuts = sorted(cuts)
    out = [cuts[0]]
    step = max(1.0, (z1 - z0) / 10)                            # slanted things: no slab much thicker than this
    for c in cuts[1:]:
        k = max(1, int(math.ceil((c - out[-1]) / step - 1e-6))) if len(cuts) < most - 6 else 1
        out += list(np.linspace(out[-1], c, k + 1)[1:])
    return np.array(out)


def _joined(cs: list):
    mf = _mf()
    return mf.CrossSection.batch_boolean(cs, mf.OpType.Add) if len(cs) > 1 else cs[0]


def turn_way(X, Y, lo: float, hi: float, g: float, tilts=None):
    """What to take from Y so that X turns from ``lo`` to ``hi`` about z at a distance ``g``: slab by slab along the
    axis its outline, turned through the whole range in the plane (exact there, and quick)."""
    mf = _mf()
    if X.is_empty() or Y.is_empty():
        return mf.Manifold()
    if tilts is not None and len(tilts) > 1:
        X = union([moved(X, t) for t in tilts])
    c, d = box_of(Y)
    a, b = box_of(X)
    z0, z1 = max(a[2], c[2] - g), min(b[2], d[2] + g)
    if z1 <= z0:
        return mf.Manifold()
    zs = _levels(X, z0, z1)
    whole, out = Y.volume(), []
    for u, v in zip(zs[:-1], zs[1:]):
        s = X.trim_by_plane((0, 0, 1), u + 1e-4).trim_by_plane((0, 0, -1), -(v - 1e-4))
        y = Y.trim_by_plane((0, 0, 1), u - g).trim_by_plane((0, 0, -1), -(v + g))
        if s.is_empty() or y.is_empty():
            continue
        there = mf.CrossSection(y.project().to_polygons(), mf.FillRule.Positive)
        flat = mf.CrossSection(s.project().to_polygons(), mf.FillRule.Positive).simplify(0.01)
        P = np.concatenate([np.asarray(q) for q in there.to_polygons()])
        r1 = float(np.linalg.norm(P, axis=1).max()) + g + 0.1
        flat = flat ^ mf.CrossSection.circle(r1, 64)
        if flat.is_empty():
            continue
        r = max(float(np.linalg.norm(np.concatenate([np.asarray(q) for q in flat.to_polygons()]), axis=1).max()), 1.0)
        n = int(min(720, max(1, math.ceil((hi - lo) * r / 0.8))))
        slack = r * (1 - math.cos((hi - lo) / n / 2)) + 0.01  # between two steps the outline bulges this much
        there = there.offset(2 * g, mf.JoinType.Miter, 2.0)
        turns = [flat.rotate(math.degrees(q)) for q in np.linspace(lo, hi, n + 1)]
        while len(turns) > 1:                                  # joined in small lots, each cut to where Y is
            turns = [_joined(turns[i:i + 6]).simplify(0.004) ^ there for i in range(0, len(turns), 6)]
        w = turns[0].offset(1.03 * g + slack, mf.JoinType.Miter, 2.0).simplify(0.015)
        if w.is_empty():
            continue
        out.append(w.extrude(v - u + 2 * g).translate((0, 0, u - g)))
    cut = cut_to(union(out), c - 0.01, d + 0.01) if out else mf.Manifold()
    if not cut.is_empty():
        left = Y - cut
        if left.is_empty() or left.volume() < 0.4 * whole:
            raise TooSmall("the moving part runs through the fixed one between its limits")
    return cut


def _area(q) -> float:
    q = np.asarray(q)
    r = np.roll(q, -1, axis=0)
    return float((q[:, 0] * r[:, 1] - q[:, 1] * r[:, 0]).sum()) / 2


def round_way(X, g: float):
    """Everything a body passes when it turns all the way round z, one gap wider: its outline (distance to the axis,
    height), turned."""
    mf = _mf()
    if X.is_empty():
        return mf.Manifold()
    me = X.simplify(0.02).refine_to_length(1.5).to_mesh64()
    V, T = np.array(me.vert_properties)[:, :3], np.array(me.tri_verts, np.int64)
    P = np.stack([np.hypot(V[:, 0], V[:, 1]), V[:, 2]], 1)[T]
    e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
    turn = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
    P[turn < 0] = P[turn < 0][:, ::-1]
    flat = P[np.abs(turn) <= 2e-3]                              # a face square to the axis is only a line here: a thin bar
    P = P[np.abs(turn) > 2e-3]
    if len(flat):
        d = np.stack([flat[:, 1] - flat[:, 0], flat[:, 2] - flat[:, 1], flat[:, 0] - flat[:, 2]], 1)
        n = np.linalg.norm(d, axis=2)
        k, r = n.argmax(1), np.arange(len(flat))
        a, v = flat[r, k], d[r, k] / np.maximum(n.max(1), 1e-9)[:, None]
        b, w = a + d[r, k], np.stack([-v[:, 1], v[:, 0]], 1) * 0.002
        q = np.unique(np.round(np.stack([a - w, b - w, b + w, a + w], 1), 4), axis=0)
        out = [mf.CrossSection([p for p in q[i:i + 2000]], mf.FillRule.NonZero) for i in range(0, len(q), 2000)]
    else:
        out = []
    out += [mf.CrossSection([p for p in P[k:k + 2000]], mf.FillRule.NonZero) for k in range(0, len(P), 2000)]
    # a body right round the axis: the outline of its cut has the inside too
    lo, hi = box_of(X)
    c = mf.CrossSection.batch_boolean(out, mf.OpType.Add).offset(g, mf.JoinType.Round, 2.0, 16).simplify(0.01)
    whole = [q for q in c.to_polygons() if _area(q) > 0]        # what lies inside it is the body's own
    c = mf.CrossSection(whole, mf.FillRule.NonZero) ^ mf.CrossSection.square((1e4, 2e4)).translate((0, -1e4))
    return c.revolve(96)


def slide_way(X, lo: float, hi: float, g: float, slabs: int = 8):
    """Everything a body passes when it slides along z from ``lo`` to ``hi``, one gap wider: its outline seen along the
    way, slab by slab."""
    mf = _mf()
    if X.is_empty():
        return mf.Manifold()
    a, b = box_of(X)
    z = np.linspace(a[2], b[2], slabs + 1)
    out = []
    for z0, z1 in zip(z[:-1], z[1:]):
        s = X.trim_by_plane((0, 0, 1), z0).trim_by_plane((0, 0, -1), -z1)
        if s.is_empty():
            continue
        flat = mf.CrossSection(s.project().to_polygons(), mf.FillRule.Positive)
        flat = flat.offset(g, mf.JoinType.Miter, 2.0).simplify(0.01)
        out.append(flat.extrude(z1 - z0 + hi - lo + 2 * g).translate((0, 0, z0 + lo - g)))
    return union(out)


def straight_way(X, d, g: float, box):
    """Everything a body passes when it goes straight out along ``d``, one gap wider, inside ``box``."""
    M = frame((0, 0, 0), d)
    X = moved(X, np.linalg.inv(M))
    cor = np.array([[x, y, z] for x in (box[0][0], box[1][0]) for y in (box[0][1], box[1][1]) for z in (box[0][2], box[1][2])]) @ M[:3, :3]
    lo, hi = cor.min(0) - 2 * g - 0.1, cor.max(0) + 2 * g + 0.1
    lo[2] = min(lo[2], box_of(X)[0][2] - 1.0) if not X.is_empty() else lo[2]
    X = cut_to(X, lo, hi)                                       # only what can pass there
    if X.is_empty():
        return _mf().Manifold()
    a, b = box_of(X)
    n = int(min(40, max(4, math.ceil(float(b[2] - a[2]) / 0.8))))
    return cut_to(moved(slide_way(X, 0.0, float(hi[2] - a[2]) + 1, g, n), M), box[0] - 0.1, box[1] + 0.1)


def free(X, Y, poses, move, limit: float = 0.6) -> tuple:
    """(the smallest distance between X and Y over the poses – 0 = they touch –, the pose where)."""
    least, where = limit, None
    lo, hi = box_of(Y)
    for p in poses:
        q = move(X, p)
        a, b = box_of(q)
        if (a > hi + least).any() or (b < lo - least).any():
            continue
        q = cut_to(q, lo - least - 0.1, hi + least + 0.1)
        if q.is_empty():
            continue
        d = q.min_gap(Y, least)
        if d < least:
            least, where = d, p
            if d <= 0:
                break
    return least, where


def biggest(m) -> tuple:
    """(the biggest body of a solid, the share of the volume it has)."""
    parts = [b for b in m.decompose() if b.volume() > 0]
    if not parts:
        return m, 0.0
    v = [b.volume() for b in parts]
    return parts[int(np.argmax(v))], max(v) / sum(v)


def tidy(m):
    """Without the slivers a cut leaves beside a surface it nearly touches (thinner than any printer makes)."""
    cs = m.decompose()
    if len(cs) < 2:
        return m
    keep = [c for c in cs if c.volume() > 0.05 and 2 * c.volume() > 0.06 * c.surface_area()]
    return m if len(keep) == len(cs) else _mf().Manifold.compose(keep) if keep else _mf().Manifold()


def finish(m, made: Made, body: int):
    """A side of the joint with everything done to it."""
    if body in made.clear:
        m = tidy(m - made.clear[body])
    if body in made.add:
        m = m + made.add[body]
    if body in made.holes:
        m = m - made.holes[body]
    return m


# ---- the hinge ---------------------------------------------------------------------------------------------------

def hinge(link: Link, parent, child, sz: Sizes, loose: bool = False) -> Made:
    """``parent`` and ``child`` in the joint's frame (z = the axis). See the module's text."""
    g, d = sz.gap, sz.d
    lo, hi = link.lo or 0.0, link.hi or 0.0
    side = link.side if loose else 0.0
    if hi - lo > math.radians(250):
        raise TooSmall("it turns too far round for a hinge: use a turntable")
    re = d / 2 + g + sz.eye                                    # the eye
    grow = re * math.tan(side)
    rs = re + g + 1.2                                          # the cheeks and the stop between them
    # The full eye, tongue and cheeks below add their own material. Relax only
    # the width check on request. Length, attachment, clearances and movement still have to pass.
    _fits(parent, child, 2 * re, factor=0.0 if link.thicken else 0.62)
    # which body has its material between the other one's? It gets the tongue. Looked at as close to the axis as there is
    # material of both, or what lies further off would hide the CAD's own eyes
    near = 0.6 * re
    sp, sc = spans(parent, near), spans(child, near)
    while (not sp or not sc) and near < 7.5 * rs:
        near *= 1.3
        sp, sc = sp or spans(parent, near), sc or spans(child, near)
    if not sp or not sc:
        raise TooSmall(f"there is no part of {'the fixed side' if not sp else 'the moving side'} near its axis")
    best = None
    for swap in (False, True):                                 # swap: the parent has the tongue
        inner, outer = (sp, sc) if swap else (sc, sp)
        for a, b in inner:
            mid = (max(a, outer[0][0]) + min(b, outer[-1][1])) / 2 if min(b, outer[-1][1]) > max(a, outer[0][0]) \
                else (a + b) / 2
            both = sum(max(0.0, min(b, q) - max(a, p)) for p, q in outer)
            inside = a >= outer[0][0] - 0.3 and b <= outer[-1][1] + 0.3
            score = (0 if inside else 1, both, swap, abs(mid))
            if best is None or score < best[0]:
                best = (score, swap, a, b, mid)
    _s, swap, a, b, mid = best
    cheek = sz.cheek
    wt = min(max(sz.tongue, b - a), 20 - NUT_H - HEAD_H - 2 * cheek - 2 * (g + grow) - 0.5)
    if a <= mid - wt / 2 and b >= mid + wt / 2:
        pass
    elif b - a >= wt:
        mid = min(max(mid, a + wt / 2), b - wt / 2)
    T, Y = (parent, child) if swap else (child, parent)        # the tongue's body, the cheeks' body
    tb, yb = (link.parent, link.child) if swap else (link.child, link.parent)
    if swap:
        lo, hi = -hi, -lo
    down = -mid
    T, Y = T.translate((0, 0, down)), Y.translate((0, 0, down))
    was = _eye_now(T, 0.0)
    if re < 0.45 * was < 4 * re and _would_fit(parent, child, 0.9 * was):    # the CAD's own eye is big enough: its size
        re = 0.45 * was
        grow = re * math.tan(side)
        rs = re + g + 1.2
        wt = min(wt, 20 - NUT_H - HEAD_H - 2 * cheek - 2 * (g + grow) - 0.5)
    room = g + grow                                            # beside the tongue
    W = wt + 2 * room + 2 * cheek
    far = max(12.0, 6 * rs)
    ways = np.arange(48) * 2 * math.pi / 48

    def begins(m, zs):
        r = np.array([[_reach(m, z, w, far) for z in zs] for w in ways])
        return r[:, :, 0].mean(1) + np.where(np.isinf(r[:, :, 0]).any(1), np.inf, 0), r[:, :, 1].min(1)
    half = math.asin(min(1.0, (re + g) / (rs + 0.01)))          # the tongue's neck seen from the axis
    zc = wt / 2 + room + cheek / 2
    span, best = hi - lo, None
    for out in (0.0, 0.8, 1.6, 2.4, 3.2, 4.8, 6.4, 8.0):        # the fork may stand further apart than the cheeks: they go out to it
        dy, thick_y = begins(Y, (-zc - out, zc + out))
        if not np.isfinite(dy).any():
            continue
        Wo = W + 2 * out
        # where the tongue's own body begins once the cheeks have their room, and the cheeks' body
        clear_t = disc(rs + g, -Wo / 2 - g, Wo / 2 + g)
        if sz.screw:
            clear_t = clear_t + disc(HEAD_R + g, -W / 2 - NUT_H - 0.6, W / 2 + HEAD_H + 0.4)
        T1, crumbs, others = _bits(T, clear_t)
        if crumbs is not None:                                 # corners behind the axis that would hang on nothing
            clear_t = clear_t + crumbs
        dt, thick_t = begins(T1, (-0.3 * wt, 0.0, 0.3 * wt))
        also = [begins(m, (-0.3 * wt, 0.0, 0.3 * wt)) for m in others]     # an arm that goes on behind the axis: held there too
        for i in np.flatnonzero(np.isfinite(dt)):
            for j in np.flatnonzero(np.isfinite(dy)):
                rel = (ways[j] - ways[i] - lo + math.pi) % (2 * math.pi) - math.pi     # from the way's start …
                rel = rel if rel >= 0 else rel + 2 * math.pi
                off = min(rel - span, 2 * math.pi - rel) if rel > span else -1.0       # … to the nearer end of it
                if off < half + math.radians(15):
                    continue
                score = dt[i] + dy[j] + 2.0 * max(0.0, math.radians(90) - off)
                more = []
                for d2, _th in also:
                    r2 = (ways[j] - ways - lo) % (2 * math.pi)
                    o2 = np.where(r2 > span, np.minimum(r2 - span, 2 * math.pi - r2), -1.0)
                    k2 = np.where(o2 >= half + math.radians(15), d2, np.inf)
                    more.append(int(np.argmin(k2)))
                    score += float(k2.min())
                if np.isfinite(score) and (best is None or score < best[0]):
                    best = (score, i, j, more)
        if best is not None:
            break
    if best is None:
        raise TooSmall("there is nothing to hold it on: the two sides leave no room for a tongue and two cheeks")
    _s, i, j, more = best
    u, v = ways[i], ways[j]
    end_t = dt[i] + min(2.0, max(1.0, 0.7 * thick_t[i]))
    end_y = max(dy[j] + min(2.0, max(1.0, 0.7 * thick_y[j])), rs)
    tongue = [disc(re, -wt / 2, wt / 2), bar(u, 0, end_t, re, -wt / 2, wt / 2)]
    big = [disc(re + g, -wt / 2 - g, wt / 2 + g), bar(u, 0, end_t + g, re + g, -wt / 2 - g, wt / 2 + g)]
    for m, (d2, th2), k2 in zip(others, also, more):
        e2 = d2[k2] + min(2.0, max(1.0, 0.7 * th2[k2]))
        tongue.append(bar(ways[k2], 0, e2, re, -wt / 2, wt / 2))
        big.append(bar(ways[k2], 0, e2 + g, re + g, -wt / 2 - g, wt / 2 + g))
        T1 = T1 + m
    tilt = [_tilt(u, q) for q in ((-side, 0.0, side) if side else (0.0,))]
    slot = way(big, lo, hi, tilt)
    yoke = disc(rs, -Wo / 2, Wo / 2) + bar(v, 0, end_y, rs * 0.92, -Wo / 2, Wo / 2)
    made = Made(link, "LOOSE" if loose else "HINGE", eye=2 * re, place=sz.pin == "PLACE")
    made.was = was
    # the rest of the tongue's body on its way past the cheeks' body
    lean = [_tilt(u, q) for q in np.linspace(-side, side, 7)] if side else None
    rest = turn_way(T1, Y + yoke, lo, hi, g, lean)
    cut = union([slot, rest])
    hole_t = _tongue_hole(sz, g, wt, side, u, loose)
    hole_y = _mf().Manifold()
    if made.place:
        r0 = min(1.7, re - 1.1)
        hc = min(1.0, wt / 2 - 0.3)
        if wt < 2.4:
            wt_need = 2.4 / wt
            raise TooSmall("no room to print it in place: use a screw or a pin", wt_need)
        z = wt / 2 + room
        cone = _mf().Manifold.cylinder(hc + room, r0, r0 * 0.45, 32)
        cones = cone.rotate((180, 0, 0)).translate((0, 0, z)) + cone.translate((0, 0, -z))
        wide = _mf().Manifold.cylinder(hc + room + g * 1.3, r0 + g * 1.3, r0 * 0.45 + g * 1.3, 32)
        hole_t = wide.rotate((180, 0, 0)).translate((0, 0, z)) + wide.translate((0, 0, -z))
        if side:                                                # it leans too
            hole_t = union([moved(hole_t, _tilt(u, q)) for q in np.linspace(-side, side, 5)])
        # (the cones are part of the cheeks: added after their room is cut, see below)
        yoke = (yoke - cut) + cones
        cut_y = cut - cones
    else:
        yoke = yoke - cut
        cut_y = cut
    if not made.place:                                          # the way in, straight along the tongue or near to it
        moving = (T1 + union(tongue)).simplify(0.02)
        fine = max(1.0, 0.04 * yoke.volume())
        box, stay = box_of(yoke), Y - cut_y
        found = None
        for q in (0.0, 0.5, -0.5, 1.0, -1.0, math.pi / 2, -math.pi / 2):
            for p in dict.fromkeys((0.0 if lo <= 0 <= hi else lo, lo, hi)):
                d_ = (math.cos(u + p + q), math.sin(u + p + q), 0.0)
                gone = straight_way(turned(moving, p) if p else moving, d_, g, box)
                a_, b_ = (0.0 if v_.is_empty() else v_.volume() for v_ in (stay ^ gone, yoke ^ gone))
                if found is None or 4 * a_ + b_ < found[0]:
                    found = (4 * a_ + b_, a_, gone, u + p + q, p)
            if found[0] < fine:
                break
        _s, a_, gone, u_in, p_in = found
        yoke = yoke - gone
        if a_ < min(3.0, 0.005 * Y.volume()):
            cut_y = cut_y + gone
        made.ways = [((math.cos(u_in), math.sin(u_in), 0.0), p_in)]
    up = (0, 0, mid)
    made.clear = {tb: clear_t.translate(up), yb: cut_y.translate(up)}
    made.add = {tb: union(tongue).translate(up), yb: yoke.translate(up)}
    made.holes = {tb: hole_t.translate(up), yb: hole_y.translate(up)}
    if made.place:
        made.how = "printed in place, already together: turn it once with care after printing, no glue between its faces"
        return made
    if swap:                                                    # (worked out as if the tongue's side moved)
        made.ways = [(tuple(-float(x) for x in turned_by(d, -p)), -p) for d, p in made.ways]
        lo, hi = -hi, -lo
    made.ways += _ways_flat(u + math.pi if swap else u, lo, hi)
    made.options = _through(sz, yb, tb, -W / 2 + mid, W / 2 + mid, box_of((Y + yoke).translate(up)),
                            hole_t.translate(up), g,
                            "leave it loose (a drop of glue on the nut)" if loose else
                            "tighten it until it stays where you put it", "both cheeks", 1 if swap else 0)
    made.holes = {}
    return made


def _ways_flat(out: float, lo: float, hi: float, n: int = 16) -> list:
    """Straight ways in the plane square to the axis, the ones nearest to ``out`` first, from the pose shown and both ends."""
    a = sorted((2 * math.pi * k / n for k in range(n)), key=lambda q: min(q, 2 * math.pi - q))
    return [((math.cos(out + p + q), math.sin(out + p + q), 0.0), p) for q in a
            for p in dict.fromkeys((0.0 if lo <= 0 <= hi else lo, lo, hi))]


FAR = 300.0                        # mm: "to the outside"
KEY, GRIP = 35.0, 15.0             # mm in front of a head for the screw and a short key, behind a nut for pliers


def _through(sz: Sizes, on: int, turns: int, z0: float, z1: float, box, hole, g: float, tight: str, where: str,
             side: int = 0) -> list:
    """The ways to fasten what turns between two walls of body ``on`` whose outer faces are at ``z0`` and ``z1``: a screw
    with a nut from either side, the same cut flush, a glued pin. ``hole``: what is drilled in the turning body."""
    lo, hi = box
    W = z1 - z0
    top, low = max(float(hi[2]) + 1, z1 + 1), min(float(lo[2]) - 1, z0 - 1)
    out = []
    (hr, hh), (nr, nh) = pf.HEAD, pf.NUT
    n = next((s for s in SCREWS if s >= W + NUT_H + 0.2), None) if sz.screw else None
    if n:
        drill = union([disc(1.0 + easy(g), z0 - 0.5, z1 + 0.5), disc(HEAD_R, z1, top), disc(HEAD_R, low, z0)])
        for cut in (False, True):
            if cut and n - W - nh < 0.6:
                break
            for s, head, nut in ((1, z1, z0), (-1, z0, z1)):
                end = nut - s * (nh + (0.3 if cut else max(0.3, n - W - nh)))
                hard = [pf.Hard("the screw's head", disc(hr, *sorted((head + s * 0.02, head + s * hh))),
                                disc(hr, *sorted((head + s * 0.02, head + s * KEY))), side),
                        pf.Hard("the nut", disc(nr, *sorted((nut - s * 0.02, nut - s * nh))),
                                disc(nr, *sorted((nut - s * 0.02, nut - s * GRIP))), side),
                        pf.Hard("the end of the screw", disc(1.0, *sorted((nut - s * nh, end))), None, side)]
                out.append(Option(f"SCREW{'' if s > 0 else ' TURNED'}{' CUT' if cut else ''}", {on: drill, turns: hole}, hard,
                                  [(f"M2 x {n} screw", 1), ("M2 nut", 1)],
                                  f"M2 x {n} screw with nut through {where}; {tight}"
                                  + (". Cut its end off at the nut: something passes there" if cut else "")))
    r = sz.d / 2 if not sz.screw else 1.0
    what = "1.75 mm filament" if r < 1.0 else "2 mm rod"
    for s, head in ((1, z1), (-1, z0)):
        drill = [disc(r + 0.05, z0 - (0.5 if s > 0 else 0.0), z1 + (0.5 if s < 0 else 0.0)),
                 disc(r + 0.15, *sorted((head, top if s > 0 else low)))]
        out.append(Option("PIN" if s > 0 else "PIN TURNED", {on: union(drill), turns: hole},
                          [pf.Hard("the pin", disc(r, *sorted((head - s * 0.1, head))),
                                   disc(r, *sorted((head - s * 0.1, head + s * KEY))), side)],
                          [(f"{what}, {W:.0f} mm long", 1)],
                          f"a pin of {what}, cut to {W:.0f} mm, pushed through {where}; a drop of glue on both its ends, none in "
                          "the middle", note="a screw has no room here" if sz.screw else ""))
    return out


def _bits(T, clear) -> tuple:
    """(what is left of a body when ``clear`` is taken away, the crumbs that would hang on nothing then or None, other big
    bits of the same body that need an arm of their own)."""
    left = T - clear
    lo, hi = box_of(clear)
    own = [c for c in T.decompose() if (box_of(c)[0] < hi).all() and (box_of(c)[1] > lo).all()]
    if not own:
        return left, None, []
    main = max(own, key=lambda c: c.volume())
    bits = sorted((c for c in (main - clear).decompose() if c.volume() > 0), key=lambda c: -c.volume())
    if len(bits) < 2:
        return left, None, []
    big = [c for c in bits[1:] if c.volume() > 0.12 * bits[0].volume()]
    small = [c for c in bits[1:] if c.volume() <= 0.12 * bits[0].volume()]
    gone = union(small) if small else None
    return (left if gone is None else left - gone) - (union(big) if big else _mf().Manifold()), gone, big


def torn(before, after) -> float:
    """How much of a side hangs on nothing after the joint is made: the volume of bits that were one body before."""
    now = [c for c in after.decompose() if c.volume() > 0.05]
    if len(now) < 2:
        return 0.0
    out = 0.0
    for c in before.decompose():
        a, b = box_of(c)
        got = []
        for q in now:
            x, y = box_of(q)
            if (x < b).all() and (y > a).all():
                v = q ^ c
                v = 0.0 if v.is_empty() else v.volume()
                if v > 0.05:
                    got.append(v)
        if len(got) > 1:
            out += sum(sorted(got)[:-1])
    return out


def _mover_turn(m, p):
    a, t = p
    return turned(moved(m, t), a)


def easy(g: float) -> float:
    """The room round a bought shaft or pin: a printer that is 0.15 mm off leaves it free (task 1010)."""
    return max(g / 2, pf.LOSS + 0.02)


def _tongue_hole(sz: Sizes, g: float, wt: float, side: float, u: float, loose: bool):
    straight = disc(sz.d / 2 + (g if loose else easy(g)), -wt / 2 - 1, wt / 2 + 1)
    return union([moved(straight, _tilt(u, q)) for q in np.linspace(-side, side, 7)]) if side else straight


def _fits(parent, child, eye: float, factor: float = 0.62, long: float = 1.6) -> None:
    """The joint may not be bigger than the parts it joins."""
    if parent.is_empty() or child.is_empty():
        raise TooSmall("nothing is left of one of its two sides here")
    for m, who in ((child, "the moving part"), (parent, "the fixed part")):
        lo, hi = box_of(m)
        size = np.sort(hi - lo)
        need = max(eye * factor / max(size[1], 1e-9), long * eye / max(size[2], 1e-9))
        if need > 1.0:
            raise TooSmall(f"{who} is {size[1]:.1f} x {size[2]:.1f} mm on the print, its eye needs {eye:.1f} mm", need)


def _would_fit(parent, child, eye: float) -> bool:
    try:
        _fits(parent, child, eye)
    except TooSmall:
        return False
    return True


# ---- the turntable -----------------------------------------------------------------------------------------------

def turntable(link: Link, parent, child, sz: Sizes) -> Made:
    mf = _mf()
    g = sz.gap
    endless = link.lo is None or link.hi is None or link.hi - link.lo >= math.radians(359)
    lo, hi = (-math.pi, math.pi) if endless else (link.lo, link.hi)
    a, b = box_of(child), box_of(parent)
    flip = child.volume() and _middle(child)[2] < _middle(parent)[2]
    F = np.diag([1.0, -1.0, -1.0, 1.0]) if flip else np.eye(4)       # the moving body above
    P, C = moved(parent, F), moved(child, F)
    if flip:
        lo, hi = -hi, -lo
    a, b = box_of(P), box_of(C)
    z0, z1 = max(a[0][2], b[0][2] - 3), min(b[1][2], a[1][2] + 3)
    if z1 <= z0:
        z0, z1 = a[1][2] - 0.5, b[0][2] + 0.5
        z0, z1 = min(z0, z1), max(z0, z1)
    reach = 12.0
    col = disc(reach, min(a[0][2], b[0][2]) - 1, max(a[1][2], b[1][2]) + 1)
    Pc, Cc = P ^ col, C ^ col
    if Pc.is_empty() or Cc.is_empty():
        raise TooSmall(f"there is no part of {'the fixed side' if Pc.is_empty() else 'the moving side'} at its axis")
    zs = np.linspace(z0, z1, 60)
    ap = np.array([Pc.slice(z).area() for z in zs])
    ac = np.array([Cc.slice(z).area() for z in zs])
    below = np.r_[0, np.cumsum(ap)[:-1]] + np.cumsum(ac[::-1])[::-1]
    best = np.flatnonzero(below >= below.max() - 1e-9)
    h = float(zs[best[len(best) // 2]])

    def radius(m, z, way_):
        for k in range(1, 12):
            s = m.slice(z + way_ * 0.25 * k)
            if s.area() > 3.0:
                return math.sqrt(s.area() / math.pi)
        return 0.0
    rp, rc = radius(Pc, h, -1), radius(Cc, h, 1)
    was = 2 * min(rp, rc)
    need = 3.2
    r = min(max(need, min(rp, rc)), reach)
    if max(rp, rc) < need / 1.6:
        raise TooSmall(f"it is {was:.1f} mm across on the print and needs {2 * need:.1f} mm",
                       need / 1.6 / max(max(rp, rc), 1e-3))
    _fits(P, C, 2 * need, 0.5)
    stops = not endless
    if stops and r < 5.0:
        if min(rp, rc) * 1.7 >= 5.0:
            r = 5.0
        else:
            stops = False
    made = Made(link, "TURNTABLE", eye=2 * r, was=was, stops=stops or endless)
    if not endless and not stops:
        made.note = "too small for stops: it turns all the way round"
        lo, hi = -math.pi, math.pi
    foot, top = 3.0, 2.6
    add_p = [disc(r, h - foot, h)]
    add_c = [disc(r, h + g, h + g + top)]
    groove = mf.Manifold()
    if stops:                                                 # a nose under the moving disc in a groove of the fixed one
        rn, nose = r - 1.6, 1.4
        u = (lo + hi) / 2 + math.pi                            # (the groove's closed part lies opposite)
        peg = _mf().Manifold.cube((nose, nose, 1.3 + g)).translate((rn - nose / 2, -nose / 2, h - 1.3)).rotate(
            (0, 0, math.degrees(u)))
        big = _mf().Manifold.cube((nose + 2 * g, nose + 2 * g, 1.3 + 2 * g)).translate(
            (rn - nose / 2 - g, -nose / 2 - g, h - 1.3 - g)).rotate((0, 0, math.degrees(u)))
        groove = way([big], lo, hi)
        add_c.append(peg)
    clear_c = disc(r + g, h - foot - 0.5, h + g)
    clear_p = disc(r + g, h, h + top + 3 * g)
    C1 = (C - clear_c) + union(add_c)
    if box_of(C - clear_c)[0][2] > h - 0.7:                    # nothing hangs down over the edge: a flat, clean face
        far_ = 2 * float(np.abs(np.r_[box_of(C)]).max()) + 10
        clear_c = clear_c + mf.Manifold.cube((far_, far_, 1.0 + g), True).translate((0, 0, h - 0.5 + g / 2))
        C1 = (C - clear_c) + union(add_c)
    base = (P - clear_p) + (union(add_p) - groove)
    body = C - clear_c
    if hi - lo > math.radians(359):
        a_, b_ = box_of(base)
        big = float(np.abs(np.r_[box_of(body)]).max()) + 1
        near = cut_to(body, (-big, -big, a_[2] - 2 * g), (big, big, b_[2] + 2 * g))
        rest = round_way(near, g)
    else:
        rest = turn_way(body, base, lo, hi, g)
    # the screw or pin in the middle
    up = _depth(C, h + 0.6, 1)
    dn = _depth(P, h - 0.6, -1)
    back = np.linalg.inv(F)
    cut_p = union([clear_p, rest])
    made.clear = {link.child: moved(clear_c, back), link.parent: moved(union([cut_p, groove]), back)}
    made.add = {link.child: moved(union(add_c), back), link.parent: moved((union(add_p) - groove) - rest, back)}
    away = back[:3, :3] @ np.array([0.0, 0.0, 1.0])
    made.ways = [(tuple(away), p) for p in dict.fromkeys((0.0 if lo <= 0 <= hi else lo, link.lo or 0.0, link.hi or 0.0))]

    def option(name, hole_c, hole_p, hard, bought, how, more_c=None, more_p=None, note=""):
        add = {k: moved(v, back) for k, v in ((link.child, more_c), (link.parent, more_p)) if v is not None}
        if more_p is not None:
            add[link.parent] = moved((more_p - groove) - rest, back)
        made.options.append(Option(
            name, {link.child: moved(union(hole_c), back), link.parent: moved(union(hole_p), back)},
            [pf.Hard(q.what, moved(q.solid, back), None if q.way is None else moved(q.way, back), q.on) for q in hard],
            bought, how, add, note))

    def part(what, r_, tall, z, s, on):
        """A head or nut lying on z, open towards ``s``."""
        return pf.Hard(what, disc(r_, *sorted((z + s * 0.02, z + s * tall))), disc(r_, *sorted((z + s * 0.02, z + s * (GRIP if "nut" in what else KEY)))), on)
    if sz.screw or sz.pin == "PLACE":
        through = up + dn <= 15.0 or dn < 7.0 and up <= 45
        if through or min(up, dn) < 5.0:                       # right through, with a nut on the other side
            seat = min(up, 3.0)
            t_dn = min(max(dn, 3.0), 20 - seat - NUT_H - HEAD_H)
            n = next((s for s in SCREWS if s >= seat + g + t_dn + NUT_H), SCREWS[-1])
            top_, low_ = h + g + seat, h - t_dn
            hole_c = [disc(1.0 + easy(g), h - 1, h + FAR), disc(HEAD_R, top_, h + FAR)]
            hole_p = [disc(1.0 + easy(g), h - FAR, h + 1), disc(HEAD_R, h - FAR, low_)]
            left = max(0.3, n - seat - g - t_dn - pf.NUT[1])
            for s, head, nut in ((1, top_, low_), (-1, low_, top_)):
                a_, b_ = (1, 0) if s > 0 else (0, 1)
                option("SCREW" if s > 0 else "SCREW TURNED", hole_c, hole_p, [
                    part("the screw's head", *pf.HEAD, head, s, a_), part("the nut", *pf.NUT, nut, -s, b_),
                    pf.Hard("the end of the screw", disc(1.0, *sorted((nut - s * pf.NUT[1], nut - s * (pf.NUT[1] + left)))), None, b_)],
                    [(f"M2 x {n} screw", 1), ("M2 nut", 1)],
                    f"M2 x {n} screw from the {'moving' if (s > 0) else 'fixed'} side, nut on the other; tighten it until it "
                    "stays where you put it" + (", then a drop of glue on the nut" if endless else ""))
        for s in ((1, -1) if up <= dn else (-1, 1)):           # a screw that cuts its own thread in the far side
            near, deep = (up, dn) if s > 0 else (dn, up)
            if near > 45 or deep < 5.0:
                continue
            sink = min(2.6, max(1.6, near))
            n = 8 if deep >= 8 - sink - g + 0.3 else 6          # its tip stays inside
            tip = h + s * (sink + g) - s * n if s > 0 else h - sink + n
            hole_near = [disc(1.0 + easy(g), *sorted((h - s, h + s * FAR))),
                         disc(HEAD_R, *sorted((h + s * (sink + g), h + s * FAR)))]
            hole_far = [disc(TAP_R, *sorted((h + s, h - s * 7.2)))]
            core = disc(TAP_R + 1.6, *sorted((h, h - s * min(8.4, deep))))
            hole_c, hole_p = (hole_near, hole_far) if s > 0 else (hole_far, hole_near)
            seat = h + s * (sink + g) if s > 0 else h - sink
            if s < 0:
                hole_p = [hole_near[0], disc(HEAD_R, h - FAR, seat)]
            option("TAP" if s > 0 else "TAP TURNED", hole_c, hole_p,
                   [part("the screw's head", *pf.HEAD, seat, s, 1 if s > 0 else 0),
                    pf.Hard("the end of the screw", disc(TAP_R - 0.05, *sorted((h - s, tip))), None, 0 if s > 0 else 1)],
                   [(f"M2 x {n} screw", 1)], f"M2 x {n} screw from {'the moving side' if s > 0 else 'the fixed side'}: it cuts its own thread; "
                   "tighten it until it stays where you put it",
                   more_c=None if s > 0 else core.translate((0, 0, g)), more_p=core if s > 0 else None)
    rr = 1.0 if sz.screw or sz.pin == "PLACE" else sz.d / 2
    depth = min(6.0, max(3.0, min(up, dn) - 1.2))
    what = "1.75 mm filament" if rr < 1.0 else "2 mm rod"
    option("ROD", [disc(rr + 0.05, h - 1, h + g + depth)], [disc(rr + easy(g), h - depth, h + 1)], [],
           [(f"{what}, {2 * depth:.0f} mm long", 1)],
           f"a pin of {what}, {2 * depth:.0f} mm long: glue it in the moving side only",
           note="only its weight keeps it on: it lifts off when you turn the model over")
    made.lie = (0.0, 0.0, 1.0)
    return made


def _middle(m) -> np.ndarray:
    lo, hi = box_of(m)
    return (lo + hi) / 2


def _depth(m, z: float, s: int) -> float:
    """How far the body goes on along the axis from ``z`` (up: s = 1), gaps counted along."""
    lo, hi = box_of(m)
    c = m ^ disc(1.2, lo[2] - 1, hi[2] + 1)
    if c.is_empty():
        return 0.0
    lo, hi = box_of(c)
    return max(0.0, (hi[2] - z) if s > 0 else (z - lo[2]))


# ---- the slide ---------------------------------------------------------------------------------------------------

RIB, LENGTH, LIP, LIP_IN = 3.0, 5.0, 1.8, 0.9   # the slide's rib, how thick its lips are and how far in the rib goes


def slide(link: Link, parent, child, sz: Sizes) -> Made:
    """A rib (3 mm) in a slot, an M2 screw through the slot into the moving body. The slot lies in the face between the
    two bodies with the most room.

    The slot is wide on the inside only, for the rib, and **open there at one end: the way in**. Outside, where the head
    lies, it is as narrow as the bare screw, so the head has lips to lie on (``pf.hold``; a washer when they are too small
    for the head alone), and closed at both ends: the screw is what stops it and what keeps it in."""
    mf = _mf()
    g = sz.gap
    lo, hi = link.lo or 0.0, link.hi or 0.0
    travel = hi - lo
    if travel < 0.4:
        raise TooSmall(f"it moves {travel:.2f} mm on the print", 0.4 / max(travel, 1e-6))
    _fits(parent, child, 6.0, 0.6)
    a, b = box_of(child)
    c, d = box_of(parent)
    faces = _faces(parent, child, lo, hi)
    if not faces:
        raise TooSmall("there is no face where the two sides lie against each other")
    neck = 1.0 + g + 0.05                                      # half the slot where the bare screw goes
    washer = pf.bears(neck + pf.LOSS, pf.SMALLEST_HEAD) < pf.HOLD
    r_head = pf.WASHER[0] if washer else pf.HEAD[0]
    chan_r = max(HEAD_R - 0.2, r_head + 0.3)                   # half the channel the head runs in
    chan = 2.2 + (pf.WASHER[1] if washer else 0.0)
    block_w = 2 * chan_r + 2.2
    why = None
    for ang, w, z, face, out in faces:
        # a frame: x = into the moving body, z = the way it slides
        R = np.eye(4)
        R[:3, 0] = (math.cos(ang), math.sin(ang), 0)
        R[:3, 1] = (-math.sin(ang), math.cos(ang), 0)
        R[:3, 3] = R[:3, 0] * face + R[:3, 1] * w + np.array([0, 0, z])

        def box(x0, x1, half, z0_, z1_, R=R):
            return moved(mf.Manifold.cube((x1 - x0, 2 * half, z1_ - z0_)).translate((x0, -half, z0_)), R)

        def rod(r_, x0, x1, R=R):
            return moved(disc(r_, x0, x1).rotate((0, 90, 0)), R)
        ribs = box(-LIP_IN + g, 0.5, RIB / 2, -LENGTH / 2, LENGTH / 2)
        core = box(0, 6.6, 2.6, -LENGTH / 2, LENGTH / 2)
        wide = (-LENGTH / 2 + lo - g, LENGTH / 2 + hi + g)     # how far the rib's part goes
        plate = box(-LIP - chan, -g, block_w / 2, wide[0] - 1.6, wide[1] + 1.6)
        channel = box(-LIP - max(out + 2, chan + 1), -LIP, chan_r, lo - chan_r - 0.1, hi + chan_r + 0.1)
        for r_, z_ in ((neck, lo), (neck, hi)):
            channel = channel + rod(r_, -LIP - 0.5, 0.5).translate((0, 0, z_))
        slot = box(-LIP_IN, g, RIB / 2 + g, *wide) + box(-LIP - 0.5, 0.5, neck, lo, hi) + channel
        drill, through = rod(TAP_R, -0.5, 7.5), rod(TAP_R + 0.15, -LIP - 1, 0.6)
        made = Made(link, "SLIDE", eye=RIB + 2 * g, was=0.0)
        clear_c = slide_way(plate, -hi, -lo, g)
        # the way in: past the end where there is less to take away, for the body with its rib
        size = float((b - a)[2])
        body = (child - clear_c) + core
        base = parent + plate
        lo_b, hi_b = box_of(base)
        rest = cut_to(slide_way(body, lo, hi, g), lo_b - 0.1, hi_b + 0.1)
        left = base - rest
        ins = []
        for e0, e1, way_ in ((hi, hi + size + 8.0, 1.0), (lo - size - 8.0, lo, -1.0)):
            extra = cut_to(slide_way(body, e0, e1, g), lo_b - 0.1, hi_b + 0.1)
            extra = union([extra, box(-LIP_IN, g, RIB / 2 + g, *sorted((wide[1 if way_ > 0 else 0] - way_ * 0.5, way_ * (size + travel + 50))))])
            ins.append(((left ^ extra).volume(), way_, extra))
        ins.sort(key=lambda e: e[0])
        vol, way_, extra = ins[0]
        if vol > 0.2 * left.volume():
            why = why or TooSmall("the moving part cannot be put in: the fixed part closes round both its ends")
            continue
        cut = union([rest, extra])
        made.clear = {link.child: clear_c, link.parent: union([cut, slot])}
        made.add = {link.child: union([ribs, core]), link.parent: (plate - slot) - cut}
        made.ways = [((0.0, 0.0, way_), hi if way_ > 0 else lo), ((0.0, 0.0, -way_), lo if way_ > 0 else hi)]
        seat = -LIP - (pf.WASHER[1] if washer else 0.0)
        hard = [pf.Hard("the screw's head", rod(pf.HEAD[0], seat - pf.HEAD[1], seat - 0.02), rod(pf.HEAD[0], seat - KEY, seat - 0.02), 1)]
        if washer:
            hard.append(pf.Hard("the washer", rod(pf.WASHER[0], seat, -LIP - 0.02), rod(pf.WASHER[0], seat - KEY, -LIP - 0.02), 1))
        # (the head's own room while the finished parts are tried: 0.02 off the lips it lies on)
        end = "far" if way_ > 0 else "near"
        n = 8                                                  # its tip: 5.9 or 6.2 mm deep, the hole 7.5, the block round it 6.6
        hard.append(pf.Hard("the end of the screw", rod(TAP_R - 0.05, 0.7, seat + n), None, 1))
        made.options = [Option("SCREW", {link.child: union([drill, through])}, hard,
                               [(f"M2 x {n} screw", 1)] + ([("M2 washer, 5 mm across, 0.3 mm thick", 1)] if washer else []),
                               f"put it in from the {end} end of its way, then an M2 x {n} screw {'with a washer ' if washer else ''}"
                               "through the slot into the moving part: it cuts its own thread and keeps it in; tighten it until it stays")]
        made.lie = tuple(R[:3, 0])
        seat_at = np.array(R)
        seat_at[:3, 3] -= R[:3, 0] * LIP
        made.hold = (seat_at, 2.5 if washer else pf.SMALLEST_HEAD, (lo, hi), g + 0.05)      # worked out on the finished side
        yield made
    raise why or TooSmall("the two sides are in each other's way all along")


def _faces(parent, child, lo: float, hi: float, most: int = 3) -> list:
    """Where the slot could lie, the best place first and no two on the same side: [(the angle the face looks in, across,
    along, how far out the moving body's face is, how thick the fixed side is there)]."""
    a, b = box_of(child)
    c, d = box_of(parent)
    got = []
    grid_z = np.linspace(max(a[2], c[2] - hi) + LENGTH / 2, min(b[2], d[2] - lo) - LENGTH / 2, 9)
    for q in range(8):                                        # from the fixed body (outside) to the moving one
        best = None
        ang = q * math.pi / 4
        n = np.array([math.cos(ang), math.sin(ang), 0.0])
        t = np.array([-n[1], n[0], 0.0])
        cor = np.array([[x, y, 0.0] for x in (a[0], b[0]) for y in (a[1], b[1])])
        t0, t1 = (cor @ t).min(), (cor @ t).max()
        n0, n1 = (cor @ n).min(), (cor @ n).max()
        for w in np.linspace(t0, t1, 7)[1:-1]:
            for z in grid_z:
                p = t * w + np.array([0, 0, z])
                start, stop = p + n * (n0 - 30.0), p + n * (n1 + 1.0)
                hc = child.ray_cast(tuple(start), tuple(stop))
                if not hc:
                    continue
                span = np.linalg.norm(stop - start)
                face = hc[0].distance * span + n0 - 30.0       # the moving body's face, along n
                hp = [h.distance * span + n0 - 30.0 for h in parent.ray_cast(tuple(start), tuple(stop))]
                hp = [x for x in hp if x <= face + 0.6]
                if hp:
                    gap, out = max(0.0, face - hp[-1]), hp[-1] - hp[0]
                else:
                    gap, out = 6.0, 0.0
                deep = (hc[1].distance - hc[0].distance) * span if len(hc) > 1 else 0.0
                score = (gap * 2 + max(0.0, out - 6) * 0.5 + max(0.0, 6 - deep) + 0.15 * abs(w - (t0 + t1) / 2)
                         + 0.05 * abs(z - (a[2] + b[2]) / 2))
                if gap <= 4.0 and (best is None or score < best[0]):
                    best = (score, ang, w, z, face, out)
        if best is not None:
            got.append(best)
    return [q[1:] for q in sorted(got, key=lambda q: q[0])[:most]]


def _mover_slide(m, p):
    return m.translate((0.0, 0.0, float(p)))


# ---- the hook on a thread -----------------------------------------------------------------------------------------

def thread(link: Link, parent, child, sz: Sizes) -> Made:
    """z = the way the hook goes. An eye on top of the hook, one where the rope leaves the boom."""
    P, C = parent, child
    if P.is_empty() or C.is_empty():
        raise TooSmall("there is no boom above the hook")
    lo_c, hi_c = box_of(C)
    lo_p, hi_p = box_of(P)
    up = 1 if (lo_p + hi_p)[2] > (lo_c + hi_c)[2] else -1
    r = 1.6
    zc = None
    for reach in (2.0, 4.0, 8.0, 15.0):
        s = spans(C, reach)
        if s:
            zc = s[-1][1] if up > 0 else s[0][0]
            break
    if zc is None:
        raise TooSmall("there is no hook on its axis")
    zp = None
    for reach in (1.5, 3.0, 6.0, 10.0):
        s = [q for q in spans(P, reach) if (q[1] > zc if up > 0 else q[0] < zc)]
        if s:
            zp = s[0][0] if up > 0 else s[-1][1]
            break
    if zp is None:
        raise TooSmall("there is no boom above the hook")

    def anchor(m, z, s):
        """An eye at the axis, its neck to the nearest material."""
        c = np.array([0, 0, z])
        ball = _mf().Manifold.cylinder(2.0, r, r, 24, True).rotate((90, 0, 0)).translate((0, 0, z))
        near = min(((_reach(m, z + s * k, w, 15.0)[0], w, z + s * k) for w in np.arange(24) * math.pi / 12
                    for k in (0.4, 1.0, 2.0)), key=lambda e: e[0])
        if not math.isfinite(near[0]) or near[0] < 0.05:
            stem = _mf().Manifold.cube((2.0, 2.0, 2.4), True).translate((0, 0, z + s * 1.2))
            return ball + stem, c
        q = np.array([math.cos(near[1]), math.sin(near[1]), 0]) * (near[0] + 0.8) + np.array([0, 0, near[2]])
        end = _mf().Manifold.cube((1.8, 1.8, 1.8), True).translate(tuple(q))
        return _hull([ball, end]), c
    top, _ = anchor(P, zp, up)
    bot, _ = anchor(C, zc, -up)
    hole = _mf().Manifold.cylinder(40.0, 0.55, 0.55, 16, True).rotate((90, 0, 0))
    made = Made(link, "THREAD", eye=2 * r)
    made.clear = {}
    made.add = {link.parent: top, link.child: bot}
    made.holes = {link.parent: cut_to(hole, (-9, -3, -9), (9, 3, 9)).translate((0, 0, zp)),
                  link.child: cut_to(hole, (-9, -3, -9), (9, 3, 9)).translate((0, 0, zc))}
    length = abs(zp - zc)
    made.bought = [("thread, about 0.5 mm", 1)]
    made.how = f"tie the hook on with a thread, {length:.0f} mm between the two eyes"
    return made


# ---- a wheel between two plates --------------------------------------------------------------------------------------

def axle(link: Link, parent, child, sz: Sizes) -> Made:
    """The wheel keeps its rim and gets a hub; what it has of a shaft beside that goes, two discs on the plates hold a screw
    or a glued 2 mm axle instead. It turns all the way round."""
    g = sz.gap
    endless = link.lo is None or link.hi is None or link.hi - link.lo >= math.radians(359)
    lo, hi = (-math.pi, math.pi) if endless else (link.lo, link.hi)
    re = 1.0 + g + sz.eye
    _fits(parent, child, 2 * re, 0.5, 0.9)
    a, b = box_of(child)
    zs = np.linspace(a[2], b[2], 62)[1:-1]
    r = np.array([_widest(child.slice(z)) for z in zs])
    k = int(np.argmax(r))
    if r[k] < re + 0.4:
        raise TooSmall(f"it is {2 * r[k]:.1f} mm across on the print and needs {2 * re + 0.8:.1f} mm", (re + 0.4) / max(r[k], 1e-3))
    i = j = k
    while i > 0 and r[i - 1] > 0.5 * r[k]:
        i -= 1
    while j < len(r) - 1 and r[j + 1] > 0.5 * r[k]:
        j += 1
    half = (zs[1] - zs[0]) / 2
    z0, z1 = float(zs[i] - half), float(zs[j] + half)
    if z1 - z0 < sz.tongue:
        z0, z1 = (z0 + z1 - sz.tongue) / 2, (z0 + z1 + sz.tongue) / 2
    beside = union([disc(FAR, z1, max(b[2], z1) + 1), disc(FAR, min(a[2], z0) - 1, z0)])
    wheel = child - beside
    if wheel.is_empty() or wheel.volume() < 0.7 * child.volume():
        raise TooSmall("it is more than a wheel: something goes on beside the plates")
    ends = {}
    add = []
    for s, face in ((1, z1 + g), (-1, z0 - g)):
        found = None
        for near in (re, 1.6 * re, 2.5 * re, 4 * re, 6 * re):
            got = [q for q in spans(parent, near) if (q[1] > face + 0.15 if s > 0 else q[0] < face - 0.15)]
            if got:
                q = got[0] if s > 0 else got[-1]
                found = (max(q[0], face), q[1]) if s > 0 else (min(q[1], face), q[0])
                break
        if found is None:
            raise TooSmall("only one side holds it: there is no plate on the other")
        start, stop = found
        if abs(start - face) > 6.0:
            raise TooSmall("the plates beside it stand too far away")
        out = start + s * min(max(abs(stop - start), sz.cheek), 4.0)
        if abs(out - face) < sz.cheek:
            out = face + s * sz.cheek
        add.append(disc(re, *sorted((face, out))))
        mid = (start + out) / 2
        far, w = min((_reach(parent, mid, w, 30.0)[0], w) for w in np.arange(24) * math.pi / 12)
        if math.isfinite(far) and far > re - 0.5:             # the plate has a big hole here: an arm to its edge
            add.append(bar(w, 0.0, far + 1.5, re, *sorted((start, out))))
        ends[s] = out
    W = ends[1] - ends[-1]
    made = Made(link, "AXLE", eye=2 * re, was=_eye_now(wheel, (z0 + z1) / 2))
    hub = disc(re, z0, z1)
    rest = round_way(wheel + hub, g) + disc(re + g, z0 - g, z1 + g)
    cheeks = union(add) - rest
    made.clear = {link.child: beside, link.parent: rest}
    made.add = {link.child: hub, link.parent: cheeks}
    made.options = _through(sz, link.parent, link.child, ends[-1], ends[1], box_of(parent + cheeks),
                            disc(sz.d / 2 + easy(g) + 0.05, z0 - 1, z1 + 1), g, "snug, not tight, a drop of glue on the nut: the wheel "
                            "must run", "both plates")
    if W > 45:
        raise TooSmall("the plates beside it stand too far away")
    made.ways = _ways_flat(math.pi / 2, 0.0, 0.0, 24)
    if not endless:
        made.stops, made.note = False, "no stops: it turns all the way round"
    return made


def _widest(cs) -> float:
    q = cs.to_polygons()
    return float(np.linalg.norm(np.concatenate([np.asarray(p) for p in q]), axis=1).max()) if q else 0.0


# ---- one joint, whichever it is ------------------------------------------------------------------------------------

def pick_style(link: Link, parent, child) -> str:
    """What AUTO means: a slide for a slide, a turntable when it turns far round or the moving body stands on the other
    along the axis, a hinge otherwise."""
    if link.style != "AUTO":
        return link.style
    if link.kind == "SLIDE":
        return "SLIDE"
    if link.lo is None or link.hi is None or link.hi - link.lo > math.radians(200):
        return "TURNTABLE"
    return "TURNTABLE" if link.hi - link.lo > math.radians(100) and _stands_on(parent, child) else "HINGE"


def styles(link: Link, parent, child) -> list:
    """What is tried, in this order. A full turn about a lying axis is a wheel first (task 1010)."""
    first = pick_style(link, parent, child)
    if link.style != "AUTO" or link.kind == "SLIDE":
        return [first]
    if first == "HINGE":
        return ["HINGE", "TURNTABLE"] if _stands_on(parent, child) else ["HINGE"]       # a small turn, but the one stands on the other
    a, b = spans(parent, 3.0), spans(child, 3.0)
    between = bool(a and b) and a[0][0] < b[-1][1] and a[-1][1] > b[0][0] and len(a) > 1
    return ["AXLE", "TURNTABLE"] if between else ["TURNTABLE", "AXLE"]


def is_wheel(link: Link, child) -> bool:
    """As far out on every side of its axis: part of a turn would be no use for it."""
    lo, hi = box_of(moved(child, np.linalg.inv(frame(link.origin, link.axis))))
    r = np.r_[-lo[:2], hi[:2]]
    return bool(r.min() > 0.6 * r.max())


BUY = {"AXLE": "buy the wheel with its 2 mm axle and clips and glue the plates to it",
       "TURNTABLE": "buy an axle Ø2 mm with clips at both ends", "HINGE": "buy a small hinge or an axle Ø2 mm with clips",
       "LOOSE": "buy an axle Ø2 mm with clips", "SLIDE": "buy a small drawer-type slide", "THREAD": "tie it on by hand"}


def _mark(m) -> tuple:
    """What tells one body from another (the same work gives the same body: the numbers are compared as they are)."""
    return (0,) if m.is_empty() else (m.num_tri(), m.volume(), m.surface_area(), *np.ravel(box_of(m)).tolist())


def _copy(made: Made, link: Link) -> Made:
    """One that may be changed."""
    return replace(made, link=link, **{k: type(v)(v) for k, v in made.__dict__.items() if isinstance(v, (dict, list, set))})


def make(link: Link, parent, child, sz: Sizes, others=(), skip=(), memo: dict | None = None) -> tuple:
    """``_make_new``, or what it gave for the same bodies before: a machine is made again when the finished pieces show that one
    joint needs another way, and the other joints are the same then (``memo``, task 1010)."""
    if memo is None:
        return _make_new(link, parent, child, sz, others, skip, {})
    key = (astuple(link), astuple(sz), _mark(parent), _mark(child), tuple((n, s, _mark(m)) for n, m, s in others), tuple(skip))
    if key not in memo:
        try:
            memo[key] = _make_new(link, parent, child, sz, others, skip, memo)
        except TooSmall as e:
            memo[key] = (str(e), e.factor)
    got = memo[key]
    if len(got) == 2:
        raise TooSmall(*got)
    return _copy(got[0], link), got[1], got[2]


def _make_new(link: Link, parent, child, sz: Sizes, others, skip, memo: dict) -> tuple:
    """(Made in the model's axes, the finished parent, the finished child). Raises ``TooSmall``.

    ``others`` = [(body, solid, 0 = stays with the fixed side, 1 = moves along)]: what a head, a nut or a screwdriver may
    meet too; ``skip`` = names of options that did not work with the finished pieces."""
    M = frame(link.origin, link.axis)
    back = np.linalg.inv(M)
    P, C = moved(parent, back), moved(child, back)
    near = [(n, cut_to(moved(m, back), (-12, -12, -FAR), (12, 12, FAR)) if link.kind == "TURN" else moved(m, back), s)
            for n, m, s in others]
    first = None
    for style in styles(link, P, C):
        try:
            made, p1, c1 = _make(link, style, P, C, sz, near, skip, memo)
            break
        except TooSmall as e:
            first = first or e
    else:
        raise first
    for part in (made.clear, made.add, made.holes):
        for k in part:
            part[k] = moved(part[k], M)
    made.hard = [pf.Hard(h.what, moved(h.solid, M), None if h.way is None else moved(h.way, M), h.on) for h in made.hard]
    made.lie = tuple(M[:3, :3] @ np.asarray(made.lie, float))
    return made, moved(p1, M), moved(c1, M)


def _make(link: Link, style: str, P, C, sz: Sizes, near: list, skip, memo: dict) -> tuple:
    if style == "SLIDE":
        first = None
        for made in _tries(slide(link, P, C, sz)):
            if isinstance(made, TooSmall):
                raise first or made
            try:
                return _whole(link, made, P, C, sz, near, skip)
            except TooSmall as e:
                first = first or e
        raise first
    key = (style, astuple(link), astuple(sz), _mark(P), _mark(C))
    if key in memo:                                             # its shape is known, only the way to fasten it is new
        return _whole(link, _copy(memo[key], link), P, C, sz, near, skip)
    made = {"HINGE": hinge, "LOOSE": lambda *a: hinge(*a, loose=True), "TURNTABLE": turntable, "AXLE": axle,
            "THREAD": thread}[style](link, P, C, sz)
    memo[key] = _copy(made, link)
    return _whole(link, made, P, C, sz, near, skip)


def _tries(got):
    try:
        yield from got
    except TooSmall as e:
        yield e


def seen(link: Link, side: float = 0.0, neck: float = 0.0) -> tuple:
    """(poses, back) for ``pf.trouble``: what is round the axis looks the same at every angle, so a turn needs one pose –
    and its leans; a slide its whole way."""
    if link.kind == "SLIDE":
        return list(np.linspace(link.lo or 0.0, link.hi or 0.0, 9)), \
            lambda m, p, on: m.translate((0.0, 0.0, p if on else -p))
    leans = [np.eye(4)] + ([_tilt(neck, q) for q in (-side, side)] if side else [])
    return leans, lambda m, T, on: m if T is leans[0] else moved(m, T if on else np.linalg.inv(T))


def _whole(link: Link, made: Made, P, C, sz: Sizes, near: list, skip) -> tuple:
    """Fasten it, finish both sides and try everything."""
    style = made.style
    side = link.side if style == "LOOSE" else 0.0
    if style != "THREAD" and link.child in made.add:
        made.neck = _neck_of(made, link)
    poses, back = seen(link, side, made.neck)
    why, own = None, dict(made.add)
    first = [o for o in made.options if o.name not in skip]     # a screw before a pin; a free way before one that is free
    pins = [o for o in first if o.name.startswith(("PIN", "ROD"))]                      # only until another part is put on
    screws = [o for o in first if o not in pins]
    todo = [(o, wait) for some in (screws, pins) for wait in (False, True) for o in some]
    for o, wait in todo or [(None, False)]:
        if o is None and made.options:
            raise TooSmall("nothing fastens it here")
        if o is not None:
            made.add = dict(own)
            made.option, made.holes, made.hard, made.bought, made.how, made.warn = \
                o.name, dict(o.holes), o.hard, list(o.bought), o.how, o.note
            for k, m in o.add.items():
                made.add[k] = made.add[k] + m if k in made.add else m
        p1, c1 = finish(P, made, link.parent), finish(C, made, link.child)
        if o is None:
            break
        sides = {0: [(link.parent, p1)] + [(n, m) for n, m, s in near if s == 0],
                 1: [(link.child, c1)] + [(n, m) for n, m, s in near if s == 1]}
        said, made.first = pf.trouble(o.hard, sides, poses, back, {link.parent, link.child} if wait else None)
        if not said and link.kind == "TURN":
            said = pf.loose_head(o.hard, sides)
        if not said:
            break
        why = why or said
    else:
        raise TooSmall(why or "nothing fastens it here")
    for before, after, who in ((P, p1, "the fixed part"), (C, c1, "the moving part")):
        v = before.volume()
        if style == "AXLE" and who == "the moving part":
            continue
        if after.is_empty() or biggest(after)[0].volume() < 0.55 * biggest(before)[0].volume() or after.volume() < 0.4 * v:
            raise TooSmall(f"making room for it would cut {who} apart")
        if torn(before, after) > max(0.5, min(0.01 * v, 10.0)):
            raise TooSmall(f"making room for it would cut a piece off {who}")
    if style != "THREAD":
        made.least, where = check(link, made, p1, c1)
        if made.least < 0.35 * sz.gap:
            what = f"{math.degrees(where[0]):.0f}°" if isinstance(where, tuple) else f"{where:.1f} mm" if where is not None else ""
            raise TooSmall(f"its two sides still touch{' at ' + what if what else ''}")
    if style == "SLIDE":
        R, r, travel, play = made.hold
        made.hold = pf.hold(p1, R, r, travel, play)
        if made.hold[1] < pf.HOLD:
            raise TooSmall(f"the screw's head would lie on {made.hold[1]:.1f} mm² only and pull through")
    return made, p1, c1


def goes_in(link: Link, made: Made, P, C) -> tuple:
    """``pf.way_in`` for the two sides in the joint's frame."""
    move = (lambda p: C.translate((0.0, 0.0, p))) if link.kind == "SLIDE" else (lambda p: turned(C, p) if p else C)
    at: dict = {}
    ways = []
    for d, p in made.ways:
        if p not in at:
            at[p] = move(p)
        ways.append((d, at[p]))
    return pf.way_in(ways, P)


def _stands_on(parent, child) -> bool:
    """One body stands on the other along the axis, nothing goes in between."""
    a, b = spans(parent, 4.0), spans(child, 4.0)
    if len(a) != 1 or len(b) != 1:
        return False
    over = min(a[0][1], b[0][1]) - max(a[0][0], b[0][0])
    least = min(a[0][1] - a[0][0], b[0][1] - b[0][0])
    return least > 2.0 and over < 0.25 * least


def check(link: Link, made: Made, P, C) -> tuple:
    """(the smallest distance over the whole range, where) – both finished, in the joint's frame."""
    if made.style == "SLIDE":
        lo, hi = link.lo or 0.0, link.hi or 0.0
        n = int(min(200, max(4, math.ceil((hi - lo) / 0.5))))
        return free(C, P, np.linspace(lo, hi, n + 1), _mover_slide)
    lo, hi = (link.lo, link.hi) if link.lo is not None and link.hi is not None and made.stops else (-math.pi, math.pi)
    if made.style == "AXLE":
        lo, hi = -math.pi, math.pi
    side = link.side if made.style == "LOOSE" else 0.0
    turns = _poses_turn(C, P, lo, hi)
    tilts = [np.eye(4)]
    if side:
        u = made.neck
        tilts += [_tilt(u, -side), _tilt(u, side)]
    return free(C, P, [(q, t) for t in tilts for q in turns], _mover_turn)


def _neck_of(made: Made, link: Link) -> float:
    """The direction the tongue points in (the joint's frame)."""
    lo, hi = box_of(made.add[link.child])
    c = (lo + hi) / 2
    return math.atan2(c[1], c[0])


# ---- does it stand ------------------------------------------------------------------------------------------------

def hull2(pts) -> np.ndarray:
    """The convex outline of points in the plane, anticlockwise."""
    p = sorted(set(map(tuple, np.round(np.asarray(pts, float), 6))))
    if len(p) < 3:
        return np.array(p, float).reshape(-1, 2)

    def half(q):
        out = []
        for x in q:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (x[1] - out[-2][1]) - \
                    (out[-1][1] - out[-2][1]) * (x[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(x)
        return out[:-1]
    return np.array(half(p) + half(p[::-1]), float)


def inside_by(poly, c) -> float:
    """How far a point lies inside a convex outline (negative: outside)."""
    if len(poly) < 3:
        return -math.inf
    e = np.roll(poly, -1, axis=0) - poly
    n = np.stack([-e[:, 1], e[:, 0]], 1) / np.maximum(np.linalg.norm(e, axis=1), 1e-12)[:, None]
    return float(((np.asarray(c, float) - poly) * n).sum(1).min())


def weight_needed(poly, mass: float, com) -> float:
    """How much weight in the middle of the footprint brings the point 10 % of the way back inside its edge (0 = none)."""
    if len(poly) < 3:
        return 0.0
    mid = poly.mean(0)
    want = 0.1 * max(0.0, inside_by(poly, mid))
    if inside_by(poly, com) >= want:
        return 0.0
    lo, hi = 0.0, 1.0                                          # share of the way to the middle
    com = np.asarray(com, float)
    for _ in range(40):
        s = (lo + hi) / 2
        lo, hi = (lo, s) if inside_by(poly, com + (mid - com) * s) >= want else (s, hi)
    return mass * hi / max(1e-6, 1.0 - hi)
