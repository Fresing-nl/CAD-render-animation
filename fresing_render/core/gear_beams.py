"""Spreader beams, lifting frames, beam clamps, hand hoists and the crane's hook block as they are really made (task 0825c)
– plain Python + NumPy, metres, no Blender. ``core/lifting_shapes`` hands ``spreader``, ``beam_clamp``, ``hoist`` and
``crane_hook_block`` over to this module: the same names, arguments and named points as before.

* A **spreader beam** is a wide-flange steel section (HE-B, EN 10365) with end plates, stiffeners at its padeyes, padeyes
  welded on, a rated-load plate, its WLL in big letters and warning stripes at the ends. The section is the smallest that
  carries the bending of its load (``section_for``: design factor 3 on the yield of S355) between its padeyes; where the
  padeyes leave too little height for one, a section welded from three plates.
* A **frame** is two such beams with cross beams bolted between them; padeyes that lie between the two beams get a cross
  beam under them.
* The padeyes' holes lie where the points say (x, y **and z**), so nothing has to be stretched afterwards.

Pieces, looks and levels: the kit of ``core/gear_hardware`` (``tasks/0825/GEAR-KIT.md``). Sizes and where they come from:
``tasks/0825/SIZES.md``. The forms are invented, no maker's. The drawn section is a picture, never a check of a beam.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from . import gear_hardware as HW
from . import lifting_shapes as SH

NEAR, FAR = HW.NEAR, HW.FAR
BODY, FITTING, WELD, PLATE, INK = range(5)
G = 9.81
ALLOWED = 355e6 / 3.0              # Pa: S355's yield ÷ 3 (the design factor of ASME B30.20, SIZES.md)
SLENDER = 50.0                     # a beam is at least this part of its length wide (a proportion: it must not buckle)
CLEAR = 1.69                       # x the size scale: a hole over the flange, so that its shackle turns free of it (a lug's rule)

# HE-B sections, mm: height -> width, web, flange, root radius (SIZES.md)
HEB = {100: (100, 6, 10, 12), 120: (120, 6.5, 11, 12), 140: (140, 7, 12, 12), 160: (160, 8, 13, 15), 180: (180, 8.5, 14, 15),
       200: (200, 9, 15, 18), 220: (220, 9.5, 16, 18), 240: (240, 10, 17, 21), 260: (260, 10, 17.5, 24), 280: (280, 10.5, 18, 24),
       300: (300, 11, 19, 27), 320: (300, 11.5, 20.5, 27), 340: (300, 12, 21.5, 27), 360: (300, 12.5, 22.5, 27),
       400: (300, 13.5, 24, 27), 450: (300, 14, 26, 27), 500: (300, 14.5, 28, 27), 550: (300, 15, 29, 27), 600: (300, 15.5, 30, 27)}


# ---------------------------------------------------------------------------------------------------------------------
# sections

@dataclass(frozen=True)
class Section:
    """An H section (m): height, width, web, flange, root radius; ``name`` "HEB 220" or "welded 280 x 300"."""
    h: float
    b: float
    tw: float
    tf: float
    r: float
    name: str = ""

    @property
    def area(self) -> float:
        return 2 * self.b * self.tf + (self.h - 2 * self.tf) * self.tw + (4 - math.pi) * self.r ** 2

    @property
    def modulus(self) -> float:
        """The section modulus about its strong axis (m3), the root fillets left out (up to 4 % less than the tables')."""
        d = self.h - 2 * self.tf
        return (self.b * self.h ** 3 - (self.b - self.tw) * d ** 3) / 6.0 / self.h

    @property
    def mass_per_m(self) -> float:
        return 7850.0 * self.area


def heb(size: int) -> Section:
    b, tw, tf, r = HEB[size]
    return Section(size / 1000, b / 1000, tw / 1000, tf / 1000, r / 1000, f"HEB {size}")


def section_for(moment: float, push: float, length: float, most: float = 9.0, wide: float = 0.0, least: float = 0.0) -> Section:
    """The smallest HE-B that carries ``moment`` (Nm) and ``push`` (N along it) over ``length``, at most ``most`` high and at
    least ``wide`` wide and ``least`` high; else three plates welded to an H: thicker, then wider, then – where there is
    room – higher, up to a sixth of the length. Between two holes that leave no room for a beam strong enough it stays the strongest that fits."""
    wide = max(wide, min(length / SLENDER, 0.2))

    def holds(s):
        return moment / s.modulus + push / s.area <= ALLOWED
    for k in HEB:
        s = heb(k)
        if s.h <= most + 1e-9 and s.b >= wide and s.h >= least - 1e-9 and holds(s):
            return s
    h = min(most, max(wide if wide > 0.3 else 0.6, least))           # (wide only for its padeyes' sake: as high as wide)
    top = min(most, max(h, 0.6, length / 6))
    b, tf = max(wide, min(0.62 * h, 0.3)), max(0.006, 0.05 * h)
    while True:
        s = Section(h, b, max(0.005, 0.55 * tf), tf, 0.0, f"welded {h * 1000:.0f} x {b * 1000:.0f}")
        if holds(s):
            return s
        if tf < 0.10 * h - 1e-9:
            tf = min(0.10 * h, 1.1 * tf)
        elif b < 0.7 * h - 1e-9:
            b = min(0.7 * h, 1.05 * b)
        elif h < top - 1e-9:
            h = min(top, 1.05 * h)
        elif b < h - 1e-9:
            b = min(h, 1.05 * b)
        elif tf < 0.16 * h - 1e-9:
            tf = min(0.16 * h, 1.1 * tf)
        else:
            return s


def h_beam(s: Section, length: float, lv: int = NEAR) -> SH.Mesh:
    """An H section along x, its middle at 0, z up; the root fillets round, the flanges' edges a little broken."""
    z1, w = -s.h / 2 + s.tf, s.tw / 2
    if lv == FAR:
        low = [(s.b / 2, -s.h / 2), (s.b / 2, z1), (w, z1)]
        k = 2                                                        # the point where the web's strip begins
    else:
        g = min(0.0015, 0.2 * s.tf)
        r = max(s.r, 0.0)
        low = [(s.b / 2 - g, -s.h / 2), (s.b / 2, -s.h / 2 + g), (s.b / 2, z1 - g), (s.b / 2 - g, z1), (w + r, z1)]
        k = 4
        if r > 1e-6:
            low += [(w + r * (1 - math.sin(a)), z1 + r * (1 - math.cos(a))) for a in np.radians((22.5, 45.0, 67.5, 90.0))]
    R = np.array(low + [(y, -z) for y, z in low[::-1]])
    n = len(R)
    ring = np.vstack([R, R[::-1] * [-1, 1]])                         # up on y > 0, down on the other side
    q = 2 * n
    V = np.vstack([np.column_stack([np.full(q, x), ring]) for x in (-length / 2, length / 2)])
    T = HW._grid(2, q, False)
    left = [q - 1 - i for i in range(n)]                             # the mirror point of R[i]
    foot = list(range(k + 1)) + [left[i] for i in range(k, -1, -1)]  # the lower flange, seen whole from its first point
    cap = [(foot[0], foot[i], foot[i + 1]) for i in range(1, len(foot) - 1)]
    for i in range(k, n - 1 - k):
        cap += [(i, i + 1, left[i + 1]), (i, left[i + 1], left[i])]
    head = [n - 1 - i for i in range(k + 1)] + [left[n - 1 - i] for i in range(k, -1, -1)]
    cap += [(head[0], head[i + 1], head[i]) for i in range(1, len(head) - 1)]
    cap = np.array(cap)
    a = V[cap[:, 1]] - V[cap[:, 0]]
    good = np.cross(a, V[cap[:, 2]] - V[cap[:, 0]])[:, 0] > 0        # all one way
    cap = np.where(good[:, None], cap, cap[:, ::-1])
    side = V[T[:, 0]]
    N = np.cross(V[T[:, 1]] - side, V[T[:, 2]] - side)
    T = T if float(np.einsum("ij,ij->", N, side)) > 0 else T[:, ::-1]
    T = np.vstack([T, cap[:, ::-1], cap + q])
    return HW.crisp(SH.Mesh(V, np.ascontiguousarray(T, np.int64), look=np.full(len(T), BODY, np.int8)))


def _across(x: float = 0.0, y: float = 0.0, z: float = 0.0) -> np.ndarray:
    """4 x 4: a plate made in the x-z plane stands across a beam along x (its thickness along x)."""
    return SH.rot((0, 0, 1), math.pi / 2, (x, y, z))


@HW._made_once
def _oblong(w: float, h: float, t: float, lv: int, hole: float = 0.0, look: int = BODY) -> SH.Mesh:
    r = min(0.008, 0.1 * min(w, h))
    if lv == FAR:
        o = np.array([(w, h), (-w, h), (-w, -h), (w, -h)]) / 2
        return HW.plate(o, t, hole, 0.0, look)
    return HW.plate(HW._rounded(w, h, r, 3), t, hole, min(0.0015, 0.2 * t), look)


_stripes = HW._made_once(HW.stripes)


def _bead(ends, leg: float, out, most: int = 8) -> SH.Mesh:
    """A straight weld between two points, light: its ripples are the look's (``gear_hardware.bead``)."""
    return HW.bead(ends, leg, False, FAR, out, most)


# ---------------------------------------------------------------------------------------------------------------------
# a spreader's padeye: as ``gear_hardware.padeye`` without its base, its foot as far under the hole as the beam is

@HW._made_once
def padeye(s: float, eye: float, lv: int = NEAR, half: float = 0.0, plain: bool = False) -> SH.Mesh:
    """A padeye (size scale ``s`` = ``lifting_shapes._wll_scale``) welded on a flange: the flange at 0, z out of it, the
    hole's middle at ``eye``; the plate in the x-z plane, the pin along y. Hole, plate and cheeks as ``padeye(wll)``'s.
    ``half``: half its foot's length (0: ``foot_half``); ``plain``: fewer triangles, for a beam with many of them."""
    near = lv == NEAR
    hole, R, t, leg = 0.682 * s, 2.4 * s, 1.3 * s, 0.34 * s
    half = half or foot_half(s, eye)
    outline = HW._lug_outline(R, eye, half, lv)
    if near:                                                         # (its round top needs fewer points than its sides' ends)
        keep = np.ones(len(outline), bool)
        on = np.abs(np.hypot(outline[:, 0], outline[:, 1]) - R) < 1e-9
        i = np.where(on)[0][1:-1]
        keep[i[np.arange(len(i)) % 3 != 1]] = False
        outline = outline[keep]
    sink = 0.02 * s                                                  # (its foot a hair in the flange: no gap, no shared face)
    low = outline[:, 1] < -eye + 1e-9
    outline = np.where(low[:, None], outline - [0, sink], outline)
    parts = [HW.plate(outline, t, hole, 0.09 * s if near else 0.0).moved(SH._at(0, 0, eye))]
    ck, ct = 1.55 * s, 0.6 * s
    a = np.linspace(0, 2 * math.pi, 18 if near else 8, endpoint=False)
    c = np.stack([np.cos(a), np.sin(a)], 1)
    for y in (-1, 1):
        parts.append(HW.plate(c * ck, ct + 0.02 * s, hole, 0.08 * s if near and not plain else 0.0).moved(
            SH._at(0, y * (t + ct - 0.02 * s) / 2, eye)))
        if near and not plain:
            ring = np.stack([c[:, 0] * ck, np.full(len(c), y * t / 2), eye + c[:, 1] * ck], 1)
            parts.append(HW._fillet(ring, np.tile([0.0, y, 0.0], (len(c), 1)), np.column_stack([c[:, 0], 0 * a, c[:, 1]]),
                                    0.85 * leg, True, FAR))
    if near:
        parts.append(HW._foot_weld(half, t, 0.0, leg, FAR if plain else lv, 0.09 * s, HW._lean(outline)))
    return HW._ready(parts, {"eye": (0, 0, eye)})


def foot_half(s: float, eye: float) -> float:
    """Half the length of a padeye's foot: wider when it stands tall."""
    return 2.75 * s + 0.3 * max(0.0, eye - 3.0 * s)


# ---------------------------------------------------------------------------------------------------------------------
# the spreader

@dataclass
class Beam:
    """One beam of a spreader: its middle and its way (unit, in plan), its length and section."""
    at: tuple
    way: tuple
    length: float
    section: Section
    z: float
    stops: tuple = ()               # where a padeye stands on it (m from its middle)
    closed: tuple = ()              # where a cross beam comes against it: (m from its middle, side, its width)
    kind: str = "beam"              # "beam", "side" (a frame's) or "cross"

    def M(self) -> np.ndarray:
        d = np.array([*self.way, 0.0])
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = d, (-d[1], d[0], 0.0), (0, 0, 1), (*self.at, self.z)
        return M


@dataclass
class Layout:
    beams: list
    eyes: list                      # (x, y, the flange's z, the hole's height over it, +1 up / -1 down, half its foot)
    scale: float                    # the padeyes' size scale
    top: float
    bottom: float

    @property
    def main(self) -> Section:
        return self.beams[0].section


def _bending(pulls) -> float:
    """The largest bending moment (Nm) of a beam under ``pulls`` [(m along it, N up)]; what does not balance is left to its ends."""
    p = sorted((float(x), float(f)) for x, f in pulls)
    if len(p) < 2:
        return 0.0
    f0 = sum(f for _x, f in p)
    m0 = sum(x * f for x, f in p)
    a, b = p[0][0], p[-1][0]
    if b - a > 1e-6:                                                 # (padeyes that share alike do not always balance)
        fb = -(m0 - a * f0) / (b - a)
        p = p + [(a, -f0 - fb), (b, fb)]
    best = 0.0
    for x, _f in p:
        best = max(best, abs(sum(f * (x - q) for q, f in p if q < x)))
    return best


def _z(p):
    return float(p[2]) if len(p) > 2 and p[2] is not None and math.isfinite(p[2]) else None


def layout(bottom, wll_t: float = 10.0, top=None, padeye_t: float | None = None) -> Layout:
    """The beams and padeyes of a spreader from its holes (``lifting_shapes.spreader``'s arguments)."""
    B = [list(p) for p in (bottom or [])] or [[-0.5, 0.0], [0.5, 0.0]]
    wll_t = max(float(wll_t), 0.05)
    s = SH._wll_scale(padeye_t if padeye_t else wll_t * 0.6)
    W = wll_t * 1000.0 * G
    b = np.array([p[:2] for p in B], float)
    lo, hi = b.min(0), b.max(0)
    if top:
        T = [list(p) for p in top]
    else:                                                            # two over the outer ones; four over a frame's corners
        frame = (hi - lo)[1] > max(0.2, 12.0 * SH._wll_scale(wll_t))
        T = [[x, y] for x in (lo[0], hi[0]) for y in (lo[1], hi[1])] if frame else \
            [[lo[0] + q * (hi[0] - lo[0]), lo[1] + q * (hi[1] - lo[1])] for q in ((0.15, 0.85) if (hi - lo).max() > 6 * s else (0.5,))]
    t = np.array([p[:2] for p in T], float)
    zb, zt = [_z(p) for p in B], [_z(p) for p in T]
    zb = zb if all(z is not None for z in zb) else None
    zt = zt if all(z is not None for z in zt) else None
    if not top and zb is not None:
        zt = None
    room = 9.0
    if zb is not None and zt is not None:
        gap = min(zt) - max(zb)
        if gap < 0.35 * (2 * CLEAR + 1.5) * s:                       # holes that say nothing about its height
            zb = zt = None
        else:                                                        # (close together: smaller padeyes, the holes where they are)
            s = min(s, gap / (2 * CLEAR + 1.5))
            room = gap - 2 * CLEAR * s

    # which way: along the longer way, or a line that lies askew
    A = np.vstack([b, t])
    span = A.max(0) - A.min(0)
    mid = (A.max(0) + A.min(0)) / 2
    u = np.array([1.0, 0.0]) if span[0] >= span[1] - 1e-9 else np.array([0.0, 1.0])
    if len(A) > 1 and span.max() > 1e-6:
        C = A - A.mean(0)
        w, v = np.linalg.eigh(C.T @ C)
        d = v[:, 1] * (1.0 if v[:, 1] @ u >= 0 else -1.0)
        if np.abs(C @ np.array([-d[1], d[0]])).max() < 0.25 * s and np.abs(C @ d).max() > 4 * s:
            u = d
            mid = A.mean(0) + d * ((C @ d).max() + (C @ d).min()) / 2
    n = np.array([-u[1], u[0]])
    ux, uy = abs(u[0]), abs(u[1])
    L = (np.vstack([t, b]) - mid) @ np.stack([u, n], 1)              # every hole along and across the beams, the top ones first
    F = np.r_[np.full(len(t), W / len(t)), np.full(len(b), -W / len(b))]
    x0, x1 = L[:, 0].min(), L[:, 0].max()
    push = 0.29 * W                                                  # (top slings at 30 degrees press the beam together)
    foot = 2.75 * s                                                  # (a padeye's plate runs along x, whichever way the beam runs)
    across = 2 * (foot * uy + 1.25 * s * ux) + 0.9 * s               # the flange a padeye needs on a beam along u, on a cross beam
    turned = 2 * (foot * ux + 1.25 * s * uy) + 0.9 * s

    got = _frame(L, F, x0, x1, s, room, push, across, turned, foot * uy + 1.25 * s * ux + 0.3 * s)
    if got is None:                                                  # one line of holes: one beam, its flange as wide as they need
        y0, y1 = L[:, 1].min(), L[:, 1].max()
        sec = section_for(_bending(list(zip(L[:, 0], F))), push, x1 - x0, room, across + y1 - y0)
        on = [sec] * len(L)
        lines, bars, rows = [(y0 + y1) / 2], [], [np.ones(len(L), bool)]
    else:
        sec, lines, rows, bars = got
        on = [sec] * len(L)
        for _x, c, mine in bars:
            for i in mine:
                on[i] = c
    zc = 0.0
    if zb is not None:
        zc = (min(zt) + max(zb)) / 2 if zt is not None else max(zb) + 3 * s + sec.h / 2
    zs = [*(zt or [None] * len(t)), *(zb or [None] * len(b))]
    ways = [1] * len(t) + [-1] * len(b)
    crossed = {i for _x, _c, mine in bars for i in mine}
    eyes, most = [], foot
    P = np.vstack([t, b])
    for i, (x, y) in enumerate(P):
        face = zc + ways[i] * on[i].h / 2
        eye = ways[i] * (zs[i] - face) if zs[i] is not None else 3 * s + (sec.h - on[i].h) / 2
        over = ux if i in crossed else uy                            # how much of its foot lies across its beam
        half = foot_half(s, eye)
        if over > 0.05:
            line = next((q for q, c, mine in bars if i in mine), 0.0) if i in crossed else \
                lines[int(np.argmin([abs(L[i, 1] - q) for q in lines]))]
            off = abs(L[i, 0 if i in crossed else 1] - line)
            half = min(half, (on[i].b / 2 - off - 0.4 * s - 1.25 * s * (1 - over)) / over)
        if i in crossed and uy > 0.05:                               # (nor past the end of its cross beam)
            reach = (lines[1] - lines[0] - sec.b) / 2 - abs(L[i, 1] - sum(lines) / 2)
            half = min(half, (reach - 0.3 * s - 1.25 * s * ux) / uy)
        near = [abs(x - q[0]) for k, q in enumerate(P) if k != i and ways[k] == ways[i] and 1e-6 < abs(x - q[0]) and abs(y - q[1]) < 2.6 * s]
        half = max(2.45 * s, min([half, *(0.5 * d - 0.3 * s for d in near)]))
        if i not in crossed:
            most = max(most, half)
        eyes.append((float(x), float(y), face, float(eye), ways[i], float(half)))

    beams = []
    half = float(x1 - x0) / 2 + max(most * ux + 1.25 * s * uy + 0.5 * sec.h, 0.08)
    xm = (x0 + x1) / 2
    for k, (y, row) in enumerate(zip(lines, rows)):
        beams.append(Beam(tuple(mid + u * xm + n * y), tuple(u), 2 * half, sec, zc, _places(L[row, 0] - xm),
                          tuple((x - xm, 1 if k == 0 else -1, min(c.b, sec.b * 1.2)) for x, c, _m in bars), "side" if bars else "beam"))
    if bars:
        ym = sum(lines) / 2
        for x, c, mine in bars:
            beams.append(Beam(tuple(mid + u * x + n * ym), tuple(n), float(lines[1] - lines[0]) - sec.b, c, zc,
                              _places(L[mine, 1] - ym) if mine else (), (), "cross"))
    want = float(SH._wll_scale(wll_t * 0.6)) * 3.0                   # ("top" / "bottom" say where a hole lies: this far from it)
    hole = [np.mean([e[2] + e[4] * e[3] for e in eyes if e[4] == q]) for q in (1, -1)]
    return Layout(beams, eyes, s, float(hole[0] - want), float(hole[1] + want))


def _places(x) -> tuple:
    return tuple(sorted({round(float(q), 6) for q in x}))


def _frame(L, F, x0, x1, s, room, push, across, turned, along):
    """(the side beams' section, their two lines, which holes stand on each, [(x, section, its holes)] of the cross beams) of
    a frame over the holes ``L`` (m along, across) with their pulls ``F``; None when one beam does. ``across`` / ``turned``:
    the flange a padeye needs on a side beam / a cross beam, ``along``: how far its foot reaches along a cross beam."""
    y = L[:, 1]
    if np.ptp(y) <= max(0.25 * s, 0.02):
        return None
    lo, hi = float(y.min()), float(y.max())                          # (a row: the holes from the outermost one inwards to lo / hi)
    for _ in range(2 * len(y) + 2):
        rows = [y <= lo + 1e-9, y >= hi - 1e-9]
        lines = [(y.min() + lo) / 2, (y.max() + hi) / 2]
        wide = across + max(lo - y.min(), y.max() - hi)
        if (rows[0] & rows[1]).any() or lines[1] - lines[0] - wide <= 0.12:
            return None
        between = [i for i in range(len(y)) if not rows[0][i] and not rows[1][i]]
        bars = _bars(L, F, between, lines, s, room, turned)
        reach = lines[1] - lines[0]
        loads = []
        for k in (0, 1):
            q = [(L[i, 0], F[i]) for i in np.where(rows[k])[0]]
            for x, _c, mine in bars:
                q += [(x, F[i] * abs(y[i] - lines[1 - k]) / reach) for i in mine]
            loads.append(_bending(q))
        side = section_for(max(loads), push / 2, x1 - x0, room, wide, max((c.h for _x, c, _m in bars), default=0.0))
        if reach - side.b <= 0.12:
            return None
        edge = [lines[0] + side.b / 2 + along, lines[1] - side.b / 2 - along]
        short = [i for i in between if y[i] < edge[0] or y[i] > edge[1]]
        if not short:
            break
        for i in short:                                              # no room for its foot beside the side beam: on it
            if y[i] - lines[0] <= lines[1] - y[i]:
                lo = max(lo, float(y[i]))
            else:
                hi = min(hi, float(y[i]))
    fits = [k for k in HEB if k / 1000 <= 0.55 * side.h]              # the ones that only hold the two together: half as high
    spare = heb(max(fits)) if fits else heb(100) if side.h >= 0.1 else section_for(0.0, 0.0, reach, side.h)
    for x in [x0, x1] + [(x0 + x1) / 2] * int(x1 - x0 > 3.0):
        if all(abs(x - q) > 0.75 * (c.b + spare.b) for q, c, _m in bars):
            bars.append((float(x), spare, []))
    return side, lines, rows, bars


def _bars(L, F, between, lines, s, room, turned) -> list:
    """[(x, section, its holes)]: the cross beams under the holes ``between`` the side beams; two that would touch are one."""
    groups = [[i] for i in sorted(between, key=lambda i: L[i, 0])]

    def bar(g):
        x = L[g, 0]
        q = [(L[i, 1], F[i]) for i in g]
        f, reach = sum(p for _y, p in q), lines[1] - lines[0]
        m = sum((a - lines[0]) * p for a, p in q) / reach
        return (float((x.min() + x.max()) / 2), section_for(_bending(q + [(lines[0], m - f), (lines[1], -m)]), 0.0, reach, room,
                                                            turned + float(np.ptp(x))), list(g))
    while True:
        bars = [bar(g) for g in groups]
        for k in range(len(bars) - 1):
            if bars[k + 1][0] - bars[k][0] < (bars[k][1].b + bars[k + 1][1].b) / 2 + max(2 * s, 0.05):
                groups[k:k + 2] = [groups[k] + groups[k + 1]]
                break
        else:
            return bars


def _stiffener(s: Section, x: float, side: int, t: float, lv: int, welds: int) -> list:
    """A plate between the flanges on one side of the web at ``x`` (in the beam's frame)."""
    return [_stiffener_at_0(s, side, t, lv, welds).moved(SH._at(x, 0, 0))]


@HW._made_once
def _stiffener_at_0(s: Section, side: int, t: float, lv: int, welds: int) -> SH.Mesh:
    x = 0.0
    w = (s.b - s.tw) / 2 - 0.02 * s.b
    h = s.h - 2 * s.tf + 0.002
    c = min(max(1.15 * s.r, 0.12 * w), 0.4 * w)
    y = side * (s.tw / 2 + w / 2 - 0.0005)
    o = np.array([(w / 2, h / 2), (-w / 2 + c, h / 2), (-w / 2, h / 2 - c), (-w / 2, -h / 2 + c), (-w / 2 + c, -h / 2), (w / 2, -h / 2)])
    o = o if side > 0 else o[::-1] * [-1, 1]
    out = [HW.plate(o, t, 0.0, 0.0 if lv == FAR else min(0.001, 0.2 * t)).moved(_across(x, y))]
    if lv == FAR or not welds:
        return out[0]
    leg = max(0.004, 0.5 * t)
    zf = s.h / 2 - s.tf
    for k in (-1, 1):
        xk = x + k * t / 2
        out.append(_bead([(xk, side * s.tw / 2, -zf + c), (xk, side * s.tw / 2, zf - c)], leg, (k, side, 0), 9))
        if welds > 1:
            for q in (-1, 1):
                out.append(_bead([(xk, side * (s.tw / 2 + c), q * zf), (xk, side * (s.b / 2 - 0.03 * s.b), q * zf)], leg, (k, 0, -q), 7))
    return HW._whole(out)


def _end(s: Section, x: float, k: int, lv: int, welds: int) -> list:
    """The end plate at ``x`` (``k`` -1 / 1: which end), its warning stripes outside and its welds to web and flanges."""
    return [_end_at_0(s, k, lv, welds).moved(SH._at(x, 0, 0))]


@HW._made_once
def _end_at_0(s: Section, k: int, lv: int, welds: int) -> SH.Mesh:
    x = 0.0
    t = max(0.008, 0.045 * s.h)
    edge = max(0.004, 0.025 * s.h)
    w, h = s.b + 2 * edge, s.h + 2 * edge
    out = [_oblong(w, h, t, lv).moved(_across(x + k * (t / 2 - 0.0005)))]
    face = x + k * (t - 0.0005)
    st = _stripes(0.94 * w, 0.94 * h, 0.55 * h, 0.0006 if lv == NEAR else 0.002)
    out.append(st.moved(_across(face) if k > 0 else SH.rot((0, 0, 1), -math.pi / 2, (face, 0, 0))))
    if lv == FAR or not welds:
        return HW._whole(out)
    leg = max(0.004, 0.4 * t)
    zf = s.h / 2 - s.tf - s.r
    for side in (-1, 1):
        out.append(_bead([(x, side * s.tw / 2, -zf), (x, side * s.tw / 2, zf)], leg, (-k, side, 0), 9))
        out.append(_bead([(x, -s.b / 2, side * s.h / 2), (x, s.b / 2, side * s.h / 2)], min(leg, edge), (-k, 0, side), 9))
    return HW._whole(out)


def _joint(s: Section, c: Section, x: float, side: int, wide: float, lv: int) -> list:
    """What a side beam needs where a cross beam ``c`` comes against it: a plate that closes the space between its flanges,
    flush with their edges, and the bolts' nuts behind it."""
    t = 0.7 * c.tf + 0.004
    h = s.h - 2 * s.tf + 0.002
    y = side * (s.b / 2 - t / 2 - 0.0002)
    return [_oblong(wide * 1.12, h, t, lv).moved(SH._at(x, y, 0))]


def _cross_ends(b: Beam, s: Section, lv: int, welds: int) -> list:
    """A cross beam's two end plates with their bolts and welds, in its own frame."""
    return [_cross_ends_of(b.section, b.length, s, lv, welds)]


@HW._made_once
def _cross_ends_of(c: Section, length: float, s: Section, lv: int, welds: int) -> SH.Mesh:
    out = []
    t = 0.8 * c.tf + 0.004
    d = min(0.030, max(0.010, 0.11 * c.b))                           # the bolts
    h = min(s.h, c.h + 0.0 if c.h > 0.9 * s.h else c.h + 0.3 * c.b)
    w = 1.06 * c.b
    for k in (-1, 1):
        x = k * (length / 2)
        out.append(_oblong(w, h, t, lv).moved(_across(x - k * (t / 2 - 0.0001))))
        if lv == FAR:
            continue
        inner = x - k * (t - 0.0001)
        zs = [q * (c.h / 2 - c.tf - 1.6 * d) for q in (-1, 1)]
        if zs[1] < 0.9 * d:
            zs = [0.0]
        for y in (-1, 1):
            for z in zs:
                m = HW.hexagon(1.5 * d, 0.62 * d, NEAR)
                out.append(m.moved(HW.along((-k, 0, 0), (inner, y * (c.tw / 2 + 0.55 * (c.b - c.tw) / 2), z))))
        if welds:
            leg = max(0.004, 0.45 * c.tf)
            zf = c.h / 2 - c.tf - c.r
            for side in (-1, 1):
                out.append(_bead([(inner, side * c.tw / 2, -zf), (inner, side * c.tw / 2, zf)], leg, (-k, side, 0), 7))
            if h > c.h + 2.2 * leg:
                for side in (-1, 1):
                    out.append(_bead([(inner, -c.b / 2, side * c.h / 2), (inner, c.b / 2, side * c.h / 2)], leg, (-k, 0, side), 7))
    return HW._whole(out)


def _words(b: Beam, wll_t: float, span: str, lv: int, sides, plated: bool) -> list:
    """The WLL in big letters and the rated-load plate on the web, in the longest free field between the stiffeners."""
    if lv == FAR:
        return []
    s = b.section
    left, right = (b.length / 2 if at is None else at[0] - 0.02 for at in _striped(b))
    x = np.array([-left, *b.stops, right])
    k = int(np.argmax(np.diff(x) - 1e-6 * np.abs(x[:-1] + x[1:])))
    room = 0.9 * (x[k + 1] - x[k])
    mid = (x[k] + x[k + 1]) / 2
    clear = s.h - 2 * s.tf - 2 * s.r
    text = f"WLL {wll_t:g} t"
    big = min(0.6 * clear, 0.24)
    m = HW.letters(text, big, 0.0012)
    pw = min(1.25 * clear, 0.30, 0.3 * room)
    wide = float(np.ptp(m.verts[:, 0]))
    need = wide + 0.45 * pw + pw
    f = min(1.0, room / max(need, 1e-9))
    if f < 0.25 or clear < 0.03:
        return []
    out = []
    for side in sides:
        M = SH.rot((0, 0, 1), 0.0 if side < 0 else math.pi, (mid, side * s.tw / 2, 0))
        out.append(m.moved(M @ SH._at(-0.5 * f * 1.45 * pw, 0, 0) @ np.diag([f, 1, f, 1])))
        if plated and side == sides[0]:
            p = HW.load_plate([text, span], f * pw, lv)
            out.append(p.moved(M @ SH._at(0.5 * f * (wide + 0.45 * pw), 0, 0)))
    return out


def _striped(b: Beam) -> list:
    """[(from, to)] of the warning stripes on the web at the beam's two ends (m from its middle, outwards): between the last
    stiffener and the end plate, no longer than half as long again as they are high."""
    s, out = b.section, []
    clear = s.h - 2 * s.tf - 2 * s.r - 0.01
    for k in (-1, 1):
        z = b.length / 2 - 0.012
        a = max(max((k * x for x in b.stops), default=0.0) + max(0.008, 0.4 * s.tf) + 0.012, z - 1.5 * clear, 0.7 * z)
        out.append((a, z) if clear >= 0.03 and z - a >= 1.2 * clear else None)       # (in a short pocket: stray bits of black)
    return out


def _end_stripes(b: Beam, lv: int, sides) -> list:
    """Warning stripes on the web beside the end plates."""
    s, out = b.section, []
    for k, at in zip((-1, 1), _striped(b)):
        if at is None:
            continue
        m = HW.stripes(at[1] - at[0], s.h - 2 * s.tf - 2 * s.r - 0.01, 0.55 * s.h, 0.0006 if lv == NEAR else 0.002)
        for side in sides:
            out.append(m.moved(SH.rot((0, 0, 1), 0.0 if side < 0 else math.pi, (k * (at[0] + at[1]) / 2, side * s.tw / 2, 0))))
    return out


def _key(points):
    return None if points is None or not len(points) else tuple(tuple(round(float(x), 6) for x in p[:3] if x is not None) for p in points)


@HW.close_up
def spreader(bottom, wll_t: float = 10.0, top=None, padeye_t: float | None = None, lv: int = NEAR, rated: bool = True) -> SH.Mesh:
    """A spreader beam or frame (m) from its padeyes' holes (``lifting_shapes.spreader``). ``rated`` False: its WLL is not
    known, so nothing on it says one."""
    return HW._copy(_spreader(_key(bottom), round(float(wll_t), 6), _key(top), None if not padeye_t else round(float(padeye_t), 6),
                              int(lv), bool(rated)))


@lru_cache(maxsize=24)
def _spreader(bottom, wll_t, top, padeye_t, lv, rated) -> SH.Mesh:
    q = layout(bottom, wll_t, top, padeye_t)
    parts = []
    welds = 2 if len(q.eyes) <= 5 else 1 if len(q.eyes) <= 8 else 0
    main = q.beams[0].section
    frame = len(q.beams) > 1
    x, y = np.ptp(np.array([p[:2] for p in bottom or ((-0.5, 0.0), (0.5, 0.0))], float), axis=0)
    span = f"{x:.3g} x {y:.3g} m" if frame else f"SPAN {math.hypot(x, y):.3g} m"
    crosses = [b for b in q.beams if b.kind == "cross"]
    for i, b in enumerate(q.beams):
        s, mine = b.section, []
        mine.append(h_beam(s, b.length, lv))
        t = max(0.008, 0.4 * s.tf)
        if b.kind == "cross":
            mine += _cross_ends(b, main, lv, welds)
            for x in b.stops:
                for side in (-1, 1):
                    mine += _stiffener(s, x, side, t, lv, 0)
        else:
            out = (1, -1) if not frame else ((-1,) if i == 0 else (1,))       # the web's faces one sees from outside
            for k in (-1, 1):
                mine += _end(s, k * b.length / 2, k, lv, welds)
            for (x, side, wide), c in zip(b.closed, crosses):
                mine += _joint(s, c.section, x, side, wide, lv)
            for x in b.stops:
                for side in (-1, 1):
                    if any(side == g and abs(x - a) < (wide + t) for a, g, wide in b.closed):
                        continue
                    mine += _stiffener(s, x, side, t, lv, welds if side in out else 0)
            mine += _end_stripes(b, lv, out)
            if rated:
                mine += _words(b, wll_t, span, lv, out[::-1] if not frame else out, i == 0)
        parts += [m.moved(b.M()) for m in mine]
    turn = SH.rot((1, 0, 0), math.pi)
    plain = len(q.eyes) + len(crosses) > 11
    for x, y, face, eye, way, half in q.eyes:
        m = padeye(q.scale, eye, lv, half, plain)
        parts.append(m.moved(SH._at(x, y, face) if way > 0 else SH._at(x, y, face) @ turn))
    m = HW._whole([p for p in parts if len(p.tris)])
    m.points = {"top": np.array([0.0, 0.0, q.top]), "bottom": np.array([0.0, 0.0, q.bottom])}
    return m


# ---------------------------------------------------------------------------------------------------------------------
# hoists, beam clamp, hook block

SEAT = 0.23                     # a hook's bowl touches a bar this much of its size over its own 0 (``lifting_shapes.hook_seat``)


def hook_size(wll_t: float) -> float:
    """``gear_hardware.hook``'s size for a hoist's hook: a bowl of 37 mm at 0.75 t, 57 mm at 3 t (SIZES.md)."""
    return 0.035 * max(float(wll_t), 0.05) ** 0.31


def falls_of(wll_t: float, kind: str = "chain_hoist") -> int:
    """How many falls of load chain a hoist has, as the app's own list (``lifting_hoist.HOISTS``)."""
    if wll_t <= 3.2:
        return 1
    return 2 if kind == "lever_hoist" or wll_t <= 7.5 else max(2, 2 * int(round(wll_t / 5.0)))


def _hull(points) -> np.ndarray:
    """The outline round points (k, 2), once round, the ones on a straight side left out."""
    P = np.asarray(sorted({(round(float(a), 9), round(float(b), 9)) for a, b in points}))

    def turn(a, b, c):
        return (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])

    def half(Q):
        out = []
        for p in Q:
            while len(out) > 1 and turn(out[-2], out[-1], p) <= 1e-10:
                out.pop()
            out.append(p)
        return out[:-1]
    return np.array(half(P) + half(P[::-1]))


