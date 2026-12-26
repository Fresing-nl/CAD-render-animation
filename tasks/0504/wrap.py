"""Task 0504 (study) – a sling round a part: the section, the wrap, choke / basket / double wrap, ratings and checks.

Plain Python + NumPy, no Blender (the build would put this in ``core/lifting_wrap.py``). Units: m, kg, N, degrees at
the interface. Nothing here is stored: a wrap is worked out again from the choices (spot, hitch, sling, turn).

The steps, as the app would run them after a click on a part of the load:

1. ``axis_at`` – the part's long axis at the clicked spot: the triangles near the click; their normals all lie square
   to a round face's axis (the smallest eigenvector of Σ n nᵀ); a flat-sided part (a beam) falls back to its box's
   long side.
2. ``section`` – a slice of THAT part's mesh (never the whole model) by the plane through the spot, square to the axis
   (turned by the user's angle). The loops are chained, the loop round the spot is kept (with any loop inside it: a
   pipe's bore), its convex hull is what the sling lies on.
3. ``corners`` – the hull's corners and their radii (a run of small turns = a round, its radius = arc / turn; a single
   big turn = an edge as sharp as the mesh's own chord tolerance allows). The app reads the CAD's round faces first
   (``fr_axes``: radius known) and only falls back to this.
4. ``Curve`` – the hull grown by half the sling's thickness (the sling's middle line): edges pushed out, corners
   rounded by the sling's own thickness.
5. ``basket`` / ``choke`` – the path in the section plane. A basket runs from the hook's direction down one side,
   round under the part and up the other; a choke is a teardrop from its choke point. The choke point is where the
   balance of three pulls holds (the leg, the strand through the eye, the eye's own end – the last reduced by friction
   round the part, the capstan rule): with no friction the three are 120° apart – the "natural" choke angle; a choke
   placed off to the side of the pull holds where friction lets it and its angle closes, or it slides round.
6. ``to_world`` – the 2D path back into 3D; a double wrap is one more turn beside the first (a helix along the axis).
7. ``rate_wrap`` – the WLL of one sling in that hitch: mode factor × choke-angle factor (ASME B30.9 table) × edge factor
   (chain: EN 818-6 / makers' 1.0 / 0.7 / 0.5), and the plain-word checks.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

# ---------------------------------------------------------------------------------------------------------------------
# numbers (sources in the task report)

MODE = {"choke": 0.8, "basket": 2.0}            # EN 1492-1/-2, EN 13414-1, EN 818-4 (chain: choke only)
# basket legs not parallel: the 2-leg factors of the uniform load method (1.4 up to 45°, 1.0 up to 60°)
BASKET_PARALLEL = 5.0                           # degrees: up to this both legs count as parallel (factor 2.0)
# ASME B30.9 choke-angle table (angle of choke in degrees: share of the choker rating), as makers print it
CHOKE_TABLE = ((120.0, 1.0), (90.0, 0.87), (60.0, 0.74), (30.0, 0.62), (0.0, 0.49))
# chain over an edge (EN 818-6 / makers): R > 2d -> 1.0, R > d -> 0.7, R <= d -> 0.5
CHAIN_EDGE = ((2.0, 1.0), (1.0, 0.7), (0.0, 0.5))
MU = {"round_sling": 0.25, "web_sling": 0.25, "chain": 0.15}   # friction on painted / bare steel (planning numbers)
LEAN_BASKET = 5.0                               # degrees: a basket whose legs lean more along the part may slide
LEAN_CHOKE = 20.0
SMALL_TURN = math.radians(30.0)                 # a hull vertex turning less: part of a round
CHORD_TOL = 0.0002                              # m: the importer's facet tolerance (a sharp edge is at most this round)


def cross2(a, b):
    """The z of the cross product of 2D vectors (rows)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


# ---------------------------------------------------------------------------------------------------------------------
# 1. the axis at the spot

def _seg_dist(a, b, p):
    ab = b - a
    t = np.clip(((p - a) * ab).sum(axis=1) / np.maximum(1e-30, (ab * ab).sum(axis=1)), 0.0, 1.0)
    return np.linalg.norm(a + ab * t[:, None] - p, axis=1)


