"""Slings round a part (task 0602, Lifting W1; study 0504, the owner's picks 10 Dec 2026) – plain Python + NumPy.

A sling set's leg can end **round a part** (the end node ``round_part`` of ``core/lifting_set.py``): choke, basket or
double wrap, with a round sling (EN 1492-2), a flat web sling (EN 1492-1) or a chain (grade 8 / 10). This module works
out where the sling lies, the angles, the rating and the plain-word checks – nothing is drawn here (0603 draws the
``WrapPath``, 0604 puts it in the app). Nothing is stored: the end keeps its choices (the part, the spot, the plane's
turn, the hitch, the wraps, where the choke was put, pads), the wrap is worked out again from them.

**The steps** (the study's method, ``tasks/0504/wrap.py`` made proper):

1. ``axis_at`` – the part's direction at the clicked spot: the faces near the spot (a growing reach) whose normals all
   lie square to one line (a round face, a beam's sides); else the long side of the part's box. A CAD round face's axis
   (``fr_axes``) is handed in as ``axis`` and wins.
2. ``section`` – a slice of THAT part's mesh only (never the model) by the plane through the spot square to the axis
   (turned by the end's ``turn``); the loop round the spot and the loops inside it (a bore) are kept; their convex hull
   is what the sling lies on.
3. ``corners`` – the hull's corners and their radii: a run of small turns is a round (radius = arc / turn), one big
   turn an edge as sharp as the mesh's chord tolerance allows; a chamfer reads as two sharp corners (makers: a chamfer
   is no round).
4. ``Curve`` – the hull grown by half the sling's loaded thickness: the sling's middle line on the part.
5. ``basket`` / ``choke`` – the path in the plane. A choke sits where its three pulls balance (the leg, the strand
   through the eye, the eye's own end: ``u + d_through + k · d_eye = 0``) – with no friction exactly 120° apart, the
   natural choke angle; one put elsewhere holds where the friction round the part allows (capstan: k between
   e^(−μα) and e^(μα)) or slides towards the natural place.
6. ``solve`` – the load hung by the app's own hang solver (``core/lifting_hang``, no change to it): a choke hands it one
   leg from the choke point, a basket its two legs from the tangent points; the wraps are worked out again in the
   load's new frame until the points move less than 1 mm (2–3 rounds); a choke keeps the place it took in the first
   round (friction holds it).
   **Across two padeyes** (task 0655e): a basket whose two ends hang from two padeyes of a spreader. Each leg leaves
   the part where its own padeye pulls it; the sling's middle is put where the part hangs level, and friction holds it
   there – a leg that leaves the part at its other corner is no slip. Friction round the part holds a difference of up to e^(μα) between them (0602's capstan
   rule); past that the sling slides round the part towards the harder pulling side until it holds. One such basket
   alone holds the load by the width of its band only: each leg is then handed to the hang as its two edges.
7. ``rate_wrap`` – the sling's WLL in its hitch and every check, red or amber (the owner's pick 4: only red stops "Put
   on the load" – ``blocks``), the ticked pads turning the edge line green (pick 5). The texts never call a lift free of risk (the owner's rule).

**Sources** (task 0602's report has the list; the standards are sold and were not read; makers' and guides' pages were
read through web search, their own sites could not be reached from the test machine):
* mode factors choke 0.8, basket 2.0 / 1.4 (≤ 45°) / 1.0 (≤ 60°): EN 1492-1/-2, EN 13414-1, EN 818-4 as LEEA COPSULE
  16.5.2 / 17.5.2 / 18.5.6 "Rating for various modes of use" prints them; a chain is not used in a basket here;
* "parallel" basket legs: within 5° of the vertical (OSHA 29 CFR 1910.184(b): "five degrees or less from the vertical
  may be considered a vertical angle"; an EN round sling sheet starts its 1.4 band at 7° – 5° is the stricter);
* the choke-angle share (ASME B30.9): ≥ 120° 100 %, 90–119° 87 %, 60–89° 74 %, 30–59° 62 %, 0–29° 49 % (Amertech
  "Rigging, Hoisting, and Signaling Practices", the ZIPS wire rope sling chart, OSHA / WAC 296-155 "120 degrees or
  greater");
* double wrap: the same factor as the hitch (EN 1492 names no other factor – Giorinastri; Unirope: "the same reduction
  factors as a standard choker"); the unchecked "1.6 ×" of the study is not used;
* a sharp edge for a textile sling: an edge radius smaller than the sling's thickness under load (SpanSet "Identify
  sharp edges", CMCO round sling safety information, Dolezych BA-103EN);
* a chain over an edge (EN 818-6 as makers' chain sheets print it): R > 2 d 1.0, R > d 0.7, R ≤ d 0.5;
* friction: chain on steel μ 0.15 (SpanSet's load-securing chapter: smooth steel on steel 0.1–0.2); a textile sling on
  painted steel μ 0.25 – a planning number (no source found); μ only decides whether a choke put away from its natural
  place holds or slides.

Units: m, kg, N, degrees at the interface.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field

import numpy as np

from . import lifting_hang as HG
from . import lifting_set as LS
from . import units_text as ut

G = 9.80665

# ---------------------------------------------------------------------------------------------------------------------
# Numbers (sources above)

HITCHES = ("choke", "basket")
KINDS = ("round_sling", "web_sling", "chain")          # slings that go round a part (no wire rope for now)
MODE = {"choke": 0.8, "basket": 2.0}
BASKET_PARALLEL = 5.0          # degrees: basket legs up to this from the vertical count as parallel (factor 2.0)
BASKET_BANDS = ((BASKET_PARALLEL, 2.0), (45.0, 1.4), (60.0, 1.0))
MAX_BETA = 60.0                # degrees: above it a basket's legs are not rated
CHOKE_TABLE = ((120.0, 1.0), (90.0, 0.87), (60.0, 0.74), (30.0, 0.62), (0.0, 0.49))   # ASME B30.9
CHAIN_EDGE = ((2.0, 1.0), (1.0, 0.7), (0.0, 0.5))      # EN 818-6: R > 2 d, R > d, R ≤ d
MU = {"round_sling": 0.25, "web_sling": 0.25, "chain": 0.15}
LEAN_BASKET = 5.0              # degrees along the part: a basket leaning more may slide along it (planning)
LEAN_CHOKE = 20.0              # degrees along the part: a choke pulled askew (planning)
SHARP_TURN = 20.0              # degrees: a corner turning less is no edge the sling bends over
SMALL_TURN = math.radians(30.0)   # a hull vertex turning less is part of a round
FLAT_RATIO = 2.0               # task 0689: an outline's edge this many times longer than its shorter neighbour is a flat face
STRAIGHT = 1.0e-3             # task 0689: radians – a hull vertex turning less lies on a straight edge (dropped)
ROUND_STEP = math.radians(50.0)   # task 0689: a vertex inside a round corner turns less (a 2-facet quarter: 45°)
CHORD_TOL = 0.0002             # m: the importer's facet tolerance (a sharp edge is at most this round)
SETTLE = 1.0e-3                # m: the wraps have settled when their points move less than this between rounds
MAX_ROUNDS = 6
CHANGED = 0.005                # m: a stored spot further than this from the part's surface: the part changed there
SHORT_MARGIN = 0.05            # m: a choke's standing part must be at least this long
DOUBLE_GAP = 1.1               # a double wrap's second turn lies this many lay widths beside the first
ROUND_TURN = 300.0             # degrees: a corner turning this much is a round part (a pipe's whole section)

PASSES = {"round_sling": "bight_through_bight", "web_sling": "band_through_eye", "chain": "hook_on_chain"}
ROLES = {"round_sling": "bight", "web_sling": "eye", "chain": "link"}


class WrapError(ValueError):
    """A wrap that cannot be worked out, in plain words (the message is shown as it is)."""


def cross2(a, b):
    """The z of the cross product of 2D vectors (rows)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def _unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-15 else v


# ---------------------------------------------------------------------------------------------------------------------
# The sling's sizes

@dataclass
class Sling:
    """A sling round a part, SI (m, kg). An endless round sling lies on the part as TWO strands side by side."""
    kind: str                  # round_sling | web_sling | chain
    wll: float                 # kg, straight
    length: float              # m: effective length (bearing point to bearing point; a chain: top to choke hook)
    strands: int = 1
    strand_width: float = 0.0  # one strand flattened (web: the band; chain: a link's outside width 3.35 d)
    lay_width: float = 0.0     # across the whole sling where it bears
    thickness: float = 0.0     # loaded thickness of one strand on the part
    diameter: float = 0.0      # one strand round in free air (round); the chain's d; 0 for a web sling
    colour: str = ""
    grade: int = 0
    eye: float = 0.0           # web sling: a sewn eye's length
    stripes: int | None = None  # web sling: a company's own tracer stripes (task 0657a; None = one per tonne)

    @property
    def mu(self) -> float:
        return MU[self.kind]

    @property
    def curve_offset(self) -> float:
        """How far the sling's middle line lies off the part: half its loaded thickness."""
        return 0.5 * self.thickness


def round_sling(wll_t: float, length: float) -> Sling:
    from . import lifting_gear as LG
    s = LG.round_sling_lay(wll_t)
    return Sling("round_sling", wll_t * 1000.0, float(length), 2, s["strand_width"], s["lay_width"], s["thickness"],
                 s["diameter"], s["colour"])


def web_sling(wll_t: float, length: float) -> Sling:
    from . import lifting_gear as LG
    s = LG.web_sling_sizes(wll_t)
    return Sling("web_sling", wll_t * 1000.0, float(length), 1, s["width"], s["width"], s["thickness"], 0.0,
                 s["colour"], eye=s["eye"])


def chain_sling(d_mm: float, length: float, grade: int = 8, wll_t: float | None = None) -> Sling:
    from . import lifting_gear as LG
    w = wll_t if wll_t is not None else LG.chain_wll(d_mm, grade)
    if w is None:
        raise WrapError(f"No grade {grade} chain of {ut.size(d_mm / 1000.0, "g")} in the table: give its WLL.")
    d = d_mm / 1000.0
    return Sling("chain", w * 1000.0, float(length), 1, 3.35 * d, 3.35 * d, 3.35 * d, d, "", int(grade))


def sling_of(node: dict, lookup=None) -> Sling:
    """The sling of a leg node of a set (``round_sling``, ``web_sling`` or ``chain``; inline numbers or a ``ref``).
    Inline ``width`` / ``thickness`` (mm) win over the tables."""
    k = node.get("kind")
    if k not in KINDS:
        if k == "wire":
            raise WrapError("A wire rope sling round a part is not offered yet: use a round sling, a web sling or a "
                            "chain.")
        raise WrapError(f"A {LS.TITLES.get(k, k or 'piece').lower()} does not go round a part: put a sling above it.")
    nm = LS.numbers(node, lookup)
    if nm.problems:
        raise WrapError(nm.problems[0])
    if k == "chain":
        s = chain_sling(nm.diameter * 1000.0, nm.length, nm.grade or 8, nm.wll / 1000.0)
    elif k == "web_sling":
        s = web_sling(nm.wll / 1000.0, nm.length)
    else:
        s = round_sling(nm.wll / 1000.0, nm.length)
    if isinstance(node.get("width"), (int, float)) and k != "chain":
        s.strand_width = float(node["width"]) / 1000.0
        s.lay_width = s.strands * s.strand_width
        if k == "round_sling":
            s.diameter = 2.0 * s.strand_width / math.pi
    if isinstance(node.get("thickness"), (int, float)) and k != "chain":
        s.thickness = float(node["thickness"]) / 1000.0
    from . import sling_standard as SS                   # task 0657a: a table's row stamped into the node
    if k != "chain" and SS.is_colour(node.get("colour")):
        s.colour = node["colour"].strip()
    if k == "web_sling" and SS._num(node.get("eye")) and node["eye"] > 0:
        s.eye = float(node["eye"]) / 1000.0
    if k == "web_sling" and SS.whole(node.get("stripes")) and 0 <= node["stripes"] <= SS.MAX_STRIPES:
        s.stripes = int(node["stripes"])
    return s


# ---------------------------------------------------------------------------------------------------------------------
# 1. The axis at the spot

def _seg_dist(a, b, p):
    ab = b - a
    t = np.clip(((p - a) * ab).sum(axis=1) / np.maximum(1e-30, (ab * ab).sum(axis=1)), 0.0, 1.0)
    return np.linalg.norm(a + ab * t[:, None] - p, axis=1)


def tri_distance(A, B, C, p):
    """Distance from p to each triangle (n,): to its plane where p's foot lies inside, else to its nearest edge."""
    n = np.cross(B - A, C - A)
    nn = np.linalg.norm(n, axis=1)
    nu = n / np.maximum(1e-30, nn)[:, None]
    h = ((p - A) * nu).sum(axis=1)
    f = p - h[:, None] * nu
    c0 = (np.cross(B - A, f - A) * nu).sum(axis=1)
    c1 = (np.cross(C - B, f - B) * nu).sum(axis=1)
    c2 = (np.cross(A - C, f - C) * nu).sum(axis=1)
    ins = (c0 >= 0) & (c1 >= 0) & (c2 >= 0)
    e = np.minimum(np.minimum(_seg_dist(A, B, p), _seg_dist(B, C, p)), _seg_dist(C, A, p))
    return np.where(ins & (nn > 1e-30), np.abs(h), e)


def spot_distance(V, T, spot) -> float:
    """How far a stored spot lies from the part's surface (m) – after a model update, more than ``CHANGED`` means the
    part changed where the sling goes round it (``spot_words``)."""
    V, T = np.asarray(V, float), np.asarray(T)
    if not len(T):
        return math.inf
    p = np.asarray(spot, float)
    return float(tri_distance(V[T[:, 0]], V[T[:, 1]], V[T[:, 2]], p).min())