def _ring(r: float, n: int, at=(0.0, 0.0), phase: float = 0.0) -> np.ndarray:
    a = np.linspace(0, 2 * math.pi, n, endpoint=False) + phase
    return np.stack([at[0] + r * np.cos(a), at[1] + r * np.sin(a)], 1)


def _way(points, radii, step: float = 18.0) -> np.ndarray:
    """A way through ``points`` (k, 2) with its corners rounded by ``radii`` (one per corner between the ends)."""
    P = [np.asarray(p, float) for p in points]
    out = [P[0]]
    for a, p, b, r in zip(P, P[1:], P[2:], radii):
        u, v = (a - p) / np.linalg.norm(a - p), (b - p) / np.linalg.norm(b - p)
        ang = math.acos(max(-1.0, min(1.0, float(u @ v))))
        cut = min(r / math.tan(ang / 2), 0.49 * np.linalg.norm(a - p), 0.49 * np.linalg.norm(b - p))
        k = max(2, int(math.ceil((180.0 - math.degrees(ang)) / step)))
        for t in np.linspace(0, 1, k + 1):                           # (a parabola: near enough to a round bend)
            out.append((1 - t) ** 2 * (p + u * cut) + 2 * t * (1 - t) * p + t * t * (p + v * cut))
    return np.array(out + [P[-1]])


