"""Study 0597, piece W – the wake round 2 in plain NumPy (the reference; ``shader2.py`` writes the same maths as
shader nodes, ``test_wake2.py`` compares them). No Blender.

**The passage map.** One static picture per Build, in the WATER's frame (metres, x east / y north as the sea object's
x / y; with a current the shader reads it at ``p - current * t``). Made from the track of the vessel's STERN point (the
middle of the transom at the waterline): arrays over time ``t`` [s], ``x``, ``y`` [m], ``u`` [m/s, the speed through
the water]. Every texel within ``reach`` of the track holds, of the nearest point of the track:

    d   signed distance to the track, m (port of the direction sailed +)
    T   the time the stern passed that point, s
    s   the arc length of the stern's path there, m
    U   the speed through the water there, m/s

and ``d = SENTINEL * reach`` where the track never came (also outside the picture: the texture is read with EXTEND and
the picture has a border of such texels). Two layers: ``last`` = the youngest passage near the texel, ``first`` = the
oldest (only made when the track comes back near itself – a crossing, a tight circle). The shader works the fields
out for both and takes the larger, so a later passage never erases an earlier one before it happens.

**The fields** – functions of (d, T, s, U), the time ``t`` and ``s_now`` (the stern's arc length now; ONE keyed
channel) and the vessel's numbers (half beam, length, propellers): ``foam`` (white, tens of seconds), ``bubbles``
(light turquoise, 1–3 min), ``slick`` (calm, glassy, 5–10+ min), the ship's waves along the curve (``kelvin2``: the
app's Kelvin pattern, narrowed by the Froude number for a fast boat), the foam arms of the V, the propellers' churn,
the trough and rooster tail of a planing boat. Everything "before the texture" (the lace / patches / streaks are
Blender noise in the shader).

Sources (checked by the worker by web search, 10 Dec 2026 – see NOTES.md): the turbulent wake's width ~ distance^(1/5)
(Milgram et al. 1993); the wake angle ~ 1 / (2 sqrt(2 pi) Fr) above Fr ~ 0.5–0.6 (Rabaud & Moisy 2013; Moisy & Rabaud
2014); bubbles of a ship's wake detected 10–30 min after it passed (Ocean Science 17, 1285, 2021).
"""

from __future__ import annotations

import math
import time as _time
from dataclasses import dataclass, field

import numpy as np

G = 9.81
KNOT = 0.514444
KELVIN = math.radians(19.47)

# ---------------------------------------------------------------------------
# constants (NOTES.md says which are physics and which are tuned by eye)
# ---------------------------------------------------------------------------

REACH = 150.0            # m: the map holds the track's neighbourhood this far out; every field is 0 beyond it
EDGE = 0.85              # the fields fade out between EDGE * REACH and REACH
SENTINEL = 2.0           # d of "no passage here" = SENTINEL * REACH
HYST = (1.0, 0.02)       # m, share of d: the distance must rise this much above its minimum to end a passage

WIDTH_C = 0.83           # half width of the turbulent wake = hb * max(1, WIDTH_C * (U age / hb) ** WIDTH_P): 1.1 hb at 4 hb
WIDTH_P = 0.2            # Milgram 1993
SPEED_ON = (0.5, 2.0)    # knots: nothing below, everything above (as the app's wake: smoothstep(0, 2 kn))

FOAM_BAND = (0.55, 1.0)  # x w: white inside, gone outside (the app's wake band)
FOAM_TAU = (23.33, 38.88, 2.0)   # s: e-fold at Foam fade 4 s = a + b / max(kn, c) = the app's (12 kn + 20 m) / U
FOAM_LATE = (1.5, 0.18)  # the lace's threshold rises by b over a x the e-fold (the app's "late")
FOAM_NEAR = (0.45, 6.0)  # the band's white right behind the stern (a) grows to full over b x hb: the propellers'
                         # two streams stand out there, their bubbles come up further aft (by eye)

BUB_BAND = (0.30, 1.05)
BUB_NEAR = (0.55, 22.0)  # strength, e-fold s: the milky water close behind the stern
BUB_FAR = (0.45, 130.0)  # strength, e-fold s: the turquoise that stays 1–3 min

SLICK_BAND = (0.75, 1.35)
SLICK_TAU = 400.0        # s: e-fold of the calm band (still 22 % after 10 min)
SLICK_FULL = 0.92        # the slick's strength right behind the stern

WOBBLE = (0.30, 20.0)    # the band's edge wanders by up to a x hb, grown in over b s (the shader's noise)

ARM_FOAM = 0.22          # the app's ARMS
ARM_WIDTH = (1.5, 0.03)  # m + share of the distance behind the stern (the app's)

CHURN_LEN = (1.2, 3.5)   # x beam: e-fold of the churn behind the propellers = (a + b * load) * beam
CHURN_RISE = 1.5         # x propeller diameter: the stream comes up over this distance behind the propeller
CHURN_WIDTH = (0.75, 0.12)   # half width = a * D + b * distance behind the propeller
CHURN_MERGE = (1.0, 4.0)     # x beam behind the propeller: two streams run into one between these
CHURN_BOIL = 0.25        # m: how high the boiling water heaves (the app's JET_BOIL)