def tri_distance(A, B, C, p):
    """Distance from p to each triangle (n,): the plane where p's foot lies inside, else the nearest edge."""
    n = np.cross(B - A, C - A)
    nn = np.linalg.norm(n, axis=1)
    nu = n / np.maximum(1e-30, nn)[:, None]
    h = ((p - A) * nu).sum(axis=1)
    f = p - h[:, None] * nu
    c0 = (np.cross(B - A, f - A) * nu).sum(axis=1)
    c1 = (np.cross(C - B, f - B) * nu).sum(axis=1)
    c2 = (np.cross(A - C, f - C) * nu).sum(axis=1)
    inside_ = (c0 >= 0) & (c1 >= 0) & (c2 >= 0)
    e = np.minimum(np.minimum(_seg_dist(A, B, p), _seg_dist(B, C, p)), _seg_dist(C, A, p))
    return np.where(inside_ & (nn > 1e-30), np.abs(h), e)


def axis_at(V, T, hit, reach: float | None = None):
    """(axis unit vector, how: 'round face' | 'box'). ``V`` (n, 3), ``T`` (m, 3) of the part (world), ``hit`` the
    clicked point. Round: the normals near the click all lie square to one direction."""
    V, T, hit = np.asarray(V, float), np.asarray(T), np.asarray(hit, float)
    A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    N = np.cross(B - A, C - A)
    area = np.linalg.norm(N, axis=1)
    ok = area > 1e-14
    cen = (A + B + C) / 3.0
    dist = tri_distance(A, B, C, hit)                  # long thin faces: never by their centres
    # the faces right round the click: the smallest reach that holds a few triangles (a bend, a flange or a
    # neighbouring face further off would spoil a round face's axis)
    for r in ((reach,) if reach else (0.03, 0.06, 0.1, 0.15, 0.25, 0.4, 0.6)):
        near = ok & (dist < r)
        if near.sum() < 4:
            continue
        n = N[near] / area[near, None]
        w = area[near]
        M = (n * w[:, None]).T @ n / w.sum()
        ev, evec = np.linalg.eigh(M)
        # faces round one line: one eigenvalue ~0 (the line), the other two share the rest (a round face, or a
        # beam's top and sides)
        if ev[0] < 0.03 and ev[1] > 0.1:
            a = evec[:, 0]
            return a / np.linalg.norm(a), f"faces within {r * 1000:.0f} mm"
    # a beam / box: the longest side of the part's own box (principal axes of its points)
    P = V - V.mean(axis=0)
    _, evec = np.linalg.eigh(P.T @ P)
    a = evec[:, -1]
    return a / np.linalg.norm(a), "box"


def plane_frame(axis, turn_deg: float = 0.0, up=(0.0, 0.0, 1.0)):
    """The section plane's frame: e1 (across, level), e2 (up in the plane), n (its normal). ``turn_deg`` turns the plane
    about the across direction (the user's drag / typed angle)."""
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    up = np.asarray(up, float)
    e1 = np.cross(up, a)
    if np.linalg.norm(e1) < 1e-6:                      # a standing part: across = world x
        e1 = np.array([1.0, 0.0, 0.0])
    e1 /= np.linalg.norm(e1)
    n = a
    if turn_deg:
        t = math.radians(turn_deg)
        e2_ = np.cross(n, e1)
        n = n * math.cos(t) + e2_ * math.sin(t)
    e2 = np.cross(n, e1)
    return e1, e2 / np.linalg.norm(e2), n / np.linalg.norm(n)


# ---------------------------------------------------------------------------------------------------------------------
# 2. the section