def _y(at=(0.0, 0.0, 0.0), sign: int = 1) -> np.ndarray:
    return HW.along((0, sign, 0), at)


def _wheel(r: float, w: float, lv: int, groove: float = 0.12, look: int = BODY, n: int = 0) -> SH.Mesh:
    """A sheave or chain wheel round z, its middle at 0: rims, a round groove, a hub that stands out."""
    k = n or (32 if lv == NEAR else 10)
    if lv == FAR:
        return HW.turned([(0, -w / 2), (r, -w / 2), (r, w / 2), (0, w / 2)], k, look)
    g = groove * r
    p = [(0, -0.62 * w), (0.30 * r, -0.62 * w), (0.30 * r, -0.36 * w), (0.74 * r, -0.36 * w), (0.80 * r, -w / 2), (0.98 * r, -w / 2),
         (r, -0.42 * w), (r - 0.55 * g, -0.22 * w), (r - g, 0.0), (r - 0.55 * g, 0.22 * w), (r, 0.42 * w), (0.98 * r, w / 2),
         (0.80 * r, w / 2), (0.74 * r, 0.36 * w), (0.30 * r, 0.36 * w), (0.30 * r, 0.62 * w), (0, 0.62 * w)]
    return HW.turned(p, k, look)


def _bag(w: float, d: float, h: float, t: float, lv: int) -> SH.Mesh:
    """A chain bag of cloth, open at the top: its rim's middle at 0, hanging down -z, ``w`` x ``d`` at the rim."""
    k = 3 if lv == NEAR else 2

    def ring(f, g, z):
        o = HW._rounded(w * f - 2 * g, d * f - 2 * g, 0.28 * min(w, d) * f, k)
        return np.column_stack([o, np.full(len(o), z)])
    rows = [ring(0.60, t, -0.97 * h), ring(0.86, t, -0.80 * h), ring(0.97, t, -0.45 * h), ring(1.0, t, 0.0),
            ring(1.05, 0, 0.004), ring(1.05, 0, -0.10 * h), ring(1.0, 0, -0.12 * h), ring(0.99, 0, -0.45 * h), ring(0.90, 0, -0.80 * h),
            ring(0.66, 0, -h)]
    return HW.loft(rows, False, None, INK)