FAST = (0.45, 0.9)       # Froude number (hull length): the pattern goes from Kelvin's to the narrow V between these
FAST_TRANSVERSE = 0.15   # share of the transverse waves left for a fast boat
FAST_SIGMA = 0.45        # the V's waves lie within this share of its angle
FAST_GAIN = 0.75         # their share of the height
AMP_PER_LENGTH = 0.045   # the waves are never taller than this x the hull's length (a RIB: 0.4 m)
FAST_MUTE = (0.9, 1.2, 0.85)   # Froude number a … b: the waves inside the V are drawn this much lower (c) – above Fr ~1
                         # a boat leaves two crisp arms, not a fan of parallel stripes (by eye, owner's remark phase 2)
FAST_ARMS = 2.5          # … and the two foam arms that much whiter (x (1 + this))
PLANE = (0.6, 1.0)       # Froude number: the transom runs dry between these (trough, rooster tail)
TROUGH_LEN = (2.0, 4.0)  # x half beam: the trough's length = (a + b * Fr) * hb
TROUGH_DEPTH = 0.30      # x half beam
TROUGH_TAPER = 0.75      # the trough narrows to (1 - this) of the beam where it closes
ROOSTER = (0.55, 1.25, 0.30, 0.45)   # height x hb, centre x trough length, length sigma x trough length, width x hb


def smoothstep(a, b, x):
    x, a, b = np.asarray(x, float), np.asarray(a, float), np.asarray(b, float)
    span = np.where(b == a, 1.0, b - a)
    tt = np.where(b == a, (x >= a).astype(float), np.clip((x - a) / span, 0.0, 1.0))
    return tt * tt * (3.0 - 2.0 * tt)


# ---------------------------------------------------------------------------
# tracks (the interface of the task file: t, x, y, psi, u of the hull's middle, one sample per frame)
# ---------------------------------------------------------------------------

@dataclass
class Track:
    """The hull's middle on the water: ``t`` s, ``x`` ``y`` m, ``psi`` rad from +x (the bow's direction), ``u`` m/s
    along the heading (through the water: the water's frame)."""
    t: np.ndarray
    x: np.ndarray
    y: np.ndarray
    psi: np.ndarray
    u: np.ndarray

    def stern(self, half_length: float):
        return (self.x - half_length * np.cos(self.psi), self.y - half_length * np.sin(self.psi))

    def at(self, time: float):
        """(x, y, psi, u) at ``time`` (straight between the samples)."""
        return tuple(float(np.interp(time, self.t, v)) for v in (self.x, self.y, np.unwrap(self.psi), self.u))