def slice_mesh(V, T, origin, normal):
    """Segments (k, 2, 3) where the plane cuts the triangles."""
    V = np.asarray(V, float)
    d = (V - np.asarray(origin, float)) @ np.asarray(normal, float)
    dT = d[T]
    s = np.sign(dT)
    s[s == 0] = 1.0
    cut = ~((s == s[:, :1]).all(axis=1))
    T, dT = T[cut], dT[cut]
    P = V[T]
    segs = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        a, b = dT[:, i], dT[:, j]
        x = (a >= 0) != (b >= 0)
        t = np.where(x, a / np.where(x, a - b, 1.0), 0.0)
        pts = P[:, i] + t[:, None] * (P[:, j] - P[:, i])
        segs.append(np.where(x[:, None], pts, np.nan))
    S = np.stack(segs, axis=1)                         # (k, 3 edges, 3)
    out = []
    for row in S:
        q = row[~np.isnan(row[:, 0])]
        if len(q) >= 2:
            out.append(q[:2])
    return np.array(out).reshape(-1, 2, 3)


def chain_loops(segs2, tol: float = 1e-7):
    """2D segments -> closed (or open) polylines."""
    key = lambda p: (round(p[0] / tol), round(p[1] / tol))   # noqa: E731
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
                k = key(line[-1])
                nxt = next(((j, e) for j, e in ends.get(k, []) if not used[j]), None)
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
    x, y = p
    c = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-300) + x1:
            c = not c
    return c


@dataclass
class Section:
    origin: np.ndarray        # the spot (world)
    e1: np.ndarray
    e2: np.ndarray
    n: np.ndarray             # the plane's normal (the part's axis, turned)
    loops: list               # 2D polylines of the part's section near the spot
    hull: np.ndarray          # 2D convex hull, ccw
    centre: np.ndarray        # 2D: the hull's area centre
    how: str = ""

    def to3(self, p2):
        p2 = np.atleast_2d(p2)
        return self.origin + p2[:, :1] * self.e1 + p2[:, 1:2] * self.e2

    def to2(self, p3):
        p3 = np.atleast_2d(np.asarray(p3, float)) - self.origin
        return np.c_[p3 @ self.e1, p3 @ self.e2]


def section(V, T, hit, axis=None, turn_deg: float = 0.0) -> Section:
    V, T = np.asarray(V, float), np.asarray(T)
    how = "given"
    if axis is None:
        axis, how = axis_at(V, T, hit)
    e1, e2, n = plane_frame(axis, turn_deg)
    segs = slice_mesh(V, T, hit, n)
    if not len(segs):
        raise ValueError("The plane through the spot does not cut the part: click on the part itself.")
    rel = segs - np.asarray(hit, float)
    s2 = np.stack([rel @ e1, rel @ e2], axis=-1)
    loops = chain_loops(list(s2))
    # the loop nearest the spot (0, 0), plus any loop inside its hull (a bore)
    dist = [float(np.min(np.linalg.norm(lp, axis=1))) for lp in loops]
    main = loops[int(np.argmin(dist))]
    h = hull2d(main)
    keep = [main] + [lp for lp in loops if lp is not main and inside(h, lp.mean(axis=0))]
    h = hull2d(np.vstack(keep))
    x, y = h[:, 0], h[:, 1]
    x1, y1 = np.roll(x, -1), np.roll(y, -1)
    cr = x * y1 - x1 * y
    A = cr.sum() / 2
    c = np.array([((x + x1) * cr).sum(), ((y + y1) * cr).sum()]) / (6 * A)
    return Section(np.asarray(hit, float), e1, e2, n, keep, h, c, how)


# ---------------------------------------------------------------------------------------------------------------------
# 3. corners

@dataclass
class Corner:
    at: np.ndarray            # 2D: the corner's middle
    turn: float               # radians the outline turns there
    radius: float             # m
    first: int                # hull vertex indices it covers
    last: int