def _links(points, d: float, look: int = FITTING, start: int = 0) -> list:
    """Chain links (pitch 3 d) along a way of points (k, 3), every other one turned."""
    P = np.asarray(points, float)
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(1, int(s[-1] / (3 * d)))
    m = SH.chain_link(d)
    m.look = np.full(len(m.tris), look, np.int8)
    out = []
    for i in range(n):
        a, b = (np.array([np.interp(q * 3 * d, s, P[:, k]) for k in range(3)]) for q in (i, i + 1))
        z = (b - a) / max(np.linalg.norm(b - a), 1e-9)
        M = HW.along(z, (a + b) / 2)
        out.append(m.moved(M @ SH.rot((0, 0, 1), math.pi / 2 * ((i + start) % 2))))
    return out


@HW._made_once
@HW.close_up
def hoist(headroom: float, wll_t: float, kind: str = "chain_hoist", lv: int = NEAR, rated: bool = True) -> SH.Mesh:
    """A hand chain hoist's or lever hoist's body with its top hook (m) in the frame of ``lifting_shapes.hoist``: the top
    hook's seat at 0, the body below, the wheels' axle along y. ``points``: "out" (where the load chain leaves), "hand" (the
    hand wheel's middle; ``"grip"`` = its size: how far the hand chain's two falls hang from it) or "lever" (the lever's end)."""
    near, lever = lv == NEAR, kind == "lever_hoist"
    falls = falls_of(wll_t, kind)
    q = wll_t / falls
    D = 0.158 * q ** 0.25 if lever else 0.145 * q ** 0.30            # the housing across (SIZES.md)
    r = hook_size(wll_t)
    chain = 0.0062 * q ** 0.44
    zp = -3.02 * r                                                   # the pin the top hook hangs from
    zc = min(zp - 0.62 * r - 0.30 * D, -0.30 * headroom)             # the wheels' axle
    gap = max(0.075 * D, 0.62 * r)                                   # half the room between the two side plates
    t = max(0.004, 0.035 * D)
    wide = 0.20 * D * max(0, falls // 2 - 1)                         # (more falls: more chain wheels beside each other)
    parts = [HW.hook(r, True, "eye_latch", lv).moved(SH.rot((1, 0, 0), math.pi, (0, 0, SEAT * r)))]
    n = 30 if near else 9
    out = _hull(np.vstack([_ring(0.80 * r, n, (0, zp - zc)), _ring(0.46 * D, n, (-wide, 0)), _ring(0.46 * D, n, (wide, 0))]))
    for s in (-1, 1):
        parts.append(HW.plate(out, t, 0.0, 0.15 * t if near else 0.0).moved(SH._at(0, s * (gap + t / 2), zc)))
    e = gap + t
    pin = 0.30 * r
    parts.append(HW.turned([(0, -e - 0.12 * r), (0.85 * pin, -e - 0.12 * r), (pin, -e - 0.08 * r), (pin, e + 0.08 * r),
                            (0.85 * pin, e + 0.12 * r), (0, e + 0.12 * r)], 16 if near else 6, FITTING, M=_y((0, 0, zp))))
    for x in (-wide, wide) if wide > 0 else (0.0,):
        parts.append(_wheel(0.33 * D, 1.64 * gap, lv, 0.16, FITTING, 20 if near else 8).moved(_y((x, 0, zc))))
    if near:                                                         # the bolts that hold the two plates together
        for a in np.radians((205.0, 335.0, 25.0, 155.0)):
            x, z = 0.40 * D * math.cos(a), 0.40 * D * math.sin(a)
            x += math.copysign(wide, x)
            parts.append(HW.turned([(0, -gap), (0.030 * D, -gap), (0.030 * D, gap), (0, gap)], 8, FITTING, M=_y((x, 0, zc + z))))
            for s in (-1, 1):                                        # (each head on what lies under it: a cover, else the plate)
                on, x1, z1 = 0.030 * D if math.hypot(x, z) < 0.42 * D else 0.0, x, z
                if s < 0 and lever:
                    on, x1, z1 = 0.17 * D, 0.89 * x, 0.89 * z
                parts.append(HW.hexagon(0.085 * D, 0.040 * D).moved(_y((x1, s * (e + on), zc + z1), s)))
    # the gears' cover on +y
    yc = 0.30 * D
    prof = [(0, 0), (0.40 * D, 0), (0.41 * D, 0.012 * D), (0.41 * D, 0.030 * D), (0.375 * D, 0.040 * D), (0.36 * D, 0.55 * yc),
            (0.325 * D, 0.80 * yc), (0.27 * D, 0.90 * yc), (0.16 * D, 0.92 * yc), (0.15 * D, yc), (0.06 * D, 1.02 * yc), (0, 1.02 * yc)]
    parts.append(HW.turned(prof if near else [prof[i] for i in (0, 1, 5, 7, 11)], n + 2 * near, BODY, M=_y((0, e, zc))))
    pts = {"out": (0, 0, zc - 0.50 * D)}
    if lever:                                                        # the brake's cover, the ratchet's head with the lever, the knob
        a = 0.17 * D
        parts.append(HW.turned([(0, 0), (0.42 * D, 0), (0.43 * D, 0.02 * D), (0.43 * D, 0.85 * a), (0.40 * D, a), (0, a)] if near else
                               [(0, 0), (0.42 * D, 0), (0.42 * D, a), (0, a)], n, BODY, M=_y((0, -e, zc), -1)))
        y = -e - a
        b = 0.16 * D
        parts.append(HW.turned([(0, 0), (0.29 * D, 0), (0.30 * D, 0.01 * D), (0.30 * D, b - 0.02 * D), (0.27 * D, b), (0, b)] if near else
                               [(0, 0), (0.29 * D, 0), (0.29 * D, b), (0, b)], n, BODY, M=_y((0, y, zc), -1)))
        L = 0.29 + 0.09 * min(1.0, max(0.0, (q - 0.75) / 0.75))      # the lever (SIZES.md)
        way = [(0, -0.10 * D), (0, -0.30 * D), (0, -0.45 * D), (0, -0.70 * L), (0, -0.71 * L), (0, -L), (0, -L - 0.004)]
        deep = np.array([0.19 * D, 0.17 * D, 0.10 * D, 0.075 * D, 0.075 * D, 0.065 * D, 0.05 * D])
        parts.append(HW.bar(np.array(way) + [0, 0], deep, 0.36 * b * np.ones(7), 3.4, 14 if near else 6).moved(SH._at(0, y - b / 2, zc)))
        parts.append(HW.bar([(0, -0.68 * L), (0, -0.685 * L), (0, -0.99 * L), (0, -1.01 * L), (0, -1.025 * L)],
                            np.array([0.080, 0.105, 0.100, 0.105, 0.080]) * D, np.array([0.40, 0.50, 0.50, 0.52, 0.40]) * b, 2.8,
                            14 if near else 6, look=INK).moved(SH._at(0, y - b / 2, zc)))
        y -= b
        knob = HW.turned([(0, 0), (0.11 * D, 0), (0.11 * D, 0.05 * D), (0.20 * D, 0.06 * D), (0.215 * D, 0.08 * D), (0.215 * D, 0.15 * D),
                          (0.19 * D, 0.17 * D), (0, 0.17 * D)] if near else [(0, 0), (0.2 * D, 0), (0.2 * D, 0.17 * D), (0, 0.17 * D)],
                         24 if near else 8, INK)
        if near:                                                     # (a hand's grips round its rim)
            v = knob.verts
            f = 1 - 0.09 * (np.arange(len(v)) % 3 == 0) * (np.hypot(v[:, 0], v[:, 1]) > 0.17 * D)
            v[:, :2] *= f[:, None]
        parts.append(knob.moved(_y((0, y, zc), -1)))
        pts["lever"] = (0, -e - a - b / 2, zc - 1.025 * L)
        plate_at, plate_w = (0.0, e + 1.02 * yc, zc), 0.24 * D
    else:                                                            # the hand wheel in its hood, open below for the hand chain
        R, b = 0.53 * D, 0.24 * D
        parts.append(HW.turned([(0, 0), (0.41 * D, 0), (0.42 * D, 0.012 * D), (0.42 * D, 0.04 * D), (0.20 * D, 0.045 * D), (0.18 * D, 0.10 * D),
                                (0, 0.10 * D)] if near else [(0, 0), (0.42 * D, 0), (0.42 * D, 0.04 * D), (0, 0.04 * D)], n, BODY, M=_y((0, -e, zc), -1)))
        ym = -e - 0.05 * D - b / 2
        parts.append(_wheel(0.43 * D, 0.55 * b, lv, 0.20, FITTING).moved(_y((0, ym, zc))))
        a = np.radians(np.linspace(-28.0, 208.0, 25 if near else 9))
        rim = np.stack([R * np.cos(a), R * np.sin(a)], 1)
        parts.append(HW.bar(rim, 0.016 * D, b / 2, 6.0, 12 if near else 4, ends=(0.004 * D, 0.004 * D)).moved(SH._at(0, ym, zc)))
        for q_ in np.radians((25.0, 90.0, 155.0)) if near else ():   # what holds the hood to the side plate
            lug = SH.box((0.482 * D, 0, 0), (0.096 * D, 0.09 * D + 0.4 * t, 0.10 * D))
            parts.append(lug.moved(SH._at(0, -e + 0.2 * t - 0.045 * D, zc) @ SH.rot((0, 1, 0), -q_)))
        front = _ring(R + 0.012 * D, 48 if near else 14)
        low = -0.62 * R                                              # (cut off below, over the two falls)
        front[:, 1] = np.maximum(front[:, 1], low)
        parts.append(HW.plate(front, 0.022 * D, 0.0, 0.004 * D if near else 0.0).moved(SH._at(0, ym - b / 2, zc)))
        yf = ym - b / 2 - 0.011 * D
        if near:
            parts.append(HW.turned([(0, 0), (0.33 * D, 0), (0.30 * D, 0.030 * D), (0, 0.034 * D)], 28, BODY, M=_y((0, yf, zc), -1)))
            for x in (-1, 1):                                        # two guides that keep the hand chain on its wheel
                parts.append(HW.bar(_way([(x * 0.485 * D, -0.20 * D), (x * 0.475 * D, -0.47 * D), (x * 0.52 * D, -0.56 * D)], (0.06 * D,)), 0.010 * D, 0.40 * b, 5.0, 8, look=FITTING).moved(SH._at(0, ym, zc)))
            yf -= 0.034 * D
        pts["hand"] = (0, ym, zc)
        pts["grip"] = (0.43 * D * 0.92, ym, zc)
        plate_at, plate_w = (0.0, yf, zc), 0.40 * D
    if near and rated:                                               # its rated-load plate, on the side one looks at
        m = HW.load_plate(f"{wll_t:g} t", plate_w, lv)
        parts.append(m.moved(SH._at(*plate_at) if plate_at[1] < 0 else SH.rot((0, 0, 1), math.pi, plate_at)))
    zo = zc - 0.46 * D                                               # below: the load chain's way out, the slack end beside it
    parts.append(SH.box((0, 0, zo + 0.02 * D), (0.50 * D, 2 * gap + t, 0.12 * D)))
    x = 0.17 * D
    if lever:                                                        # a short slack end with its stop ring
        p = [(x, 0, zo), (x, 0, zo - 15.2 * chain)]
        if near:
            parts += _links(p, chain)
        parts.append(HW.link(4 * chain, 4 * chain, chain, lv, False, (10, 8) if near else (4, 5)).moved(SH._at(x, 0, zo - 17.0 * chain)))
    else:                                                            # the slack chain runs into its bag
        w, d, h = max(0.62 * D, 11 * chain), max(0.44 * D, 9 * chain), 0.85 * D
        xb, zb = 0.46 * D + w / 2, zo - 0.15 * D
        parts.append(_bag(w, d, h, 0.004, lv).moved(SH._at(xb, 0, zb)))
        if near:
            parts += _links([(x, 0, zo), (x + 0.10 * D, 0, zo - 0.07 * D), (xb - 0.30 * w, 0, zb + 0.10 * D), (xb - 0.10 * w, 0, zb + 0.03 * D),
                             (xb, 0, zb - 0.18 * D), (xb, 0, zb - 0.55 * h)], chain)
        for s in (-1, 1):                                            # two straps up to the side plates
            up = _way([(0.36 * D, 0.06 * D + zc), (0.36 * D + 0.25 * w, 0.02 * D + zc), (xb + 0.30 * w, zb - 0.04 * h)], (0.06 * D,))
            parts.append(HW.bar(up, 0.0025, 0.055 * D, 6.0, 6 if near else 4, look=INK).moved(
                SH._at(0, s * min(d / 2 + 0.003, e - 0.05 * D), 0)))
    m = HW._ready(parts, pts)
    return m


def clamp_wll(flange_b: float) -> float:
    """The WLL (t) of the app's own clamp for this flange when nothing says it: 1 t up to 200 mm, 3 t above."""
    return 1.0 if flange_b <= 0.2 else 3.0


@HW._made_once
@HW.close_up
def beam_clamp(flange_b: float, flange_t: float, wll_t: float = 0.0, lv: int = NEAR) -> SH.Mesh:
    """A beam clamp under a flange (m) in the frame of ``lifting_shapes.beam_clamp``: two jaws of two plates each round the
    flange's edges, a spindle that draws them together, a bar at the bottom. ``points`` "eye" = where a hook lies on that bar."""
    near = lv == NEAR
    w = wll_t if wll_t > 0 else clamp_wll(flange_b)
    t = 0.004 + 0.010 * min(1.0, max(0.0, (w - 1.0) / 9.0)) ** 0.8   # the plates' thickness, the bar, the spindle (SIZES.md)
    bar_d = 0.020 + 0.018 * min(1.0, max(0.0, (w - 1.0) / 9.0)) ** 0.9
    sp = 0.75 * bar_d
    rh = hook_size(w)
    C = max(0.050 if w <= 2 else 0.070, 0.76 * rh + 2 * t)           # the jaws across, over the inner plates
    b = flange_b / 2
    strip = 0.50 * bar_d + 0.010                                     # half the plates' width
    zs = -(strip + 0.9 * sp + 0.008)                                 # the spindle, the bar under it (a hook goes between)
    ze = zs - 0.5 * sp - 1.02 * rh - 0.5 * bar_d - 0.010
    grip = min(0.42 * b, 0.030 + 0.012 * w ** 0.5)
    ys = max(0.60 * b, 0.030)
    yo = b + strip + 0.003
    way = _way([(b - grip, flange_t + strip), (yo, flange_t + strip), (yo, -strip), (ys, zs), (0.0, ze)],
               (strip * 1.3, strip * 1.5, strip * 1.2), 15.0 if near else 60.0)
    k = len(way)
    f = np.linspace(0, 1, k)
    deep = strip * (0.72 + 0.28 * HW._ease(f / 0.15)) * (1 + 0.10 * np.exp(-((f - 0.8) / 0.12) ** 2))
    parts = []
    for side in (1, -1):
        off = C / 2 - t / 2 if side > 0 else C / 2 + 0.55 * t + 0.0005
        P = way * [side, 1]
        for x in (-off, off):
            parts.append(HW.bar(P, deep, t / 2, 8.0, 12 if near else 4, ends=(0.004, strip * 0.7)).moved(SH.rot((0, 0, 1), math.pi / 2, (x, 0, 0))))
        o = off + t / 2
        parts.append(HW.turned([(0, -o - 0.004), (0.85 * sp, -o - 0.004), (0.85 * sp, o + 0.004), (0, o + 0.004)], 14 if near else 6, FITTING,
                               M=HW.along((1, 0, 0), (0, side * ys, zs))))      # the nut the spindle turns in
    o = C / 2 + 1.1 * t + 0.0005
    parts.append(HW.turned([(0, -o - 0.35 * bar_d), (0.8 * bar_d, -o - 0.35 * bar_d), (0.8 * bar_d, -o), (bar_d / 2, -o), (bar_d / 2, o),
                            (0.8 * bar_d, o), (0.8 * bar_d, o + 0.35 * bar_d), (0, o + 0.35 * bar_d)] if near else
                           [(0, -o), (bar_d / 2, -o), (bar_d / 2, o), (0, o)], 20 if near else 7, FITTING, M=HW.along((1, 0, 0), (0, 0, ze))))
    y1 = yo + 0.055
    L = y1 + ys + 0.045
    parts.append(HW.thread(sp, L, lv, FITTING, 34).moved(HW.along((0, 1, 0), (0, y1, zs))))
    arm = 0.1075 + 0.03 * min(1.0, (w - 1.0) / 9.0)                  # its handle bar
    hub = [(0, 0), (0.95 * sp, 0), (0.95 * sp, 1.6 * sp), (0, 1.6 * sp)]
    parts.append(HW.turned(hub, 14 if near else 6, FITTING, M=HW.along((0, 1, 0), (0, y1 - 0.002, zs))))
    h = 0.26 * sp
    parts.append(HW.turned([(0, -arm), (1.5 * h, -arm), (1.7 * h, -arm + h), (h, -arm + 2 * h), (h, arm - 2 * h), (1.7 * h, arm - h), (1.5 * h, arm),
                            (0, arm)] if near else [(0, -arm), (h, -arm), (h, arm), (0, arm)], 12 if near else 5, FITTING,
                           M=HW.along((1, 0, 0), (0, y1 + 0.8 * sp, zs))))
    if near:
        p = HW.load_plate(f"{w:g} t", min(1.5 * strip, 0.035), lv) if wll_t > 0 else None
        if p is not None:
            parts.append(p.moved(SH.rot((0, 0, 1), -math.pi / 2, (-(C / 2 + 1.05 * t + 0.0005), -yo + 0.2 * strip, flange_t / 2)) @ SH.rot((0, 1, 0), math.pi / 2)))
    return HW._ready(parts, {"eye": (0, 0, ze + bar_d / 2)})


@HW._made_once
@HW.close_up
def crane_hook_block(wll_t: float, sheaves: int = 2, lv: int = NEAR, rated: bool = True) -> SH.Mesh:
    """A crane's hook block (m) in the frame of ``lifting_shapes.crane_hook_block``: grooved sheaves on one axle between
    guard plates, a trunnion under them, the hook on its nut and bearing in it."""
    near = lv == NEAR
    r = 0.028 * float(max(wll_t, 1.0)) ** 0.4                        # the hook's size: 0.07 m at 10 t, 0.18 m at 100 t
    R = 0.95 * r                                                     # the sheaves (the hook as big as the block)
    n = max(1, int(sheaves))
    w = 0.38 * r
    pack = n * w + (n + 1) * 0.08 * r
    span = max(pack, 1.08 * r)                                       # (at least room for the hook's nut and bearing)
    zc = 3.25 * r + 1.45 * r + 1.15 * R                              # the axle
    zx = zc - 1.5 * R - 0.25 * r                                     # the trunnion
    t = 0.11 * r
    k = 32 if near else 10
    out = _hull(np.vstack([_ring(1.24 * R, k), [(-1.05 * R, zx - zc - 0.42 * r), (1.05 * R, zx - zc - 0.42 * r)],
                           _ring(0.25 * r, 8, (-0.85 * R, zx - zc - 0.40 * r)), _ring(0.25 * r, 8, (0.85 * R, zx - zc - 0.40 * r))]))
    parts = []
    y = [-pack / 2 + 0.08 * r + w / 2 + i * (w + 0.08 * r) for i in range(n)]
    for q in y:
        parts.append(_wheel(R, w, lv, 0.14, FITTING).moved(_y((0, q, zc))))
    e = span / 2 + t
    for s in (-1, 1):
        parts.append(HW.plate(out, t, 0.0, 0.12 * t if near else 0.0).moved(SH._at(0, s * (span / 2 + t / 2), zc)))
        c = _hull(np.vstack([_ring(0.70 * R, k, (0, -0.10 * R)), _ring(0.45 * R, k, (0, -0.95 * R))]))       # a cast weight on it
        parts.append(HW.plate(c, 0.26 * r, 0.0, 0.06 * r if near else 0.0).moved(SH._at(0, s * (e + 0.125 * r), zc)))
        f = e + 0.25 * r
        if near:
            parts.append(HW.stripes(1.0 * R, 0.62 * R, 0.42 * R, 0.0008).moved(SH.rot((0, 0, 1), 0 if s < 0 else math.pi, (0, s * (f + 0.006 * r), zc - 0.95 * R))))
            parts.append(HW.hexagon(0.52 * r, 0.16 * r).moved(_y((0, s * (f - 0.002), zc), s)))
            for x in (-1, 1):                                        # the plates' stay bolts
                parts.append(HW.hexagon(0.24 * r, 0.10 * r).moved(_y((x * 1.02 * R, s * (e - 0.001), zc + 0.15 * R), s)))
                parts.append(HW.hexagon(0.24 * r, 0.10 * r).moved(_y((x * 0.90 * R, s * (e - 0.001), zc - 1.0 * R), s)))
    f = e + 0.25 * r
    parts.append(HW.turned([(0, -f), (0.2 * r, -f), (0.2 * r, f), (0, f)], 16 if near else 6, FITTING, M=_y((0, 0, zc))))
    for x in (-1.02 * R, 1.02 * R):
        parts.append(HW.turned([(0, -span / 2 - 0.01 * r), (0.09 * r, -span / 2 - 0.01 * r), (0.09 * r, span / 2 + 0.01 * r), (0, span / 2 + 0.01 * r)],
                               10 if near else 5, FITTING, M=_y((x, 0, zc + 0.15 * R))))
    half = max(0.30 * r, span / 2 - 0.01 * r)                        # the trunnion, its two ends in the plates
    parts.append(HW.bar([(-0.95 * R, zx), (-0.80 * R, zx), (0.80 * R, zx), (0.95 * R, zx)], np.array([0.20, 0.27, 0.27, 0.20]) * r, half, 6.0,
                        16 if near else 6))
    parts.append(HW.turned([(0, -e - 0.10 * r), (0.24 * r, -e - 0.10 * r), (0.24 * r, e + 0.10 * r), (0, e + 0.10 * r)], 18 if near else 7, FITTING,
                           M=_y((0, 0, zx))))
    top = zx + 0.27 * r
    parts.append(HW.turned([(0, 2.7 * r), (0.30 * r, 2.7 * r), (0.30 * r, top), (0, top)], 20 if near else 7, FITTING))
    parts.append(HW.turned([(0, zx - 0.45 * r), (0.40 * r, zx - 0.45 * r), (0.50 * r, zx - 0.40 * r), (0.50 * r, zx - 0.26 * r), (0, zx - 0.26 * r)],
                           24 if near else 8, FITTING))
    parts.append(HW.turned([(0, top - 0.01 * r), (0.46 * r, top - 0.01 * r), (0.46 * r, top + 0.10 * r), (0, top + 0.10 * r)], 24 if near else 8, FITTING))
    parts.append(HW.hexagon(0.80 * r, 0.30 * r, lv).moved(SH._at(0, 0, top + 0.09 * r)))
    parts.append(HW.hook(r, True, "eye_latch", lv))
    if near and rated:
        parts.append(HW.load_plate(f"{wll_t:g} t", 0.62 * R, lv).moved(SH._at(0, -e, zc + 0.86 * R)))
    return HW._ready(parts, {"seat": (0, 0, 0), "top": (0, 0, zc + 1.24 * R)})
