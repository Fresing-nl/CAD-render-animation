"""How the gear hangs IN the crane's hook (task 0813) – plain Python + NumPy, no Blender.

``measure`` reads the hook's real steel from its mesh (any crane: built in, made, a supplier's, the workshop crane's):
the section of the bar a sling lies on, the bowl's round, a double hook's two horns and the hole through its middle.
``arrange`` says what hangs in it, ``Plan.drop`` how far the legs' top lies under the hook point, ``pieces`` draws it.

**What hangs in what**

* one leg, or two soft slings (web, round): each sling's own eye lies round the hook's bowl ("eye");
* a chain, a wire set of two, three or four legs: a master link in the bowl, each leg's end in it ("link"); three and
  four legs with two intermediate links ("quad");
* a double hook: the legs are shared over both horns, each horn with its own eye(s) or link ("horns"); one leg, and
  slings round a part, hang in a shackle through the hole in its middle ("hole").

**The frame** of a hook: metres, the origin = the hook point (the seat's lowest place), z up; the frame's axes are the
block's. A *seat* is a bar bent to a bow: the loop lies on the inside of the bow (radius ``R`` round ``centre``, in the
plane of ``ax`` and up); ``section`` is the steel's outline across the bar.

**The leg's length** (owner's brief: drawing and sums agree) runs from the lowest link – or the hook itself for an eye –
to the shackle's pin. ``drop`` is what hangs between the hook point and there.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field, replace
from functools import cached_property, lru_cache, partial

import numpy as np

from . import gear_hardware as HW
from . import gear_slings as GS
from . import lifting_shapes as SH

CLEAR = 0.0015                 # m: a loop's inside against the steel it goes round
SOFT = ("web", "round")
#: the bars master links come in (mm; inside 10 x 5.6 bar, the rule of the built-in ones: invented, makers' shape)
LINK_BARS = (10, 13, 16, 18, 20, 22, 26, 28, 32, 36, 40, 45, 50, 56, 63, 70, 80, 90, 100, 110, 125, 140, 160, 180, 200)
STEP = math.radians(2.5)       # how fine the steel is kept along the bow
YAW = 1.0e4                    # the load's heading held by a double hook (``lifting_hang.solve``'s ``yaw``)


# ---------------------------------------------------------------------------------------------------------------------
# the hook, measured

@dataclass
class Seat:
    centre: np.ndarray         # the bow's middle (m, the hook's frame)
    R: float                   # its inside radius
    ax: np.ndarray             # along the bar at its lowest place
    section: np.ndarray        # (n, 2): the steel's outline across the bar – u across, z up, 0 = the seat's lowest place
    row: list = field(default_factory=list)        # [(angle, inside radius, section)] along the bow, by angle
    one: tuple = (-1.0, 1.0)   # from where to where of them it is one bar (a horn's inner end runs into the middle)
    up: np.ndarray = field(default_factory=lambda: np.array([0.0, 0.0, 1.0]))

    @property
    def width(self) -> float:
        return float(2.0 * np.abs(self.section[:, 0]).max())

    @property
    def depth(self) -> float:
        return float(-self.section[:, 1].min())

    @cached_property
    def _bow(self) -> tuple:
        """The steel every 2.5° along the bow: (angles, inside radii, outlines (angle, direction, 2), points (angle,
        direction, 3) as (along ``ax``, across, up) from the bow's middle)."""
        row = self.row if len(self.row) > 1 else [(-1.0, self.R, self.section), (1.0, self.R, self.section)]
        a = np.array([q[0] for q in row])
        A = np.arange(a[0] - 0.22, a[-1] + 0.22 + STEP, STEP)
        k = np.clip(np.searchsorted(a, A), 1, len(a) - 1)
        f = np.clip((A - a[k - 1]) / (a[k] - a[k - 1]), 0.0, 1.0)
        # every outline as its corner in each of the same 90 directions: they blend point by point
        S = np.stack([q[2][np.argmax(_AROUND @ q[2].T, axis=1)] for q in row])
        r = np.array([q[1] for q in row])
        R = r[k - 1] * (1 - f) + r[k] * f
        S = S[k - 1] * (1 - f)[:, None, None] + S[k] * f[:, None, None]
        d = R[:, None] - S[:, :, 1]
        return A, R, S, np.stack([d * np.sin(A)[:, None], S[:, :, 0], -d * np.cos(A)[:, None]], axis=2)

    @property
    def across(self) -> np.ndarray:
        return np.cross(self.ax, self.up)

    def _slope(self, th: float) -> tuple:
        """The bar's direction at ``th`` as (along ``ax``, up): the bow is not a circle, a horn's tip closes in."""
        A, R, _S, _P = self._bow
        r0, r1 = np.interp([th - STEP, th + STEP], A, R)
        x = r1 * math.sin(th + STEP) - r0 * math.sin(th - STEP)
        z = -r1 * math.cos(th + STEP) + r0 * math.cos(th - STEP)
        q = math.hypot(x, z)
        return x / q, z / q

    def frame(self, th: float) -> tuple:
        """At the angle ``th`` along the bow (0 = its lowest place): (the way out of the steel into the bow, along the
        bar, across it)."""
        x, z = self._slope(th) if len(self.row) > 1 and abs(th) > 1e-9 else (math.cos(th), math.sin(th))
        t = self.ax * x + self.up * z
        n = self.up * x - self.ax * z
        return n, t, self.across

    def under(self, th: float, width: float = 0.0, slope: float = 0.0) -> np.ndarray:
        """The outline (across the bar, out of the steel; 0 = its surface at ``th``) a flat loop ``width`` wide lies on
        at ``th``: the steel under it from edge to edge. ``slope``: how far along the bar the loop's sides run per
        metre down – what they pass there counts too."""
        A, _R, _S, P = self._bow
        x, z = self._slope(th) if len(self.row) > 1 and abs(th) > 1e-9 else (math.cos(th), math.sin(th))
        o = self.on(th) - self.centre
        X = P[:, :, 0] - float(o @ self.ax)
        Z = P[:, :, 2] - float(o @ self.up)
        s, h = X * x + Z * z, Z * x - X * z
        deep = np.clip(-h / max(1e-6, self.depth), 0.0, 1.0)
        m = np.abs(s + slope * np.minimum(h, 0.0)) <= 0.5 * width * (1.0 + 0.25 * deep) + 0.7 * STEP * (self.R - np.minimum(h, 0.0))
        m &= (h > -2.0 * self.depth) & (np.abs(A - th) < 1.05)[:, None]
        return _hull(np.stack([P[:, :, 1][m], h[m]], axis=1))

    @property
    def room(self) -> tuple:
        """From where to where along the bow it is one bar (angles)."""
        return self.one[0] - 0.05, self.one[1] + 0.05

    def keep(self, th: float, width: float = 0.0) -> float:
        """``th``, kept where a loop ``width`` wide still lies on one bar (a horn's inner end runs into the hook's
        middle, its outer end into the tip)."""
        half = 0.5 * width / self.R
        lo, hi = self.room[0] + half, self.room[1] - half
        return 0.5 * (lo + hi) if lo > hi else max(lo, min(hi, th))

    def square(self, u) -> float:
        """The angle where the bar stands square to a pull ``u`` (unit, down): where a loose loop slides to."""
        x, z = float(u @ self.ax), float(u @ self.up)
        lo, hi = self.one
        best = None
        A = np.arange(lo, hi + STEP / 2, STEP / 2)
        f = np.array([(lambda q: q[0] * x + q[1] * z)(self._slope(t)) for t in A])
        for k in np.flatnonzero((f[:-1] >= 0) & (f[1:] < 0)):          # it slides down to there from both sides
            t = A[k] + (A[k + 1] - A[k]) * f[k] / max(1e-12, f[k] - f[k + 1])
            if best is None or abs(t) < abs(best):
                best = float(t)
        return best if best is not None else float(hi if f.mean() > 0 else lo)

    def angle(self, p) -> float:
        """The angle along the bow a place lies at."""
        v = np.asarray(p, float) - self.centre
        return math.atan2(float(v @ self.ax), -float(v @ self.up))

    def on(self, th: float, gap: float = 0.0) -> np.ndarray:
        """The seat's surface at ``th`` (``gap``: proud of it)."""
        A, R, _S, _P = self._bow
        r = float(np.interp(th, A, R)) if len(self.row) > 1 else self.R
        return self.centre + (self.ax * math.sin(th) - self.up * math.cos(th)) * (r - gap)


@dataclass
class Hook:
    kind: str                  # "single" | "double"
    seat: Seat                 # the bowl under the hook point (a double hook: the bottom of the hole in its middle)
    horns: list = field(default_factory=list)      # two Seats, the one towards -ax first (a double hook)
    hole: float = 0.0          # the hole's Ø (a double hook)
    measured: bool = True      # False: nothing was found under the hook point, a plain bar stands in
    off: bool = False          # the steel is not where the hook point says: beside it, or higher or lower


def _segments(V, T, o, n):
    """The mesh cut by the plane through ``o`` square to ``n``: (k, 2, 3) pieces of line."""
    s = (V - o) @ n
    s = np.where(np.abs(s) < 1e-9, 1e-9, s)
    q = s[T]
    m = (q.min(1) < 0) & (q.max(1) > 0)
    if not m.any():
        return np.zeros((0, 2, 3))
    q, P = q[m], V[T[m]]
    out = np.full((len(q), 2, 3), np.nan)
    got = np.zeros(len(q), int)
    for a, b in ((0, 1), (1, 2), (2, 0)):
        x = np.flatnonzero((q[:, a] < 0) != (q[:, b] < 0))
        f = (q[x, a] / (q[x, a] - q[x, b]))[:, None]
        out[x, got[x]] = P[x, a] * (1 - f) + P[x, b] * f
        got[x] += 1
    return out[got == 2]


def _pieces_of(seg, tol: float = 2e-6) -> list:
    """The closed outlines of a cut, each as its (k, 2, 3) lines."""
    if not len(seg):
        return []
    keys = np.round(seg.reshape(-1, 3) / tol).astype(np.int64)
    _u, idx = np.unique(keys, axis=0, return_inverse=True)
    idx = idx.reshape(-1)
    a, b = idx[0::2], idx[1::2]
    lab = np.arange(int(idx.max()) + 1)
    while True:                                       # each point takes the smallest number among its neighbours
        low = np.minimum(lab[a], lab[b])
        new = lab.copy()
        np.minimum.at(new, a, low)
        np.minimum.at(new, b, low)
        new = new[new]
        if np.array_equal(new, lab):
            break
        lab = new
    c = lab[a]
    return [seg[c == k] for k in np.unique(c)]


def _bar_under(V, T, p, ax, up) -> tuple | None:
    """The steel's section square to ``ax`` right under the point ``p`` (on its top, or a little above it): (the
    section's points as (u, z) from its own top at u = 0, how far that top lies under p). None: no steel there."""
    w = np.cross(ax, up)
    best = None
    for seg in _pieces_of(_segments(V, T, p, ax)):
        u, z = (seg - p) @ w, (seg - p) @ up
        m = (u[:, 0] < 0) != (u[:, 1] < 0)            # the lines that cross the plumb line through p
        if not m.any():
            continue
        f = u[m, 0] / (u[m, 0] - u[m, 1])
        zz = z[m, 0] + f * (z[m, 1] - z[m, 0])
        under = zz[zz < 0.004]
        if not len(under):
            continue
        top = float(under.max())
        if best is None or top > best[1]:
            best = (np.stack([u.ravel(), z.ravel() - top], axis=1), top)
    return best


_AROUND = np.radians(np.arange(0.0, 360.0, 4.0))
_AROUND = np.stack([np.cos(_AROUND), np.sin(_AROUND)], axis=1)


def _hull(P) -> np.ndarray:
    """The convex outline of points, as its corners seen every 4° round it (within 0.1 % of its size)."""
    P = np.asarray(P, float)
    k = np.argmax(_AROUND @ P.T, axis=1)
    keep = np.r_[True, k[1:] != k[:-1]]
    k = k[keep]
    return P[k[:-1] if len(k) > 1 and k[0] == k[-1] else k]


def _even(sec) -> np.ndarray:
    """A forged bar is as wide to the left as to the right, its mesh only nearly: both halves the same (the larger of
    the two), else a hair's difference between two horns twists the load and shares it unevenly over four legs."""
    lo, hi = float(sec[:, 0].min()), float(sec[:, 0].max())
    if abs(lo + hi) > 0.05 * (hi - lo):
        return sec
    return _hull(np.vstack([sec, sec * np.array([-1.0, 1.0])]))


def rest(section, r: float, lean: float = 0.0) -> tuple | None:
    """Where a link with a round end of inside radius ``r`` lies on a section when it hangs ``lean`` (radians, towards
    +u) out of plumb: (u, z) of its inside top. None: the steel does not fit in it."""
    c, s = math.cos(lean), math.sin(lean)
    q = np.stack([section[:, 0] * c + section[:, 1] * s, -section[:, 0] * s + section[:, 1] * c], axis=1)
    lo, hi = float(q[:, 0].min()) - CLEAR, float(q[:, 0].max()) + CLEAR
    if hi - lo > 2.0 * r:
        return None
    best = None
    for off in np.linspace(max(lo, hi - r), min(hi, lo + r), 21) if hi - r > lo else np.linspace(hi - r, lo + r, 21):
        u = np.abs(q[:, 0] - off) + CLEAR
        if float(u.max()) > r:
            continue
        # the link's round end reaches down to its middle, then its sides run straight
        z = float(np.max(q[:, 1] + r - np.sqrt(np.maximum(r * r - u * u, 0.0))))
        if best is None or z < best[1] - 1e-6:
            best = (float(off), z)
    if best is None:
        return None
    u, z = best
    return u * c - z * s, u * s + z * c


def lift_of(section, r: float) -> float | None:
    """How far a link with a round end of inside radius ``r`` stands off the section's top; None: it does not fit."""
    got = rest(section, r)
    return None if got is None else max(0.0, got[1])


def _bow_of(V, T, p, ax, up, guess: float) -> float:
    """The bowl's inside radius along ``ax`` at the seat ``p``: from how high the steel stands a little to each side."""
    rs = []
    for f in (0.12, 0.2):
        s = f * guess
        for sg in (-1.0, 1.0):
            got = _bar_under(V, T, p + ax * sg * s + up * 0.5 * guess, ax, up)
            if got is not None:
                z = got[1] + 0.5 * guess
                if z > 1e-5:
                    rs.append((s * s + z * z) / (2.0 * z))
    return float(np.median(rs)) if rs else guess


def _seat_at(V, T, p, ax, up, R=None) -> Seat | None:
    got = _bar_under(V, T, p, ax, up)
    if got is None or got[1] < -0.25 * max(1e-3, float(np.ptp(got[0][:, 0]))) - 0.002:
        return None
    sec = _even(_hull(got[0]))
    top = p + up * got[1]
    if R is None:
        R = _bow_of(V, T, top, ax, up, 0.9 * float(np.ptp(sec[:, 0])))
    return Seat(top + up * R, float(R), np.asarray(ax, float), sec, up=np.asarray(up, float))


def _along(V, T, seat: Seat, reach: float = 80.0) -> Seat:
    """The seat with its steel measured every 10° along the bow, as far as it is one bar there."""
    row, one = [], []
    w0, d0 = seat.width, seat.depth
    near = np.linalg.norm(V[T].mean(axis=1) - seat.centre, axis=1) < 2.6 * (seat.R + seat.depth)
    T = T[near]
    for sg in (-1.0, 1.0):
        bar, end = True, 0.0
        for deg in np.arange(10.0, reach + 1.0, 10.0):
            a = sg * math.radians(deg)
            n = seat.up * math.cos(a) - seat.ax * math.sin(a)
            t = seat.ax * math.cos(a) + seat.up * math.sin(a)
            got = _bar_under(V, T, seat.centre, t, n)
            if got is None or not 0.6 < -got[1] / seat.R < 1.8:
                break
            P = got[0][np.abs(got[0][:, 0]) < 1.6 * w0]     # (what is far to the side a loop does not reach)
            sec = _even(_hull(P[P[:, 1] > -2.5 * d0]))
            bar = bar and -got[1] / seat.R < 1.5 and np.ptp(sec[:, 0]) < 1.5 * w0 and -sec[:, 1].min() < 1.6 * d0
            end = a if bar else end
            row.append((a, -got[1], sec))
        one.append(end)
    seat.row = sorted(row + [(0.0, seat.R, seat.section)], key=lambda q: q[0])
    seat.one = tuple(one)
    return seat


def plain(width: float = 0.06) -> Hook:
    """A hook nothing was measured on: a round bar under the hook point, along x."""
    t = np.linspace(0, 2 * math.pi, 25)[:-1]
    r = width / 2
    sec = np.stack([r * np.cos(t), r * np.sin(t) - r], axis=1)
    return Hook("single", Seat(np.array([0.0, 0.0, 0.8 * width]), 0.8 * width, np.array([1.0, 0, 0]), sec),
                measured=False)


def horn_size(V) -> float:
    """A double hook's seat diameter (each horn's) from how wide its two horns reach (3.525 of it, ``lifting_model/
    hooks.DOUBLE``), 0 for a hook that is not flat and wide. ``measure`` looks whether the horns are there."""
    V = np.asarray(V, float)
    if not len(V):
        return 0.0
    ex, ey = float(np.ptp(V[:, 0])), float(np.ptp(V[:, 1]))
    return ey / 3.525 if ey > 3.0 * ex else 0.0


def _beside_point(V, T, ax, up, single: bool) -> bool:
    """Is the hook point not the bowl's lowest place: the steel's top there higher or lower, the bar not square under
    it, or the bowl still sloping?"""
    top = _bar_under(V, T, np.zeros(3), ax, up)
    if top is None:
        return True
    lo, hi = float(top[0][:, 0].min()), float(top[0][:, 0].max())
    w = hi - lo
    if abs(top[1]) > 0.006 or abs(lo + hi) > 0.15 * w:
        return True
    z = [_bar_under(V, T, ax * sg * 0.15 * w + up * 0.5 * w, ax, up) for sg in (-1.0, 1.0)]
    return single and None not in z and abs(z[1][1] - z[0][1]) > 0.2 * 0.3 * w


def measure(V, T, double: float = 0.0, guess: float = 0.06) -> Hook:
    """``_measure``, and whether the steel is where the hook point says (``Hook.off``)."""
    V, T = np.asarray(V, float), np.asarray(T, np.int64)
    hk = _measure(V, T, double, guess)
    if hk.measured:
        hk.off = _beside_point(V, T, hk.seat.ax, np.array([0.0, 0.0, 1.0]), hk.kind == "single")
    return hk


def _measure(V, T, double: float = 0.0, guess: float = 0.06) -> Hook:
    """The hook read from its mesh (``V`` in the hook's frame, m). ``double``: a double hook's seat diameter (each
    horn's) when the crane's own numbers say it has one; its horns are looked for and used only when they are there
    (an older project's crane may have another hook). ``guess``: a bar to stand in when there is no steel."""
    V, T = np.asarray(V, float), np.asarray(T, np.int64)
    up, o = np.array([0.0, 0.0, 1.0]), np.zeros(3)
    if not len(T):
        return plain(guess)
    best = None
    for ax in (np.array([1.0, 0, 0]), np.array([0, 1.0, 0])):    # the bar runs where its section is the smallest
        got = _bar_under(V, T, o, ax, up)
        if got is None or got[1] < -0.02:
            continue
        size = float(np.ptp(got[0][:, 0]) * np.ptp(got[0][:, 1]))
        if best is None or size < best[0]:
            best = (size, ax)
    if best is None:
        return plain(guess)
    a = float(double)
    if a <= 0:
        s = _seat_at(V, T, o, best[1], up)
        return Hook("single", _along(V, T, s)) if s is not None else plain(guess)
    ax = np.array([0, 1.0, 0])
    mid = _seat_at(V, T, o, ax, up, 0.26 * a)
    horns = []
    for sg in (-1.0, 1.0):
        # from the middle of the horn's bowl down: its seat, a round of half the diameter
        c = np.array([0.0, sg * 0.84 * a, 0.95 * a])
        got = _bar_under(V, T, c, ax, up)
        if got is None or not 0.35 * a < -got[1] < 0.65 * a:
            horns = []
            break
        top = c + up * got[1]
        sec = _even(_hull(got[0]))
        horns.append(_along(V, T, Seat(top + up * a / 2, a / 2, ax, sec, up=up)))
    if len(horns) != 2 or mid is None:
        s = _seat_at(V, T, o, best[1], up)
        return Hook("single", _along(V, T, s)) if s is not None else plain(guess)
    return Hook("double", mid, horns, 0.52 * a)


# ---------------------------------------------------------------------------------------------------------------------
# what hangs in it

@dataclass
class Plan:
    """What hangs between the hook and the legs (sizes in m)."""
    how: str                   # "eye" | "link" | "quad" | "horns" | "hole"
    n: int                     # legs
    material: str              # chain | wire | web | round
    d: float                   # a leg's bar / rope / strand Ø
    width: float               # a soft leg's width where it bears (chain, wire: d)
    thick: float = 0.0         # and its thickness
    link: tuple = ()           # the master link (or each horn's): (bar, inside length, inside width)
    mid: tuple = ()            # the two intermediate links, the same
    own: tuple = ()            # the master link that belongs to the sling set (before the hook asked for a bigger one)
    bow: tuple = ()            # the shackle in a double hook's hole: (pin, jaw, inside length, bar)
    drop: float = 0.0          # the hook point -> where the legs' length begins (0 on a double hook's horns: ``tops``)
    master: object = None      # the master link as ``upper`` last hung it (its ``Ring``): the set's tag hangs on it
    words: str = ""            # what the owner has to know ("this hook needs a longer link …"), "" = nothing

    @property
    def needs_longer(self) -> bool:
        return bool(self.link and self.own and self.link[0] > self.own[0] + 1e-9)


def own_link(material: str, d: float, n: int, wll: float = 0.0) -> tuple:
    """((master link), (intermediate link)) that belong to a set of ``n`` legs of bar ``d`` – the built-in ones' rule
    (``core/lifting_gear.py``: inside 10 x 5.6 bar). Soft slings and wire: as the chain with their WLL (``wll``, kg)."""
    c = d
    if material != "chain":
        c = 0.00566 * math.sqrt(max(wll, 0.0) / 1000.0) if wll > 0 else (0.7 * d if material == "wire" else 0.013)
    c = max(c, 0.008) if material in SOFT else c
    bar = (1.6 if n <= 2 else 1.9) * c
    mid = (1.5 * c, 9.0 * c, 5.2 * c) if n > 2 else ()          # room for two legs beside each other
    return (bar, 10.0 * bar, 5.6 * bar), mid


def _link_fits(seat: Seat, link: tuple, below: float, slides: bool = False) -> float | None:
    """How far a link stands off the seat when it hangs in it; None when it does not go round the steel (``below``:
    the room its lower end needs for what hangs in it). ``slides``: on a horn it slides along the bowl and leans – it
    must go round there too."""
    bar, length, width = link
    if bar > 1.2 * seat.R:
        return None
    g = lift_of(seat.section, width / 2)
    if g is None or length - g < seat.depth + below or g > 0.25 * width:
        return None
    if slides:
        for th in (-0.3, 0.0, 0.35, 0.7):
            sec = seat.under(seat.keep(th, bar), bar)
            for lean in (-0.4, 0.0, 0.4):
                got = rest(sec, width / 2, lean)
                if got is None:
                    return None
                z = sec[:, 1] * math.cos(lean) - sec[:, 0] * math.sin(lean)
                top = got[1] * math.cos(lean) - got[0] * math.sin(lean)
                if length - top < -float(z.min()) + 0.5 * below:
                    return None
    return g


def _fit_link(seat: Seat, own: tuple, below: float, slides: bool = False) -> tuple:
    """((bar, inside length, inside width), how far it stands off the seat): the set's own link, or the next size that
    goes round the hook's steel."""
    g = _link_fits(seat, own, below, slides)
    if g is not None:
        return own, g
    for b in LINK_BARS:
        bar = b / 1000.0
        if bar <= own[0]:
            continue
        link = (bar, 10.0 * bar, 5.6 * bar)
        g = _link_fits(seat, link, below, slides)
        if g is not None:
            return link, g
    w = 1.15 * seat.width + 0.01                    # no size of the row: made to measure
    bar = min(w / 5.6, 0.9 * seat.R)
    g = lift_of(seat.section, w / 2)
    g = 0.25 * w if g is None else g
    return (bar, max(10.0 * bar, seat.depth + g + 1.05 * below), w), g


def soft_width(width: float, R: float, n: int = 1) -> float:
    """How wide a soft sling lies on a bar bent to a bow of radius ``R``: a wide one bunches up, so that its middle
    never stands more than a few millimetres off the steel; ``n`` of them share the bow's bottom."""
    return min(width, 1.25 * R / n if n > 1 else width, math.sqrt(8.0 * R * max(0.004, 0.03 * R)))


def lie(strand: float, thick: float, R: float, n: int = 1) -> tuple:
    """(width, thickness) of a round sling's strand where it bears on a bar bent to a bow of radius ``R``, one of ``n``
    beside each other."""
    w = min(0.9 * strand, soft_width(strand, R, n))
    per = 2 * (strand - thick) + math.pi * thick
    t = 1.12 * thick if w >= 0.9 * strand else (per / 2.0 - w) * 0.32 + 1.12 * thick
    return w, min(t, max(thick, 0.3 * R))


def _words(link: tuple, own: tuple) -> str:
    return (f"The set's own master link (inside {own[1] * 1000:.0f} x {own[2] * 1000:.0f} mm) does not go round this hook: "
            f"it needs a longer link (drawn: inside {link[1] * 1000:.0f} x {link[2] * 1000:.0f} mm, bar "
            f"{link[0] * 1000:.0f} mm) or a shackle")


OFF = ("This hook's steel is not at its hook point: the slings are drawn at the hook point and may run through the "
       "hook")
THICK = "These slings are too thick for this hook: they do not fit in it. Pick a lighter set"


def arrange(hook: Hook, n: int, material: str, d: float, width: float = 0.0, wll: float = 0.0,
            middle: bool = False, thick: float = 0.0) -> Plan:
    """``_arrange``, with the words on a hook that is not where its point is and on slings no such hook takes."""
    p = _arrange(hook, n, material, d, width, wll, middle, thick)
    if hook.off or not hook.measured:
        p.words = OFF
    elif p.material not in SOFT and d > 0.6 * (hook.horns[0] if hook.horns else hook.seat).R:
        p.words = THICK
    return p


def _arrange(hook: Hook, n: int, material: str, d: float, width: float = 0.0, wll: float = 0.0,
             middle: bool = False, thick: float = 0.0) -> Plan:
    """What ``n`` legs hang in on this hook. ``wll``: kg per leg (soft slings: the size of their link). ``middle``: on a
    double hook all of it in the hole in its middle (slings round a part)."""
    n = max(1, int(n))
    material = material if material in ("chain", "wire", "web", "round") else "chain"
    width = width or d
    soft = material in SOFT
    direct = (soft and n <= 2) or (material == "wire" and n == 1)
    p = Plan("eye", n, material, d, width, thick or 0.15 * width)
    loop = 0.35 * width if soft else 2.6 * d         # what the lower end of a link must take
    own, mid = own_link(material, d, n, wll)
    if hook.kind == "double" and (n == 1 or middle):
        jaw = max(1.12 * hook.seat.width, (n + 0.3) * (width if soft else 1.5 * d) if n > 1 else 0.0)
        pin = min(0.88 * hook.hole, jaw / 1.6)
        bar = 0.85 * pin
        inside = max(3.9 * pin, hook.seat.depth + pin + bar + 1.5 * loop)
        p.how, p.bow = "hole", (pin, jaw, inside, bar)
        p.drop = inside - pin / 2.0
        return p
    if hook.kind == "double":
        per = (n + 1) // 2
        p.how = "horns"
        if not (soft and per <= 2) and not (material == "wire" and per == 1):
            own2, _m = own_link(material, d, min(per, 2), wll)
            p.own = own2
            p.link, _g = _fit_link(hook.horns[0], own2, loop, True)
            p.words = _words(p.link, own2) if p.needs_longer else ""
        return p
    if direct:
        return p
    if n <= 2:
        p.how, p.own = "link", own
        p.link, g = _fit_link(hook.seat, own, loop)
        p.drop = p.link[1] - g
    else:
        p.how, p.own = "quad", own
        # each intermediate link goes round the master link's bar and takes two legs beside each other (a wide sling
        # bunches up in it); its bar stays its own size, its inside grows
        p.link, g = _fit_link(hook.seat, own, 1.7 * mid[0])
        want = 2.6 * min(width if material == "web" and width <= 0.075 else 0.6 * width, 0.07) if soft else 3.0 * 1.1 * d if material == "wire" else mid[2]
        k = max(1.0, want / mid[2], (p.link[0] + 2 * CLEAR) * 1.1 / mid[2])
        p.mid = (mid[0] * min(k, 1.25), mid[1] * k, mid[2] * k)
        p.drop = p.link[1] - g + p.mid[1]
    p.words = _words(p.link, own) if p.needs_longer else ""
    return p


def share(points, ax) -> list:
    """Which side each leg goes to (0: towards -ax, 1: towards +ax): the lift points in the order along ``ax``, halved
    (an odd one goes to the side it lies on)."""
    s = np.asarray(points, float) @ np.asarray(ax, float)
    n = len(s)
    if n < 2:
        return [0] * n
    order = np.argsort(s, kind="stable")
    half = n // 2
    if n % 2 and s[order[half]] < 0.5 * (s[order[0]] + s[order[-1]]) - 1e-9:
        half += 1
    out = [0] * n
    for k, i in enumerate(order):
        out[int(i)] = 0 if k < half else 1
    return out


def horn_tops(hook: Hook, plan: Plan, sides, pulls, forces) -> tuple:
    """Where each leg's length begins on a double hook (the hook's frame), and per horn how its link hangs: (inside top,
    the way down, angle along the bow). The sling's eye or the horn's link slides along the horn's bowl until it stands
    square to what pulls in it. ``pulls``: each leg's direction down (unit), ``forces``: what it carries."""
    out, feet = [None] * len(sides), {}
    for side, seat in enumerate(hook.horns):
        mine = [i for i, s in enumerate(sides) if s == side]
        if not mine:
            continue
        F = [np.asarray(pulls[i], float) * max(float(forces[i]), 1e-6) for i in mine]
        F = [sum(F)] * len(F) if plan.link else F
        for i, f in zip(mine, F):
            u = f / np.linalg.norm(f)
            th = seat.keep(seat.square(u),
                           plan.link[0] if plan.link else loop_width(plan, seat.R))
            p = seat.on(th)
            if plan.link:
                n, _t, w = seat.frame(th)
                lean = math.atan2(float(u @ w), max(1e-9, -float(u @ n)))
                down = max(0.3, -float(u @ n))
                got = rest(seat.under(th, plan.link[0], float(u @ _t) / down), plan.link[2] / 2, lean) or (0.0, 0.0)
                r = plan.link[0] / 2                   # (the link's bar lies on the steel; it leans along the horn)
                sq = _unit(u - _t * float(u @ _t))
                p = p + w * got[0] + n * got[1] - sq * r + u * r
                feet[side] = (p, u, th)
                p = p + u * plan.link[1]
            out[i] = p
    return out, feet


# ---------------------------------------------------------------------------------------------------------------------
# drawn

SLOTS = ("textile", "steel", "fittings", "pads", "welds")     # ``blender/lifting_wrap.PIECES``
NEAR, FAR = 1, 2                                     # ``props_scale``'s levels
RING = {NEAR: (14, 12), FAR: (4, 5)}                 # points round a ring's end, round its bar


def _unit(v):
    v = np.asarray(v, float)
    return v / max(1e-12, float(np.linalg.norm(v)))


def _mat(x, y, z, o) -> np.ndarray:
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, o
    return M


@dataclass
class Bar:
    """What a loop hangs round: the place on its surface the loop's inside touches (``top``), the way out of the steel
    there, along the bar, and its steel – a round of radius ``r`` or a section."""
    top: np.ndarray
    out: np.ndarray
    ax: np.ndarray
    r: float = 0.0
    section: np.ndarray | None = None
    R: float = 1e9             # the bow it is bent to (inside), 1e9 = straight
    seat: tuple = ()           # (Seat, angle): a hook's own steel
    n: int = 1                 # how many loops lie beside each other on it
    thin: float = 0.0          # a plate's edge (task 0926): its thickness, where 2 r is how much steel stands over the hole

    def facing(self, pull) -> np.ndarray:
        """The place on a round bar right opposite ``pull``: beside ``top`` when the loop pulls across the bar."""
        p = pull - self.ax * float(self.ax @ pull)
        return self.top + (_unit(p) - self.out) * self.r

    def sag(self, width: float) -> float:
        """How far a flat loop ``width`` wide stands off the middle of the bow."""
        return min(0.02, width * width / (8.0 * self.R))

    def bar(self, pull, width: float = 0.0, thick: float = 0.0, flat: bool = False) -> tuple:
        """``lifting_shapes._over_bar``'s bar for a loop ``width`` wide and ``thick`` that pulls against ``pull`` (from
        the steel into the loop). ``flat``: a band, it lies flat on the bar also where the bar runs askew."""
        if self.section is None and flat:
            up = _unit(pull - self.ax * float(self.ax @ pull))
            return self.facing(pull) + up * (self.sag(width) + 0.0005 + 0.06 * thick - self.r), up, self.ax, self.r
        if self.section is None:
            g = 0.5 * width * min(0.35, abs(float(self.ax @ pull)))  # (askew on it: its edge)
            ax = _unit(self.ax - pull * float(self.ax @ pull))
            lean = abs(float(self.ax @ pull))
            g += self.sag(width * (1.0 + lean)) + 0.0005 + 0.06 * thick
            g += thick / 2 * (1.0 / math.sqrt(max(0.2, 1.0 - lean * lean)) - 1.0)     # (it crosses askew)
            # (its middle lies over the steel's place, not over the bar's middle: in a link's bend that is further out)
            return self.facing(pull) + pull * (g - self.r), pull, ax, self.r
        sec = self.section
        if self.seat:
            down = max(0.3, float(pull @ self.out))
            sec = self.seat[0].under(self.seat[1], width, -float(pull @ self.ax) / down)
        return self.top, pull, self.ax, SH.SectionBar(sec, np.cross(self.ax, self.out), self.out)


def seat_bar(seat: Seat, th: float) -> Bar:
    n, t, _w = seat.frame(th)
    return Bar(seat.on(th), n, t, section=seat.under(th), R=seat.R, seat=(seat, th))


@dataclass
class Ring:
    """A link that hangs: its inside top, the way down (unit), its width's direction, its sizes."""
    top: np.ndarray
    down: np.ndarray
    side: np.ndarray
    bar: float
    length: float
    width: float
    hub: float = GS.HUB        # a chain's coupling link: how thick its sides are at the pin, x ``bar``

    @property
    def bottom(self) -> np.ndarray:
        return self.top + self.down * self.length

    def mesh(self, lv: int) -> SH.Mesh:
        na, n = RING[lv]
        z = -self.down
        return HW.link(self.length, self.width, self.bar, lv, segs=(na, n)).moved(
            _mat(self.side, np.cross(z, self.side), z, self.top + self.down * self.length / 2))

    def coupling(self, lv: int, over: float, under: float, longer: float = 0.0) -> SH.Mesh:
        """The same link as a chain's coupling link (task 0825b): two halves on a pin. ``over`` / ``under``: how thick
        the steel is that lies in its upper and its lower end; no room for the pin: a plain link. ``longer``: of its
        length, what was left over (``GS.coupling``)."""
        m = None if lv == FAR else GS.coupling(self.length - longer, self.width, self.bar, over, under, longer, self.hub)
        z = -self.down
        return self.mesh(lv) if m is None else m.moved(
            _mat(self.side, np.cross(z, self.side), z, self.top + self.down * self.length / 2))

    def lug(self, over: float, under: float) -> list:
        """The coupling link's lugs as a probe: [(points, radius)]."""
        at = GS.coupling_pin(self.length, self.bar, over, under)
        if at is None:
            return []
        e = self.side * (self.width / 2 + (self.hub - 0.5 * GS.HUB_R) * self.bar)
        c = [self.top + self.down * (at[0] + k * self.bar) for k in (-0.6, 0.0, 0.6)]
        return [(np.stack([q - f * e for q in c for f in np.linspace(-1.0, 1.0, 11)]), GS.HUB_R * self.bar)]

    def seat(self, th: float) -> Bar:
        """The inside of its lower end, ``th`` round from its lowest place."""
        R = self.width / 2
        c = self.bottom - self.down * R
        dn = self.side * math.sin(th) + self.down * math.cos(th)
        return Bar(c + dn * R, -dn, self.side * math.cos(th) - self.down * math.sin(th), r=self.bar / 2, R=R)


def _ring_on(bar: Bar, down, link: tuple, gap: float = 0.0) -> Ring:
    """A link round a bar, its inside end on it, hanging towards ``down``."""
    down = _unit(down)
    side = np.cross(bar.ax, down)
    side = _unit(side) if np.linalg.norm(side) > 1e-6 else _unit(np.cross(bar.out, down))
    r = link[0] / 2
    if bar.section is None:                            # two round bars that cross touch where both are square to it
        p = -_unit(down - bar.ax * float(down @ bar.ax))
        top = bar.top - bar.out * bar.r + p * (bar.r + r + 0.0005) + down * r
    else:
        top = bar.top + bar.out * (gap + r) + down * r
    return Ring(top, down, side, *link)


def _probe(plan: Plan, bar: Bar, end) -> list:
    """The upper end of a leg on ``bar`` as lines with a thickness: [(points, radius)] – what must not touch the
    others' (its eye or connecting link and the first of the leg under it)."""
    end = np.asarray(end, float)
    u = _unit(bar.top - end)
    d = plan.d
    far = min(0.45 * float(np.linalg.norm(bar.top - end)), 0.8)
    if plan.material == "chain":
        r = _ring_on(bar, -u, coupling_size(bar, d))
        claw = [_line(r.bottom - u * a * d, r.bottom - u * b * d, w * d) for a, b, w in ((0.8, 4.0, 1.5), (4.0, 6.0, 1.95), (6.0, 11.0, 1.75))]
        return [(_stadium_line(r), 0.6 * d), *r.lug(2 * bar.r, d), _line(r.bottom, r.bottom - u * far, 1.68 * d)] + \
            (claw if plan.n > 1 else [])               # (a set's shortening claws)
    half = max(bar.r, float(np.abs(bar.section[:, 0]).max()) if bar.section is not None else 0.0)
    deep = float(-bar.section[:, 1].min()) if bar.section is not None else 2 * bar.r
    y = np.cross(bar.ax, bar.out)
    n = _unit(y - u * float(y @ u))
    seat = _thimble_seat(bar, u, d) if plan.material == "wire" else None
    if seat:                                           # its thimble, the ferrule under it, the rope (task 0825b)
        (Ri, top), q = seat, GS.eye_line(d, seat[0])
        loop = top + q[:, :1] * n + q[:, 1:] * u
        ax, base = np.cross(n, u), top - u * GS.eye_depth(d, Ri)
        e = GS.WIDE * d - 0.42 * d
        loop = _dense(loop, 0.3 * d)
        return [(np.vstack([loop - ax * e, loop, loop + ax * e]), 0.5 * d)] + \
            [_line(base, base - u * GS.FERRULE * d, GS.FERRULE_R * d), _line(base, base - u * far, d / 2)]
    if plan.material == "wire":
        base = bar.top - u * max(14.0 * d, deep + 4.0 * half + 2 * d)
        o, _n = SH._over_bar(base + n * 0.6 * d, base - n * 0.6 * d, bar.bar(u, 0.0, d), d)
        return [(_dense(np.vstack([base + n * 0.5 * d, o, base - n * 0.5 * d])), d / 2),
                _line(base + u * 0.6 * d, base - u * 4.2 * d, 1.12 * d), _line(base, base - u * far, d / 2)]
    if plan.material == "web":
        far = web_eye(plan.width, bar, float(np.linalg.norm(bar.top - end)))
        w, t = web_ring(plan.width, plan.thick, bar)
        w, t = w + 0.004, t + 0.0015
        hb = plan.thick / 4
    else:
        w, t = lie(plan.width, plan.thick, bar.R, bar.n)
        hb = 0.02
    base = bar.top - u * far
    o, no = SH._over_bar(base + n * hb, base - n * hb, bar.bar(u, w, t, plan.material == "web"), t)
    loop = _dense(np.vstack([base + n * hb, o, base - n * hb]), 0.008)
    ax = _unit(np.cross(n, u))
    e = max(0.0, w - t) / 2
    # (it lies flat on the steel, so its width runs along the bar there)
    way = np.cross(np.gradient(o, axis=0), no)
    way /= np.maximum(np.linalg.norm(way, axis=1), 1e-9)[:, None]
    way = np.vstack([way[:1], way, way[-1:]]) * (1.0 if float(way[len(way) // 2] @ ax) >= 0 else -1.0)
    P = np.vstack([base + n * hb, o, base - n * hb])
    near = [(_dense(P + way * e * f, 0.008), t / 2) for f in (-1.0, -0.5, 0.0, 0.5, 1.0)]
    if plan.material == "web":                       # its eye, then the band on its way down
        band = _dense(np.array([base, base - u * 0.4]), 0.01)
        return near + [(band + ax * plan.width * f, 0.005) for f in (-0.5, -0.25, 0.0, 0.25, 0.5)]
    # a round sling: flat on the steel, round in free air
    free = (loop - bar.top) @ u < -(0.06 + max(deep, 0.0))
    dia = round_dia(plan.width, plan.thick)
    return near + (
        [(loop[free] + ax * 0.2 * dia * f, 0.45 * dia) for f in (-1.0, 1.0)] if free.any() else [])


def round_dia(strand: float, thick: float) -> float:
    """One strand of a round sling in free air (m)."""
    return (2 * (strand - thick) + math.pi * thick) / math.pi * 0.72


def web_ring(width: float, thick: float, bar: Bar) -> tuple:
    """(width, thickness) of a web sling's eye on a bar: folded when it is wide, bunched on a small bow."""
    w = min(width / 2 if width > 0.075 else width, soft_width(width, bar.R, bar.n))
    return w, min(thick / 2 * width / w, 2.0 * thick)


def web_eye(width: float, bar: Bar, room: float) -> float:
    """How long a web sling's eye is drawn on a bar (m): its own length, longer where the steel is deep."""
    half = max(bar.r, float(np.abs(bar.section[:, 0]).max()) if bar.section is not None else 0.0)
    deep = float(-bar.section[:, 1].min()) if bar.section is not None else 2 * bar.r
    return min(max(SH.web_eye_length(width), deep + 5.0 * half), 0.45 * room)


def _dense(P, step: float = 0.004) -> np.ndarray:
    return SH._dense(P, step)


def _line(a, b, r: float) -> tuple:
    a, b = np.asarray(a, float), np.asarray(b, float)
    k = max(2, int(math.ceil(float(np.linalg.norm(b - a)) / max(0.006, 0.3 * r))) + 1)
    return a + (b - a) * np.linspace(0.0, 1.0, k)[:, None], r


def _stadium_line(r: Ring) -> np.ndarray:
    rc = (r.width + r.bar) / 2
    s = max(0.0, r.length + r.bar - 2 * rc)
    t = np.linspace(0, math.pi, 14)
    x = np.r_[rc * np.cos(t), -rc * np.cos(t), rc]
    z = np.r_[s / 2 + rc * np.sin(t), -s / 2 - rc * np.sin(t), s / 2]
    m = r.top + r.down * r.length / 2
    return _dense(m + x[:, None] * r.side - z[:, None] * r.down)


def _apart(a: list, b: list) -> float:
    """How far two probes come into each other (m, > 0: they do)."""
    worst = -1.0
    for P, ra in a:
        lo, hi = P.min(0) - ra, P.max(0) + ra
        for Q, rb in b:
            if (Q.min(0) - rb > hi).any() or (Q.max(0) + rb < lo).any():
                continue
            d2 = (P * P).sum(1)[:, None] + (Q * Q).sum(1)[None, :] - 2.0 * P @ Q.T
            worst = max(worst, ra + rb - math.sqrt(max(0.0, float(d2.min()))))
    return worst


def _want(lean: float) -> float:
    """Where a loop on a round bow slides to (its angle) when it leans ``lean`` (0 … 1) along the bow: most of the way
    to where the bow is square to it."""
    return 0.6 * math.asin(max(-0.9, min(0.9, lean)))


def _slots(angles, widths, R: float, probe=None, room: tuple = (-1.5, 1.5)) -> list:
    """Where loops ``widths`` wide sit on a bow of radius ``R`` (angles from its lowest place): each as near as it can
    to where it slides to (``angles``), beside each other, never in each other – ``probe(i, angle)`` gives a loop's
    lines (``_probe``); ``room``: from where to where there is a bar to lie on."""
    n = len(angles)
    order = sorted(range(n), key=lambda i: (round(angles[i], 4), i))
    want = [angles[i] * R for i in order]
    gap = [0.53 * (widths[order[k]] + widths[order[k + 1]]) + 0.001 for k in range(n - 1)]
    lo, hi = room[0] * R + widths[order[0]] / 2, room[1] * R - widths[order[-1]] / 2

    def place():
        x = list(want)
        for _ in range(12):                            # push neighbours apart evenly until they have their room
            for k in range(n - 1):
                miss = gap[k] - (x[k + 1] - x[k])
                if miss > 1e-7:
                    x[k] -= miss / 2
                    x[k + 1] += miss / 2
        over = max(0.0, lo - x[0]) - max(0.0, x[-1] - hi)     # the whole row back onto the bar
        x = [v + over for v in x]
        span, have = x[-1] - x[0], hi - lo
        if span > have > 0:
            m = 0.5 * (x[0] + x[-1])
            x = [0.5 * (lo + hi) + (v - m) * have / span for v in x]
        return [v / R for v in x]
    th = place()
    if probe is not None and n > 1:
        for _ in range(8):
            lines = [probe(order[k], th[k]) for k in range(n)]
            hit = False
            for k in range(n - 1):
                deep = _apart(lines[k], lines[k + 1])
                if deep > -2e-4:
                    gap[k] = max(gap[k], (th[k + 1] - th[k]) * R) + 1.1 * deep + 4e-4
                    hit = True
            if not hit:
                break
            th = place()
    out = [0.0] * n
    for k, i in enumerate(order):
        out[i] = th[k]
    return out


# --- one leg between two bars

def _round_leg(a: Bar, b: Bar, size: dict, lv: int) -> list:
    lvl = SH.DETAIL["near" if lv == NEAR else "far"]
    sw, th = size["strand"], size["thick"]
    per = 2 * (sw - th) + math.pi * th
    dia = round_dia(sw, th)
    fr = (1.16 * dia, 0.88 * dia)
    u = _unit(a.top - b.top)

    sa, sb = lie(sw, th, a.R, a.n), lie(sw, th, b.R, b.n)
    A, B = a.bar(u, *sa), b.bar(-u, *sb)
    side = lambda bar, k: np.cross(bar.ax, bar.out) * k            # noqa: E731
    half = 0.02
    if float(np.cross(a.ax, a.out) @ np.cross(b.ax, b.out)) > 0:
        s1, s2 = 1.0, 1.0
    else:
        s1, s2 = 1.0, -1.0
    oa, na = SH._over_bar(b.top + side(b, s2 * half), b.top - side(b, s2 * half), A, sa[1])
    ob, nb = SH._over_bar(oa[-1], oa[0], B, sb[1])
    st = SH._Strand(max(0.006, 0.3 * fr[0]))
    st.add(oa, na, sa)
    st.to(ob[0], sb, fr)
    n0 = sum(len(p) for p in st.P)
    st.add(ob, nb, sb)
    st.to(oa[0], sa, fr)
    P, N, w, t, z = st.arrays()
    # the two strands lie against each other where they come together above the shackle: they flatten there
    way = (P - b.top) @ u
    other = np.arange(len(P)) >= n0
    free = np.isnan(N[:, 0])
    for me, ot in ((~other, other), (other, ~other)):
        idx, jdx = np.flatnonzero(me & free), np.flatnonzero(ot & free)
        if not len(idx) or not len(jdx):
            continue
        o = jdx[np.argsort(way[jdx])]
        q = np.stack([np.interp(way[idx], way[o], P[o, k]) for k in range(3)], axis=1)
        d = np.linalg.norm(P[idx] - q, axis=1)
        tt = np.clip(0.97 * d, 0.35 * th, t[idx])
        w[idx] *= np.minimum(1.35, t[idx] / tt)
        t[idx] = tt
    _T, Nf = SH._frames(P, N, True)
    k0 = len(oa) + int(0.62 * (n0 - len(oa))) if n0 > 60 else 0
    if k0 and lvl["links"]:                            # the cover's joint: its ends overlapped and sewn (as round a part)
        j = max(len(oa), k0 - max(2, int(round(0.07 / st.step))))
        z[j:k0] = SH.ZONE_STITCH
        t[j:k0] *= 1.12
    m = [SH._ribbon(P, Nf, w, t, lvl, zone=z, per=per, closed=True, shade=N)]
    if lvl["links"] and k0:                            # the plain tag beside the joint
        lab = SH._label(P[:n0], Nf[:n0], k0, 0.075, min(0.04, 1.2 * fr[0]), t[:n0] / 2, lvl)
        if lab is not None:
            m.append(lab)
    return [("textile", x) for x in m]


def _web_leg(a: Bar, b: Bar, size: dict, lv: int) -> list:
    lvl = SH.DETAIL["near" if lv == NEAR else "far"]
    W, T = size["strand"], size["thick"]
    stripes = SH.sling_stripes(size)
    ply = T / 2
    u = _unit(a.top - b.top)
    room = float(np.linalg.norm(a.top - b.top))
    band, stitch, ring0 = (W, T), (W, 1.22 * T), (W - 0.002, ply)
    bury = min(0.03, 0.5 * W)
    st = SH._Strand(max(0.006, 0.15 * W))
    out, ends = [], []
    for bar, sg in ((a, 1.0), (b, -1.0)):
        We, te = web_ring(W, T, bar)
        le = web_eye(W, bar, room)
        pull = u * sg
        B = bar.bar(pull, We + 0.004, te + 0.0015, True)
        base = bar.top - pull * le + size.get("aside", 0.0)
        y = np.cross(bar.ax, bar.out)
        n = _unit(y - pull * float(y @ pull))
        r = SH._Strand(max(0.006, 0.15 * W))
        ring, ringw = (We, te), (We + 0.004, te + 0.0015)
        back = base - pull * bury
        o, no = SH._over_bar(base + n * ply / 2, base - n * ply / 2, B, ringw[1])
        r.add(np.array([back, base]) + n * ply / 2, n, ring0)
        r.to(o[0], ringw, ring, ease=1.2 * W)
        r.add(o, no, ringw)
        r.to(base - n * ply / 2, ring0, ring, ease=1.2 * W)
        r.add(np.array([base, back]) - n * ply / 2, -n, ring0)
        P, N, w, t, z = r.arrays()
        far = np.linalg.norm(P - base, axis=1)
        m = far > 0.32 * far.max()
        z[m] = SH.ZONE_SLEEVE
        w[m], t[m] = np.maximum(w[m], ringw[0]), np.maximum(t[m], ringw[1])
        out.append(SH._ribbon(P, N, w, t, lvl, zone=z, band=True, stripes=stripes, piece=SH.PIECE_EYE))
        ends.append((base, n, min(1.2 * W + 0.06, 0.4 * (room - le))))
    n1 = ends[1][1] * (1.0 if float(ends[0][1] @ ends[1][1]) >= 0 else -1.0)
    st.add(ends[0][0], ends[0][1], stitch)
    st.to(ends[1][0], band, band)
    st.add(ends[1][0], n1, stitch)
    P, N, w, t, z = st.arrays()
    s = SH._way(P)
    m = (s < ends[0][2]) | (s > s[-1] - ends[1][2])
    z[m] = SH.ZONE_STITCH
    t[m] = stitch[1]
    T_, Nf = SH._frames(P, N, False)
    out.insert(0, SH._ribbon(P, Nf, w, t, lvl, zone=z, band=True, stripes=stripes, shade=N))
    if lvl["links"] and s[-1] > 0.4:
        lab = SH._label(P, Nf, int(np.searchsorted(s, ends[0][2] + 0.01)), 0.07, 0.035, t / 2, lvl)
        if lab is not None:
            out.append(lab)
    return [("textile", x) for x in out]


BENDS = GS.BENDS               # pieces of a straight rope, so that it can hang through while it is slack (task 0852m)


def _bendy(a, b) -> np.ndarray:
    """Points from ``a`` to ``b`` for a rope that must be able to bend."""
    return np.asarray(a, float) + np.linspace(0.0, 1.0, BENDS + 1)[:, None] * (np.asarray(b, float) - np.asarray(a, float))


def _thimble(bar: Bar, d: float) -> float | None:
    """The thimble's inside radius of a rope ``d`` on this bar; None: a soft eye (a hook's own steel, a thick bar)."""
    return None if bar.section is not None else GS.eye_radius(bar.r, d, CLEAR)


_BOW = np.linspace(-1.3, 1.3, 53)[:, None]


def _thimble_seat(bar: Bar, pull, d: float) -> tuple | None:
    """(inside radius, where its inside top comes) of the thimble of a rope ``d`` on a bar it pulls away from towards
    ``pull``; None: a soft eye. Its inside is a ring of round section (radius ``q``), the bar runs askew through it or is
    bent to a bow: it lies so far out that no point of the bar's middle line comes nearer to the ring's than the two are
    thick. (A bigger thimble where it is tight – two legs side by side, straight down in a small link – was tried: it then
    stands further in the other leg.)"""
    R0 = _thimble(bar, d)
    if not R0:
        return None
    at, q, r = bar.facing(pull), (GS.GROOVE + GS.WALL) * d, bar.r
    if bar.R > 1e3:
        L = bar.top - bar.out * r + bar.ax * np.linspace(-6 * d, 6 * d, 25)[:, None]
    else:
        L = bar.top + bar.out * bar.R + (bar.R + r) * (np.sin(_BOW) * bar.ax - np.cos(_BOW) * bar.out)
    y = np.cross(bar.ax, bar.out)
    n = _unit(y - pull * float(y @ pull))
    Q = L - at
    x, h, z = Q @ n, Q @ np.cross(n, pull), Q @ pull
    m = (np.abs(h) < q + r) & (z > -4.0 * d)
    if not m.any():
        return R0, at + pull * 0.0005
    x, z, slim = x[m], z[m], np.sqrt((q + r) ** 2 - h[m] ** 2)
    g = GS.eye_ring(d, R0) - slim                      # how far from the ring's middle each point may be
    off = max(0.0, float((z + R0 - np.sqrt(np.maximum(g * g - x * x, 0.0))).max()))
    return R0, at + pull * (min(off, R0) + 0.0005)


def _wire_leg(a: Bar, b: Bar, size: dict, lv: int) -> list:
    """A thimble round a link's or a shackle's bar, a soft eye round a hook's own steel, a pressed ferrule at each."""
    d = size["d"]
    u = _unit(a.top - b.top)
    room = float(np.linalg.norm(a.top - b.top))
    seats = [_thimble_seat(bar, pull, d) for bar, pull in ((a, u), (b, -u))]
    need = [GS.eye_depth(d, q[0]) if q else 0.0 for q in seats]
    ends = []
    for bar, pull, seat in ((a, u, seats[0]), (b, -u, seats[1])):
        y = np.cross(bar.ax, bar.out)
        n = _unit(y - pull * float(y @ pull))
        if seat and room - sum(need) > 2 * (GS.FERRULE_MIN + 1.0) * d:
            ends.append(dict(at=seat[1], pull=pull, n=n, Ri=seat[0]))
            continue
        half = max(bar.r, float(np.abs(bar.section[:, 0]).max()) if bar.section is not None else 0.0)
        deep = float(-bar.section[:, 1].min()) if bar.section is not None else 2 * bar.r
        base = bar.top - pull * min(max(12.0 * d, deep + 4.0 * half + 2 * d), 0.42 * room)
        o, _no = SH._over_bar(base + n * GS.PAIR * d, base - n * GS.PAIR * d, bar.bar(pull, 0.0, d), d,
                              9.0 if lv == NEAR else 30.0)
        ends.append(dict(at=base, pull=pull, n=n, Ri=None, over=o))
    return GS.wire(ends, d, lv)


def connector(bar: Bar, d: float) -> tuple:
    """The shortest connecting link between a bar and a chain of bar ``d``: (bar, inside length, inside width)."""
    wd = max(1.5 * d, (bar.thin or 2.0 * bar.r) * 1.10 + 2 * CLEAR)
    return 1.2 * d, max(4.2 * d, 1.25 * wd, 2.0 * bar.r + 2.4 * d), wd


def coupling_size(bar: Bar, d: float, slim: bool = False) -> tuple:
    """A leg's coupling link as real ones are (task 0825b: inside about 6.1 x 2.1 d, ``tasks/0825/SIZES.md``). ``slim``: a
    narrower one, for legs that hang close side by side."""
    b, ln, wd = connector(bar, d)
    return b, max(ln, 6.1 * d, 2.0 * bar.r + 3.2 * d), wd if slim else max(wd, 2.1 * d)


LINK_LONGER = 1.03                 # what is left over whole links makes each link this much longer at most


def _chain_ends(a: Bar, b: Bar, d: float, slim: bool = False) -> tuple:
    """A chain leg's two coupling links and what lies between: (upper ``Ring``, lower one, the whole links between them,
    how much longer each coupling link got, the leg's length where it lies)."""
    u = _unit(a.top - b.top)
    p = 3.0 * d
    for how in (partial(coupling_size, slim=slim), connector):     # (a short leg: the shortest links there are)
        la, lb = how(a, d), how(b, d)
        ra, rb = _ring_on(a, -u, la), _ring_on(b, u, lb)
        ra.hub = rb.hub = GS.SLIM if slim else GS.HUB
        D = float((ra.top - rb.top) @ u)
        left = D - la[1] - lb[1]
        n = int(math.floor(left / p + 1e-6))
        if n >= 1:
            break
    over = max(0.0, left - n * p)                      # spread over the links; a short chain: the coupling links too
    more = max(0.0, over - (LINK_LONGER - 1.0) * n * p) / 2
    ra.length += more
    rb.length += more
    return ra, rb, n, more, D


CLAW_ROOM = GS.CLAW + 12.0         # x d of chain: a shorter leg has no shortening claw


def _claw_frame(ra: Ring, rb: Ring, out) -> np.ndarray:
    """A shortening claw's place on the upper coupling link, its prongs to the side that looks more to ``out``."""
    z = _unit(ra.bottom - rb.bottom)
    x = np.cross(ra.side, z)
    x = _unit(x if float(x @ np.asarray(out, float)) >= 0 else -x)
    return _mat(x, np.cross(z, x), z, ra.bottom)


def _chain_leg(a: Bar, b: Bar, size: dict, lv: int) -> list:
    d = size["d"]
    u = _unit(a.top - b.top)
    p = 3.0 * d
    ra, rb, n, more, D = _chain_ends(a, b, d, size.get("slim", False))
    if n < 1:                                          # no room for a chain: one link between the two bars
        ra.length = max(D, ra.width)
        return [("steel", ra.mesh(lv))]
    E = [ra.coupling(lv, 2 * a.r, d, more), rb.coupling(lv, 2 * b.r, d, more)]
    A, B = ra.bottom, rb.bottom
    out, k = size.get("out"), int(round(GS.CLAW))
    if out is not None and n * p >= CLAW_ROOM * d:     # a set's shortening claw takes the place of the first three links
        E.append(GS.claw(d, lv).moved(_claw_frame(ra, rb, out)))
        if lv == NEAR:
            A = A + _unit(B - A) * k * d
            n -= k // 3
    if lv == FAR:
        return [("steel", m) for m in (*E, SH.tube(_bendy(A + u * d, B - u * d), 1.15 * d, n=6))]
    z = _unit(B - A)
    # the first link stands square to the upper coupling link, the last one to the lower: the chain twists between
    turn = lambda v, ang: v * math.cos(ang) + np.cross(z, v) * math.sin(ang)      # noqa: E731
    na = turn(np.cross(z, ra.side), -math.pi / 4)
    last = math.pi / 4 if (n - 1) % 2 else -math.pi / 4
    nb = [turn(s * np.cross(z, rb.side), last) for s in (1.0, -1.0)]
    nb = max(nb, key=lambda v: float(v @ na))
    k = max(2, 2 * n)
    f = np.linspace(0.0, 1.0, k + 1)
    ang = math.atan2(float(np.cross(na, nb) @ z), float(na @ nb))
    g = np.clip((f * n - 0.5) / max(1e-9, n - 1.0), 0.0, 1.0) * ang
    N = np.cos(g)[:, None] * na + np.sin(g)[:, None] * np.cross(z, na)
    lk = SH._links(A + (B - A) * f[:, None], N, d, fine=True, pitch=float(np.linalg.norm(B - A)) / n)
    if lk is not None:
        E.append(lk)
    return [("steel", m) for m in E]


def bands_aside(size: dict, bars, pins) -> list:
    """``size`` per web leg: two wide bands that hang close beside each other lie one before the other where they
    overlap, not in each other – ``aside``: how far a band stands out of the plane both hang in (m, 3)."""
    W, off = size["strand"], 1.0 * size["thick"]
    tops, pins = [np.asarray(b.top, float) for b in bars], [np.asarray(p, float) for p in pins]
    ways = [_unit(t - p) for t, p in zip(tops, pins)]
    base = [t - u * web_eye(W, bar, float(np.linalg.norm(t - p))) for t, p, u, bar in zip(tops, pins, ways, bars)]
    out = [dict(size) for _ in bars]
    near = sorted((float(np.linalg.norm(base[i] - base[j])), j, i) for i in range(len(bars)) for j in range(i))
    for gap, j, i in near:                             # the nearest two first
        if gap > 1.08 * W or "aside" in out[i] and "aside" in out[j]:
            continue
        v = np.cross(ways[i], ways[j])
        v = _unit(v) if np.linalg.norm(v) > 0.02 else _unit(np.cross(bars[i].ax, bars[i].out))
        i, j = (j, i) if "aside" in out[i] else (i, j)
        if "aside" not in out[j]:
            out[j]["aside"] = v * off
        out[i]["aside"] = -v * off if float(out[j]["aside"] @ v) > 0 else v * off
    return out


# a claw as lines with a thickness, in chain diameters (``gear_slings.claw``'s frame): (points, radius)
_CLAW = [([(0, 0, -1.4), (0, 0, -9.0)], 0.85), ([(0, -0.35, -4.0), (0, -0.35, -9.0)], 0.85), ([(0, 0.35, -4.0), (0, 0.35, -9.0)], 0.85),
         ([(0, -1.0, -8.4), (0, -1.0, -10.6)], 0.62), ([(0, 1.0, -8.4), (0, 1.0, -10.6)], 0.62), ([(0, -1.42, -9.55), (0, 1.42, -9.55)], 0.55)] + \
    [([(-0.1, y, -3.6), (0.85, y, -4.55), (1.6, y, -4.95), (2.35, y, -4.95), (2.9, y, -4.45), (3.1, y, -3.75)], 0.55) for y in (-1.2, 1.2)] + \
    [([(-0.1, y, -3.6), (1.25, y, -4.8)], 0.6) for y in (-0.5, 0.5)]


def _claw_probe(M: np.ndarray, d: float) -> list:
    return [(_dense(np.asarray(P, float) * d, 0.35 * d) @ M[:3, :3].T + M[:3, 3], r * d) for P, r in _CLAW]


def claws(size: dict, bars, lows) -> list:
    """``size`` per leg of a chain set of two legs and more (``bars``: what each hangs on, ``lows``: its lower end):
    ``out`` = where its shortening claw's prongs stand – away from the other legs, or to the other side where they would
    stand in a neighbour's claw or chain. No side is free (legs close side by side): the set has no claws. ``slim``: the
    coupling links would stand in each other, so the whole set has narrower ones."""
    d, n = size["d"], len(bars)
    if n < 2 or n > 8:
        return [size] * n
    ends = [_chain_ends(a, b, d) for a, b in zip(bars, lows)]
    links = [[(_stadium_line(e[0]), 0.6 * d), *e[0].lug(2 * a.r, d)] for a, e in zip(bars, ends)]
    # (a hub's square corners stand a little out of its probe)
    if any(_apart(links[i], links[j]) > -0.25 * d for i in range(n) for j in range(i)):
        size = {**size, "slim": True}
        ends = [_chain_ends(a, b, d, True) for a, b in zip(bars, lows)]
    have = [e[2] * 3.0 >= CLAW_ROOM for e in ends]
    P = np.array([b.top for b in lows], float)
    away = (P - P.mean(0)) * [1.0, 1.0, 0.0]
    away[np.linalg.norm(away, axis=1) < 1e-6] = [1.0, 0.0, 0.0]
    frames = [[_claw_frame(e[0], e[1], v), _claw_frame(e[0], e[1], -v)] for e, v in zip(ends, away)]
    rest = [[(_stadium_line(e[0]), 0.6 * d), *e[0].lug(2 * a.r, d),
             (_dense(np.array([e[0].bottom, e[0].bottom + (e[1].bottom - e[0].bottom) * min(1.0, 20.0 / (3.0 * max(e[2], 1)))]),
                     0.5 * d), 1.68 * d)] for a, e in zip(bars, ends)]
    lines = {}

    def probe(i, k):
        if (i, k) not in lines:
            lines[i, k] = _claw_probe(frames[i][k], d)
        return lines[i, k]
    known = {}

    def deep(i, ki, j, kj) -> float:
        key = (i, ki, j, kj)
        if key not in known:
            a = probe(i, ki) if have[i] else rest[i]
            b = probe(j, kj) if have[j] else rest[j]
            known[key] = max(_apart(a, b), _apart(a, rest[j]) if have[i] else -1.0, _apart(b, rest[i]) if have[j] else -1.0)
        return known[key]
    if any(have):
        for ks in sorted(itertools.product((0, 1), repeat=n), key=sum):       # (outwards first)
            if all(deep(i, ks[i], j, ks[j]) < 0.0005 for i in range(n) for j in range(i)):
                return [{**size, "out": away[i] * (-1.0 if ks[i] else 1.0)} if have[i] else size for i in range(n)]
    return [size] * n


def own_sizes(mats, sizes, bars, lows) -> list:
    """Each leg's own size in its set: a chain's claws (``claws``), two wide web bands beside each other (``bands_aside``)."""
    out = list(sizes)
    for mat, how in (("chain", claws), ("web", lambda q, a, b: bands_aside(q, a, [x.top for x in b]))):
        idx = [i for i, m in enumerate(mats) if m == mat]
        if len(idx) > 1:
            for i, q in zip(idx, how(sizes[idx[0]], [bars[i] for i in idx], [lows[i] for i in idx])):
                out[i] = {**sizes[i], **{k: q[k] for k in ("out", "aside", "slim") if k in q}}
    return out


def tag_on(plan: Plan, text: str, pins) -> list:
    """The set's tag on the master link ``upper`` hung last: [(level, slot, Mesh)], hanging plumb beside the link, on the side the
    legs (to ``pins``) leave more room; [] without a master link (a sling's own eye in the hook, a double hook)."""
    r = plan.master
    if r is None or not text:
        return []
    down = np.array([0.0, 0.0, -1.0])

    def room(side) -> float:
        low = r.top + r.down * r.length / 2 + side * (0.5 * r.width + 2.0 * r.bar) + down * (1.3 * GS.tag_size(r.bar) + 1.2 * r.bar)
        ways = [_unit(np.asarray(p, float) - r.bottom) for p in pins]
        return min(float(np.linalg.norm(np.cross(low - r.bottom, w))) if float((low - r.bottom) @ w) > 0 else 1e9 for w in ways)
    side = max((r.side, -r.side), key=lambda v: round(room(v), 4))
    at = r.top + r.down * r.length / 2 + side * (r.width + r.bar) / 2
    x = _unit(side - down * float(side @ down))
    M = _mat(x, np.cross(-down, x), -down, at)
    return [(lv, s, m.moved(M)) for lv in (NEAR, FAR) for s, m in GS.tag(text, r.bar, lv)]


_LEG = {"chain": _chain_leg, "wire": _wire_leg, "web": _web_leg, "round": _round_leg}


def leg(material: str, a: Bar, b: Bar, size: dict, lv: int) -> list:
    """One leg from the bar ``a`` (above) to the bar ``b``: [(slot, Mesh)]."""
    return [(s, m) for s, m in _LEG[material](a, b, size, lv) if m is not None and len(m.tris)]


# --- shackles

def shackle_far(pin: float, jaw: float, inside: float, bar: float) -> SH.Mesh:
    """``lifting_shapes.shackle`` in few triangles."""
    return SH.shackle(pin, jaw, inside, bar, lv=FAR)


@lru_cache(maxsize=32)
def _shackle_mesh(size: tuple, lv: int) -> SH.Mesh:
    """A set's shackles are all of one size: made once (``moved`` gives a new mesh)."""
    return SH.shackle(*size) if lv == NEAR else shackle_far(*size)


@dataclass
class Shackle:
    pin_at: np.ndarray
    axis: np.ndarray           # the pin's
    up: np.ndarray             # from the pin to the bow's crown (unit, square to the pin)
    size: tuple                # (pin, jaw, inside length, bar)

    def mesh(self, lv: int) -> SH.Mesh:
        m = _shackle_mesh(tuple(round(float(x), 6) for x in self.size), lv)
        return m.moved(_mat(self.axis, np.cross(self.up, self.axis), self.up, self.pin_at))

    def crown(self) -> Bar:
        return Bar(self.pin_at + self.up * self.size[2], -self.up, self.axis, r=self.size[3] / 2, R=0.8 * self.bow)

    @property
    def bow(self) -> float:
        """The bow's inside radius at its crown (``lifting_shapes.shackle``'s outline there)."""
        jaw = self.size[1]
        return max(0.3 * jaw, HW.bow_radius(*self.size))


def shackle_at(pin_at, towards, size: tuple, axis=None) -> Shackle:
    """A shackle with its pin at ``pin_at`` and its bow towards ``towards``. ``axis``: the hole's own; the pin lies level
    and square to the leg when there is none, or when the leg pulls too far along it for a shackle."""
    pin_at = np.asarray(pin_at, float)
    u = _unit(np.asarray(towards, float) - pin_at)
    if axis is not None:
        ax = _unit(axis)
        if abs(float(ax @ u)) < math.sin(math.radians(20.0)):
            return Shackle(pin_at, ax, _unit(u - ax * float(u @ ax)), size)
    ax = np.cross(u, [0.0, 0.0, 1.0])
    ax = _unit(ax) if np.linalg.norm(ax) > 1e-4 else np.array([1.0, 0.0, 0.0])
    return Shackle(pin_at, ax, u, size)


# --- the whole of it

def _both(fn) -> list:
    return [(lv, s, m) for lv in (NEAR, FAR) for s, m in fn(lv)]


def _beside(plan: Plan, ends, idx, at, R: float, ax, origin, room=(-1.5, 1.5)) -> dict:
    """The legs ``idx`` side by side on a bow: {leg: its ``Bar``}; ``at(angle)`` -> Bar."""
    idx = list(idx)
    m = len(idx)
    want = [_want(float(_unit(ends[i] - origin) @ ax)) for i in idx]
    slots = _slots(want, [slot_width(plan, R, m)] * m, R,
                   lambda k, t: _probe(plan, replace(at(t), n=m), ends[idx[k]]), room)
    return {i: replace(at(th), n=m) for i, th in zip(idx, slots)}


def in_hole(at, towards, axis, hole: float, plate: float, rim: float) -> Bar:
    """Task 0926: what a leg hangs round that goes straight through a padeye's hole, no shackle: the steel over the hole
    (``at``: the hole's middle, ``axis``: its way, ``hole``: Ø) on the side of ``towards``: a ``plate`` thick, ``rim``
    m of it from the hole's edge out – a chain's link goes round both, an eye lies round the larger."""
    at, ax = np.asarray(at, float), _unit(axis)
    u = np.asarray(towards, float) - at
    u = u - ax * float(u @ ax)
    if np.linalg.norm(u) < 1e-9:                       # (the leg runs along the hole)
        u = np.cross(ax, [0.0, 0.0, 1.0] if abs(ax[2]) < 0.9 else [1.0, 0.0, 0.0])
    u = _unit(u)
    return Bar(at + u * hole / 2, -u, np.cross(ax, u), r=max(plate, rim) / 2, R=max(hole / 2, 0.004), thin=plate)


def sling_hook_size(wll_t: float, hole: float = 0.0) -> float:
    """``lifting_shapes.hook``'s size (m) for a sling hook of that WLL; its bowl's steel (0.64 x the size) goes through a
    ``hole`` (m, 0 = none)."""
    s = 0.017 * math.sqrt(max(float(wll_t), 0.25))
    return min(s, 0.9 * hole / 0.64) if hole > 0 else s


def hook_on(bar: Bar, towards, size: float, clevis: bool) -> tuple:
    """Task 0930b: a sling's own hook with its bowl round ``bar`` (the steel over a padeye's hole, a shackle's bow), its
    neck towards ``towards``: (level -> Mesh, the ``Bar`` the sling's end hangs round – its eye, or a chain's ``clevis``
    pin)."""
    z = np.asarray(towards, float) - bar.top
    along = bar.ax                                     # the steel in the bowl; the hook's own opens across it
    z = _unit(z) if np.linalg.norm(z) > 1e-9 else -bar.out
    x = np.cross(along, z)
    x = _unit(x) if np.linalg.norm(x) > 1e-6 else _unit(np.cross([0.0, 0.0, 1.0] if abs(z[2]) < 0.9 else [0.0, 1.0, 0.0], z))
    y = np.cross(z, x)
    M = _mat(x, y, z, bar.top - z * 0.23 * size)       # (the bowl's lowest inside: ``gear_hardware.hook``)
    eye = 3.25 * size

    def mesh(lv: int) -> SH.Mesh:
        return SH.hook(size, True, "clevis_self_locking" if clevis else "eye_latch", lv).moved(M)
    r = (0.15 if clevis else 0.17) * size
    inside = eye - r if clevis else eye + 0.34 * size
    at = M[:3, 3] + z * inside
    return mesh, Bar(at, -z, y if clevis else x, r=r, R=1e9 if clevis else 0.34 * size)


def in_shackle(plan: Plan, sh: Shackle, ends) -> list:
    """The bar of each of the loops that lie beside each other in one shackle's bow."""
    c, u = sh.crown(), sh.up
    R = c.R
    o = c.top - u * R

    def at(th):
        dn = sh.axis * math.sin(th) + u * math.cos(th)
        return Bar(o + dn * R, -dn, sh.axis * math.cos(th) - u * math.sin(th), r=sh.size[3] / 2, R=R)
    ends = [np.asarray(e, float) for e in ends]
    got = _beside(plan, ends, range(len(ends)), at, R, sh.axis, c.top)
    return [got[i] for i in range(len(ends))]


def upper(hook: Hook, plan: Plan, ends, sides=None, tops=None, feet=None) -> tuple:
    """What hangs in the hook: (the drawn links / shackle [(level, slot, Mesh)], the bar each leg hangs on). ``ends``:
    where each leg goes to (the hook's frame, m) – its shackle's pin. ``sides``, ``tops``, ``feet``: a double hook's
    ``share`` and ``horn_tops``."""
    ends = [np.asarray(e, float) for e in ends]
    n = len(ends)
    bars = [None] * n
    out = []
    seat = hook.seat

    def beside(idx, at, R, ax, origin, room=(-1.5, 1.5)):
        for i, b in _beside(plan, ends, idx, at, R, ax, origin, room).items():
            bars[i] = b

    if plan.how == "eye":
        beside(range(n), lambda th: seat_bar(seat, th), seat.R, seat.ax, seat.on(0.0), seat.room)
        return out, bars
    if plan.how == "horns":
        for side, s in enumerate(hook.horns):
            mine = [i for i in range(n) if sides[i] == side]
            if not mine:
                continue
            if plan.link:
                p, u, th = feet[side]
                sd = np.cross(s.frame(th)[1], u)
                r = Ring(p, u, _unit(sd), *plan.link)
                out += _both(lambda lv, r=r: [("steel", r.mesh(lv))])
                beside(mine, r.seat, r.width / 2, r.side, r.bottom)
            else:
                # (the hang has put each eye where the horn is square to its leg: ``horn_tops``)
                m = len(mine)
                want = [s.angle(tops[i]) for i in mine]
                for i, th in zip(mine, _slots(want, [slot_width(plan, s.R, m)] * m, s.R, lambda k, t, s=s, mine=mine:
                                              _probe(plan, replace(seat_bar(s, t), n=len(mine)), ends[mine[k]]), s.room)):
                    bars[i] = replace(seat_bar(s, th), n=m)
        return out, bars
    if plan.how == "hole":
        pin, jaw, inside, bar = plan.bow
        sh = Shackle(seat.on(0.0) + seat.up * pin / 2, _unit(np.cross(seat.ax, seat.up)), -seat.up, plan.bow)
        out += _both(lambda lv: [("steel", sh.mesh(lv))])
        return out, in_shackle(plan, sh, ends)
    g = lift_of(seat.section, plan.link[2] / 2) or 0.0
    master = _ring_on(seat_bar(seat, 0.0), -seat.up, plan.link, g)
    out += _both(lambda lv: [("steel", master.mesh(lv))])
    plan.master = master
    if plan.how == "link":
        beside(range(n), master.seat, master.width / 2, master.side, master.bottom)
        return out, bars
    side = share([e - master.bottom for e in ends], master.side)
    b, ln, wd = plan.mid
    pairs = [[i for i in range(n) if side[i] == k] for k in (0, 1)]
    R = master.width / 2
    pull = [sum(_unit(ends[i] - master.bottom) for i in p) if p else master.down for p in pairs]
    lean = [float(_unit(v) @ master.side) for v in pull]
    if lean[1] < lean[0]:
        lean = [0.0, 0.0]

    def hung(k, th):
        """The intermediate link ``k`` at ``th`` on the master link, and the bars of its two legs."""
        r = _ring_on(master.seat(th), pull[k], (b, ln, wd))
        got = {}
        idx = pairs[k]
        m = len(idx)
        want = [_want(float(_unit(ends[i] - r.bottom) @ r.side)) for i in idx]
        for i, t in zip(idx, _slots(want, [slot_width(plan, r.width / 2, m)] * m, r.width / 2,
                                    lambda q, t: _probe(plan, replace(r.seat(t), n=m), ends[idx[q]]))):
            got[i] = replace(r.seat(t), n=m)
        return r, got

    def lines(k, th):
        r, got = hung(k, th)
        return [(_stadium_line(r), b / 2)] + [q for i, br in got.items() for q in _probe(plan, br, ends[i])]
    use = [k for k in (0, 1) if pairs[k]]
    for k, th in zip(use, _slots([_want(lean[k]) for k in use], [b] * len(use), R, lambda q, t: lines(use[q], t))):
        r, got = hung(k, th)
        out += _both(lambda lv, r=r: [("steel", r.mesh(lv))])
        for i, br in got.items():
            bars[i] = br
    return out, bars


def slot_width(plan: Plan, R: float, n: int = 1) -> float:
    """The way along the bar one leg's end takes: a thick loop inside a bow has less room at its top."""
    w = loop_width(plan, R, n)
    if plan.material not in SOFT:
        return w
    t = lie(plan.width, plan.thick, R, n)[1] if plan.material == "round" else 2.0 * plan.thick
    return w * R / (R - min(t, 0.45 * R))


def loop_width(plan: Plan, R: float, n: int = 1) -> float:
    """How wide one leg's end lies on a bar."""
    if plan.material == "chain":
        return 1.2 * plan.d
    if plan.material == "wire":
        return plan.d
    w = plan.width
    if plan.material == "web":
        return min(w / 2 if w > 0.075 else w, soft_width(w, R, n)) + 0.004
    return lie(w, plan.thick, R, n)[0]


def hang_on(hook: Hook, plan: Plan, pins, size: dict, shackles, axes=None, sides=None, tops=None,
            feet=None) -> tuple:
    """Everything between the hook and the lift points, in the hook's frame (m): (links [(level, slot, Mesh)], per leg
    [(level, slot, Mesh)], per leg its ``Shackle``). ``pins``: the lift points; ``shackles``: per leg (pin, jaw, inside
    length, bar); ``axes``: per leg its hole's axis or None; ``size``: the leg's own sizes (``d``; soft: ``strand``,
    ``thick``, ``kind``, ``wll``, ``stripes``; ``tag``: what the set's tag says)."""
    links, bars = upper(hook, plan, pins, sides, tops, feet)
    links = links + tag_on(plan, size.get("tag", ""), pins)
    shs = [shackle_at(p, bars[i].top, shackles[i], axes[i] if axes else None) for i, p in enumerate(pins)]
    lows = [sh.crown() for sh in shs]
    own = own_sizes([plan.material] * len(lows), [size] * len(lows), bars, lows)
    legs = [_both(lambda lv, a=a, c=c, s=s: leg(plan.material, a, c, s, lv)) for a, c, s in zip(bars, lows, own)]
    return links, legs, shs