def sail(pieces, dt: float = 0.25, x0: float = 0.0, y0: float = 0.0, psi0: float = 0.0, kn0: float | None = None,
         half_length: float = 0.0, pivot: float = 0.0) -> Track:
    """A track from pieces, sampled every ``dt`` s: ("straight", seconds, knots) · ("turn", degrees to port (+) or
    starboard (-), radius m, knots) · ("speed", seconds, knots at its end – a smooth change) · ("stop", seconds).
    ``pivot``: a ship turns about a point ahead of its middle (share of the half length), so its stern swings out."""
    kn = float(kn0 if kn0 is not None else next((p[-1] for p in pieces if p[0] in ("straight", "turn")), 0.0))
    ts, us, rs = [0.0], [kn * KNOT], [0.0]        # time, speed, turn rate
    for p in pieces:
        if p[0] == "straight":
            n = max(int(round(p[1] / dt)), 1)
            kn = float(p[2])
            ts += [ts[-1] + dt * (i + 1) for i in range(n)]
            us += [kn * KNOT] * n
            rs += [0.0] * n
        elif p[0] == "turn":
            kn = float(p[3])
            v = kn * KNOT
            dur = abs(math.radians(p[1])) * p[2] / max(v, 1e-6)
            n = max(int(round(dur / dt)), 1)
            ease = min(n // 4, int(8.0 / dt))     # the rudder goes over in ~8 s
            w = np.full(n, math.radians(p[1]) / (n * dt))
            if ease > 1:
                ramp = np.linspace(0.0, 1.0, ease + 2)[1:-1]
                w[:ease] *= ramp
                w[-ease:] *= ramp[::-1]
                w *= math.radians(p[1]) / (w.sum() * dt)
            ts += [ts[-1] + dt * (i + 1) for i in range(n)]
            us += [v] * n
            rs += list(w)
        elif p[0] == "speed":
            n = max(int(round(p[1] / dt)), 1)
            f = smoothstep(0.0, 1.0, (np.arange(n) + 1.0) / n)
            v0, kn = us[-1], float(p[2])
            ts += [ts[-1] + dt * (i + 1) for i in range(n)]
            us += list(v0 + (kn * KNOT - v0) * f)
            rs += [0.0] * n
        elif p[0] == "stop":
            n = max(int(round(p[1] / dt)), 1)
            kn = 0.0
            ts += [ts[-1] + dt * (i + 1) for i in range(n)]
            us += [0.0] * n
            rs += [0.0] * n
        else:
            raise ValueError(p[0])
    t, u, r = np.array(ts), np.array(us), np.array(rs)
    psi = psi0 + np.concatenate([[0.0], np.cumsum((r[1:] + r[:-1]) / 2 * np.diff(t))])
    # the pivot point moves along the heading; the middle lies behind it
    px = x0 + np.concatenate([[0.0], np.cumsum((u[1:] * np.cos(psi[1:]) + u[:-1] * np.cos(psi[:-1])) / 2 * np.diff(t))])
    py = y0 + np.concatenate([[0.0], np.cumsum((u[1:] * np.sin(psi[1:]) + u[:-1] * np.sin(psi[:-1])) / 2 * np.diff(t))])
    off = pivot * half_length
    x = px - off * (np.cos(psi) - math.cos(psi0))
    y = py - off * (np.sin(psi) - math.sin(psi0))
    return Track(t, x, y, psi, u)


# ---------------------------------------------------------------------------
# the passage map
# ---------------------------------------------------------------------------

@dataclass
class PassageMap:
    x0: float                 # the water-frame place of texel (0, 0)'s CORNER
    y0: float
    texel: float
    reach: float
    last: np.ndarray          # (H, W, 4) float32: d, T, s, U
    first: np.ndarray | None  # the same of the oldest passage; None: the track never comes back near itself
    s: np.ndarray             # the (thinned) polyline it was made from: arc length …
    t_in: np.ndarray          # … the time the stern arrived at each vertex …
    t_out: np.ndarray         # … and left it (later after a stop)
    px: np.ndarray
    py: np.ndarray
    pu: np.ndarray
    seconds: float = 0.0
    pa: np.ndarray | None = None   # the path's direction at each vertex (rad)
    info: dict = field(default_factory=dict)

    @property
    def shape(self):
        return self.last.shape[:2]

    def uv(self, x, y):
        """Texture coordinates (0 … 1) of water-frame points."""
        h, w = self.shape
        return (np.asarray(x, float) - self.x0) / (w * self.texel), (np.asarray(y, float) - self.y0) / (h * self.texel)

    def read(self, x, y, layer: str = "last"):
        """(d, T, s, U) at water-frame points, read as the shader's Image Texture does: Linear, EXTEND."""
        img = self.last if layer == "last" else self.first
        h, w = self.shape
        fx = (np.asarray(x, float) - self.x0) / self.texel - 0.5
        fy = (np.asarray(y, float) - self.y0) / self.texel - 0.5
        ix, iy = np.floor(fx).astype(int), np.floor(fy).astype(int)
        ax, ay = (fx - ix)[..., None], (fy - iy)[..., None]
        cx0, cx1 = np.clip(ix, 0, w - 1), np.clip(ix + 1, 0, w - 1)
        cy0, cy1 = np.clip(iy, 0, h - 1), np.clip(iy + 1, 0, h - 1)
        v = ((img[cy0, cx0] * (1 - ax) + img[cy0, cx1] * ax) * (1 - ay)
             + (img[cy1, cx0] * (1 - ax) + img[cy1, cx1] * ax) * ay)
        return v[..., 0], v[..., 1], v[..., 2], v[..., 3]

    def s_at(self, time):
        """The stern's arc length at ``time`` (the keyed channel ``s_now``)."""
        return np.interp(time, self._tt, self._ss)

    def megabytes(self) -> float:
        n = self.last.nbytes + (self.first.nbytes if self.first is not None else 0)
        return n / 1e6


def thin_track(t, x, y, u, step: float = 2.0, tol: float = 0.02, extend: float = 0.0):
    """The stern's track as a polyline with as few vertices as it needs: resampled every ``step`` m of arc length,
    then vertices dropped while the path stays within ``tol`` m and its time and speed within ``tol`` (s, m/s) of
    straight lines. A stop keeps one vertex with two times (arrived, left). ``extend``: metres added straight ahead
    of the end at the last speed (the water beside the hull at the last frame: the bow's waves).
    Returns (s, px, py, t_in, t_out, pu, pa) – pa = the path's own direction at each vertex (rad; a chord round
    a bend points a little off it) – and the full-rate (time, arc length) table."""
    t, x, y, u = (np.asarray(v, float) for v in (t, x, y, u))
    seg = np.hypot(np.diff(x), np.diff(y))
    s_full = np.concatenate([[0.0], np.cumsum(seg)])
    total = float(s_full[-1])
    if total < 1e-6:
        raise ValueError("the track has no length")
    n = max(int(math.ceil(total / step)), 1)
    sg = np.linspace(0.0, total, n + 1)
    stops = s_full[1:][(seg < 1e-9) & (np.diff(t) > 0)]       # a stop gets a vertex of its own (two times)
    if len(stops):
        sg = np.unique(np.concatenate([sg, np.unique(np.round(stops, 6))]))
        sg = sg[np.concatenate([[True], np.diff(sg) > 1e-6])]
        n = len(sg) - 1
    # first and last sample at each arc length (a stop: a run of equal s)
    lo = np.searchsorted(s_full, sg, side="left")
    lo = np.clip(lo, 1, len(s_full) - 1)
    f = np.where(s_full[lo] > s_full[lo - 1], (sg - s_full[lo - 1]) / np.maximum(s_full[lo] - s_full[lo - 1], 1e-12), 1.0)
    f = np.clip(f, 0.0, 1.0)
    px = x[lo - 1] + (x[lo] - x[lo - 1]) * f
    py = y[lo - 1] + (y[lo] - y[lo - 1]) * f
    t_in = t[lo - 1] + (t[lo] - t[lo - 1]) * f
    pu = u[lo - 1] + (u[lo] - u[lo - 1]) * f
    hi = np.searchsorted(s_full, sg, side="right") - 1          # the last sample still at or before this arc length
    hi = np.clip(hi, 0, len(s_full) - 2)
    still = s_full[hi + 1] - s_full[hi] > 1e-12
    f2 = np.where(still, (sg - s_full[hi]) / np.maximum(s_full[hi + 1] - s_full[hi], 1e-12), 0.0)
    t_out = np.maximum(t[hi] + (t[hi + 1] - t[hi]) * np.clip(f2, 0.0, 1.0), t_in)
    t_in[0], t_out[0] = t[0], t_out[0]
    t_out[-1] = max(t_in[-1], t_out[-1])
    pa = np.arctan2(np.gradient(py, sg), np.gradient(px, sg)) if n > 1 else np.full(n + 1, math.atan2(py[-1] - py[0], px[-1] - px[0]))
    # greedy thinning: keep a vertex when dropping it would bend the path, the time or the speed
    keep = [0]
    i = 0
    stopv = (t_out - t_in) > 1e-6
    while i < n:
        j = min(i + 2, n)
        best = i + 1
        while j <= n:
            k = np.arange(i + 1, j)
            if len(k) == 0:
                break
            if stopv[k].any():
                break
            w = (sg[k] - sg[i]) / (sg[j] - sg[i])
            ex = px[i] + (px[j] - px[i]) * w - px[k]
            ey = py[i] + (py[j] - py[i]) * w - py[k]
            et = t_out[i] + (t_in[j] - t_out[i]) * w - t_in[k]
            eu = pu[i] + (pu[j] - pu[i]) * w - pu[k]
            if max(np.abs(ex).max(), np.abs(ey).max(), np.abs(et).max(), np.abs(eu).max()) > tol:
                break
            best = j
            if j == n:
                break
            j = min(j + max(1, (j - i) // 2), n)  # (grows: a straight leg becomes one segment in ~log steps)
        keep.append(best)
        i = best
    keep = np.array(keep)
    s, px, py, t_in, t_out, pu, pa = (v[keep] for v in (sg, px, py, t_in, t_out, pu, pa))
    if extend > 0.0:
        ex, ey = math.cos(pa[-1]), math.sin(pa[-1])
        ln = 1.0
        v = max(float(pu[-1]), 0.05)
        s = np.append(s, s[-1] + extend)
        px = np.append(px, px[-1] + ex / ln * extend)
        py = np.append(py, py[-1] + ey / ln * extend)
        t_in = np.append(t_in, t_out[-1] + extend / v)
        t_out = np.append(t_out, t_out[-1] + extend / v)
        pu = np.append(pu, pu[-1])
        pa = np.append(pa, pa[-1])
    return (s, px, py, t_in, t_out, pu, pa), (t, s_full)


def comes_back(px, py, s, reach: float) -> bool:
    """The polyline comes within 2 x ``reach`` of a part of itself that lies more than ~3 x ``reach`` along it away
    (a crossing, a tight circle): then two layers are needed."""
    # sample every ~reach / 3 along it
    n = max(int(s[-1] / (reach / 3.0)), 2)
    sg = np.linspace(0.0, s[-1], n + 1)
    x, y = np.interp(sg, s, px), np.interp(sg, s, py)
    d = np.hypot(x[:, None] - x[None, :], y[:, None] - y[None, :])
    far = np.abs(sg[:, None] - sg[None, :]) > 3.2 * reach
    return bool((d[far] < 2.0 * reach).any()) if far.any() else False


PAST = 1.0            # a texel past a segment's end (between the lines square to the path at its ends) belongs to
                      # the next segment, also where this chord is a hair nearer: metres past count as distance


def _end_tilts(px, py, pa=None):
    """Per segment (tan a, tan b): how far the lines SQUARE TO THE PATH at its two ends lean from square to the
    chord (a left bend +). ``pa`` = the path's direction at the vertices; without it the chords' own halved bends."""
    ex, ey = np.diff(px), np.diff(py)
    ca = np.arctan2(ey, ex)
    if pa is None:
        turn = np.zeros(len(px))
        if len(ca) > 1:
            turn[1:-1] = (np.diff(ca) + np.pi) % (2 * np.pi) - np.pi
        a, b = turn[:-1] / 2.0, turn[1:] / 2.0
    else:
        pa = np.asarray(pa, float)
        a = (ca - pa[:-1] + np.pi) % (2 * np.pi) - np.pi
        b = (pa[1:] - ca + np.pi) % (2 * np.pi) - np.pi
    return np.tan(np.clip(a, -1.3, 1.3)), np.tan(np.clip(b, -1.3, 1.3))


def _along(u, v, L, ta, tb):
    """Where along a segment (0 … 1, not clipped) a point belongs: its place between the two lines square to the
    path at the segment's ends (u along the chord, v to port, both m; ta, tb from ``_end_tilts``). On a straight path that is the foot of the
    perpendicular; round a bend it is the place on the arc, so the time and the arc length read off the polyline do
    not jump from one chord to the next (a jump of chord x distance / radius: 1.3 m at 100 m beside a 300 m turn
    with 4 m chords)."""
    return (u - v * ta) / np.maximum(L - v * (ta + tb), 0.05 * L)


def _scan(order, grid, px, py, s, t_in, t_out, pu, pa, x0, y0, h, reach_c, lock: bool):
    """One pass over the segments in ``order``: per texel the nearest point of the FIRST passage met in that order
    (``lock``) or of the nearest passage of all (not ``lock``)."""
    H, W = grid
    best = np.full((H, W), np.inf, np.float32)
    out = np.zeros((H, W, 4), np.float32)
    locked = np.zeros((H, W), bool) if lock else None
    bestd = np.full((H, W), np.inf, np.float32) if lock else None        # the distance itself of the one taken
    seen = np.full((H, W), -10, np.int32) if lock else None
    xs = x0 + (np.arange(W) + 0.5) * h
    ys = y0 + (np.arange(H) + 0.5) * h
    tas, tbs = _end_tilts(px, py, pa)
    for n, k in enumerate(order):
        ax, ay, bx, by = px[k], py[k], px[k + 1], py[k + 1]
        ex, ey = bx - ax, by - ay
        L2 = ex * ex + ey * ey
        if L2 < 1e-12:
            continue
        i0 = max(int((min(ax, bx) - reach_c - x0) / h), 0)
        i1 = min(int((max(ax, bx) + reach_c - x0) / h) + 1, W)
        j0 = max(int((min(ay, by) - reach_c - y0) / h), 0)
        j1 = min(int((max(ay, by) + reach_c - y0) / h) + 1, H)
        if i1 <= i0 or j1 <= j0:
            continue
        rx = (xs[i0:i1] - ax)[None, :]
        ry = (ys[j0:j1] - ay)[:, None]
        f = np.clip((rx * ex + ry * ey) / L2, 0.0, 1.0)
        qx, qy = rx - f * ex, ry - f * ey
        dist = np.sqrt(qx * qx + qy * qy).astype(np.float32)
        L = math.sqrt(L2)
        fa = _along((rx * ex + ry * ey) / L, (ex * ry - ey * rx) / L, L, tas[k], tbs[k])
        key = dist + (PAST * L * np.maximum(np.maximum(fa - 1.0, -fa), 0.0)).astype(np.float32)
        fa = np.clip(fa, 0.0, 1.0)
        b = best[j0:j1, i0:i1]
        inside = dist <= reach_c
        if lock:
            lk = locked[j0:j1, i0:i1]
            sn = seen[j0:j1, i0:i1]
            had = np.isfinite(b)
            bd = bestd[j0:j1, i0:i1]
            lk |= had & ((dist > bd + HYST[0] + HYST[1] * bd) | (inside & (sn < n - 1)))
            take = inside & ~lk & (key < b)
            sn[inside] = n
            bd[take] = dist[take]
        else:
            take = inside & (key < b)
        if not take.any():
            continue
        b[take] = key[take]
        side = np.where(ex * ry - ey * rx >= 0.0, 1.0, -1.0)
        o = out[j0:j1, i0:i1]
        ft = fa[take]
        o[take, 0] = (dist * side)[take]
        o[take, 1] = t_out[k] + (t_in[k + 1] - t_out[k]) * ft
        o[take, 2] = s[k] + (s[k + 1] - s[k]) * ft
        o[take, 3] = pu[k] + (pu[k + 1] - pu[k]) * ft
    none = ~np.isfinite(best)
    out[none, 0] = SENTINEL * (reach_c)
    return out, none


def passage_map(t, x, y, u, texel: float = 1.0, reach: float = REACH, step: float | None = None,
                extend: float = 0.0, layers: str = "auto") -> PassageMap:
    """The passage map of a stern's track (module docstring). ``layers``: "auto" (two only when the track comes back
    near itself), "one", "two"."""
    t0 = _time.perf_counter()
    (s, px, py, t_in, t_out, pu, pa), (tt, ss) = thin_track(t, x, y, u, step or max(2.0 * texel, 1.0), extend=extend)
    reach_c = reach + 2.0 * texel                 # worked out a little further than the fields reach: no mixed texels
    pad = reach_c + 2.0 * texel                   # + a border of "no passage" texels (the texture is read EXTEND)
    x0, y0 = px.min() - pad, py.min() - pad
    W = int(math.ceil((px.max() + pad - x0) / texel))
    H = int(math.ceil((py.max() + pad - y0) / texel))
    nseg = len(s) - 1
    two = layers == "two" or (layers == "auto" and comes_back(px, py, s, reach_c))
    args = (px, py, s, t_in, t_out, pu, pa, x0, y0, texel, reach_c)
    sentinel = SENTINEL * reach                    # (the same number whatever the texel)
    if two:
        last, none = _scan(range(nseg - 1, -1, -1), (H, W), *args, lock=True)
        first, _n = _scan(range(nseg), (H, W), *args, lock=True)
        same = np.abs(first[..., 1] - last[..., 1]) < 1e-3
        if same.all():
            first = None
        else:
            first[same, 0] = sentinel               # one passage only: nothing in the older layer
            first[none, 0] = sentinel
    else:
        last, none = _scan(range(nseg), (H, W), *args, lock=False)
        first = None
    last[none, 0] = sentinel
    m = PassageMap(float(x0), float(y0), float(texel), float(reach), last, first, s, t_in, t_out, px, py, pu)
    m._tt, m._ss = tt, ss
    m.pa = pa
    m._uu = np.asarray(u, float)
    m.seconds = _time.perf_counter() - t0
    m.info = {"segments": int(nseg), "width": int(W), "height": int(H), "layers": 2 if first is not None else 1,
              "length_m": float(s[-1]), "seconds": round(m.seconds, 3), "megabytes": round(m.megabytes(), 2)}
    return m


def exact(px, py, s, t_in, t_out, pu, x, y, reach: float = REACH, pa=None):
    """Brute force for the tests: for points (x, y) the list of passages – local minima of the distance along the
    polyline, a new one when the distance has risen by the hysteresis – each (d signed, T, s, U). Returns
    (first, last) arrays (N, 4); NaN d where the track never comes within ``reach``."""
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
    first = np.full((len(x), 4), np.nan)
    last = np.full((len(x), 4), np.nan)
    tas, tbs = _end_tilts(px, py, pa)
    for i, (qx, qy) in enumerate(zip(x, y)):
        ax, ay, bx, by = px[:-1], py[:-1], px[1:], py[1:]
        ex, ey = bx - ax, by - ay
        L2 = np.maximum(ex * ex + ey * ey, 1e-12)
        f = np.clip(((qx - ax) * ex + (qy - ay) * ey) / L2, 0.0, 1.0)
        dx, dy = qx - ax - f * ex, qy - ay - f * ey
        true = np.hypot(dx, dy)
        L = np.sqrt(L2)
        f = _along(((qx - ax) * ex + (qy - ay) * ey) / L, (ex * (qy - ay) - ey * (qx - ax)) / L, L,
                   tas, tbs)
        dist = true + PAST * L * np.maximum(np.maximum(f - 1.0, -f), 0.0)
        f = np.clip(f, 0.0, 1.0)
        side = np.where(ex * (qy - ay) - ey * (qx - ax) >= 0.0, 1.0, -1.0)
        vals = np.stack([true * side, t_out[:-1] + (t_in[1:] - t_out[:-1]) * f, s[:-1] + (s[1:] - s[:-1]) * f,
                         pu[:-1] + (pu[1:] - pu[:-1]) * f], axis=1)

        def scan(order):
            best, bk, prev_in, bd = np.inf, -1, -10, np.inf
            for n, k in enumerate(order):
                dk = true[k]
                if bk >= 0 and (dk > bd + HYST[0] + HYST[1] * bd or (dk <= reach and prev_in < n - 1)):
                    break
                if dk <= reach:
                    prev_in = n
                    if dist[k] < best:
                        best, bk, bd = dist[k], k, dk
            return bk
        kf, kl = scan(range(len(dist))), scan(range(len(dist) - 1, -1, -1))
        if kf >= 0:
            first[i] = vals[kf]
        if kl >= 0:
            last[i] = vals[kl]
    return first, last


# ---------------------------------------------------------------------------
# the vessel's numbers
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Hull:
    """What the wake needs of a vessel: ``length`` at the waterline, ``hb`` half beam (m), ``props`` = (distance
    ahead of the transom, distance to port of the middle line, diameter) of every propeller that pushes ahead (m),
    ``foam_fade`` = the sea's Foam fade (s)."""
    length: float = 120.0
    hb: float = 13.5
    props: tuple = ()
    foam_fade: float = 4.0

    def froude(self, U):
        return np.asarray(U, float) / math.sqrt(G * self.length)


def wake_angle(fr):
    """Half angle (rad) of the V of the largest waves at hull-length Froude number ``fr``: Kelvin's 19.47° up to
    Fr ~ 0.59, then 1 / (2 sqrt(2 pi) Fr) (Moisy & Rabaud 2014)."""
    fr = np.maximum(np.asarray(fr, float), 1e-6)
    return np.minimum(KELVIN, 1.0 / (2.0 * math.sqrt(2.0 * math.pi) * fr))


# ---------------------------------------------------------------------------
# the fields (each "before the texture"); d, T, s, U as read from the map; t, s_now = now
# ---------------------------------------------------------------------------

def edge(d, reach: float = REACH):
    return 1.0 - smoothstep(EDGE * reach, reach, np.abs(d))


def speed_on(U):
    return smoothstep(SPEED_ON[0], SPEED_ON[1], np.asarray(U, float) / KNOT)


def half_width(age, U, hull: Hull):
    """Half width (m) of the turbulent wake ``age`` s after the stern passed at ``U`` m/s."""
    xe = np.maximum(np.asarray(U, float) * np.maximum(age, 0.0), 1e-3)
    return hull.hb * np.maximum(1.0, WIDTH_C * (xe / hull.hb) ** WIDTH_P)


def foam_tau(U, hull: Hull):
    kn = np.maximum(np.asarray(U, float) / KNOT, FOAM_TAU[2])
    return (FOAM_TAU[0] + FOAM_TAU[1] / kn) * hull.foam_fade / 4.0


def _gate(d, age, U):
    return np.where(age > 0.0, 1.0, 0.0) * edge(d) * speed_on(U)


def band_distance(d, age, wob=0.0):
    """|d| as the bands see it: the edge wanders by ``wob`` metres (the shader's noise; 0 in the middle of its
    range), grown in over WOBBLE[1] s."""
    return np.maximum(np.abs(d) + np.asarray(wob, float) * np.clip(np.maximum(age, 0.0) / WOBBLE[1], 0.0, 1.0), 0.0)


def foam(d, age, U, hull: Hull, wob=0.0):
    """White foam (0 … 1): the band of the turbulent wake, fading in tens of seconds."""
    w = half_width(age, U, hull)
    band = 1.0 - smoothstep(FOAM_BAND[0] * w, FOAM_BAND[1] * w, band_distance(d, age, wob))
    xe = np.asarray(U, float) * np.maximum(age, 0.0)
    near = FOAM_NEAR[0] + (1.0 - FOAM_NEAR[0]) * smoothstep(0.0, FOAM_NEAR[1] * hull.hb, xe)
    return band * near * np.exp(-np.maximum(age, 0.0) / foam_tau(U, hull)) * _gate(d, age, U)


def foam_late(age, U, hull: Hull):
    """How much the lace's threshold has risen (the foam breaks into patches with age)."""
    return np.clip(np.maximum(age, 0.0) / (FOAM_LATE[0] * foam_tau(U, hull)), 0.0, 1.0) * FOAM_LATE[1]


def bubbles(d, age, U, hull: Hull, wob=0.0):
    """The lighter turquoise (0 … 1): fine bubbles under the surface, strongest in the middle of the track."""
    w = half_width(age, U, hull)
    band = 1.0 - smoothstep(BUB_BAND[0] * w, BUB_BAND[1] * w, band_distance(d, age, wob))
    a = np.maximum(age, 0.0)
    life = BUB_NEAR[0] * np.exp(-a / BUB_NEAR[1]) + BUB_FAR[0] * np.exp(-a / BUB_FAR[1])
    return band * life * _gate(d, age, U)


def slick(d, age, U, hull: Hull, wob=0.0):
    """The calm, glassy band (0 … 1): short waves damped, for minutes."""
    w = half_width(age, U, hull)
    band = 1.0 - smoothstep(SLICK_BAND[0] * w, SLICK_BAND[1] * w, band_distance(d, age, wob))
    return SLICK_FULL * band * np.exp(-np.maximum(age, 0.0) / SLICK_TAU) * _gate(d, age, U)


def arms(d, xs, age, U, hull: Hull):
    """The thin foam arms of the V (0 … ARM_FOAM), ``xs`` = s_now - s metres behind the stern along the path."""
    xp = np.maximum(xs, 0.0)
    ta = np.tan(wake_angle(hull.froude(U)))
    arm_d = np.abs(np.abs(d) - (hull.hb + xp * ta))
    core = 1.0 - smoothstep(0.0, ARM_WIDTH[0] + ARM_WIDTH[1] * xp, arm_d)
    return ARM_FOAM * core * np.exp(-np.maximum(age, 0.0) / (0.7 * foam_tau(U, hull))) * _gate(d, age, U) \
        * np.where(xs > 0.0, 1.0, 0.0)


def kelvin_amp(U, hull: Hull):
    U = np.asarray(U, float)
    return np.minimum(np.minimum(0.012 * U * U, 0.8), AMP_PER_LENGTH * hull.length)


KELVIN_NOW = (0.5, 3.0)  # knots NOW: the pattern fades out when the vessel slows down to a stop


def kelvin_now(knots_now):
    return smoothstep(KELVIN_NOW[0], KELVIN_NOW[1], knots_now)


def kelvin2(xb, y, U, hull: Hull):
    """Height (m) of the vessel's waves ``xb`` m behind the BOW along the path and ``y`` off it: the app's Kelvin
    pattern (``core/vessel_work.kelvin``) below Froude number FAST[0]; above it the transverse waves fade and the
    divergent ones gather in the narrow V at ``wake_angle``."""
    xb, y, U = np.asarray(xb, float), np.abs(np.asarray(y, float)), np.asarray(U, float)
    kn = U / KNOT
    v2 = np.maximum(U * U, 1e-4)
    k0 = G / v2
    xp = np.maximum(xb, 1e-3)
    ta = y / xp
    disc = 1.0 - 8.0 * ta * ta
    inside = smoothstep(0.0, 0.12, disc)
    q = np.sqrt(np.maximum(disc, 0.0))
    tc = np.maximum(ta, 1e-3)
    tt, td = 2.0 * tc / (1.0 + q), (1.0 + q) / (4.0 * tc)
    pt = k0 * np.sqrt(1.0 + tt * tt) * (xp + y * tt)
    pd = k0 * np.sqrt(1.0 + td * td) * (xp + y * td)
    fade = np.sqrt(20.0 / (20.0 + xp)) * np.exp(-xp / (80.0 + 30.0 * kn))
    fr = hull.froude(U)
    narrow = smoothstep(FAST[0], FAST[1], fr)
    tp = np.tan(wake_angle(fr))
    wt = 0.6 * (1.0 - (1.0 - FAST_TRANSVERSE) * narrow)
    wd_slow = 0.4 * smoothstep(0.1, 0.4, ta * math.sqrt(8.0))
    z = (ta - tp) / (FAST_SIGMA * tp)
    wd_fast = FAST_GAIN * np.exp(-z * z)
    wd = wd_slow + (wd_fast - wd_slow) * narrow
    h = kelvin_amp(U, hull) * fade * inside * (wt * np.cos(pt) + wd * np.cos(pd))
    return np.where(xb > 0.0, h, 0.0) * smoothstep(0.1, 0.6, kn)


def churn(d, xs, load, hull: Hull):
    """The propellers' boiling water (0 … 1) ``xs`` m behind the stern along the path, ``d`` off it; ``load`` 0 … 1
    (the propellers' load sailing ahead). Two streams run into one a few beams aft."""
    d, xs = np.asarray(d, float), np.asarray(xs, float)
    beam = 2.0 * hull.hb
    out = np.zeros(np.broadcast(d, xs).shape)
    for (ahead, port, dia) in hull.props:
        xp = xs + ahead                            # metres behind the propeller
        xq = np.maximum(xp, 0.0)
        merge = 1.0 - smoothstep(CHURN_MERGE[0] * beam, CHURN_MERGE[1] * beam, xq)
        q = np.abs(d - port * merge)
        w = CHURN_WIDTH[0] * dia + CHURN_WIDTH[1] * xq
        rise = smoothstep(0.0, CHURN_RISE * dia, xp)
        along = np.exp(-xq / ((CHURN_LEN[0] + CHURN_LEN[1] * load) * beam))
        across = 1.0 - smoothstep(0.45 * w, w, q)
        out = np.maximum(out, rise * along * across)
    return np.clip(load, 0.0, 1.0) * out * np.where(xs > 0.0, 1.0, 0.0)


def fast_mute(U, hull: Hull):
    """What is left of the wave pattern's height behind a very fast boat (1 … 1 - FAST_MUTE[2])."""
    return 1.0 - FAST_MUTE[2] * smoothstep(FAST_MUTE[0], FAST_MUTE[1], hull.froude(U))


def fast_arms(U, hull: Hull):
    """How much whiter the V's two foam arms are behind a very fast boat (1 … 1 + FAST_ARMS)."""
    return 1.0 + FAST_ARMS * smoothstep(FAST_MUTE[0], FAST_MUTE[1], hull.froude(U))


def planing(U, hull: Hull):
    return smoothstep(PLANE[0], PLANE[1], hull.froude(U))


def trough(d, xs, U, hull: Hull):
    """Height (m, <= 0 in the hollow, > 0 in the rooster tail) of the water behind a planing boat's transom, and the
    white of the rooster tail (0 … 1): (height, white)."""
    d, xs, U = np.abs(np.asarray(d, float)), np.asarray(xs, float), np.asarray(U, float)
    p = planing(U, hull)
    fr = hull.froude(U)
    Lt = (TROUGH_LEN[0] + TROUGH_LEN[1] * fr) * hull.hb
    xp = np.maximum(xs, 0.0)
    f = np.clip(xp / Lt, 0.0, 1.0)
    wt = hull.hb * (1.0 - TROUGH_TAPER * f)
    hollow = -TROUGH_DEPTH * hull.hb * (1.0 - f) * (1.0 - smoothstep(0.55 * wt, 1.05 * wt, d))
    zr = (xp - ROOSTER[1] * Lt) / (ROOSTER[2] * Lt)
    zd = d / (ROOSTER[3] * hull.hb)
    tail = np.exp(-zr * zr - zd * zd)
    on = np.where(xs > 0.0, 1.0, 0.0) * p
    return (hollow + ROOSTER[0] * hull.hb * tail) * on, tail * on


def all_fields(m: PassageMap, x, y, t: float, hull: Hull, load: float = 0.0, layer: str = "last") -> dict:
    """Every field at water-frame points at time ``t``, from one layer of the map (the shader takes the larger of the
    two layers for foam, bubbles and slick; the waves from the layer the bow has reached)."""
    d, T, s, U = m.read(x, y, layer)
    age = t - T
    s_now = float(m.s_at(t))
    xs = s_now - s
    out = {"d": d, "age": age, "xs": xs, "U": U,
           "foam": foam(d, age, U, hull), "bubbles": bubbles(d, age, U, hull), "slick": slick(d, age, U, hull),
           "arms": arms(d, xs, age, U, hull), "late": foam_late(age, U, hull),
           "kelvin": kelvin2(xs + hull.length, d, U, hull) * edge(d) * kelvin_now(np.interp(t, m._tt, m._uu) / KNOT),
           "churn": churn(d, xs, load, hull) * edge(d) * np.where(age > 0, 1.0, 0.0)}
    th, tw = trough(d, xs, U, hull)
    out["trough"], out["rooster"] = th * edge(d), tw * edge(d)
    return out