def corners(hull, tol: float = CHORD_TOL, faces=None) -> list:
    """The hull's corners with their radii. ``faces`` (optional): per hull vertex the CAD face radius (0 = a flat face),
    as the app reads from ``fr_axes`` – when given, it wins."""
    H = np.asarray(hull, float)
    n = len(H)
    e = np.roll(H, -1, axis=0) - H                    # edge i: H[i] -> H[i+1]
    L = np.linalg.norm(e, axis=1)
    d = e / L[:, None]
    turn = np.array([math.atan2(cross2(d[i - 1], d[i]), float(d[i - 1] @ d[i])) for i in range(n)])
    small = turn < SMALL_TURN
    out = []
    # runs of small turns (a faceted round) – start after a big turn so runs do not wrap the list end
    start = int(np.argmax(~small)) if (~small).any() else 0
    i = 0
    while i < n:
        k = (start + i) % n
        if not small[k]:
            r = tol / max(1e-9, 1.0 - math.cos(turn[k] / 2))
            r = min(r, tol / (1.0 - math.cos(min(turn[k], math.pi / 2) / 2)))
            out.append(Corner(H[k], float(turn[k]), float(min(r, 1e-3)), k, k))
            i += 1
            continue
        run = [k]
        i += 1
        while i < n and small[(start + i) % n]:
            run.append((start + i) % n)
            i += 1
        tt = float(turn[run].sum())
        arc = float(sum(L[j] for j in run[:-1])) + 0.5 * (L[(run[0] - 1) % n] + L[run[-1]]) if len(run) > 1 else 0.0
        if len(run) == 1:
            arc = min(L[(k - 1) % n], L[k])           # one gentle vertex: the edges next to it bound its radius
        r = arc / max(tt, 1e-9)
        out.append(Corner(H[run[len(run) // 2]], tt, float(r), run[0], run[-1]))
    if faces is not None:
        for c in out:
            fr = [faces[j] for j in range(c.first, c.last + 1)] if c.first <= c.last else []
            if fr:
                c.radius = float(max(fr))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# 4. the sling's middle line round the hull

class Curve:
    """The hull grown by ``r`` (half the sling's thickness): a closed ccw polyline, dense on the rounded corners."""

    def __init__(self, hull, r: float, step_deg: float = 6.0):
        H = np.asarray(hull, float)
        n = len(H)
        e = np.roll(H, -1, axis=0) - H
        d = e / np.linalg.norm(e, axis=1)[:, None]
        nrm = np.c_[d[:, 1], -d[:, 0]]                 # outward for ccw
        pts = []
        for i in range(n):
            a0 = math.atan2(nrm[i - 1][1], nrm[i - 1][0])
            a1 = math.atan2(nrm[i][1], nrm[i][0])
            da = (a1 - a0) % (2 * math.pi)
            k = max(1, int(math.ceil(math.degrees(da) / step_deg)))
            for j in range(k + 1):
                a = a0 + da * j / k
                pts.append(H[i] + r * np.array([math.cos(a), math.sin(a)]))
        P = np.array(pts)
        keep = np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-9]
        self.P = P[keep]
        if np.linalg.norm(self.P[0] - self.P[-1]) < 1e-9:
            self.P = self.P[:-1]
        self.r = r
        seg = np.linalg.norm(np.roll(self.P, -1, axis=0) - self.P, axis=1)
        self.s = np.r_[0.0, np.cumsum(seg)]            # arc length at each point (closed: s[-1] = perimeter)
        self.length = float(self.s[-1])

    def tangents(self, p):
        """Indices of the two tangent points seen from an outside point p: (right, left) as seen from p looking at the
        part – going ccw from ``right`` to ``left`` runs round the far side, from ``left`` on over the side facing p."""
        P = self.P
        v = P - p
        n = len(P)
        nxt = np.roll(P, -1, axis=0) - P
        prv = P - np.roll(P, 1, axis=0)
        c1 = cross2(v, nxt)
        c0 = cross2(v, prv)
        right = np.flatnonzero((c0 <= 0) & (c1 > 0))
        left = np.flatnonzero((c0 > 0) & (c1 <= 0))
        if not len(right) or not len(left):
            raise ValueError("The point is inside the part's outline.")
        return int(right[0]), int(left[0])

    def arc(self, i, j):
        """Points ccw from i to j (inclusive) and their length."""
        n = len(self.P)
        idx = [(i + k) % n for k in range(((j - i) % n) + 1)]
        pts = self.P[idx]
        return pts, float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())


def _turn_of(pts) -> float:
    d = np.diff(pts, axis=0)
    a = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    return float(abs(a[-1] - a[0])) if len(a) > 1 else 0.0


# ---------------------------------------------------------------------------------------------------------------------
# 5. hitches in the plane

@dataclass
class Wrap2:
    hitch: str                # "basket" | "choke"
    path: np.ndarray          # 2D: the sling's middle line, eye(s) outside
    legs: list                # 2D points where the free leg(s) leave the part (tangent points / choke point)
    contact: tuple            # (curve index from, to) ccw: where it lies on the part
    wrap_angle: float         # degrees the sling turns round the part
    contact_length: float     # m
    choke_angle: float | None = None
    slid: float = 0.0         # degrees the choke slid round from where it was put
    k: float | None = None    # eye-end pull / leg pull (choke)
    notes: list = field(default_factory=list)


def basket(curve: Curve, hook2) -> Wrap2:
    """A basket: from the hook's direction down to one tangent point, round under the part, up from the other."""
    p = np.asarray(hook2, float)
    r, l = curve.tangents(p)
    pts, ln = curve.arc(r, l)                          # the far side, ccw from right tangent to left tangent
    path = np.vstack([p, pts, p])
    # the turn from the leg coming down to the leg going up (exact at the tangent points, not from the arc's chords)
    return Wrap2("basket", path, [curve.P[l], curve.P[r]], (r, l), math.degrees(_turn_of(path)), ln)


def _choke_at(curve: Curve, C, u, through_left: bool):
    """At a choke point C with the leg pulling along u (2D unit): (balance error ⟂, k, d_through, d_eye, r, l)."""
    r, l = curve.tangents(C)
    dl = curve.P[l] - C
    dr = curve.P[r] - C
    dl /= np.linalg.norm(dl)
    dr /= np.linalg.norm(dr)
    dt, de = (dl, dr) if through_left else (dr, dl)
    s = u + dt                                         # the strand through the eye bends from dt to u
    perp = np.array([-de[1], de[0]])
    err = float(s @ perp)                              # must be 0: the eye's own end pulls only along de
    k = -float(s @ de)                                 # the eye end's pull / the leg's
    return err, k, dt, de, r, l


def choke(curve: Curve, hook2, at_deg: float | None = None, mu: float = 0.25, turns: int = 1) -> Wrap2:
    """A choke. ``at_deg``: where the choke point was put, seen from the hull's middle (degrees from the plane's e1;
    None: towards the hook – the natural place). The choke point sits on that ray where the three pulls balance; if the
    friction round the part (capstan: e^(±μα)) cannot hold that, it slides round to where it can. Both ways of
    passing the eye are tried; the one with the larger choke angle is kept (rig the choke towards the pull)."""
    p = np.asarray(hook2, float)
    c0 = np.asarray(curve.P.mean(axis=0))
    hc = p - c0
    psi_hook = math.degrees(math.atan2(hc[1], hc[0]))
    psi0 = psi_hook if at_deg is None else float(at_deg)
    span = max(np.ptp(curve.P[:, 0]), np.ptp(curve.P[:, 1]))

    def solve_ray(psi, through_left):
        d = np.array([math.cos(math.radians(psi)), math.sin(math.radians(psi))])
        # the ray leaves the curve at s0
        proj = (curve.P - c0) @ d
        s0 = float(proj.max())
        ss = s0 + span * np.geomspace(1e-3, 20.0, 48)
        best = None
        prev = None
        for s in ss:
            C = c0 + d * s
            u = p - C
            if np.linalg.norm(u) < 1e-9:
                continue
            u = u / np.linalg.norm(u)
            try:
                err, k, *_ = _choke_at(curve, C, u, through_left)
            except ValueError:
                continue
            if prev is not None and (prev[1] > 0) != (err > 0):
                lo, hi = prev[0], s
                for _ in range(32):
                    mid = 0.5 * (lo + hi)
                    Cm = c0 + d * mid
                    um = (p - Cm) / np.linalg.norm(p - Cm)
                    e2, *_ = _choke_at(curve, Cm, um, through_left)
                    if (e2 > 0) == (prev[1] > 0):
                        lo = mid
                    else:
                        hi = mid
                Cm = c0 + d * 0.5 * (lo + hi)
                um = (p - Cm) / np.linalg.norm(p - Cm)
                e2, k, dt, de, r, l = _choke_at(curve, Cm, um, through_left)
                if k > 0 and (best is None or float(np.linalg.norm(Cm - c0)) < best[0]):
                    best = (float(np.linalg.norm(Cm - c0)), Cm, um, k, dt, de, r, l)
                break
            prev = (s, err)
        return best

    def wrap_angle(r, l, C):
        pts, _ = curve.arc(r, l)
        return _turn_of(np.vstack([C, pts, C])) + 2 * math.pi * (turns - 1)

    def feasible(psi, through_left):
        b = solve_ray(psi, through_left)
        if b is None:
            return None
        _, C, u, k, dt, de, r, l = b
        alpha = wrap_angle(r, l, C)
        if math.exp(-mu * alpha) - 1e-9 <= k <= math.exp(mu * alpha) + 1e-9:
            return (psi, C, u, k, dt, de, r, l, alpha)
        return None

    results = []
    dpsi = (psi_hook - psi0 + 180.0) % 360.0 - 180.0      # the short way round to the natural place
    for through_left in (True, False):
        hit = feasible(psi0, through_left)
        step = 0.0
        if hit is None:
            # it slides towards the natural place (towards the pull) until friction holds it
            lo, hi = 0.0, 1.0
            best = feasible(psi_hook, through_left)
            if best is None:
                continue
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
        raise ValueError("No place round the part where a choke holds: use a basket or another spot.")

    def angle_of(res):
        _, _, (psi, C, u, k, dt, de, r, l, alpha) = res
        return math.degrees(math.acos(max(-1.0, min(1.0, float(u @ dt)))))
    res = max(results, key=lambda x: (-round(x[1], 1), angle_of(x)))
    through_left, step, (psi, C, u, k, dt, de, r, l, alpha) = res
    phi = angle_of(res)
    pts, ln = curve.arc(r, l)
    # the path: eye at C -> along de to its tangent point -> round -> back to C through the eye -> up to the hook
    seq = pts if through_left else pts[::-1]
    path = np.vstack([C, seq, C, p])
    w = Wrap2("choke", path, [C], (r, l), math.degrees(alpha), ln + 2 * curve.r * 0, phi, float(step), float(k))
    if step:
        w.notes.append(f"the choke slid {step:.0f}° round the part from where it was put")
    return w


# ---------------------------------------------------------------------------------------------------------------------
# 6. into 3D

def to_world(sec: Section, w: Wrap2, hook3, turns: int = 1, pitch: float = 0.0):
    """The wrap as world points: the part of the path on the part in the section plane (a second turn beside it,
    ``pitch`` m along the axis); the legs straight to the hook (world). Returns (points, index where the legs start)."""
    hook3 = np.asarray(hook3, float)
    P2 = w.path[1:-1]                                  # without the hook ends
    body = sec.to3(P2)
    if turns > 1 and pitch:
        # one more full turn round the curve before (basket) / after (choke) the contact arc, shifted along n
        n = len(body)
        shift = np.linspace(0.0, pitch, n)[:, None] * sec.n
        body = np.vstack([body - pitch * sec.n + shift, body + shift])
    if w.hitch == "basket":
        return np.vstack([hook3, body, hook3])
    return np.vstack([body, hook3])


# ---------------------------------------------------------------------------------------------------------------------
# 7. ratings and checks

def choke_share(angle_deg: float) -> float:
    for top, f in CHOKE_TABLE:
        if angle_deg >= top - 1e-9:
            return f
    return CHOKE_TABLE[-1][1]


def chain_edge_share(radius: float, d: float) -> float:
    for k, f in CHAIN_EDGE:
        if radius > k * d + 1e-12 or k == 0.0:
            return f
    return 0.5


@dataclass
class WrapRating:
    wll: float                # kg: this sling in this hitch at these angles
    words: str
    checks: list              # (status 'ok' | 'amber' | 'red', words)


def rate_wrap(kind: str, leg_wll_kg: float, hitch: str, legs_beta_deg, choke_angle=None, contact_corners=(),
              thickness: float = 0.0, chain_d: float = 0.0, round_load: bool = False, double: bool = False,
              lean_deg: float = 0.0, protected: bool = False) -> WrapRating:
    """One sling's WLL in its hitch (kg) and its checks. ``legs_beta_deg``: the leg angle(s) to the vertical (basket: its
    two legs). ``contact_corners``: Corners the sling lies on. Never the word 'safe'."""
    checks = []
    words = []
    if hitch == "basket":
        b = max(legs_beta_deg)
        if b <= BASKET_PARALLEL:
            f = 2.0
        elif b <= 45.0:
            f = 1.4
        elif b <= 60.0:
            f = 1.0
        else:
            return WrapRating(0.0, f"basket legs {b:.0f}° from the vertical: above 60° not rated",
                              [("red", f"The basket's legs stand {b:.0f}° from the vertical: above 60° a sling is "
                                       "not rated – a longer sling or a spreader.")])
        words.append(f"basket {f:g} × {leg_wll_kg / 1000:g} t (legs up to {b:.0f}°)")
        if kind == "chain":
            checks.append(("red", "A chain sling is not used in a basket here: choke it, or use a round or web "
                                  "sling."))
        if round_load and not double:
            checks.append(("amber", "A single basket round a round part can roll or slip out: wrap it twice "
                                    "(double wrap), or use two slings choked."))
        if lean_deg > LEAN_BASKET:
            checks.append(("amber", f"The basket leans {lean_deg:.0f}° along the part: it may slide along it – hang "
                                    "the hook over the sling, or choke it."))
    else:
        f = MODE["choke"]
        sh = choke_share(choke_angle if choke_angle is not None else 120.0)
        words.append(f"choke 0.8 × {leg_wll_kg / 1000:g} t")
        if sh < 1.0:
            words.append(f"choke angle {choke_angle:.0f}° → {sh:.0%}")
            checks.append(("amber", f"The choke angle is {choke_angle:.0f}° (below 120°): the sling is rated at "
                                    f"{sh:.0%} of its choke rating. Turn the choke point towards the hook."))
        f *= sh
        if lean_deg > LEAN_CHOKE:
            checks.append(("amber", f"The sling leans {lean_deg:.0f}° along the part: it pulls the wrap askew – hang "
                                    "the hook over the sling, or use a spreader."))
    if double:
        words.append("double wrap: same rating, more grip")
    # edges
    sharp = [c for c in contact_corners if c.turn > math.radians(20)]
    if kind == "chain" and chain_d > 0 and sharp:
        r = min(c.radius for c in sharp)
        e = chain_edge_share(r, chain_d)
        if e < 1.0:
            f *= e
            words.append(f"edge R {r * 1000:.0f} mm vs chain {chain_d * 1000:.0f} mm → {e:g}")
            checks.append(("amber", f"The chain runs over an edge of {r * 1000:.0f} mm (chain {chain_d * 1000:.0f} "
                                    f"mm): rated at {e:.0%} (EN 818-6). Packing round the edge (R > 2 d) gives it "
                                    "back."))
    elif kind in ("round_sling", "web_sling") and sharp and thickness > 0:
        r = min(c.radius for c in sharp)
        if r < thickness and not protected:
            checks.append(("amber", f"Edge protection needed: the sling lies on an edge of {r * 1000:.1f} mm, sharper "
                                    f"than the sling is thick ({thickness * 1000:.0f} mm)."))
        elif r < thickness:
            checks.append(("ok", f"Edge protection on the {len(sharp)} edges ({r * 1000:.1f} mm)."))
    wll = f * leg_wll_kg
    return WrapRating(wll, "; ".join(words) + f" = {wll / 1000:.2f} t", checks)