REACHES = (0.03, 0.06, 0.1, 0.15, 0.25, 0.4, 0.6)


def axis_at(V, T, spot, reach: float | None = None):
    """(the part's direction at the spot as a unit vector, how it was found). Round: the normals of the faces near the
    spot all lie square to one line (one eigenvalue of Σ n nᵀ near 0, the next clearly not); the smallest reach that
    shows it wins (a bend, a flange further off would spoil it). Else the long side of the part's box."""
    V, T, spot = np.asarray(V, float), np.asarray(T), np.asarray(spot, float)
    A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    N = np.cross(B - A, C - A)
    area = np.linalg.norm(N, axis=1)
    ok = area > 1e-14
    dist = tri_distance(A, B, C, spot)                 # long thin faces: never by their centres
    for r in ((reach,) if reach else REACHES):
        near = ok & (dist < r)
        if near.sum() < 4:
            continue
        n = N[near] / area[near, None]
        w = area[near]
        M = (n * w[:, None]).T @ n / w.sum()
        ev, evec = np.linalg.eigh(M)
        if ev[0] < 0.03 and ev[1] > 0.1:
            return _unit(evec[:, 0]), f"faces within {ut.mm(r, 0)}"
    P = V - V.mean(axis=0)
    _, evec = np.linalg.eigh(P.T @ P)
    return _unit(evec[:, -1]), "box"


def plane_frame(axis, turn_deg: float = 0.0, up=(0.0, 0.0, 1.0)):
    """The sling's plane: e1 (across the part, level), e2 (up in the plane), n (its normal: the axis, tipped by
    ``turn_deg`` about e1 – the end's turn). n = e1 × e2."""
    a = _unit(axis)
    up = np.asarray(up, float)
    e1 = np.cross(up, a)
    if np.linalg.norm(e1) < 1e-6:                      # a standing part: across = world x
        e1 = np.array([1.0, 0.0, 0.0])
    e1 = _unit(e1)
    n = a - e1 * float(a @ e1)
    n = _unit(n)
    if turn_deg:
        t = math.radians(turn_deg)
        n = n * math.cos(t) + np.cross(n, e1) * math.sin(t)
    e2 = _unit(np.cross(n, e1))
    return e1, e2, _unit(n)


# ---------------------------------------------------------------------------------------------------------------------
# 2. The section

def slice_mesh(V, T, origin, normal):
    """The segments (k, 2, 3) where the plane cuts the triangles."""
    V, T = np.asarray(V, float), np.asarray(T)
    d = (V - np.asarray(origin, float)) @ np.asarray(normal, float)
    dT = d[T]
    pos = dT >= 0
    cut = pos.any(axis=1) & ~pos.all(axis=1)
    T, dT = T[cut], dT[cut]
    if not len(T):
        return np.zeros((0, 2, 3))
    P = V[T]
    pts, valid = [], []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        a, b = dT[:, i], dT[:, j]
        x = (a >= 0) != (b >= 0)
        t = np.where(x, a / np.where(x, a - b, 1.0), 0.0)
        pts.append(P[:, i] + t[:, None] * (P[:, j] - P[:, i]))
        valid.append(x)
    S = np.stack(pts, axis=1)                          # (k, 3 edges, 3)
    X = np.stack(valid, axis=1)
    order = np.argsort(~X, axis=1, kind="stable")[:, :2]     # the two crossing edges first
    rows = np.arange(len(S))[:, None]
    return S[rows, order]


def chain_loops(segs2, tol: float = 1e-7) -> list:
    """2D segments -> polylines (closed ones end where they start)."""
    def key(p):
        return (round(float(p[0]) / tol), round(float(p[1]) / tol))
    ends = {}
    for i, (a, b) in enumerate(segs2):
        ends.setdefault(key(a), []).append((i, 0))
        ends.setdefault(key(b), []).append((i, 1))
    used = np.zeros(len(segs2), bool)
    loops = []
    for i in range(len(segs2)):
        if used[i]:
            continue
        used[i] = True
        line = [segs2[i][0], segs2[i][1]]
        for _ in range(2):
            while True:
                nxt = next(((j, e) for j, e in ends.get(key(line[-1]), []) if not used[j]), None)
                if nxt is None:
                    break
                j, e = nxt
                used[j] = True
                line.append(segs2[j][1 - e])
            line.reverse()
        loops.append(np.array(line))
    return loops


def hull2d(P):
    """Convex hull, counter-clockwise (monotone chain)."""
    P = np.unique(np.round(np.asarray(P, float), 9), axis=0)
    if len(P) < 3:
        return P
    P = P[np.lexsort((P[:, 1], P[:, 0]))]

    def half(pts):
        h = []
        for p in pts:
            while len(h) >= 2 and cross2(h[-1] - h[-2], p - h[-2]) <= 1e-15:
                h.pop()
            h.append(p)
        return h
    lo, hi = half(P), half(P[::-1])
    return np.array(lo[:-1] + hi[:-1])


def inside(poly, p) -> bool:
    """Is a 2D point inside a polygon (even-odd)?"""
    poly = np.asarray(poly, float)
    x, y = float(p[0]), float(p[1])
    x1, y1 = poly[:, 0], poly[:, 1]
    x2, y2 = np.roll(x1, -1), np.roll(y1, -1)
    cross = (y1 > y) != (y2 > y)
    xs = (x2 - x1) * (y - y1) / np.where(cross, y2 - y1, 1.0) + x1
    return bool(np.count_nonzero(cross & (x < xs)) % 2)


def hull_distance(hull, p):
    """Signed distance of 2D point(s) to a ccw convex hull (m): positive outside. One point -> a float, (k, 2) -> (k,)."""
    H = np.asarray(hull, float)
    q = np.asarray(p, float)
    one = q.ndim == 1
    q = np.atleast_2d(q)
    e = np.roll(H, -1, axis=0) - H
    L = np.linalg.norm(e, axis=1)
    d = e / np.maximum(L, 1e-30)[:, None]
    rel = q[:, None, :] - H[None, :, :]                # (k, edges, 2)
    side = d[None, :, 0] * rel[..., 1] - d[None, :, 1] * rel[..., 0]    # < 0 outside an edge (inside is to the left)
    t = np.clip((rel * d[None]).sum(axis=2), 0.0, L[None, :])
    near = np.linalg.norm(H[None] + d[None] * t[..., None] - q[:, None, :], axis=2).min(axis=1)
    inside_ = (side >= -1e-12).all(axis=1)
    out = np.where(inside_, -side.min(axis=1), near)
    return float(out[0]) if one else out


@dataclass
class Section:
    """The part's section in the sling's plane, near the spot."""
    origin: np.ndarray        # the spot (rest frame)
    e1: np.ndarray
    e2: np.ndarray
    n: np.ndarray             # the plane's normal (the part's axis, turned)
    loops: list               # 2D polylines of the part kept (the loop round the spot and the loops inside it)
    hull: np.ndarray          # 2D convex hull, ccw
    centre: np.ndarray        # 2D: the hull's area centre
    how: str = ""

    def to3(self, p2):
        p2 = np.atleast_2d(np.asarray(p2, float))
        return self.origin + p2[:, :1] * self.e1 + p2[:, 1:2] * self.e2

    def to2(self, p3):
        p3 = np.atleast_2d(np.asarray(p3, float)) - self.origin
        return np.c_[p3 @ self.e1, p3 @ self.e2]

    def vec3(self, v2):
        v2 = np.atleast_2d(np.asarray(v2, float))
        return v2[:, :1] * self.e1 + v2[:, 1:2] * self.e2


def _cut(V, T, origin, e1, e2, n):
    segs = slice_mesh(V, T, origin, n)
    if not len(segs):
        return None
    rel = segs - np.asarray(origin, float)
    s2 = np.stack([rel @ e1, rel @ e2], axis=-1)
    return chain_loops(list(s2))


def section(V, T, spot, axis=None, turn_deg: float = 0.0) -> Section:
    """The section of ONE part's mesh (V, T in the rest frame) by the sling's plane through the spot. ``axis``: the
    part's direction there when known (a CAD round face's axis), else found from the faces (``axis_at``)."""
    V, T = np.asarray(V, float), np.asarray(T)
    spot = np.asarray(spot, float)
    how = "given"
    if axis is None:
        axis, how = axis_at(V, T, spot)
    e1, e2, n = plane_frame(axis, turn_deg)
    loops = _cut(V, T, spot, e1, e2, n)
    if not loops:
        raise WrapError("The sling's plane through the spot does not cut the part: pick the spot on the part itself.")
    dist = [float(np.min(np.linalg.norm(lp, axis=1))) for lp in loops]
    main = loops[int(np.argmin(dist))]
    h = hull2d(main)
    if len(h) < 3:
        raise WrapError("The part's section at the spot is too small to go round: pick the spot on the part itself.")
    keep = [main] + [lp for lp in loops if lp is not main and inside(h, lp.mean(axis=0))]
    h = hull2d(np.vstack(keep))
    x, y = h[:, 0], h[:, 1]
    x1, y1 = np.roll(x, -1), np.roll(y, -1)
    cr = x * y1 - x1 * y
    A = cr.sum() / 2
    c = np.array([((x + x1) * cr).sum(), ((y + y1) * cr).sum()]) / (6 * A)
    return Section(spot, e1, e2, n, keep, h, c, how)


# ---------------------------------------------------------------------------------------------------------------------
# 3. Corners

@dataclass
class Corner:
    at: np.ndarray            # 2D: the corner's middle
    turn: float               # radians the outline turns there
    radius: float             # m
    first: int                # the hull vertices it covers
    last: int


def corners(hull, tol: float = CHORD_TOL, faces=None) -> list:
    """The hull's corners with their radii. ``faces`` (optional): per hull vertex the CAD face radius (0 = a flat face)
    – when given, it wins.

    Task 0689 (review 0667, slings #2): an outline with flat sides is first cut at them – an edge much longer than its
    neighbours (``FLAT_RATIO``) is a flat face – and each run of two or more short edges between them is ONE round
    corner, its radius from its facets (chord / 2 sin(step / 2), the step = its inner vertices' turn), however finely
    or coarsely it was faceted. Before, a box whose four corners were rounded in fine facets read as one pipe (its edges
    never checked) and one rounded in 2–3 facets as eight or twelve sharp edges. An outline with no flat side (a pipe,
    a polygon) is read as before (``_corners_round``)."""
    H0 = np.asarray(hull, float)
    n = len(H0)
    _L, turn0 = _edges(H0)
    idx = np.flatnonzero(np.abs(turn0) >= STRAIGHT)    # a slice puts a point on a facet's diagonal: no corner there
    if len(idx) < 3:
        idx = np.arange(n)
    H = H0[idx]
    L, turn = _edges(H)
    near = np.minimum(np.roll(L, 1), np.roll(L, -1))
    flat = L > FLAT_RATIO * near                       # edge i lies on a flat face
    if not flat.any():
        out = _corners_round(H, L, turn, tol)
    else:
        out = _corners_flats(H, L, turn, flat, tol)
    for c in out:                                      # back to the hull's own vertex numbers
        c.first, c.last = int(idx[c.first]), int(idx[c.last])
    if faces is not None:
        for c in out:
            fr = [faces[j % n] for j in range(c.first, c.last + 1 if c.last >= c.first else c.last + n + 1)]
            if fr:
                c.radius = float(max(fr))
    return out


def _edges(H):
    """Each edge's length (edge i: H[i] -> H[i+1]) and the turn at each vertex (radians, + = ccw)."""
    e = np.roll(H, -1, axis=0) - H
    L = np.linalg.norm(e, axis=1)
    d = e / np.maximum(L, 1e-15)[:, None]
    dp = np.roll(d, 1, axis=0)
    return L, np.arctan2(cross2(dp, d), (dp * d).sum(axis=1))


def _sharp(H, turn, k, tol) -> Corner:
    r = tol / max(1e-9, 1.0 - math.cos(min(float(turn[k]), math.pi / 2) / 2))
    return Corner(H[k], float(turn[k]), float(min(r, 1e-3)), k, k)


def _lone(H, L, turn, k, tol) -> Corner:
    """A vertex between two flat faces: an edge when it turns ``SMALL_TURN`` or more, else a gentle bend (its edges
    bound its radius)."""
    n = len(H)
    if turn[k] >= SMALL_TURN:
        return _sharp(H, turn, k, tol)
    return Corner(H[k], float(turn[k]), float(min(L[(k - 1) % n], L[k]) / max(float(turn[k]), 1e-9)), k, k)


def _corners_flats(H, L, turn, flat, tol) -> list:
    """Corners of an outline with flat sides (``corners``): the runs of short edges between the flats."""
    n = len(H)
    s0 = int(np.argmax(flat))                           # start right after a flat edge
    out = []
    i = 0
    while i < n:
        k = (s0 + 1 + i) % n                           # vertex k: edge k-1 came in, edge k goes out
        if flat[k]:                                     # a vertex between a flat and a flat (or the flat's start)
            out.append(_lone(H, L, turn, k, tol))
            i += 1
            continue
        run = [k]                                       # the vertices of a run of short edges k, k+1 … (edge j: j -> j+1)
        j = k
        while not flat[j]:
            j = (j + 1) % n
            run.append(j)
        m = len(run) - 1                               # short edges in the run
        i += m + 1                                      # the run's last vertex starts a flat edge: done with it too
        inner = run[1:-1]
        big = [v for v in inner if turn[v] >= ROUND_STEP]
        if m < 2 or big:                                # one short edge (a chamfer: no round), or a sharp edge inside
            out += [_lone(H, L, turn, v, tol) if turn[v] < ROUND_STEP else _sharp(H, turn, v, tol) for v in run]
            continue
        first, last = turn[run[0]] >= ROUND_STEP, turn[run[-1]] >= ROUND_STEP   # the round meets a flat at an edge
        mine = run[1 if first else 0:len(run) - 1 if last else len(run)]
        step = float(np.median(turn[inner]))
        chord = float(np.mean(L[run[:-1]]))
        r = chord / max(1e-12, 2.0 * math.sin(0.5 * step))
        if first:
            out.append(_sharp(H, turn, run[0], tol))
        out.append(Corner(H[run[len(run) // 2]], float(turn[mine].sum()), float(r), mine[0], mine[-1]))
        if last:
            out.append(_sharp(H, turn, run[-1], tol))
    return out


def _corners_round(H, L, turn, tol) -> list:
    """Corners of an outline with no flat side (a pipe, a polygon) – the reading before task 0689: a run of vertices
    turning less than ``SMALL_TURN`` is a round (radius = arc / turn), each other vertex a sharp edge."""
    n = len(H)
    small = turn < SMALL_TURN
    out = []
    start = int(np.argmax(~small)) if (~small).any() else 0
    i = 0
    while i < n:
        k = (start + i) % n
        if not small[k]:
            out.append(_sharp(H, turn, k, tol))
            i += 1
            continue
        run = [k]
        i += 1
        while i < n and small[(start + i) % n]:
            run.append((start + i) % n)
            i += 1
        tt = float(turn[run].sum())
        if len(run) == n:                              # all the way round (a pipe): its length over 2π
            r = float(L.sum()) / max(tt, 1e-9)
        elif len(run) > 1:                             # the edges between the run's vertices span its turn less half
            inner = float(sum(L[j] for j in run[:-1]))  # of its first and last vertex's
            r = inner / max(tt - 0.5 * float(turn[run[0]] + turn[run[-1]]), 1e-9)
        else:
            r = min(L[(k - 1) % n], L[k]) / max(tt, 1e-9)   # one gentle vertex: the edges next to it bound its radius
        out.append(Corner(H[run[len(run) // 2]], tt, float(r), run[0], run[-1]))
    return out


def is_round(cs) -> bool:
    """A round part (a pipe's whole section is one round)."""
    return any(math.degrees(c.turn) > ROUND_TURN for c in cs) or (len(cs) <= 2 and sum(c.turn for c in cs) > 5.5)


# ---------------------------------------------------------------------------------------------------------------------
# 4. The sling's middle line round the hull

class Curve:
    """The hull grown by ``r``: a closed ccw polyline (dense on the rounded corners), its outward normals ``N`` and the
    arc length ``s`` at each point."""

    def __init__(self, hull, r: float, step_deg: float = 6.0):
        H = np.asarray(hull, float)
        n = len(H)
        e = np.roll(H, -1, axis=0) - H
        d = e / np.linalg.norm(e, axis=1)[:, None]
        nrm = np.c_[d[:, 1], -d[:, 0]]                 # outward for ccw
        pts, nor = [], []
        for i in range(n):
            a0 = math.atan2(nrm[i - 1][1], nrm[i - 1][0])
            a1 = math.atan2(nrm[i][1], nrm[i][0])
            da = (a1 - a0) % (2 * math.pi)
            k = max(1, int(math.ceil(math.degrees(da) / step_deg)))
            for j in range(k + 1):
                a = a0 + da * j / k
                u = np.array([math.cos(a), math.sin(a)])
                pts.append(H[i] + r * u)
                nor.append(u)
        P, N = np.array(pts), np.array(nor)
        keep = np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-9]
        P, N = P[keep], N[keep]
        if np.linalg.norm(P[0] - P[-1]) < 1e-9:
            P, N = P[:-1], N[:-1]
        self.P, self.N, self.r = P, N, float(r)
        seg = np.linalg.norm(np.roll(self.P, -1, axis=0) - self.P, axis=1)
        self.s = np.r_[0.0, np.cumsum(seg)]
        self.length = float(self.s[-1])

    def tangents(self, p):
        """The two tangent points (indices) seen from an outside point p: (right, left) – going ccw from ``right`` to
        ``left`` runs round the far side."""
        P = self.P
        v = P - p
        nxt = np.roll(P, -1, axis=0) - P
        prv = P - np.roll(P, 1, axis=0)
        c1 = cross2(v, nxt)
        c0 = cross2(v, prv)
        right = np.flatnonzero((c0 <= 0) & (c1 > 0))
        left = np.flatnonzero((c0 > 0) & (c1 <= 0))
        if not len(right) or not len(left):
            raise WrapError("The sling's top lies inside the part's outline.")
        return int(right[0]), int(left[0])

    def arc_idx(self, i, j) -> list:
        n = len(self.P)
        return [(i + k) % n for k in range(((j - i) % n) + 1)]

    def arc(self, i, j):
        """Points ccw from i to j (both included) and their length."""
        pts = self.P[self.arc_idx(i, j)]
        return pts, float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())


def _turn_of(pts) -> float:
    d = np.diff(pts, axis=0)
    d = d[np.linalg.norm(d, axis=1) > 1e-12]
    a = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    return float(abs(a[-1] - a[0])) if len(a) > 1 else 0.0


# ---------------------------------------------------------------------------------------------------------------------
# 5. Hitches in the plane

@dataclass
class Wrap2:
    """A hitch in the plane (2D)."""
    hitch: str                # basket | choke
    idx: list                 # curve indices of the contact, in the order the sling runs over them
    legs: list                # 2D points where the leg(s) leave: basket the two tangent points, choke the choke point
    wrap_angle: float         # degrees the sling turns round the part (one turn)
    contact_length: float     # m (one turn)
    choke_point: np.ndarray | None = None
    choke_angle: float | None = None
    natural: bool = True
    slid: float = 0.0         # degrees it slid round from where it was put
    k: float | None = None    # the eye end's pull / the leg's (choke)
    psi: float | None = None  # degrees: where the choke point sits, seen from the hull's middle


def basket(curve: Curve, top2) -> Wrap2:
    """A basket: from the top down to one tangent point, round under the part, up from the other."""
    p = np.asarray(top2, float)
    r, l = curve.tangents(p)
    pts, ln = curve.arc(r, l)
    return Wrap2("basket", curve.arc_idx(r, l), [curve.P[r], curve.P[l]],
                 math.degrees(_turn_of(np.vstack([p, pts, p]))), ln)


def basket_across(curve: Curve, a2, b2) -> Wrap2:
    """A basket between two tops (task 0655e): from ``a2`` (on the e1-negative side) down to its tangent point, round
    under the part, up to ``b2``."""
    a, b = np.asarray(a2, float), np.asarray(b2, float)
    r, l = curve.tangents(a)[0], curve.tangents(b)[1]
    pts, ln = curve.arc(r, l)
    if len(pts) > 1 and ln > 0.98 * curve.length:                 # the legs would cross under the part: it holds nothing
        raise WrapError("The two padeyes are too low or too far apart for a basket round this part.")
    return Wrap2("basket", curve.arc_idx(r, l), [curve.P[r], curve.P[l]],
                 math.degrees(_turn_of(np.vstack([a, pts, b]))), ln)


def _choke_at(curve: Curve, C, u, through_left: bool):
    """At a choke point C with the leg pulling along u: (balance error, k, d_through, d_eye, right, left)."""
    r, l = curve.tangents(C)
    dl = _unit(curve.P[l] - C)
    dr = _unit(curve.P[r] - C)
    dt, de = (dl, dr) if through_left else (dr, dl)
    s = u + dt                                         # the strand through the eye bends from dt to u
    perp = np.array([-de[1], de[0]])
    return float(s @ perp), -float(s @ de), dt, de, r, l


def choke(curve: Curve, top2, at_deg: float | None = None, mu: float = 0.25, wraps: int = 1) -> Wrap2:
    """A choke. ``at_deg``: where the choke point was put, seen from the hull's middle (degrees from e1; None: towards
    the top – its natural place). It sits on that ray where the three pulls balance; if friction round the part cannot
    hold it there it slides towards the pull until it can. Both ways of passing the eye are tried; the one that slides
    least, then the larger choke angle, is kept (rig the choke towards the pull)."""
    p = np.asarray(top2, float)
    c0 = curve.P.mean(axis=0)
    hc = p - c0
    psi_top = math.degrees(math.atan2(hc[1], hc[0]))
    psi0 = psi_top if at_deg is None else float(at_deg)
    span = max(float(np.ptp(curve.P[:, 0])), float(np.ptp(curve.P[:, 1])), 1e-3)

    def solve_ray(psi, through_left):
        d = np.array([math.cos(math.radians(psi)), math.sin(math.radians(psi))])
        s0 = float(((curve.P - c0) @ d).max())
        prev, best = None, None
        for s in s0 + span * np.geomspace(1e-3, 20.0, 48):
            C = c0 + d * s
            u = p - C
            if np.linalg.norm(u) < 1e-9:
                continue
            try:
                err, *_ = _choke_at(curve, C, _unit(u), through_left)
            except WrapError:
                continue
            if prev is not None and (prev[1] > 0) != (err > 0):
                lo, hi = prev[0], s
                for _ in range(32):
                    mid = 0.5 * (lo + hi)
                    Cm = c0 + d * mid
                    e2, *_ = _choke_at(curve, Cm, _unit(p - Cm), through_left)
                    if (e2 > 0) == (prev[1] > 0):
                        lo = mid
                    else:
                        hi = mid
                Cm = c0 + d * 0.5 * (lo + hi)
                um = _unit(p - Cm)
                _e, k, dt, de, r, l = _choke_at(curve, Cm, um, through_left)
                if k > 0:
                    best = (Cm, um, k, dt, de, r, l)
                break
            prev = (s, err)
        return best

    def wrap_angle(r, l, C):
        pts, _ = curve.arc(r, l)
        return _turn_of(np.vstack([C, pts, C])) + 2 * math.pi * (wraps - 1)

    def feasible(psi, through_left):
        b = solve_ray(psi, through_left)
        if b is None:
            return None
        C, u, k, dt, de, r, l = b
        alpha = wrap_angle(r, l, C)
        if math.exp(-mu * alpha) - 1e-9 <= k <= math.exp(mu * alpha) + 1e-9:
            return (psi, C, u, k, dt, de, r, l, alpha)
        return None

    results = []
    dpsi = (psi_top - psi0 + 180.0) % 360.0 - 180.0   # the short way round to the natural place
    for through_left in (True, False):
        hit = feasible(psi0, through_left)
        step = 0.0
        if hit is None:
            best = feasible(psi_top, through_left)
            if best is None:
                continue
            lo, hi = 0.0, 1.0
            for _ in range(12):
                mid = 0.5 * (lo + hi)
                h = feasible(psi0 + dpsi * mid, through_left)
                if h is None:
                    lo = mid
                else:
                    hi, best = mid, h
            hit, step = best, abs(dpsi) * hi
        results.append((through_left, step, hit))
    if not results:
        raise WrapError("No place round the part where a choke holds: use a basket, or another spot.")

    def angle_of(res):
        u, dt = res[2][2], res[2][4]
        return math.degrees(math.acos(max(-1.0, min(1.0, float(u @ dt)))))
    res = max(results, key=lambda x: (-round(x[1], 1), angle_of(x)))
    through_left, step, (psi, C, u, k, dt, de, r, l, alpha) = res
    idx = curve.arc_idx(r, l)
    # the eye at C, along de to its tangent point, round, back to C (through the eye) – the order the sling runs
    order = idx if (de @ (curve.P[r] - C)) > (de @ (curve.P[l] - C)) else idx[::-1]
    _, ln = curve.arc(r, l)
    return Wrap2("choke", order, [C], math.degrees(alpha), ln, C, angle_of(res), at_deg is None,
                 float(step), float(k), float(psi))


# ---------------------------------------------------------------------------------------------------------------------
# 6. Ratings and checks

def choke_share(angle_deg: float) -> float:
    """ASME B30.9: the share of a choker's rating at a choke angle (degrees)."""
    for top, f in CHOKE_TABLE:
        if angle_deg >= top - 1e-9:
            return f
    return CHOKE_TABLE[-1][1]


def chain_edge_share(radius: float, d: float) -> float:
    """EN 818-6: a chain's share over an edge of ``radius`` (m) for chain size ``d`` (m)."""
    for k, f in CHAIN_EDGE:
        if k == 0.0 or radius > k * d + 1e-12:
            return f
    return CHAIN_EDGE[-1][1]


def basket_factor(beta: float) -> float | None:
    """A basket's factor on the sling's WLL by its legs' largest angle to the vertical; None above 60°."""
    for top, f in BASKET_BANDS:
        if beta <= top + 1e-9:
            return f
    return None


OK, AMBER, RED = "ok", "amber", "red"


@dataclass
class WrapRating:
    wll: float                # kg: this sling in this hitch at these angles (0: not rated)
    factor: float             # × the sling's straight WLL
    words: str
    checks: list = field(default_factory=list)       # (status, plain words)

    def data(self) -> dict:
        return {"wll": self.wll, "factor": self.factor, "words": self.words, "checks": [list(c) for c in self.checks]}


def _t(kg: float) -> str:
    return ut.t(kg / 1000.0, 2)


def rate_wrap(sling: Sling, hitch: str, betas=(0.0,), choke_angle: float | None = None, edges=(), round_load=False,
              wraps: int = 1, lean: float = 0.0, pads: bool = False, name: str = "", overhang: float = 0.0,
              carried: float | None = None, slack: bool = False) -> WrapRating:
    """One sling's WLL in its hitch (kg) and its checks. ``betas``: the leg angle(s) to the vertical (a basket: its two
    legs). ``edges``: the Corners the sling lies on. ``overhang``: m the band reaches past the part's end (0: it lies
    whole). ``carried``: kg the sling carries in the hang (for the red "more than its rating")."""
    who = f"Sling {name}" if name else "The sling"
    checks, words = [], []
    textile = sling.kind in ("round_sling", "web_sling")
    if hitch not in HITCHES:
        raise WrapError(f"Unknown hitch '{hitch}': choke or basket.")
    if hitch == "basket":
        b = max(betas) if len(betas) else 0.0
        f = basket_factor(b)
        if sling.kind == "chain":
            checks.append((RED, "A chain sling is not used in a basket here: choke it, or use a round or web sling."))
        if f is None:
            checks.append((RED, f"The basket's legs stand {ut.deg(b, 0)} from the vertical: above {ut.angle(MAX_BETA)} a sling is "
                                "not rated – a longer sling or a spreader."))
            return WrapRating(0.0, 0.0, f"basket legs {ut.deg(b, 0)} from the vertical: not rated", checks)
        words.append(f"basket {f:g} × {ut.t(sling.wll / 1000)} (legs up to {ut.deg(b, 0)})")
        if round_load and wraps < 2:
            checks.append((AMBER, "A single basket round a round part can roll or slip out: wrap it twice (double "
                                  "wrap), or use two slings choked."))
        if lean > LEAN_BASKET:
            checks.append((AMBER, f"The basket leans {ut.deg(lean, 0)} along the part: it may slide along it – hang the hook "
                                  "over the sling, or choke it."))
    else:
        f = MODE["choke"]
        ang = 120.0 if choke_angle is None else float(choke_angle)
        sh = choke_share(ang)
        words.append(f"choke {MODE['choke']:g} × {ut.t(sling.wll / 1000)}")
        if sh < 1.0:
            words.append(f"choke angle {ut.deg(ang, 1) if round(ang) >= 120 else ut.deg(ang, 0)} → {sh:.0%}")
            shown = ut.deg(ang, 1) if round(ang) >= 120 else ut.deg(ang, 0)   # 119.6° is not "120° (below 120°)"
            checks.append((AMBER, f"The choke angle is {shown} (below {ut.deg(120)}): the sling is rated at {sh:.0%} of its "
                                  "choke rating. Turn the choke point towards the hook."))
        f *= sh
        if lean > LEAN_CHOKE:
            checks.append((AMBER, f"The sling leans {ut.deg(lean, 0)} along the part: it pulls the wrap askew – hang the hook "
                                  "over the sling, or use a spreader."))
    if wraps >= 2:
        words.append("double wrap: the same rating, more grip")
    sharp = [c for c in edges if math.degrees(c.turn) > SHARP_TURN and not (math.degrees(c.turn) > ROUND_TURN)]
    if sling.kind == "chain" and sharp and sling.diameter > 0:
        r = min(c.radius for c in sharp)
        e = chain_edge_share(r, sling.diameter)
        if e < 1.0:
            f *= e
            words.append(f"edge R {ut.mm(r, 0)}, chain {ut.mm(sling.diameter, 0)} → {e:g}")
            checks.append((AMBER, f"The chain runs over an edge of {ut.mm(r, 0)} (chain {ut.mm(sling.diameter, 0)}"
                                  f"): rated at {e:.0%} (EN 818-6). Packing round the edge (R > 2 d) gives it back."))
    elif textile and sling.thickness > 0:
        tight = [c for c in sharp if c.radius < sling.thickness]
        if tight:
            r = min(c.radius for c in tight)
            if pads:
                checks.append((OK, f"Edge protection on the {len(tight)} {'edge' if len(tight) == 1 else 'edges'} "
                                   f"({ut.mm(r, 1)})."))
            else:
                checks.append((AMBER, f"Edge protection needed: the sling lies on an edge of {ut.mm(r, 1)}, sharper "
                                      f"than the sling is thick ({ut.mm(sling.thickness, 0)})."))
    if overhang > 0 and textile:
        if pads:
            checks.append((OK, "Edge protection on the part's end, where the sling runs over it."))
        else:
            checks.append((AMBER, f"The sling is {ut.mm(sling.lay_width, 0)} wide and runs {ut.mm(overhang, 0)} "
                                  "over the end of the part there: move the spot along the part, or protect the "
                                  "edge."))
    wll = f * sling.wll
    if carried is not None and carried > wll + 1e-6:
        checks.append((RED, f"{who} carries {_t(carried)}: more than its rating in this hitch ({_t(wll)})."))
    if slack:
        checks.append((AMBER, f"{who} is slack: it carries nothing."))
    return WrapRating(wll, f, "; ".join(words) + f" = {_t(wll)}", checks)


def carried_by(hitch: str, legs, across: bool = False) -> float:
    """kg one sling carries in the hang, as its hitch's rating counts it (task 0689, review 0667 slings #1). A choke:
    its leg's tension. A basket: the VERTICAL share of its two legs, Σ T·cos β – the basket factor (1.4 for legs up to
    45°, EN 1492 / EN 13414-1) already holds the angle, so the factor × WLL is the mass the basket may lift; the legs'
    tension sum counted the angle a second time (+17 % at 31°, +41 % at 45°). ``across`` (task 0655e: its two ends on two
    padeyes): at least twice the harder leg's share – the factor counts two equal legs, and here they may differ. ``legs``: with ``force`` (N) and
    ``angle`` (degrees to the vertical) – the hang's legs, or their dicts."""
    def get(lg, k):
        return float(lg[k] if isinstance(lg, dict) else getattr(lg, k))
    if hitch == "basket":
        up = [get(lg, "force") * math.cos(math.radians(get(lg, "angle"))) for lg in legs]
        return max(sum(up), 2.0 * max(up, default=0.0) if across else 0.0) / G
    return sum(get(lg, "force") for lg in legs) / G


def planned_by(carried: float, hitch: str, mass: float, slings: int, angle: float = 0.0, spreader: bool = False,
               mode: str = "rigid", steepest: float | None = None) -> float:
    """kg one of ``slings`` slings is planned for (task 0812), as the set's rating counts it (``lifting_set.rate``): with
    three or more on a rigid load two carry – from a spreader always, from the hook by the "3 / 4 legs" rule ``mode``
    (equalised: an equal share, dnv: that × 1.25). ``angle``: the sling's largest leg angle (degrees to the vertical) –
    a choke's one leg pulls 1 / cos β harder, a basket's factor holds its angle. Never less than ``carried``.
    Task 0852m: with "equalised" / "dnv" the whole set also stays within its marked rating (2.1 / 1.5 × one leg,
    ``lifting_set.multi_factor``), as the gear window counts it. ``steepest``: the largest leg angle among the set's
    chokes (None: this sling's own; baskets count as upright there)."""
    if slings < 3:
        return carried
    least = 0.0
    if not spreader and mode != "rigid":
        f = LS.multi_factor(slings, (0.0 if hitch == "basket" else angle) if steepest is None else steepest, mode)
        least = mass / f if f else 0.0
    part = {"equalised": 1.0 / slings, "dnv": LS.SKEW_DNV / slings}.get(mode, 0.5) if not spreader else 0.5
    if hitch != "basket":
        part /= max(0.1, math.cos(math.radians(angle)))
    return max(carried, part * mass, least)


def steepest_choke(legs, owner) -> float:
    """The largest angle (degrees to the vertical) among the legs of the set's chokes, 0 with baskets only (task 0852m).
    ``owner``: {leg name: its path}."""
    return max((float(lg.angle) for lg in legs if owner.get(lg.name) is not None and owner[lg.name].hitch != "basket"),
               default=0.0)


def blocks(checks) -> bool:
    """The owner's pick 4: only red checks stop "Put on the load"; amber ones show on the end and in the plan."""
    return any(c[0] == RED for c in checks)


def spot_words(name: str = "", gone: bool = False) -> tuple:
    """After a model update: the part changed where the sling goes round it (amber), or the part is gone (red)."""
    who = f"sling {name}" if name else "the sling"
    if gone:
        return (RED, f"The part {who} goes round is no longer in the model: pick a part and a spot again.")
    return (AMBER, f"The part changed where {who} goes round it – pick the spot again.")


# ---------------------------------------------------------------------------------------------------------------------
# 7. An end, worked out with the hang

@dataclass
class End:
    """A "Round a part" end at work: the part's mesh (rest frame), the spot, the choices, the sling above it."""
    name: str
    V: np.ndarray
    T: np.ndarray
    spot: np.ndarray
    sling: Sling
    hitch: str = "choke"
    wraps: int = 1
    turn: float = 0.0
    choke_at: float | None = None   # degrees from the plane's e1 where the choke was put (None: towards the top)
    pads: bool = False
    axis: np.ndarray | None = None  # the part's direction when known (CAD round face)
    top: np.ndarray | None = None   # a fixed top in the world (a spreader's hook); None: the crane hook
    top_target: str = "crane_hook"  # the kind of the node above the sling
    top_node: str = ""
    node: str = ""                  # the end node's id
    held: float | None = None       # where the choke settled in the first round (friction holds it after)
    sec: Section | None = None
    curve: Curve | None = None
    wrap: Wrap2 | None = None
    points: list = field(default_factory=list)      # rest: the legs' bottoms
    lengths: list = field(default_factory=list)
    leg_names: list = field(default_factory=list)
    edges: list = field(default_factory=list)       # Corners of the section (all)
    overhang: float = 0.0
    timings: dict = field(default_factory=dict)
    top_on: tuple | None = None     # task 0655a: (body index >= 1, point of that body at rest, world m) – a spreader's
                                    # padeye that hangs and turns with the spreader (``solve(bodies=…)``); wins over top
    top_extra: float = 0.0          # task 0655a: m between that padeye and the sling (a shackle's inside length)
    # task 0655e: a basket's other end on a second padeye (None: both ends on ``top_on``)
    top2_on: tuple | None = None    # as ``top_on``
    top2_extra: float = 0.0
    top2_target: str = ""
    top2_node: str = ""
    swapped: bool | None = None     # the second padeye is on the plane's e1-negative side (kept from the first round)
    mark: float | None = None       # m along the outline: where the sling's middle lies on the part (first round; held)
    split: float = 0.0              # m: slid from there – the e1-negative leg longer by half of it, the other shorter
    run: list = field(default_factory=list)         # m along the outline from each leg's bottom to ``mark`` (relaxed)
    ease: list = field(default_factory=list)        # per leg: how much of the way to its new place it takes a round
    turned: list = field(default_factory=list)      # per leg: its last move, m (to see it swing between two corners)
    edge_legs: bool = False         # each leg handed to the hang as the band's two edges (the only sling of the load)

    @property
    def across(self) -> bool:
        return self.hitch == "basket" and self.top_on is not None and self.top2_on is not None


def end_of(node: dict, sling: Sling, V, T, spot, axis=None, top=None, top_target: str = "crane_hook",
           top_node: str = "") -> End:
    """An ``End`` from a ``round_part`` node's choices (``hitch``, ``wraps``, ``turn``, ``choke_at``, ``pads``). ``spot``
    in the rest frame (the app turns the stored spot – the part's own coordinates – into it)."""
    hitch = node.get("hitch", "choke")
    if hitch not in HITCHES:
        raise WrapError(f"Unknown hitch '{hitch}': choke or basket.")
    wraps = int(node.get("wraps", 1))
    if wraps not in (1, 2):
        raise WrapError("A sling goes round a part once or twice (double wrap).")
    ca = node.get("choke_at")
    return End(str(node.get("name") or node.get("id", "")), np.asarray(V, float), np.asarray(T), np.asarray(spot, float),
               sling, hitch, wraps, float(node.get("turn", 0.0) or 0.0), None if ca is None else float(ca),
               bool(node.get("pads", False)), None if axis is None else np.asarray(axis, float),
               None if top is None else np.asarray(top, float), top_target, top_node, str(node.get("id", "")))


def prepare(e: End) -> None:
    """The section, its corners, the sling's middle line and the check across the band's width (once per end)."""
    t = time.perf_counter()
    e.sec = section(e.V, e.T, e.spot, e.axis, e.turn)
    e.edges = corners(e.sec.hull)
    t1 = time.perf_counter()
    e.curve = Curve(e.sec.hull, e.sling.curve_offset)
    e.overhang = overhang(e.V, e.T, e.sec, e.curve, _band_width(e.sling, e.wraps))
    e.timings["section"] = t1 - t
    e.timings["curve"] = time.perf_counter() - t1


def _band_width(s: Sling, wraps: int) -> float:
    return s.lay_width * (1.0 + DOUBLE_GAP * (wraps - 1))


def overhang(V, T, sec: Section, curve: Curve, width: float, steps: int = 2) -> float:
    """How far the sling's band (``width`` across, centred on the spot along the plane's normal) reaches past the end
    of the part (m; 0 when the part bears it all the way across). The part is cut again at offsets across the band; an
    offset whose section no longer carries the sling's line (empty, or the line more than the sling's thickness off
    it) is past the end. An endless round sling's two strands make the band twice a strand wide (the owner's note)."""
    if width <= 0:
        return 0.0
    tol = max(2.0 * curve.r, 0.003)
    span = float(np.ptp(curve.P, axis=0).max())
    probe = curve.P[:: max(1, len(curve.P) // 48)] - curve.N[:: max(1, len(curve.P) // 48)] * curve.r

    def bears(off):
        loops = _cut(V, T, sec.origin + sec.n * off, sec.e1, sec.e2, sec.n)
        near = [lp for lp in (loops or []) if np.min(np.linalg.norm(lp - sec.centre, axis=1)) < span]
        if not near:
            return False
        h = hull2d(np.vstack(near))
        return len(h) >= 3 and float(hull_distance(h, probe).max()) <= tol

    out = 0.0
    half = 0.5 * width
    for sgn in (-1.0, 1.0):
        ok = 0.0
        for k in range(1, steps + 1):
            off = half * k / steps
            if bears(sgn * off):
                ok = off
                continue
            lo, hi = ok, off                           # the part ends between these: find where (4 more cuts)
            for _ in range(4):
                mid = 0.5 * (lo + hi)
                if bears(sgn * mid):
                    lo = mid
                else:
                    hi = mid
            out = max(out, half - 0.5 * (lo + hi))
            break
    return float(min(out, width))


def _wrap_len(pts) -> float:
    return float(np.linalg.norm(np.diff(np.asarray(pts), axis=0), axis=1).sum())


def _place_across(e: End, tops_rest) -> None:
    """``place`` for a basket across two padeyes (task 0655e; ``tops_rest``: the first and the second padeye): the tops
    moved together along the line up from the part until both legs, the sling under the part and the extra turn of a
    double wrap are as long as the sling (the shackles are no part of it). The first round puts the sling's middle where
    the part hangs level (``e.mark``); friction holds it there, whichever corner a leg leaves the part at – unless it
    slides (``e.split``, ``_slide``)."""
    sec, cur, s = e.sec, e.curve, e.sling
    A = np.asarray(tops_rest, float)
    P2 = np.array([sec.to2(q)[0] for q in A])
    if e.swapped is None:
        e.swapped = bool(P2[1][0] < P2[0][0])
    if abs(P2[1][0] - P2[0][0]) < 1e-3:
        raise WrapError(f"Sling {e.name}: its two padeyes lie over each other seen along the part – turn the sling's plane.")
    ends2 = P2[::-1] if e.swapped else P2                      # the e1-negative one first
    extras = [e.top2_extra, e.top_extra] if e.swapped else [e.top_extra, e.top2_extra]
    off = ((A - sec.origin) @ sec.n)[::-1] if e.swapped else (A - sec.origin) @ sec.n
    c = cur.P.mean(axis=0)
    mid = 0.5 * (ends2[0] + ends2[1])
    u = np.array([0.0, 1.0]) if mid[1] - c[1] < 1e-6 else _unit(mid - c)
    ends2 = ends2 - u * float((mid - c) @ u)                   # level with the part's middle
    more = (e.wraps - 1) * cur.length
    want = s.length + sum(extras)                              # from padeye to padeye, the shackles too

    def length_at(D):
        w = basket_across(cur, ends2[0] + u * D, ends2[1] + u * D)
        q = [math.hypot(float(np.linalg.norm(p + u * D - b)), float(o)) for p, b, o in zip(ends2, w.legs, off)]
        return w.contact_length + sum(q) + more, w, q[0]
    lo, hi, got = 0.0, max(1.0, want) + float(np.ptp(cur.P, axis=0).max()), None
    least = None
    for _ in range(60):
        D = 0.5 * (lo + hi)
        try:
            got = length_at(D)
        except WrapError:                                      # a top inside the outline: too low
            lo = D
            continue
        least = got[0] if least is None else min(least, got[0])
        if got[0] > want:
            hi = D
        else:
            lo = D
    if got is None or abs(got[0] - want) > 0.002:
        raise WrapError(_too_short(e, (least or want) - sum(extras)))
    e.wrap = got[1]
    both = s.length - e.wrap.contact_length - more
    if both <= 2 * SHORT_MARGIN:
        raise WrapError(_too_short(e, s.length - both))
    half, at = 0.5 * (s.length - more), float(cur.s[e.wrap.idx[0]])
    if e.mark is None:
        e.mark = at + half - (got[2] - extras[0])
    under = 0.5 * e.wrap.contact_length
    under += (e.mark - at - under + 0.5 * cur.length) % cur.length - 0.5 * cur.length    # first leg's end to the mark
    e.points = _ease(e, [under, e.wrap.contact_length - under])
    one, two = half - e.run[0], half - e.run[1]
    e.split = max(-2 * (one - SHORT_MARGIN), min(2 * (two - SHORT_MARGIN), e.split))
    e.lengths = [one + 0.5 * e.split, two - 0.5 * e.split]
    if min(e.lengths) < 0.5 * SHORT_MARGIN:
        raise WrapError(f"Sling {e.name} slides out round the part: one of its legs has no length left – move the spot, or "
                        "hang it from padeyes over the part.")
    e.leg_names = [f"{e.name}1", f"{e.name}2"]


def _too_short(e: End, least: float) -> str:
    """The words for a sling shorter than ``least`` m + a bit of leg on both sides, rounded up (a sling of the length
    said is long enough)."""
    need = math.ceil((least + 4 * SHORT_MARGIN) * 20.0 - 1e-6) / 20.0
    return (f"Sling {e.name} is too short for a basket across the two padeyes: it needs at least {ut.m(need, 2)}.")


def _ease(e: End, run) -> list:
    """The legs' bottoms (rest, 3D) of a basket across two padeyes, ``run`` = the outline's length from each to the
    sling's middle. A leg that lies flat on a side of the part leaves it at the one corner in one round and at the other
    in the next, for ever: such a leg takes a half, a quarter … of the way, so it comes to rest between the two, where the
    leg runs along the side."""
    if not e.run:
        e.run, e.ease, e.turned = list(run), [1.0, 1.0], [0.0, 0.0]
    cur, out = e.curve, []
    for i, new in enumerate(run):
        d = new - e.run[i]
        if d * e.turned[i] < 0.0 and abs(d) > 0.5 * SETTLE:
            e.ease[i] *= 0.5
        e.turned[i] = d
        e.run[i] = new if e.ease[i] == 1.0 else e.run[i] + e.ease[i] * d
        s = (e.mark + (e.run[i] if i else -e.run[i])) % cur.length
        k = min(int(np.searchsorted(cur.s, s, side="right")) - 1, len(cur.P) - 1)
        a, b = cur.P[k], cur.P[(k + 1) % len(cur.P)]
        out.append(e.sec.to3(a + (b - a) * (s - cur.s[k]) / max(1e-12, cur.s[k + 1] - cur.s[k]))[0])
    return out


def place(e: End, top_rest) -> None:
    """The wrap for legs pulling towards ``top_rest`` (the top seen in the load's rest frame; two of them for a basket
    across two padeyes): the hang solver's legs (``e.points`` / ``e.lengths``)."""
    t = time.perf_counter()
    if e.across:
        _place_across(e, top_rest)
        e.timings["wrap"] = e.timings.get("wrap", 0.0) + time.perf_counter() - t
        return
    sec, cur, s = e.sec, e.curve, e.sling
    top_rest = np.asarray(top_rest, float)
    h2 = sec.to2(top_rest)[0]
    extra = (e.wraps - 1) * cur.length
    off = float((top_rest - sec.origin) @ sec.n)
    if e.hitch == "basket":
        # the legs from the top's place in the plane to the tangent points; the top's distance so that the basket
        # (round under + both legs + the extra turn) is as long as the sling
        c = cur.P.mean(axis=0)
        u = _unit(h2 - c)
        if np.linalg.norm(h2 - c) < 1e-9:
            u = np.array([0.0, 1.0])
        big = float(np.ptp(cur.P, axis=0).max())

        def length_at(D):
            w = basket(cur, c + u * (D + big))
            hk = sec.to3(c + u * (D + big))[0] + sec.n * off
            legs = sum(float(np.linalg.norm(hk - sec.to3(q)[0])) for q in w.legs)
            return w.contact_length + legs + extra, w
        if length_at(1e-4)[0] > s.length:
            raise WrapError(f"Sling {e.name} is too short to go round the part in a basket: it needs at least "
                            f"{ut.m(length_at(1e-4)[0], 2)}.")
        lo, hi = 1e-4, max(1.0, s.length)
        for _ in range(60):
            D = 0.5 * (lo + hi)
            if length_at(D)[0] > s.length:
                hi = D
            else:
                lo = D
        D = 0.5 * (lo + hi)
        _, e.wrap = length_at(D)
        hk3 = sec.to3(c + u * (D + big))[0] + sec.n * off
        e.points = [sec.to3(q)[0] for q in e.wrap.legs]
        e.lengths = [float(np.linalg.norm(hk3 - q)) for q in e.points]
        e.leg_names = [f"{e.name}1", f"{e.name}2"]
    else:
        at = e.choke_at if e.choke_at is not None else e.held
        e.wrap = choke(cur, h2, at, mu=s.mu, wraps=e.wraps)
        if e.held is None:
            e.held = e.wrap.psi
        loop = np.vstack([e.wrap.choke_point, cur.P[e.wrap.idx], e.wrap.choke_point])
        lw = _wrap_len(loop) + extra
        leg = s.length - lw
        if leg <= SHORT_MARGIN:
            raise WrapError(f"Sling {e.name} is too short to go round the part: it needs at least "
                            f"{ut.m(lw + SHORT_MARGIN, 2)}.")
        e.points = [sec.to3(e.wrap.choke_point)[0]]
        e.lengths = [leg]
        e.leg_names = [e.name]
    e.timings["wrap"] = e.timings.get("wrap", 0.0) + time.perf_counter() - t


@dataclass
class Result:
    hang: object                       # lifting_hang.Hang (None when a wrap could not be worked out)
    paths: list                        # WrapPath per end
    rounds: int
    seconds: float
    problems: list = field(default_factory=list)   # what keeps the wraps from being worked out (plain words)
    notes: list = field(default_factory=list)
    spreader: object = None            # task 0655a: the ``SpreaderHang`` when the slings hang from a spreader

    @property
    def blocked(self) -> bool:
        return bool(self.problems) or any(blocks(p.rating.checks) for p in self.paths if p.rating)

    def factors(self) -> dict:
        """{end node id: factor on the sling's straight WLL} – for ``lifting_set.rate(hitch=…)``."""
        return {p.end: p.rating.factor for p in self.paths if p.rating and p.end}


def solve(ends, mass: float, cog, hook, legs=(), max_rounds: int = MAX_ROUNDS, tol: float = SETTLE,
          bodies=()) -> Result:
    """Hang a load from its wrap ends (and any other legs: ``lifting_hang.Leg`` of lift points, body 0). ``hook``: the
    crane hook (world) for ends without their own ``top``. Rounds until the wraps' points move less than ``tol``.

    Task 0655a: ``bodies`` = more ``lifting_hang.Body``s (index 1 …: a spreader) hung by ``legs`` (from the hook to its
    top padeyes); an end with ``top_on = (b, point)`` hangs from that body's point – each round its top is where the
    last round's pose of body b put it, seen in the load's rest frame. An end's ``top_extra`` (a shackle between the
    padeye and the sling) lengthens its legs; the sling's drawn top is that much below the padeye, in line with the leg."""
    t0 = time.perf_counter()
    try:
        for e in ends:
            if e.sec is None:
                prepare(e)
    except WrapError as err:
        return Result(None, [], 0, time.perf_counter() - t0, [str(err)])
    hook = np.asarray(hook, float)
    bodies = list(bodies)
    both = [e for e in ends if e.across]
    for e in ends:                                      # the only sling of the load: its band's width holds it level
        e.edge_legs = e.across and len(ends) == 1 and not any(lg.bottom[0] == 0 for lg in legs)
    poses, rnd = [np.eye(4)] * (1 + len(bodies)), 0
    slid: dict = {}
    try:
        h, poses, owner, rnd = _settle(ends, mass, cog, hook, legs, bodies, poses, max_rounds, tol)
        if both:                                        # task 0655e: the slings slide until friction holds the rest
            h, poses, owner, rnd = _slide(both, (h, poses, owner, rnd), lambda at: _settle(
                ends, mass, cog, hook, legs, bodies, at, max_rounds, tol, True))
            slid = {id(e): 0.5 * abs(e.split) for e in both if e.split}
    except WrapError as err:
        return Result(None, [], rnd or getattr(err, "rounds", 0), time.perf_counter() - t0, [str(err)])
    pose = poses[0]
    paths = []
    R = pose[:3, :3]
    for e in ends:
        mine = [lg for lg, o in zip(h.legs, owner) if o is e]
        n_w = R @ e.sec.n
        lean = max(math.degrees(math.asin(min(1.0, abs(float(_unit(lg.top - lg.bottom) @ n_w))))) for lg in mine)
        carried = carried_by(e.hitch, mine, e.across)
        touched = _touched(e)
        rr = rate_wrap(e.sling, e.hitch, [lg.angle for lg in mine], e.wrap.choke_angle, touched, is_round(e.edges),
                       e.wraps, lean, e.pads, e.name, e.overhang, carried, slack=not any(lg.taut for lg in mine))
        if e.edge_legs:
            rr.checks.append((AMBER, f"{'Sling ' + e.name if e.name else 'The sling'} holds the load at one place along "
                                     f"the part: it stays level on the sling's width alone ({ut.mm(e.sling.lay_width, 0)}) – "
                                     "use two slings round the part, or tag lines and a trial lift."))
        paths.append(_path(e, pose, [_sling_top(lg, x) for lg, x in zip(mine, _extras(e))], touched, lean, rr))
    notes = list(h.notes)
    for e in both:
        if id(e) in slid:
            notes.append(f"Sling {e.name} slid {ut.mm(slid[id(e)], 0)} round the part"
                         + ("." if h.problems else " until friction held it."))
        f = [lg.force for lg, o in zip(h.legs, owner) if o is e]
        if min(f) > 0 and max(f) > 1.02 * min(f):
            notes.append(f"The two legs of sling {e.name} do not pull alike: {ut.kn(f[0] / 1000)} and "
                         f"{ut.kn(f[1] / 1000)} – friction round the part holds the difference.")
    for e in ends:
        if e.hitch == "choke" and e.wrap.slid > 0.5:
            notes.append(f"The choke of sling {e.name} slid {ut.deg(e.wrap.slid, 0)} round the part from where it was put.")
    return Result(h, paths, rnd, time.perf_counter() - t0, _sling_words(h.problems, ends), notes)


def _extras(e: End) -> list:
    """m between the sling and what it hangs on, per leg in the wrap's order."""
    if not e.across:
        return [e.top_extra] * max(1, len(e.leg_names))
    return [e.top2_extra, e.top_extra] if e.swapped else [e.top_extra, e.top2_extra]


def _hang_legs(e: End) -> list:
    """The end's legs for the hang solver: one per leg of the wrap – or (task 0655e, ``edge_legs``) two per leg, the
    two edges of the band, from the padeye to half the band's width either side of the wrap's plane."""
    out = []
    for i, (nm, q, L, x) in enumerate(zip(e.leg_names, e.points, e.lengths, _extras(e))):
        top = _leg_top(e, i)
        if not e.edge_legs:
            out.append(HG.Leg(nm, top, (0, q), L + x))
            continue
        half = 0.5 * _band_width(e.sling, e.wraps)
        for sgn in (-1.0, 1.0):
            out.append(HG.Leg(nm, top, (0, np.asarray(q, float) + sgn * half * e.sec.n), math.hypot(L + x, half)))
    return out


def _joined(h, owner) -> tuple:
    """The hang with the two edges of a band taken together again (task 0655e): one leg per leg of the wrap – its force
    the length of the edges' summed pull – and what the hang said about the edges left out."""
    legs, own, i = [], [], 0
    edges = set()
    while i < len(h.legs):
        lg, o = h.legs[i], owner[i]
        i += 1
        if o is None or not o.edge_legs:
            legs.append(lg)
            own.append(o)
            continue
        two = h.legs[i]
        i += 1
        edges.add(lg.name)
        F = sum(x.force * _unit(np.asarray(x.top, float) - np.asarray(x.bottom, float)) for x in (lg, two))
        bottom = 0.5 * (np.asarray(lg.bottom, float) + np.asarray(two.bottom, float))
        d = np.asarray(lg.top, float) - bottom
        legs.append(HG.LegResult(lg.name, lg.top, bottom, float(np.linalg.norm(d)), float(np.linalg.norm(F)),
                                 math.degrees(math.atan2(math.hypot(d[0], d[1]), d[2])), lg.taut or two.taut,
                                 max(lg.stretch, two.stretch), lg.at_hook))
        own.append(o)
    if edges:
        h.legs = legs
        slack = [lg.name for lg in legs if not lg.taut]
        h.notes = [n for n in h.notes if not n.startswith(("Leg ", "Legs "))]
        if slack:
            h.notes.insert(0, f"Leg {slack[0]} is slack: it carries nothing." if len(slack) == 1 else
                           "Legs " + ", ".join(slack) + " are slack: they carry nothing.")
        h.problems = list(dict.fromkeys(h.problems))
    return h, own


def _settle(ends, mass, cog, hook, legs, bodies, poses, max_rounds, tol, warm: bool = False) -> tuple:
    """The rounds of ``solve``: wraps placed, load hung, until the wraps' points stand still. (hang, poses, the end each
    of its legs belongs to, rounds). A basket across two padeyes goes on from the round before (``warm``: also the first
    round from ``poses``) – near the end of a round only a few steps instead of ~50."""
    prev, h, owner, rnd, still = None, None, [], 0, False
    on = any(e.across for e in ends)
    for e in ends:
        e.ease, e.turned = [min(1.0, 8.0 * x) for x in e.ease], [0.0] * len(e.turned)
    for rnd in range(1, (max(max_rounds, ACROSS_ROUNDS) if on else max_rounds) + 1):
        Pi = np.linalg.inv(poses[0])
        for e in ends:
            tops = [(Pi @ np.r_[t, 1.0])[:3] for t in _tops_world(e, hook, poses)]
            try:
                place(e, tops if e.across else tops[0])
            except WrapError as err:
                err.rounds = rnd
                raise
        pts = np.array([q for e in ends for q in e.points])
        hl, owner = list(legs), [None] * len(legs)
        for e in ends:
            mine = _hang_legs(e)
            hl += mine
            owner += [e] * len(mine)
        h = HG.solve([HG.Body(mass, tuple(cog))] + bodies, hl, hook, start=poses if on and (warm or rnd > 1) else None,
                     frozen=on, max_iter=ACROSS_ITER if on else 400)
        if on and h.rolled:                              # rolled over: nothing to place the sling on any more
            poses = [np.asarray(P, float) for P in h.poses]
            break
        poses = [np.asarray(P, float) for P in h.poses]
        if prev is not None and float(np.max(np.linalg.norm(pts - prev, axis=1))) < tol:
            still = True
            break
        prev = pts
    if on and not h.problems:
        if h.iterations >= ACROSS_ITER or not still:
            h.problems.append("The load does not come to rest in the basket across the two padeyes: use two slings, or "
                              "padeyes about as far apart as the part is wide.")
        elif max(_roll(poses[0], e) for e in ends if e.across) > ACROSS_TILT:      # held from below: on its way over
            h.problems.append(ACROSS_ROLLS)
    h, owner = _joined(h, owner)
    return h, poses, owner, rnd


ACROSS_ITER = 150              # steps of the hang per round with a basket across two padeyes (~5 when level, 131 the most
                               # seen for one that came to rest; a load on its way over takes any number)
ACROSS_ROUNDS = 24             # rounds with such a basket (2–4 when plain; a leg lying flat on a side takes ~10)
ACROSS_TILT = 30.0             # degrees (planning): a load turned further in such a basket counts as rolling over
SLIDE_STEP, SLIDE_MOST = 0.01, 0.04      # m: the first and the longest step of ``End.split`` while a sling slides
SLIDE_TRIES = 60               # how often the load is hung again while its slings slide (task 0655e)


def _roll(pose, e: End) -> float:
    """Degrees the load is turned in the sling ``e``: round the part's length – or, when the sling is all that holds
    it (``edge_legs``), any way. A slope along a part held by more slings is no rolling over."""
    up = np.asarray(pose, float)[:3, :3].T @ np.array([0.0, 0.0, 1.0])     # the world's up, seen in the load at rest
    if e.edge_legs:
        return math.degrees(math.acos(max(-1.0, min(1.0, float(up[2])))))
    n = np.asarray(e.sec.n, float)
    u = np.array([0.0, 0.0, 1.0]) - n * n[2]
    if float(np.linalg.norm(u)) < 0.2:                   # a part standing on its end
        return 0.0
    u = _unit(u)
    return abs(math.degrees(math.atan2(float(up @ np.cross(n, u)), float(up @ u))))


def _pull(e: End, h, owner) -> float:
    """ln(pull of the first leg / of the second) of a basket across two padeyes, a slack leg as 1 : 1000."""
    a, b = [max(lg.force, 1e-9) for lg, o in zip(h.legs, owner) if o is e]
    return max(-7.0, min(7.0, math.log(a / b)))


def _slide(both, got, again):
    """Baskets across two padeyes whose legs pull more unlike than friction round the part holds (e^(μα), 0602's capstan
    rule) slide round the part towards the harder pulling leg – that leg grows, the other shortens – until friction holds
    every one of them. In small steps from where they lie, all of them together (one that slides loads the others anew),
    so that each stops where it first holds. ``got`` / ``again(poses)``: the load settled as it is / from these poses
    with the ends' new ``split``. A load that rolls over on the way comes back with that problem."""
    last = {}
    for _ in range(SLIDE_TRIES):
        h, poses, owner, _rnd = got
        if h.problems:
            return got
        want = {}
        for e in both:
            hold = e.sling.mu * math.radians(e.wrap.wrap_angle + 360.0 * (e.wraps - 1))
            y, x = _pull(e, h, owner), e.split
            if abs(y) <= hold + 1e-6:
                continue
            sgn, step = (1.0 if y > 0 else -1.0), SLIDE_STEP
            if id(e) in last and abs(x - last[id(e)][0]) > 1e-9:
                k = (y - last[id(e)][1]) / (x - last[id(e)][0])
                step = (0.95 * hold - abs(y)) / k if k < -1e-6 else SLIDE_MOST
            last[id(e)] = (x, y)
            e.split = want[id(e)] = x + sgn * max(0.2 * SLIDE_STEP, min(SLIDE_MOST, step))
        if not want:
            return got
        out = next(e for e in both if id(e) in want)
        try:
            got = again(poses)
        except WrapError:                                # tilted so far that nothing goes round it any more
            break
        if any(e.split != want.get(id(e), e.split) for e in both):       # one leg is all used up
            break
    raise WrapError(f"Sling {out.name} slides out round the part: its two legs cannot share the load – move the spot, or "
                    "hang it from padeyes over the part.")


ACROSS_ROLLS = ("The load would roll over: a basket across two padeyes holds it from below, so its CoG has to lie right "
                "between the two legs, and legs far apart at the top hold it less well. Move the spot (Over the balance "
                "point), use padeyes about as far apart as the part is wide, or hold it with more slings.")


def _sling_words(problems, ends) -> list:
    """The hang's "Leg A is too short to reach its point …" said of a sling round a part as what it is (task 0655a,
    DESIGN 5.4): the sling cannot reach the hook – or its spreader's padeye."""
    out = []
    for p in problems:
        if p.startswith("The load would roll over") and any(e.across for e in ends):
            out.append(ACROSS_ROLLS)
            continue
        e = next((e for e in ends for nm in e.leg_names if p.startswith(f"Leg {nm} is too short to reach its point")), None)
        if e is None:
            out.append(p)
            continue
        short = p[p.find("(") + 1:p.find(")")] if "(" in p else ""
        where = "the spreader's padeye" if e.top_on is not None else "the hook"
        more = "" if e.top_on is not None else ", or hang it from a spreader"
        out.append(f"Sling {e.name} is too short to reach {where}{f' ({short})' if short else ''}: choose a longer "
                   f"sling{more}.")
    return out


def _tops_world(e: End, hook, poses) -> list:
    """Where the end's tops are now (world): a spreader's padeye moved by its body's last pose (two for a basket across
    two padeyes), a fixed top, the hook."""
    if e.top_on is not None:
        ons = [e.top_on, e.top2_on] if e.across else [e.top_on]
        return [(np.asarray(poses[b], float) @ np.r_[np.asarray(q, float), 1.0])[:3] for b, q in ons]
    return [hook if e.top is None else np.asarray(e.top, float)]


def _sling_top(lg, extra: float) -> np.ndarray:
    """Where the sling itself ends on a hang leg: the leg's top, or ``extra`` below it along the leg (a shackle's bow)."""
    top = np.asarray(lg.top, float)
    if extra <= 0:
        return top
    return top + _unit(np.asarray(lg.bottom, float) - top) * min(float(extra), 0.5 * float(np.linalg.norm(lg.bottom - top)))


def _leg_top(e: End, i: int = 0):
    """The hang's top of the wrap's leg ``i`` (a basket across two padeyes: each its own)."""
    if e.top_on is not None:
        on = e.top2_on if e.across and (i == 0) == bool(e.swapped) else e.top_on
        return (int(on[0]), np.asarray(on[1], float))
    return None if e.top is None else HG.fixed(e.top)


def _touched(e: End) -> list:
    """The section's corners the sling lies on (near the contact)."""
    pts = e.curve.P[e.wrap.idx]
    return [c for c in e.edges
            if float(np.min(np.linalg.norm(pts - c.at, axis=1))) < e.curve.r * 1.5 + 0.02]


# ---------------------------------------------------------------------------------------------------------------------
# 8. The result handed to the drawing (tasks/0602/WRAP-PATH.md)

@dataclass
class WrapPath:
    """One sling round a part, as 0603 draws it and 0604 places it (``tasks/0602/WRAP-PATH.md``)."""
    end: str
    name: str
    kind: str
    hitch: str
    wraps: int
    strands: int
    strand_width: float
    lay_width: float
    thickness: float
    diameter: float
    length: float
    wll: float
    colour: str
    points: np.ndarray
    normal: np.ndarray
    side: np.ndarray
    on_part: np.ndarray
    stretches: list
    tops: list
    choke: dict | None
    corners: list
    plane: dict
    pose: np.ndarray
    lean: float = 0.0
    rating: WrapRating | None = None
    notes: list = field(default_factory=list)
    stripes: int | None = None  # task 0657a: a web sling's own tracer stripes (a company's table); None = by its WLL

    def data(self) -> dict:
        """The plain (JSON) form."""
        def ls(a):
            return np.asarray(a, float).tolist()
        d = {k: getattr(self, k) for k in ("end", "name", "kind", "hitch", "wraps", "strands", "strand_width",
                                            "lay_width", "thickness", "diameter", "length", "wll", "colour", "lean")}
        d.update({"points": ls(self.points), "normal": ls(self.normal), "side": ls(self.side),
                  "on_part": [bool(x) for x in self.on_part], "stretches": [dict(x) for x in self.stretches],
                  "tops": [{**t, "point": ls(t["point"]), "point_rest": ls(t["point_rest"])} for t in self.tops],
                  "choke": None if self.choke is None else {**self.choke, "point": ls(self.choke["point"])},
                  "corners": [{**c, "at": ls(c["at"])} for c in self.corners],
                  "plane": {k: ls(v) for k, v in self.plane.items()}, "pose": ls(self.pose),
                  "rating": None if self.rating is None else self.rating.data(), "notes": list(self.notes)})
        for k in ("strand_width", "lay_width", "thickness", "diameter", "length", "wll", "lean"):
            d[k] = float(d[k])
        if self.stripes is not None:                    # task 0657a: only when the table gave its own (additive)
            d["stripes"] = int(self.stripes)
        return d

    @classmethod
    def from_data(cls, d: dict) -> "WrapPath":
        def ar(x):
            return np.asarray(x, float)
        r = d.get("rating")
        return cls(d["end"], d["name"], d["kind"], d["hitch"], int(d["wraps"]), int(d["strands"]),
                   float(d["strand_width"]), float(d["lay_width"]), float(d["thickness"]), float(d["diameter"]),
                   float(d["length"]), float(d["wll"]), d.get("colour", ""), ar(d["points"]), ar(d["normal"]),
                   ar(d["side"]), np.asarray(d["on_part"], bool), [dict(x) for x in d["stretches"]],
                   [{**t, "point": ar(t["point"]), "point_rest": ar(t["point_rest"])} for t in d["tops"]],
                   None if d.get("choke") is None else {**d["choke"], "point": ar(d["choke"]["point"])},
                   [{**c, "at": ar(c["at"])} for c in d.get("corners", [])],
                   {k: ar(v) for k, v in d["plane"].items()}, ar(d["pose"]), float(d.get("lean", 0.0)),
                   None if r is None else WrapRating(r["wll"], r["factor"], r["words"],
                                                     [tuple(c) for c in r["checks"]]), list(d.get("notes", [])),
                   d.get("stripes") if isinstance(d.get("stripes"), int) else None)

    @property
    def across(self) -> bool:
        """A basket whose two ends hang from two padeyes (task 0655e)."""
        return len(self.tops) == 2 and all("end" in t for t in self.tops)

    def world(self) -> np.ndarray:
        """The middle line in the hanging world."""
        return self.points @ self.pose[:3, :3].T + self.pose[:3, 3]


def _helix(e: End, n: int, angle_total: float, angles) -> np.ndarray:
    """Offsets along the plane's normal for a double wrap's points: one lay width (× DOUBLE_GAP) per full turn,
    centred on the spot."""
    if e.wraps < 2:
        return np.zeros(n)
    pitch = DOUBLE_GAP * e.sling.lay_width
    a = np.asarray(angles, float)
    return pitch * (a / 360.0) - pitch * angle_total / 720.0


def _contact(e: End):
    """The contact as (2D points, 2D outward normals) in the order the sling runs, with the extra turn of a double
    wrap: the whole round first (from the first contact point back to it), then the contact itself."""
    cur, w = e.curve, e.wrap
    idx = list(w.idx)
    if e.wraps >= 2:
        n = len(cur.P)
        step = 1 if (idx[1] - idx[0]) % n == 1 or len(idx) < 2 else -1
        loop = [(idx[0] + step * k) % n for k in range(n)]
        idx = loop + idx
    return cur.P[idx], cur.N[idx]


def _path(e: End, pose, tops_world, touched, lean, rating) -> WrapPath:
    sec, s = e.sec, e.sling
    pose = np.asarray(pose, float)
    Pi = np.linalg.inv(pose)
    P2, N2 = _contact(e)
    body = sec.to3(P2)
    nrm = sec.vec3(N2)
    ang = np.r_[0.0, np.cumsum(np.abs(np.diff(np.unwrap(np.arctan2(N2[:, 1], N2[:, 0])))))]
    ang = np.degrees(ang)
    body = body + _helix(e, len(body), float(ang[-1]), ang)[:, None] * sec.n
    tops_rest = [(Pi @ np.r_[np.asarray(t, float), 1.0])[:3] for t in tops_world]
    role, target = ROLES[s.kind], e.top_target
    where = [(e.top_target, e.top_node), (e.top_target, e.top_node)]
    if e.across:
        where[0 if e.swapped else 1] = (e.top2_target or e.top_target, e.top2_node)
    if e.hitch == "basket":
        pts = np.vstack([tops_rest[0], body, tops_rest[-1]])
        on = np.r_[False, np.ones(len(body), bool), False]
        nor = np.vstack([nrm[:1], nrm, nrm[-1:]])
        m = len(pts) - 1
        stretches = [{"what": "leg", "first": 0, "last": 1}, {"what": "on_part", "first": 1, "last": m - 1},
                     {"what": "leg", "first": m - 1, "last": m}]
        tops = [{"role": role, "target": where[0][0], "node": where[0][1], "point": np.asarray(tops_world[0], float),
                 "point_rest": tops_rest[0], "index": 0},
                {"role": role, "target": where[1][0], "node": where[1][1], "point": np.asarray(tops_world[-1], float),
                 "point_rest": tops_rest[-1], "index": m}]
        if e.across:                                     # task 0655e: only then, so older results read the same
            for i, t in enumerate(tops):
                t["end"] = i if not e.swapped else 1 - i    # which end of the sling (the link's ``in``)
        ch = None
    else:
        C = sec.to3(e.wrap.choke_point)[0]
        off = _helix(e, len(body), float(ang[-1]), [0.0, float(ang[-1])])
        C0, C1 = C + off[0] * sec.n, C + off[1] * sec.n
        pts = np.vstack([C0, body, C1, tops_rest[0]])
        on = np.r_[False, np.ones(len(body), bool), False, False]
        nor = np.vstack([nrm[:1], nrm, nrm[-1:], nrm[-1:]])
        m = len(pts) - 1
        stretches = [{"what": "free", "first": 0, "last": 1}, {"what": "on_part", "first": 1, "last": m - 2},
                     {"what": "free", "first": m - 2, "last": m - 1}, {"what": "leg", "first": m - 1, "last": m}]
        tops = [{"role": role, "target": target, "node": e.top_node, "point": np.asarray(tops_world[0], float),
                 "point_rest": tops_rest[0], "index": m}]
        ch = {"point": C, "index_eye": 0, "index_through": m - 1, "passes": PASSES[s.kind],
              "angle": float(e.wrap.choke_angle), "natural": bool(e.choke_at is None),
              "slid": float(e.wrap.slid), "lean": float(lean)}
    side, nor = _frames(pts, nor, on, sec.n)
    corners_ = []
    for c in touched:
        sharp = (math.degrees(c.turn) > SHARP_TURN and math.degrees(c.turn) <= ROUND_TURN
                 and c.radius < (s.thickness if s.kind != "chain" else 2.0 * s.diameter))
        corners_.append({"at": sec.to3(c.at)[0], "radius": float(c.radius), "turn": float(math.degrees(c.turn)),
                         "sharp": bool(sharp), "padded": bool(sharp and e.pads)})
    plane = {"origin": sec.origin, "axis": sec.n, "e1": sec.e1, "e2": sec.e2}
    return WrapPath(e.node, e.name, s.kind, e.hitch, e.wraps, s.strands, s.strand_width, s.lay_width, s.thickness,
                    s.diameter, s.length, s.wll, s.colour, pts, nor, side, on, stretches, tops, ch, corners_, plane,
                    pose, float(lean), rating, [], s.stripes)


def _frames(pts, nor, on, axis):
    """Per point: ``side`` (across the band) and ``normal`` (the band's face). On the part the normal is the part's
    outward normal and the side the plane's normal; off it both are kept square to the line, the normal turned to
    agree with its neighbour on the part."""
    pts = np.asarray(pts, float)
    t = np.gradient(pts, axis=0)
    t = t / np.maximum(np.linalg.norm(t, axis=1), 1e-15)[:, None]
    axis = _unit(axis)
    side = axis[None, :] - t * (t @ axis)[:, None]
    bad = np.linalg.norm(side, axis=1) < 1e-9
    side[bad] = np.cross(t[bad], nor[bad]) if bad.any() else side[bad]
    side = side / np.maximum(np.linalg.norm(side, axis=1), 1e-15)[:, None]
    out = np.array(nor, float)
    for i in range(len(pts)):
        if on[i]:
            out[i] = _unit(nor[i])
            side[i] = axis
            continue
        f = _unit(np.cross(side[i], t[i]))
        if float(f @ nor[i]) < 0:
            f = -f
        out[i] = f
    return side, out


# ---------------------------------------------------------------------------------------------------------------------
# 9. The set's ends round a part

def wrap_ends(graph, groups=None) -> list:
    """(end node, the sling node above it, the node the sling hangs on) for every ``round_part`` end of a set."""
    g = LS.flatten(graph, groups)
    out = []
    for n in g.nodes:
        if n.get("kind") != LS.ROUND_PART:
            continue
        leg = g.parent(n["id"])
        top = g.parent(leg) if leg else None
        out.append((n, g.node(leg) if leg else None, g.node(top) if top else None))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# 10. Over the balance point (task 0604a, the owner's pick 3 of study 0504)

LEVEL = 0.05                   # degrees: the search stops when the part's axis is this close to level
LEVEL_SAID = 0.1               # degrees: more than this left after the search is said in words
BALANCE_STEP = 0.02            # m: the search's first step along the part


def _fresh(e: End, spot=None) -> End:
    """A copy of an end with nothing worked out yet (a choke's ``held`` place too), at ``spot`` when given."""
    import dataclasses
    return dataclasses.replace(e, spot=np.asarray(e.spot if spot is None else spot, float), held=None, sec=None,
                               curve=None, wrap=None, points=[], lengths=[], leg_names=[], edges=[], overhang=0.0,
                               timings={}, swapped=None, mark=None, split=0.0, run=[], ease=[], turned=[])


def pitch_of(pose, axis) -> float:
    """The part's axis (rest frame) against the level once hung (degrees, + = the axis's end up). Its roll about the
    axis is no tilt a sling moved along the part can fix."""
    R = np.asarray(pose, float)[:3, :3]
    return math.degrees(math.asin(max(-1.0, min(1.0, float((R @ _unit(axis))[2])))))


def balance(ends, mass: float, cog, hook, index: int = -1, tries: int = 14, **hang) -> tuple:
    """Over the balance point: how far the end ``ends[index]`` must move along its part (along its plane's normal, m)
    for the load to hang level, and the pitch left (degrees). One end: under the CoG first, then the same search;
    two or more: a secant search on the pitch – a few solves. Raises ``WrapError`` in words when moving that end
    cannot level the load (it would leave the part, or the pitch does not follow it)."""
    ends = list(ends)
    if not ends:
        raise WrapError("No sling round a part to move.")
    index = index % len(ends)
    e0 = _fresh(ends[index])
    prepare(e0)
    a = np.asarray(e0.sec.n, float)                      # the plane's normal = the part's direction at the spot
    spot0 = np.asarray(e0.spot, float)
    cog = np.asarray(cog, float)
    who = e0.name or "the sling"

    def pitch(s):
        es = [_fresh(e) for e in ends]
        es[index] = _fresh(ends[index], spot0 + a * s)
        try:
            res = solve(es, mass, cog, hook, **hang)      # task 0655a: legs= / bodies= of a spreader
        except WrapError as err:
            raise WrapError(f"Sling {who} would leave the part {'+' if s >= 0 else ''}{ut.m(s, 2)} along it: it cannot level the load by "
                            f"itself – move another sling. ({err})") from err
        if res.problems or res.hang is None:
            why = res.problems[0] if res.problems else "the load could not be hung"
            raise WrapError(f"Sling {who} cannot level the load {'+' if s >= 0 else ''}{ut.m(s, 2)} along the part: {why}")
        return pitch_of(res.hang.poses[0], a)

    alone = len(ends) == 1 and not any(lg.bottom[0] == 0 for lg in hang.get("legs", ()))    # (0656a: no lift point beside it)
    s0 = float((cog - spot0) @ a) if alone else 0.0
    f0 = pitch(s0)
    if abs(f0) < LEVEL:
        return s0, abs(f0)
    s1 = s0 + BALANCE_STEP
    f1 = pitch(s1)
    for _ in range(tries):
        if abs(f1) < LEVEL:
            break
        if abs(f1 - f0) < 1e-9:
            raise WrapError(f"Sling {who}: moving it along the part does not change how the load hangs (it carries "
                            "little or nothing) – move another sling.")
        s0, s1, f0 = s1, s1 - f1 * (s1 - s0) / (f1 - f0), f1
        f1 = pitch(s1)
    if abs(f1) > LEVEL_SAID:
        raise WrapError(f"Sling {who} cannot level the load by moving along the part: it still hangs {ut.deg(abs(f1), 1)} "
                        "off level – move another sling, or check the load's centre of gravity.")
    return s1, abs(f1)


# ---------------------------------------------------------------------------------------------------------------------
# 11. From a spreader's padeyes (task 0655a, W4; prep 0655; the owner's answer 2 of 11 Dec and Q2 of 14 Dec: amber)

SPREADER_PLUMB = 5.0           # degrees (planning, no source read): a choke leaning more than this off the plumb from
                               # its spreader padeye pulls the padeye sideways – amber (the owner's pick, 14 Dec)


def spreader_rest(spots, bottoms, sp_cog, z_bottom: float) -> np.ndarray:
    """The spreader at rest over the load (4 x 4, its own frame -> world): level, turned so that the bottom padeyes the
    slings hang from (``bottoms``, own frame, one per end in the ends' order) lie best over the ends' spots (``spots``,
    world at rest: a 2-D fit of the turn), the mean of those padeyes over the mean of the spots, their height
    ``z_bottom``. One end: not turned, that padeye over its spot."""
    S = np.asarray(spots, float)[:, :2]
    B = np.asarray(bottoms, float)
    Bxy = B[:, :2]
    yaw = 0.0
    if len(S) >= 2:
        s0, b0 = S - S.mean(axis=0), Bxy - Bxy.mean(axis=0)
        yaw = math.atan2(float(np.sum(b0[:, 0] * s0[:, 1] - b0[:, 1] * s0[:, 0])), float(np.sum(b0 * s0)))
    c, sn = math.cos(yaw), math.sin(yaw)
    R = np.array([[c, -sn, 0.0], [sn, c, 0.0], [0.0, 0.0, 1.0]])
    M = np.eye(4)
    M[:3, :3] = R
    mid = R @ B.mean(axis=0)
    M[:3, 3] = [S[:, 0].mean() - mid[0], S[:, 1].mean() - mid[1], z_bottom - float(B[:, 2].mean())]
    return M


@dataclass
class SpreaderHang:
    """What ``from_spreader`` hands back besides the wrap ``Result``: the spreader's rest matrix, its hung pose, the top
    legs' names and the per-end padeye checks."""
    rest: np.ndarray
    pose: np.ndarray
    top_legs: list
    checks: dict                      # end node id -> [(status, text)]


def _rest_targets(ends, ports, ports2, sp_bottom, more=()) -> tuple:
    """(spots, bottoms) for ``spreader_rest``: an end's spot under its padeye; a basket across two padeyes (task 0655e)
    asks for one padeye on either side of the part – of the ways round, the one that fits best, then turns least.
    ``more`` (task 0656a): (rest spot, padeye) of the set's lift points that hang from the spreader too."""
    S = [np.asarray(q, float) for q, _k in more]
    B = [np.asarray(sp_bottom[k], float) for _q, k in more]
    pairs = []
    for e, k, k2 in zip(ends, ports, ports2):
        b = np.asarray(sp_bottom[k], float)
        if k2 is None:
            S.append(np.asarray(e.spot, float))
            B.append(b)
            continue
        if e.sec is None:
            prepare(e)
        b2 = np.asarray(sp_bottom[k2], float)
        u = np.array([e.sec.e1[0], e.sec.e1[1], 0.0])
        if np.linalg.norm(u) < 0.2:
            raise WrapError(f"Sling {e.name}: its plane lies flat – turn it so its two legs go up to the padeyes.")
        half = 0.5 * float(np.linalg.norm((b2 - b)[:2])) * _unit(u)
        pairs.append((len(S), np.asarray(e.spot, float), half))
        S += [None, None]
        B += [b, b2]
    if not pairs:
        return S, B
    best = None
    for bits in range(2 ** min(len(pairs), 8)):
        T = list(S)
        for j, (i, spot, half) in enumerate(pairs):
            h = -half if bits >> j & 1 else half
            T[i], T[i + 1] = spot - h, spot + h
        M = spreader_rest(T, B, None, 0.0)
        off = sum(float(np.linalg.norm((M[:3, :3] @ b + M[:3, 3] - t)[:2])) for t, b in zip(T, B))
        key = (round(off, 4), round(abs(math.atan2(M[1, 0], M[0, 0])), 6), bits)
        if best is None or key < best[0]:
            best = (key, T)
    return best[1], B


def spreader_hang(ends, ports, sp_mass: float, sp_cog, sp_top, sp_bottom, top_lengths, top_names=None,
                  gap: float | None = None, extras=None, between=None, ports2=None, extras2=None,
                  between2=None, more=()) -> tuple:
    """The spreader as body 1 of the wrap hang: put at rest (``spreader_rest`` – its bottom ``gap``, default half the
    shortest sling, over the highest point of the parts the slings go round), each end ``ends[i]`` given its padeye
    ``ports[i]`` as ``top_on`` (and ``extras[i]`` m between: a shackle's inside length; ``between[i]`` the kinds there
    – "shackle" names the sling's top), the top legs from the hook. ``ports2`` / ``extras2`` / ``between2`` (task
    0655e): the same for the second padeye of a basket across two (None for the other ends). ``more`` (task 0656a): the
    set's lift points hung from it too, (rest spot, padeye). Returns (rest 4 x 4, {"legs", "bodies"} for
    ``solve`` / ``balance``, the top legs' names). Changes the ends."""
    ends = list(ends)
    if len(ports) != len(ends):
        raise WrapError("Every sling round a part under a spreader needs its padeye.")
    ports2 = [None] * len(ends) if ports2 is None else list(ports2)
    for k in list(ports) + [k for k in ports2 if k is not None]:
        if not 0 <= int(k) < len(sp_bottom):
            raise WrapError(f"The spreader has no bottom padeye {int(k) + 1}.")
    if not len(sp_top):
        raise WrapError("The spreader has no top padeye to hang it from the hook.")
    extras = [0.0] * len(ends) if extras is None else [float(x or 0.0) for x in extras]
    between = [[] for _ in ends] if between is None else [list(b or []) for b in between]
    extras2 = [float(x or 0.0) for x in (extras2 or [0.0] * len(ends))]
    between2 = [list(b or []) for b in (between2 or [[] for _ in ends])]
    spots, Bown = _rest_targets(ends, ports, ports2, sp_bottom, more)
    if gap is None:
        gap = 0.5 * min(e.sling.length for e in ends)
    zb = max([float(np.max(e.V[:, 2])) for e in ends] + [float(q[2]) for q, _k in more]) + gap + max(extras + extras2)
    M = spreader_rest(spots, Bown, sp_cog, zb)
    w = lambda q: (M @ np.r_[np.asarray(q, float), 1.0])[:3]          # noqa: E731
    for e, k, x, bt in zip(ends, ports, extras, between):
        e.top_on = (1, w(sp_bottom[k]))
        e.top_extra = x
        e.top_target = "shackle" if "shackle" in bt else "spreader"
    for e, k, x, bt in zip(ends, ports2, extras2, between2):
        e.top2_on = None if k is None else (1, w(sp_bottom[k]))
        e.top2_extra = 0.0 if k is None else x
        e.top2_target = "" if k is None else "shackle" if "shackle" in bt else "spreader"
    tl = list(top_lengths) if np.ndim(top_lengths) else [float(top_lengths)] * len(sp_top)
    names = list(top_names) if top_names else [f"top {i + 1}" for i in range(len(sp_top))]
    legs = [HG.Leg(names[i], None, (1, w(sp_top[i])), float(tl[i])) for i in range(len(sp_top))]
    return M, {"legs": legs, "bodies": [HG.Body(float(sp_mass), tuple(w(sp_cog)), "spreader")]}, names


def plumb_checks(res: Result, ends) -> dict:
    """{end node id: [(AMBER, words)]} – a choke hanging more than ``SPREADER_PLUMB`` off the plumb from its spreader
    padeye (a basket's two legs from one padeye always lean: not checked). Task 0655e: a basket across two padeyes,
    whose legs pull each padeye sideways when they stand off the plumb."""
    out = {}
    if res.hang is None:
        return out
    for e in ends:
        if e.top_on is None or (e.hitch != "choke" and not e.across):
            continue
        worst = max((lg.angle for lg in res.hang.legs if lg.name in e.leg_names), default=0.0)
        if e.across:
            if worst > SPREADER_PLUMB:
                out[e.node] = [(AMBER, f"The legs of sling {e.name} stand {ut.deg(worst, 0)} off the plumb: they pull the two "
                                       "padeyes sideways – use padeyes about as far apart as the part is wide, or a "
                                       "longer sling, and check what the spreader takes sideways.")]
            continue
        if worst > SPREADER_PLUMB:
            out[e.node] = [(AMBER, f"Sling {e.name} hangs {ut.deg(worst, 0)} off the plumb from the spreader's padeye: "
                                   "it pulls the padeye sideways – move the spot under the padeye, or use the padeye over "
                                   "it.")]
    return out


def from_spreader(ends, ports, mass: float, cog, hook, sp_mass: float, sp_cog, sp_top, sp_bottom, top_lengths,
                  top_names=None, gap: float | None = None, extras=None, between=None, ports2=None, extras2=None,
                  between2=None, **kw):
    """Slings round a part hung from a spreader's bottom padeyes: the spreader is body 1 of the hang (its top legs from
    the crane hook, ``top_lengths``), each end ``ends[i]`` hangs from bottom padeye ``ports[i]`` (spreader frame:
    ``sp_bottom``, ``sp_top``, ``sp_cog``; ``spreader_hang``; ``ports2``: a basket's second padeye). Returns (``Result``, ``SpreaderHang``); the result's
    ``spreader`` is the same ``SpreaderHang`` and each path's checks carry its end's plumb check."""
    ends = list(ends)
    M, hang, names = spreader_hang(ends, ports, sp_mass, sp_cog, sp_top, sp_bottom, top_lengths, top_names, gap,
                                   extras, between, ports2, extras2, between2)
    res = solve(ends, mass, cog, hook, **hang, **kw)
    pose = np.asarray(res.hang.poses[1], float) if res.hang is not None else np.eye(4)
    checks = plumb_checks(res, ends)
    for p in res.paths:
        if p.rating is not None and p.end in checks:
            p.rating.checks.extend(checks[p.end])
    sh = SpreaderHang(M, pose, names, checks)
    res.spreader = sh
    return res, sh


def spreader_plan(graph, lookup=None, groups=None) -> dict | None:
    """The spreader the set's round-part ends hang from (task 0655a), read from the set: None when no end has a spreader
    above it; else {"node", "mass" (kg), "wll" (kg), "cog", "height", "top", "bottom" (its own frame, m), "top_lengths"
    (m, one per top padeye), "top_nodes" (the legs it hangs by when they are in the set), "ports" {end id: bottom
    padeye}, "between" {end id: [kinds between the padeye and the sling]}, "extra" {end id: m – the shackles' inside
    lengths there}} and, for a basket across two padeyes only (task 0655e), "ports2" / "between2" / "extra2" the same for
    its second end, "top2" {end id: the node that end hangs on}. Raises
    ``WrapError`` in words for what W4 does not hang (two spreaders, some ends under it and some not). Task 0656a: the
    set's lift points count in both rules – every end hangs from the one spreader, or none does."""
    g = LS.flatten(graph, groups)
    ends = [n["id"] for n in g.nodes if n.get("kind") == LS.ROUND_PART]
    ups = {e: LS.path_up(g, e) for e in ends}
    points = [LS.path_up(g, n["id"]) for n in g.nodes if n.get("kind") == "lift_point"] if ends else []
    sps = {x for up in [*ups.values(), *points] for x in up if g.kind(x) == "spreader"}
    if not sps:
        return None
    if len(sps) > 1:
        raise WrapError("Slings round a part from two spreaders in one set are not worked out – use one spreader.")
    sid = next(iter(sps))
    if any(sid not in up for up in ups.values()):
        raise WrapError("Hang every sling round a part from the spreader, or none of them." if not points else
                        "Hang every sling of the set from the spreader, or none of them.")
    if any(sid not in up for up in points):
        raise WrapError("Hang every sling of the set from the spreader, or none of them.")
    sp = g.node(sid)
    nd = dict(sp)
    if sp.get("ref"):
        d = (lookup or LS.default_lookup)(sp["ref"]) or {}
        nd = {**dict(d.get("rigging") or {}), **{k: v for k, v in sp.items() if k != "ref"}}
    num = LS.numbers(sp, lookup)
    bottom = [list(map(float, b[:3])) for b in LS.spreader_bottom(sp, lookup)]
    top = [list(map(float, t[:3])) for t in (LS.spreader_top(sp, lookup) or [[0.0, 0.0, float(nd.get("height", 0.3)) / 2]])]
    uppers = [k["from"] for k in LS.ins_in_order(g, sid) if g.kind(k["from"]) in LS.LEGS]
    if len(uppers) > 1:                                   # a frame hung by two legs (task 0545): those are the top legs
        ins = {k["from"]: k.get("in") for k in g.ins(sid)}
        top = [top[ins[u]] if isinstance(ins[u], int) and ins[u] < len(top) else top[i] for i, u in enumerate(uppers)]
        tl = [float(LS.numbers(g.node(u), lookup).length) for u in uppers]
    else:
        tl = [float(nd.get("top_length") or 2.0)] * len(top)
    ports, between, extra = {}, {}, {}
    ports2, between2, extra2, top2 = {}, {}, {}, {}

    def inside(ids):
        return sum(_inside_length(g.node(x), lookup) for x in ids if g.kind(x) == "shackle")
    for e, up in ups.items():
        if LS.across(g, e):                               # task 0655e: both ends of the sling, by the links' ``in``
            leg = g.parent(e)
            (_s, a, ba), (_s2, b, bb) = LS.sling_ways(g, leg)[:2]
            for p in (a, b):
                if not 0 <= p < len(bottom):
                    raise WrapError(f"The spreader has no bottom padeye {p + 1} for sling {g.title(e)}.")
            ports[e], ports2[e] = a, b
            between[e], between2[e] = [g.kind(x) for x in ba], [g.kind(x) for x in bb]
            extra[e], extra2[e] = inside(ba), inside(bb)
            top2[e] = bb[0] if bb else sid
            continue
        k = up.index(sid)
        child = up[k - 1]
        link = next(ln for ln in g.links if ln["from"] == sid and ln["to"] == child)
        port = int(link.get("port", 0) or 0)
        if not 0 <= port < len(bottom):
            raise WrapError(f"The spreader has no bottom padeye {port + 1} for sling {g.title(e)}.")
        ports[e] = port
        between[e] = [g.kind(x) for x in up[2:k]]         # up[0] = the end, up[1] = its sling
        extra[e] = inside(up[2:k])
    return {"node": sid, "mass": float(num.mass or 0.0), "wll": float(num.wll or 0.0),
            "cog": list(map(float, (nd.get("cog") or [0, 0, 0])[:3])), "height": float(nd.get("height") or 0.3),
            "top": top, "bottom": bottom, "top_lengths": tl, "top_nodes": uppers, "ports": ports, "between": between,
            "extra": extra, "ports2": ports2, "between2": between2, "extra2": extra2, "top2": top2}


def _inside_length(node: dict, lookup=None) -> float:
    """A shackle's inside length (m): its own number (mm), its library item's, else the 0232 rule from its WLL."""
    d = dict(node or {})
    if d.get("ref"):
        try:
            item = (lookup or LS.default_lookup)(d["ref"]) or {}
        except Exception:  # noqa: BLE001 – a library not found: the rule below
            item = {}
        d = {**dict(item.get("rigging") or {}), **{k: v for k, v in d.items() if k != "ref"}}
    mm = d.get("inside_length")
    if not isinstance(mm, (int, float)) or isinstance(mm, bool) or mm <= 0:
        from . import lifting_gear as LG
        wll = float(LS.numbers(node, lookup).wll or 0.0) / 1000.0
        mm = LG.shackle_numbers(max(wll, 0.33), str(d.get("style") or "bow"))["inside_length"]
    return float(mm) / 1000.0
