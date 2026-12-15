"""A cable hanging into the sea: the catenary from the hang-off down to the seabed, and the cable lying on the
seabed behind it (task 0081). No Blender; metres, radians, NumPy; every function works on F moments at once.

**The shape.** A cable that weighs w per metre in water and is pulled along the seabed with the force H hangs as
a catenary with the parameter a = H / w (metres). Its lowest point is where it touches down (TDP); from there,
at the height h above the cable's middle on the seabed::

    suspended length   s = sqrt(h² + 2 a h)              horizontal span   X = a acosh(1 + h / a)
    at arc length σ from the TDP:   x = a asinh(σ / a),   z = sqrt(a² + σ²) − a
    angle below horizontal at the top: cos θ = a / (a + h),  sin θ = s / (a + h)
    tension at the top = H + w h

(the classic results; e.g. Irvine, "Cable Structures", 1981, ch. 1). Behind the TDP the cable lies on the seabed
in a straight line along the lay direction ``aft`` to its end ``start`` (S), which lies still.

**One unknown.** Given the hang-off point T, S and the cable's length L from T to S, the laid length x and the
suspended length s add up to L. With TDP = S − x · aft the span is X(x) = |T − TDP| measured flat; x + s(X, h) grows
with x (s − X shrinks as the span grows), so there is one answer, found by bisection on a (``hang``). Three edge
cases are kept, never drawn with a wrong length without a word (``kind``):

* ``LIFTED`` – so tight that even with nothing on the seabed the touching-down catenary is longer than L: the cable
  lifts off its end. The shape is then the catenary through S and T of length L (not tangent at S):
  sqrt(L² − h²) = 2 a sinh(X / 2a) (a plain bisection on the touching shape gave a wrong length here: task 0075).
* ``PILED`` – more cable than the flat distance plus the depth: it would pile up on the seabed. It hangs straight
  down under T; on the seabed it lies straight from S along the lay line and carries the extra length in **one
  bight** next to the touch-down (task 0248, ``bight``), so the length stays L. (Before 0248 it snaked in waves of
  4 m over the whole way from S to the TDP: a let-go cable wobbled from end to end.)
* ``STRETCHED`` – L shorter than the straight line from T to S: drawn straight (the length is then wrong; the app
  warns).

**Leaving a wheel** (``hang_off``). The cable comes onto its last contact (a horn, chute or sheave: a wheel of
radius r) and leaves it where the catenary's tangent at T is the wheel's tangent – no kink. The point T lies at the
wrap ψ round the wheel from where the cable arrives; the catenary from T(ψ) with L(ψ) = L₀ − r ψ gives a direction,
that direction a ψ: a fixed point, found in a few rounds (T moves little against the span). When the catenary is
steeper than the wheel's end (``wrap_max``: a chute ends) the cable leaves at the end (``steep``); when it would
leave before it arrives, it does not touch the wheel (``short``, ψ = 0). The wrap wanted is read as the one nearest
the wheel's range (an angle a little beyond half a turn is "beyond the end", not "before the start": task 0125).

**No kink** (task 0125). Where the catenary's direction is not the wheel's tangent – beyond a chute's end, or out of
the wheel's plane (a wheel tilted out of the catenary's vertical plane) – the cable does not kink: it goes on in a
**free bend** of the wheel's radius from the wheel's tangent to the catenary's direction (in the plane of the two),
and the catenary starts where that bend ends (a fixed point: the catenary's direction depends a little on where it
starts). ``bend_points`` gives its points.

**A wheel lying flat, near the seabed** (task 0172: the D tipped flat and set down, shot 11 of the demo). Where the
cable hangs nearly straight down past a wheel lying flat, the catenary's direction direction says nothing about where round the wheel the cable goes: its sideways part flipped the
leave point from one end of the gutter to its middle and back. For a wheel whose plane holds less than ``FLAT`` of
"down" the wrap is read from the way the cable lies on the seabed (the lay direction from the touch-down towards S),
blended in as the wheel lies flatter: the cable stays in the gutter to the end that points the way it lies. A free bend that would reach into the seabed turns only as far as
fits above it (the cable comes off the bend onto the seabed: the touch-down) – before, it was left out and the cable
kinked by up to 60° at the wheel.

**Onto the seabed, and no jumps** (task 0408). Where the free bend reaches the seabed it is no longer cut there still
pointing down (the cable folded there by up to 50–90°): it turns down, levels out and turns on the seabed the way the
cable lies on, all on the wheel's radius (``_land``). The free bend is there also where the cable only just touches
its wheel (``short``) or leaves it under the seabed's level. Along an animation (``hang_off_steady``) a moment whose
catenary start lies further than ``EASE`` from the frame before's – where the bend switches on or off, or comes onto
the seabed – is drawn part of the way from that frame's bend to its own (``_ease``): a few frames later it is on its
own answer.
"""

from __future__ import annotations

import math

import numpy as np

G = 9.81                        # m/s²
NORMAL, LIFTED, PILED, STRETCHED = 0, 1, 2, 3
KINDS = ("touches down", "lifts off its end", "piles up on the seabed", "is too short")
WET_200 = 38.0                  # kg/m in water of a 200 mm power cable (task 0173: study 0152's public cables are
#                                 22–39 kg/m at Ø 200 – the heavy, lead-sheathed end; it was 51 = 0083's 500 N/m)
ROUNDS = 64                     # bisection steps (2⁻⁶⁴ of the range in log: far below a micrometre)
ARC_ROUNDS = 44                 # … with the arc onto the lay line (task 0491: dearer rounds; 2⁻⁴⁴ of a range of ln a below
#                                 30 is 2e-12 of a – a nanometre on a = 1 km)
FIX_ROUNDS = 60                 # rounds of the fixed point on the wrap
FIX_TOL = 1e-12                 # rad
BEND_MIN = 1e-4                 # rad: a smaller kink is left as it is (no free bend)
BEND_TOL = 1e-8                 # rad: the free bend is settled when a round changes it less (task 0374: was 1e-10)
BEND_ROUNDS = 80                # rounds of the fixed point on the free bend's turn
FLAT = 0.2                      # a wheel whose plane holds less of "down" than this lies (nearly) flat (as paths_sea.FLAT)
BED_GAP = 1e-3                  # m: a free bend ends at least this far over the cable's middle on the seabed
BED_BAND = 1e-9                 # m: a free bend ending this near the seabed bends in the catenary's plane at the wheel
BIGHT_TURN = math.radians(45.0)  # a bight's feet turn this far off the lay line when no bend radius is known
BIGHT_TURN_MAX = math.radians(140.0)  # … and at most this far (beyond 150° its feet would cross: a loop)
BIGHT_EASE = 1.5                # a bight bends at this many times the cable's smallest bend radius (not at it)
BIGHT_ROUNDS = 60               # bisection steps of a bight's turn
MBR_DIAMETERS = 10.0            # no smallest bend radius given: 10 x the cable's diameter (task 0248)
_TINY = 1e-9


def wet_weight(diameter: float) -> float:
    """A power cable's weight in water (kg/m) for its diameter (m): 38 kg/m at 200 mm, as the square of Ø."""
    return WET_200 * (float(diameter) / 0.2) ** 2


def dry_weight(weight: float, diameter: float) -> float:
    """A cable's weight in air (kg/m) from its weight in water (kg/m) and its diameter (m): the water it pushes aside
    added back (task 0693)."""
    return float(weight) + RHO_SEA * math.pi / 4.0 * max(float(diameter), 0.0) ** 2


def tensions(a, h, weight: float, air=0.0, dry=None):
    """(bottom, top) tension in kN for the catenary parameter a (m), the height h (m) and the weight in water
    (kg/m): H = a w g, top = H + w g h. Task 0693 (owner's pick, 0667 choice 2): ``air`` (m, ≤ h) of that height lies
    above the water – the cable between the waterline and the hang-off weighs ``dry`` kg/m there (its weight in air),
    so top = H + w g (h − air) + dry g air: what the tensioner really holds. The shape stays the wet catenary's."""
    wg = float(weight) * G
    a = np.asarray(a, dtype=float)
    h = np.asarray(h, dtype=float)
    top = (a + h) * wg
    if dry is not None:
        air = np.clip(np.asarray(air, dtype=float), 0.0, np.maximum(h, 0.0))
        top = top + air * (float(dry) - float(weight)) * G
    return a * wg / 1000.0, top / 1000.0


# ---------------------------------------------------------------------------
# the touching-down catenary in terms of q = h / a
# ---------------------------------------------------------------------------

def _acosh1p(q):
    """acosh(1 + q), accurate for small q."""
    q = np.maximum(q, 0.0)
    return np.log1p(q + np.sqrt(q * (q + 2.0)))


def span(a, h):
    """X = a acosh(1 + h/a): how far the touching-down catenary reaches flat over the height h."""
    a, h = np.asarray(a, dtype=float), np.asarray(h, dtype=float)
    return a * _acosh1p(h / np.maximum(a, 1e-300))


def suspended(a, h):
    """s = sqrt(h² + 2 a h): its length from the touch-down to the height h."""
    a, h = np.asarray(a, dtype=float), np.asarray(h, dtype=float)
    return np.sqrt(h * h + 2.0 * a * h)


SMALL = 8                       # this many moments or fewer: the bisections run on plain numbers (task 0159: posing a
#                                 cable into the sea solved one moment with ~2,500 tiny array steps per catenary)


def _acosh1p_1(q: float) -> float:
    q = max(q, 0.0)
    return math.log1p(q + math.sqrt(q * (q + 2.0)))


def _a_for_span_1(X: float, h: float) -> float:
    """``a_for_span`` for one moment, the same bisection on plain numbers."""
    ratio = X / max(h, _TINY)
    lo, hi = -80.0, 80.0
    for _ in range(ROUNDS * 2):
        mid = 0.5 * (lo + hi)
        q = math.exp(mid)
        if _acosh1p_1(q) / q > ratio:           # reaches further than wanted: q must grow
            lo = mid
        else:
            hi = mid
    return h / math.exp(0.5 * (lo + hi))


SPAN_TOL = 1e-14                # ln(h/a): a_for_span stops here (relative 1e-14 in a)


def a_for_span(X, h):
    """The catenary parameter a whose touching-down catenary reaches X flat over the height h (bisection on
    ln(h / a); X/h falls from infinity to 0 as h/a grows)."""
    X, h = np.broadcast_arrays(np.asarray(X, dtype=float), np.asarray(h, dtype=float))
    if X.size <= SMALL:
        return np.array([_a_for_span_1(float(x), float(y)) for x, y in zip(X.reshape(-1), h.reshape(-1))]
                        ).reshape(X.shape)
    ratio = X / np.maximum(h, _TINY)
    lo, hi = np.full(ratio.shape, -80.0), np.full(ratio.shape, 80.0)     # ln q
    for n in range(ROUNDS * 2):
        mid = 0.5 * (lo + hi)
        q = np.exp(mid)
        far = _acosh1p(q) / q > ratio           # reaches further than wanted: q must grow
        lo = np.where(far, mid, lo)
        hi = np.where(far, hi, mid)
        if n >= 52 and n % 4 == 0 and float(np.max((hi - lo) / np.maximum(np.abs(lo), 1.0), initial=0.0)) < SPAN_TOL:
            break                               # (task 0374: ln q to 1e-14 is a's last digits; 128 rounds did no more)
    return h / np.exp(0.5 * (lo + hi))


# ---------------------------------------------------------------------------
# the catenary through two points (the lifted case)
# ---------------------------------------------------------------------------

def _k_for(rho):
    """k with sinh(k) / k = rho (rho >= 1)."""
    rho = np.maximum(np.asarray(rho, dtype=float), 1.0)
    lo, hi = np.zeros(rho.shape), np.full(rho.shape, 1.0)
    for _ in range(80):                         # find an upper bound
        grow = np.sinh(hi) / hi < rho
        if not grow.any():
            break
        hi = np.where(grow, hi * 2.0, hi)
    for _ in range(ROUNDS * 2):
        mid = 0.5 * (lo + hi)
        f = np.where(mid > 0.0, np.sinh(mid) / np.where(mid > 0.0, mid, 1.0), 1.0)
        below = f < rho
        lo = np.where(below, mid, lo)
        hi = np.where(below, hi, mid)
    return 0.5 * (lo + hi)


def two_point(X, h, L):
    """(a, x_v): the catenary from (0, 0) to (X, h) of length L (> the straight line): z = a (cosh((x − x_v)/a) −
    cosh(x_v / a)), its lowest point at x_v (left of 0 when it rises from the start)."""
    X, h, L = (np.asarray(v, dtype=float) for v in (X, h, L))
    X = np.maximum(X, _TINY)
    rho = np.sqrt(np.maximum(L * L - h * h, 0.0)) / X
    k = np.maximum(_k_for(rho), 1e-12)
    a = X / (2.0 * k)
    xv = 0.5 * X - a * np.arcsinh(h / (2.0 * a * np.sinh(k)))
    return a, xv


# ---------------------------------------------------------------------------
# the hanging cable
# ---------------------------------------------------------------------------

def _horiz(v):
    out = np.array(v, dtype=float)
    out[..., 2] = 0.0
    return out


def _unit(v, fallback=None):
    v = np.asarray(v, dtype=float)
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    out = v / np.maximum(n, 1e-300)
    if fallback is not None:
        out = np.where(n > 1e-12, out, np.broadcast_to(fallback, out.shape))
    return out


def _a_normal_1(lo: float, hi: float, h: float, xi_c: float, eta: float, L: float) -> float:
    """``hang``'s bisection on ln a for one moment, on plain numbers."""
    for _ in range(ROUNDS):
        mid = 0.5 * (lo + hi)
        a = math.exp(mid)
        X = a * _acosh1p_1(h / max(a, 1e-300))
        x = xi_c - math.sqrt(max(X * X - eta * eta, 0.0))
        if x + math.sqrt(h * h + 2.0 * a * h) > L:     # too long: a must grow
            lo = mid
        else:
            hi = mid
    return math.exp(0.5 * (lo + hi))


def _a_onto_line_1(lo: float, hi: float, h: float, xi_c: float, eta: float, L: float, R: float) -> float:
    """``_a_onto_line`` for one moment, on plain numbers (``_onto_line`` written out)."""
    for _ in range(ARC_ROUNDS):
        mid = 0.5 * (lo + hi)
        a = math.exp(mid)
        X = a * _acosh1p_1(h / max(a, 1e-300))
        x_old = xi_c - math.sqrt(max(X * X - eta * eta, 0.0))
        r = max(min(R, 0.5 * x_old), 0.0)
        phi = 2.0 * math.atan(min(max(eta / max(X + math.sqrt(max(X * X + eta * (2.0 * r - eta), 0.0)), 1e-300),
                                      0.0), 1.0))
        x = xi_c - r * math.sin(phi) - X * math.cos(phi)
        if x + r * phi + math.sqrt(h * h + 2.0 * a * h) > L:     # too long: a must grow
            lo = mid
        else:
            hi = mid
    return math.exp(0.5 * (lo + hi))


def hang(top, start, aft, bottom_z, length, a_min=0.0, approach=None, turn_r=0.0) -> dict:
    """The cable from the hang-off points ``top`` (F, 3) down to its end lying on the seabed at ``start`` ((3,) or
    (F, 3); its z is not used), ``aft`` (3,) the flat direction the cable is laid in (from the vessel towards its
    end), ``bottom_z`` the height of the cable's middle lying on the seabed, ``length`` (F,) from T to S.

    Returns arrays over the F moments: ``kind`` (NORMAL, LIFTED, PILED, STRETCHED), ``a`` (m), ``suspended``
    (length hanging), ``laid`` (length on the seabed), ``tdp`` (F, 3) the touch-down point (S when lifted),
    ``layback`` (flat distance from T to the TDP), ``angle`` (below horizontal at T, rad), ``direction`` (F, 3) the
    unit tangent at T pointing down the cable, ``excess`` (m of cable piled up, or missing when stretched), ``h``,
    and what ``points`` needs.

    ``a_min`` (scalar or (F,), m): the bottom of the hang is never bent tighter than this (task 0408: the cable's
    smallest bend radius). A catenary's bottom bends at the radius a; a slack cable whose a would come below a_min
    piles up with a = a_min instead – its hang leans towards S and bends onto the seabed at that radius (before, a
    piled cable hung straight down and folded onto the seabed at a corner). 0: as before (a hang as tight as the
    lay-out allows). ``approach`` (rad, None: any): a cable lying (almost) on the seabed beside the lay line comes onto
    it at no more than this angle to it – its touch-down lies that far along the line at least (task 0408: a cable
    brought onto the seabed beside the lay line went square across to it).

    ``turn_r`` (m, scalar): a hang-off beside the lay line – off it by eta – comes onto it **in an arc** of this radius
    on the seabed (task 0491: before, the catenary's plane ran from T to a touch-down on the line and the cable turned
    onto the line there at a corner – 30–115° where T was metres off the line, 90° where a sheave let go had come down
    onto the seabed beside it). The touch-down then lies beside the line, the catenary's plane turned by φ from the
    lay line, and the cable on the seabed turns by φ on the radius ``turn_r`` until it lies along the line at Q
    (``turn_len`` = r φ of it; ``xi`` is then S … Q). φ comes in closed form from r (1 − cos φ) + X sin φ = eta
    (X the catenary's span; t = tan(φ/2) solves (2r − eta) t² + 2 X t − eta = 0), at most a right angle; near S the
    radius shrinks with the room there (none at S: the touch-down then lies on S as before). 0: as before, exactly."""
    top = np.asarray(top, dtype=float).reshape(-1, 3)
    F = len(top)
    S = np.broadcast_to(np.asarray(start, dtype=float), (F, 3)).copy()
    S[:, 2] = bottom_z
    u = np.tile(_unit(_horiz(np.asarray(aft, dtype=float).reshape(3))), (F, 1))
    L = np.broadcast_to(np.asarray(length, dtype=float), (F,)).astype(float)
    h = np.maximum(top[:, 2] - np.asarray(bottom_z, dtype=float), 1e-6)
    d = _horiz(top - S)                                    # flat, from S to T
    xi = -(d * u).sum(1)                                   # T lies this far from S towards the vessel
    # the hang-off level with or behind the cable's end (the vessel went back over it): the cable lies from its end
    # towards the hang-off instead of along the lay line (it can then touch down, or pile up, as anywhere else)
    back = xi <= 1e-9
    if back.any():
        n0 = np.linalg.norm(d[back], axis=1)
        turn = n0 > 1e-9
        idx = np.flatnonzero(back)[turn]
        u[idx] = -d[idx] / n0[turn][:, None]
        xi = -(d * u).sum(1)
    lat_v = d + xi[:, None] * u
    eta = np.linalg.norm(lat_v, axis=1)
    X0 = np.linalg.norm(d, axis=1)
    line = np.sqrt(X0 * X0 + h * h)
    xi_c = np.maximum(xi, 0.0)
    # the shortest and longest the cable can be while it touches down between S and under T
    a_full = a_for_span(X0, h)                              # nothing laid: TDP at S
    s_full = suspended(a_full, h)
    R = max(float(turn_r), 0.0)
    # all laid: TDP under T (beside it by eta) – with an arc onto the line (task 0491): beside the line by at most the
    # arc's sideways reach, where the cable comes square onto the line
    X_flat = np.maximum(eta - R, 0.0) if R > 0.0 else eta
    a_flat = a_for_span(np.maximum(X_flat, 1e-9), h)
    # task 0408: no tighter than a_min at the bottom (never wider than the nothing-laid catenary: a_full ≥ a_flat)
    a_low = np.minimum(np.maximum(a_flat, np.broadcast_to(np.asarray(a_min, dtype=float), (F,))), a_full)
    if approach is not None:
        lean = eta / max(math.sin(float(approach)), 1e-9)
        a_low = np.minimum(np.maximum(a_low, a_for_span(np.maximum(np.minimum(lean, X0), 1e-9), h)), a_full)
    raised = a_low > a_flat
    X_low = np.where(raised, span(a_low, h), X_flat)
    if R > 0.0:
        x_low, phi_low, R_low = _onto_line(X_low, xi_c, eta, R)
        x_low = np.clip(x_low, 0.0, None)
    else:
        x_low = np.where(raised, np.clip(xi_c - np.sqrt(np.maximum(X_low * X_low - eta * eta, 0.0)), 0.0, None), xi_c)
        phi_low, R_low = np.zeros(F), np.zeros(F)
    most = x_low + R_low * phi_low + np.where(raised, suspended(a_low, h), suspended(a_flat, h))
    kind = np.full(F, NORMAL, dtype=np.int64)
    kind = np.where(L > most + 1e-9, PILED, kind)
    kind = np.where((L < s_full - 1e-9) & (xi > 1e-9), LIFTED, kind)
    kind = np.where(L <= line + 1e-9, STRETCHED, kind)
    # NORMAL: bisection on ln a between a_flat (all laid) and a_full (nothing laid); x + s falls as a grows
    lo, hi = np.log(np.minimum(a_low, a_full)), np.log(np.maximum(a_full, a_low))
    if R > 0.0 and F <= SMALL:
        a_n = np.array([_a_onto_line_1(*v, R) for v in zip(lo, hi, h, xi_c, eta, L)])
    elif R > 0.0:
        a_n = _a_onto_line(lo, hi, h, xi_c, eta, L, R)
    elif F <= SMALL:
        a_n = np.array([_a_normal_1(*v) for v in zip(lo, hi, h, xi_c, eta, L)])
    else:
        for _ in range(ROUNDS):
            mid = 0.5 * (lo + hi)
            a = np.exp(mid)
            X = span(a, h)
            x = xi_c - np.sqrt(np.maximum(X * X - eta * eta, 0.0))
            long_ = x + suspended(a, h) > L                 # too long: a must grow
            lo = np.where(long_, mid, lo)
            hi = np.where(long_, hi, mid)
        a_n = np.exp(0.5 * (lo + hi))
    X_n = span(a_n, h)
    if R > 0.0:
        x_n, phi_n, R_n = _onto_line(X_n, xi_c, eta, R)
        x_n = np.clip(x_n, 0.0, None)
    else:
        x_n = np.clip(xi_c - np.sqrt(np.maximum(X_n * X_n - eta * eta, 0.0)), 0.0, None)
        phi_n, R_n = np.zeros(F), np.zeros(F)
    s_n = suspended(a_n, h)
    # the touch-down on the lay line (task 0491: beside it, at the arc's start), the flat way from it to T
    n_lat = np.where(np.linalg.norm(lat_v, axis=1, keepdims=True) > 1e-12, _unit(lat_v),
                     np.cross(np.array([0.0, 0.0, 1.0]), u))                # (from the line towards T)
    def _tdp_of(x, phi, Rr):
        return (S - (x + Rr * np.sin(phi))[:, None] * u + (Rr * (1.0 - np.cos(phi)))[:, None] * n_lat)
    tdp = _tdp_of(x_n, phi_n, R_n)
    hdir = np.where(np.linalg.norm(_horiz(top - tdp), axis=1, keepdims=True) > 1e-12, _unit(_horiz(top - tdp)), -u)
    out = {"kind": kind, "h": h, "S": S, "T": top, "u": u, "L": L}
    a_out, s_out, x_out, X_out = a_n.copy(), s_n.copy(), x_n + R_n * phi_n, X_n.copy()
    phi_out, R_out = phi_n.copy(), R_n.copy()
    excess = np.zeros(F)
    # PILED: hangs (almost) straight down beside/under T – bent onto the seabed no tighter than a_min, leaning towards
    # S by as much (task 0408) –, the rest lies in a bight on the seabed
    pile = kind == PILED
    xi_out = xi_c.copy()                                   # (piled: S … TDP along the line, as ``bight`` reads it)
    if pile.any():
        a_out[pile] = a_low[pile]
        s_out[pile] = suspended(a_low[pile], h[pile])
        x_out[pile] = L[pile] - s_out[pile]                 # the length on the seabed
        X_out[pile] = X_low[pile]
        excess[pile] = L[pile] - most[pile]
        phi_out[pile], R_out[pile] = phi_low[pile], R_low[pile]
        tdp[pile] = _tdp_of(x_low, phi_low, R_low)[pile]
        xi_out[pile] = x_low[pile]
        fl = _horiz(top[pile] - tdp[pile])
        hdir[pile] = np.where(np.linalg.norm(fl, axis=1, keepdims=True) > 1e-12, _unit(fl), -u[pile])
    # LIFTED: the catenary through S and T of length L
    lift = kind == LIFTED
    xv = np.zeros(F)
    if lift.any():
        a2, xv2 = two_point(X0[lift], h[lift], L[lift])
        a_out[lift], xv[lift] = a2, xv2
        s_out[lift], x_out[lift], X_out[lift] = L[lift], 0.0, X0[lift]
        phi_out[lift], R_out[lift] = 0.0, 0.0
        tdp[lift] = S[lift]
    # STRETCHED: straight
    st = kind == STRETCHED
    if st.any():
        s_out[st], x_out[st], X_out[st] = L[st], 0.0, X0[st]
        phi_out[st], R_out[st] = 0.0, 0.0
        excess[st] = L[st] - line[st]
        tdp[st] = S[st]
    flat_ts = _horiz(top - S)
    hdir_ts = np.where(np.linalg.norm(flat_ts, axis=1, keepdims=True) > 1e-12, _unit(flat_ts), -u)
    hdir = np.where((lift | st)[:, None], hdir_ts, hdir)
    # the tangent at T, pointing down along the cable
    a_safe = np.maximum(a_out, 1e-300)
    up = (hdir * a_out[:, None] + np.array([0.0, 0.0, 1.0]) * s_out[:, None]) / (a_out + h)[:, None]
    if lift.any():
        m = np.sinh((X0[lift] - xv[lift]) / a_safe[lift])
        up[lift] = (hdir[lift] + np.array([0.0, 0.0, 1.0]) * m[:, None]) / np.sqrt(1.0 + m * m)[:, None]
    if st.any():
        up[st] = _unit(top[st] - S[st])
    direction = -_unit(up)
    angle = np.arcsin(np.clip(-direction[:, 2], -1.0, 1.0))
    out.update(kind=kind, a=a_out, suspended=s_out, laid=x_out, tdp=tdp, layback=X_out, angle=angle,
               direction=direction, excess=excess, xv=xv, hdir=hdir, X0=X0, xi=xi_out, line=line,
               turn_phi=phi_out, turn_R=R_out, turn_len=R_out * phi_out)
    return out


def _onto_line(X, xi_c, eta, R: float):
    """(x, φ, r) of a hang-off ``xi_c`` along and ``eta`` beside the lay line whose catenary reaches X flat (task 0491):
    the cable on the seabed turns by φ on the radius r onto the line, which it reaches x from S. r is R, less near S
    (at most half the length the cable would lie on the line if it came straight from the touch-down – none at S)."""
    X, xi_c, eta = (np.asarray(v, dtype=float) for v in (X, xi_c, eta))
    x_old = xi_c - np.sqrt(np.maximum(X * X - eta * eta, 0.0))
    r = np.clip(np.minimum(R, 0.5 * x_old), 0.0, None)
    disc = np.maximum(X * X + eta * (2.0 * r - eta), 0.0)
    t = np.clip(eta / np.maximum(X + np.sqrt(disc), 1e-300), 0.0, 1.0)
    phi = 2.0 * np.arctan(t)
    return xi_c - r * np.sin(phi) - X * np.cos(phi), phi, r


def _a_onto_line(lo, hi, h, xi_c, eta, L, R: float) -> np.ndarray:
    """``hang``'s bisection on ln a with the arc onto the lay line (task 0491): x + r φ + s falls as a grows.
    (``_onto_line`` written out with what does not change between rounds worked out once: half the cost per round)"""
    h2, eta2, two_h = h * h, eta * eta, 2.0 * h
    for _ in range(ARC_ROUNDS):
        mid = 0.5 * (lo + hi)
        a = np.exp(mid)
        q = h / np.maximum(a, 1e-300)
        X = a * np.log1p(q + np.sqrt(q * (q + 2.0)))
        XX = X * X
        x_old = xi_c - np.sqrt(np.maximum(XX - eta2, 0.0))
        r = np.maximum(np.minimum(R, 0.5 * x_old), 0.0)
        t = np.minimum(eta / np.maximum(X + np.sqrt(np.maximum(XX + eta * (2.0 * r) - eta2, 0.0)), 1e-300), 1.0)
        # (φ = 2 atan t: sin φ = 2t / (1 + t²), cos φ = (1 − t²) / (1 + t²))
        tt = t * t
        den = 1.0 / (1.0 + tt)
        x = xi_c - r * (2.0 * t * den) - X * ((1.0 - tt) * den)
        long_ = x + r * (2.0 * np.arctan(t)) + np.sqrt(h2 + two_h * a) > L     # too long: a must grow
        lo = np.where(long_, mid, lo)
        hi = np.where(long_, hi, mid)
    return np.exp(0.5 * (lo + hi))


# ---------------------------------------------------------------------------
# task 0403: the hang in a current
# ---------------------------------------------------------------------------
#
# A current U (flat, uniform over the depth: the sea's Spec has one) drags the hanging span across itself: Morison's
# normal drag ½ ρ Cd D |Uₙ| Uₙ per metre, Uₙ the current's part across the cable there (the honest model – only what
# crosses the cable drags). From the touch-down (arc length 0, the cable lies on the seabed, its tension H₀ flat) the
# tension A(σ) changes as  A' = w ẑ − ½ ρ Cd D |Uₙ| Uₙ  and the cable runs along A / |A|. Written per weight in water
# (Ã = A / w, metres) the shape depends on drag / weight alone. Unknowns: |H₀| / w (the a of the still catenary), its
# flat direction φ on the seabed (from the lay line, towards the vessel, + to the left) and the length ℓ lying on the
# seabed; the span is integrated by RK4 in ``CUR_STEPS`` steps (prep 0403: 20 agree with 400 to under 1 mm); three
# equations – its top lands on the hang-off. Newton, started from the closed form ``lean_shape`` (a catenary under a
# uniform tilted load – exact when the whole current crosses the cable), from the still answer. With the arc onto the
# lay line (``turn_r``, task 0491) the cable on the seabed turns by φ on that radius to the tension's direction, so it
# leaves the seabed without a kink; without it the touch-down lies on the lay line (a kink of φ there, as a hang-off
# beside the lay line has today).

RHO_SEA = 1025.0                # kg/m³, sea water
CD_CABLE = 1.2                  # drag of a cylinder across the flow at a cable's Reynolds numbers – one number for every
#                                 cable (owner, Q7)
CUR_STEPS = 20                  # RK4 steps over the hanging span
CUR_TOL = 1e-6                  # m: the span's top lands this near the hang-off
CUR_OK = 1e-4                   # m: an answer further off than this is not taken (the still hang is kept)
CUR_ROUNDS = 25                 # Newton steps at most (2–5 from the closed form; a slack hang in a strong current more)
CUR_MIN = 1e-6                  # m/s: a slower current is none
CUR_BISECT = 6                  # halvings of the share of a current too strong to hang in (1/64 of it)
_FD = 1e-6                      # Newton's Jacobian: steps of this share of each unknown (at least 1e-6)


def drag_k(diam_m) -> float:
    """½ ρ Cd D (N s²/m³ per metre of cable): the normal drag per metre is drag_k x |Uₙ| Uₙ."""
    return 0.5 * RHO_SEA * CD_CABLE * float(diam_m)


def _lean_pts(h0, p, s):
    """``lean_shape`` on (F, 3), (F, 3), (F, k) → (F, k, 3)."""
    a = (p * p).sum(-1)[:, None]
    b = (h0 * p).sum(-1)[:, None]
    c = (h0 * h0).sum(-1)[:, None]
    d = np.maximum(np.linalg.norm(np.cross(h0, p), axis=-1), 1e-300)[:, None]
    i0 = (np.arcsinh((a * s + b) / d) - np.arcsinh(b / d)) / np.sqrt(a)
    i1 = (np.sqrt(np.maximum(c + 2.0 * b * s + a * s * s, 0.0)) - np.sqrt(c)) / a - b / a * i0
    return i0[..., None] * h0[:, None, :] + i1[..., None] * p[:, None, :]


def lean_shape(h0_vec, p_vec, s):
    """The cable from its touch-down under a load per metre that does not depend on its direction (the closed form of
    prep 0403): ``h0_vec`` the flat tension at the touch-down (N, or N per N/m: any unit, the same as ``p_vec``),
    ``p_vec`` = (−q_x, −q_y, w) the change of the tension per metre (w the weight in water, q the drag along the
    current – the whole current taken as across the cable), ``s`` the arc lengths from the touch-down. The tension is
    A(s) = H₀ + p s and the cable runs along A / |A|:  r(s) = H₀ I₀(s) + p I₁(s),  I₀ = (asinh((a s + b) / D) −
    asinh(b / D)) / √a,  I₁ = (√Q − √c) / a − b I₀ / a,  a = |p|², b = H₀·p, c = |H₀|², D = |H₀ × p|, Q = c + 2bs + as².
    With q = 0 it is the still catenary (a = H / w). One cable ((3,), (3,), s (k,) or a number) or F at once ((F, 3),
    (F, 3), (F, k)); returns the points from the touch-down ((k, 3), (3,) or (F, k, 3))."""
    h0, p, s = (np.asarray(v, dtype=float) for v in (h0_vec, p_vec, s))
    if h0.ndim == 1:
        out = _lean_pts(h0[None], p.reshape(1, 3), np.atleast_1d(s).reshape(1, -1))[0]
        return out[0] if s.ndim == 0 else out
    F = len(h0)
    p = np.broadcast_to(p.reshape(-1, 3), (F, 3))
    s2 = s.reshape(1, 1) if s.ndim == 0 else (s if s.ndim == 2 else s[None, :])
    out = _lean_pts(h0, p, np.broadcast_to(s2, (F, s2.shape[1])))
    return out[:, 0] if s.ndim == 0 else out


def _shoot(A, U, c, ds, n: int = CUR_STEPS):
    """The honest span by RK4 in ``n`` steps from the touch-down: Ã (E, 3) the tension per weight there (m), U (E, 3)
    the current, c the drag per weight (drag_k / w), ds (E,) the step. Returns (top (E, 3), the points and the unit
    tangents at the n + 1 nodes ((E, n + 1, 3) each)). A few rows: on plain numbers (``_shoot_few``)."""
    if len(A) <= SMALL:
        return _shoot_few(A, U, c, ds, n)
    A = np.array(A, dtype=float)
    U = np.broadcast_to(U, A.shape)
    Ux, Uy, Uz = U[:, 0], U[:, 1], U[:, 2]
    UU = Ux * Ux + Uy * Uy + Uz * Uz
    ax, ay, az = A[:, 0].copy(), A[:, 1].copy(), A[:, 2].copy()

    def f(x, y, z):
        q = 1.0 / np.sqrt(x * x + y * y + z * z)
        tx, ty, tz = x * q, y * q, z * q
        ut = Ux * tx + Uy * ty + Uz * tz
        k = c * np.sqrt(np.maximum(UU - ut * ut, 0.0))         # c |Uₙ|
        kt = k * ut
        return kt * tx - k * Ux, kt * ty - k * Uy, 1.0 + kt * tz - k * Uz, tx, ty, tz

    h, s6 = 0.5 * ds, ds / 6.0
    rx, ry, rz = np.zeros(len(A)), np.zeros(len(A)), np.zeros(len(A))
    P, Tg = [(rx, ry, rz)], []
    for _ in range(n):
        a1, b1, c1, t1x, t1y, t1z = f(ax, ay, az)
        if not Tg:
            Tg.append((t1x, t1y, t1z))
        a2, b2, c2, t2x, t2y, t2z = f(ax + h * a1, ay + h * b1, az + h * c1)
        a3, b3, c3, t3x, t3y, t3z = f(ax + h * a2, ay + h * b2, az + h * c2)
        a4, b4, c4, t4x, t4y, t4z = f(ax + ds * a3, ay + ds * b3, az + ds * c3)
        rx = rx + s6 * (t1x + 2.0 * (t2x + t3x) + t4x)
        ry = ry + s6 * (t1y + 2.0 * (t2y + t3y) + t4y)
        rz = rz + s6 * (t1z + 2.0 * (t2z + t3z) + t4z)
        ax = ax + s6 * (a1 + 2.0 * (a2 + a3) + a4)
        ay = ay + s6 * (b1 + 2.0 * (b2 + b3) + b4)
        az = az + s6 * (c1 + 2.0 * (c2 + c3) + c4)
        q = 1.0 / np.sqrt(ax * ax + ay * ay + az * az)
        P.append((rx, ry, rz))
        Tg.append((ax * q, ay * q, az * q))
    P = np.stack([np.stack(p, axis=-1) for p in P], axis=1)
    Tg = np.stack([np.stack(t, axis=-1) for t in Tg], axis=1)
    return P[:, -1], P, Tg


def _shoot_few(A, U, c, ds, n: int = CUR_STEPS):
    """``_shoot`` on plain numbers, row by row (a NumPy call costs 1–2 µs however small: CLAUDE.md 8)."""
    A = np.asarray(A, dtype=float)
    U = np.broadcast_to(np.asarray(U, dtype=float), A.shape)
    E = len(A)
    P = np.empty((E, n + 1, 3))
    Tg = np.empty((E, n + 1, 3))
    sq = math.sqrt
    for e in range(E):
        ax, ay, az = (float(x) for x in A[e])
        Ux, Uy, Uz = (float(x) for x in U[e])
        UU = Ux * Ux + Uy * Uy + Uz * Uz
        d = float(ds[e])
        h, s6 = 0.5 * d, d / 6.0
        rx = ry = rz = 0.0
        q = 1.0 / sq(ax * ax + ay * ay + az * az)
        pts = [(0.0, 0.0, 0.0)]
        tgs = [(ax * q, ay * q, az * q)]
        for _ in range(n):
            # (the four stages written out: k = c |Uₙ|, A' = ẑ − k (U − (U·t) t), r' = t)
            q = 1.0 / sq(ax * ax + ay * ay + az * az)
            t1x, t1y, t1z = ax * q, ay * q, az * q
            ut = Ux * t1x + Uy * t1y + Uz * t1z
            k = c * sq(max(UU - ut * ut, 0.0))
            kt = k * ut
            a1, b1, c1 = kt * t1x - k * Ux, kt * t1y - k * Uy, 1.0 + kt * t1z - k * Uz
            x, y, z = ax + h * a1, ay + h * b1, az + h * c1
            q = 1.0 / sq(x * x + y * y + z * z)
            t2x, t2y, t2z = x * q, y * q, z * q
            ut = Ux * t2x + Uy * t2y + Uz * t2z
            k = c * sq(max(UU - ut * ut, 0.0))
            kt = k * ut
            a2, b2, c2 = kt * t2x - k * Ux, kt * t2y - k * Uy, 1.0 + kt * t2z - k * Uz
            x, y, z = ax + h * a2, ay + h * b2, az + h * c2
            q = 1.0 / sq(x * x + y * y + z * z)
            t3x, t3y, t3z = x * q, y * q, z * q
            ut = Ux * t3x + Uy * t3y + Uz * t3z
            k = c * sq(max(UU - ut * ut, 0.0))
            kt = k * ut
            a3, b3, c3 = kt * t3x - k * Ux, kt * t3y - k * Uy, 1.0 + kt * t3z - k * Uz
            x, y, z = ax + d * a3, ay + d * b3, az + d * c3
            q = 1.0 / sq(x * x + y * y + z * z)
            t4x, t4y, t4z = x * q, y * q, z * q
            ut = Ux * t4x + Uy * t4y + Uz * t4z
            k = c * sq(max(UU - ut * ut, 0.0))
            kt = k * ut
            a4, b4, c4 = kt * t4x - k * Ux, kt * t4y - k * Uy, 1.0 + kt * t4z - k * Uz
            rx += s6 * (t1x + 2.0 * (t2x + t3x) + t4x)
            ry += s6 * (t1y + 2.0 * (t2y + t3y) + t4y)
            rz += s6 * (t1z + 2.0 * (t2z + t3z) + t4z)
            ax += s6 * (a1 + 2.0 * (a2 + a3) + a4)
            ay += s6 * (b1 + 2.0 * (b2 + b3) + b4)
            az += s6 * (c1 + 2.0 * (c2 + c3) + c4)
            q = 1.0 / sq(ax * ax + ay * ay + az * az)
            pts.append((rx, ry, rz))
            tgs.append((ax * q, ay * q, az * q))
        P[e] = pts
        Tg[e] = tgs
    return P[:, -1].copy(), P, Tg


def _cur_geom(v, S, u, nl, L, R: float):
    """The touch-down, the span's length and the tension's flat direction there for the unknowns ``v`` (…, 3) = (a, φ,
    ℓ): from S along the lay line (−u, towards the vessel) to Q, an arc of radius r (``turn_r``, less near S) turning by
    φ, the touch-down; ℓ = what lies on the seabed (straight + arc)."""
    a, phi, ell = v[..., 0], v[..., 1], v[..., 2]
    sp, cp = np.sin(phi), np.cos(phi)
    if R > 0.0:
        r = np.clip(np.minimum(R, 0.5 * ell), 0.0, None)
        ap = np.abs(phi)
        # (along the line: ℓ − r(|φ| − sin|φ|) – smooth through φ = 0; across: r (1 − cos φ) to the side it turns)
        along = ell - r * (ap - np.sin(ap))
        side = r * (1.0 - cp) * np.sign(phi)
    else:
        along, side = ell, np.zeros(phi.shape)
    tdp = S - along[..., None] * u + side[..., None] * nl
    d0 = -cp[..., None] * u + sp[..., None] * nl
    return tdp, L - ell, d0, a


def _cur_top(v, S, u, nl, L, R, U, c, honest: bool):
    """(top, nodes' points, nodes' tangents) of the spans for the unknowns ``v`` (E, 3); the points from the touch-down
    (the top = the touch-down + the last)."""
    tdp, s, d0, a = _cur_geom(v, S, u, nl, L, R)
    A0 = a[:, None] * d0
    if honest:
        end, P, Tg = _shoot(A0, U, c, s / CUR_STEPS)
        return tdp + end, P, Tg
    p = -c * np.sqrt((U * U).sum(-1))[:, None] * U
    p[:, 2] += 1.0
    sig = s[:, None] * (np.arange(CUR_STEPS + 1) / CUR_STEPS)
    P = _lean_pts(A0, p, sig)
    At = A0[:, None, :] + p[:, None, :] * sig[..., None]
    return tdp + P[:, -1], P, At / np.linalg.norm(At, axis=-1, keepdims=True)


def _cur_newton(v, J, T, S, u, nl, L, R, U, c, honest: bool):
    """Newton on (a, φ, ℓ) for the rows given: the span's top onto T. ``J`` (m, 3, 3) the Jacobian (d top / d unknown,
    a row per unknown) to start with – a moment's last one (NaN: none), refreshed by finite differences where it stops
    helping (a chord method: in the wheel's fixed point the hang-off moves a little each round, and one evaluation of
    the span then does). Returns (v, err (m,), J, the nodes' points and tangents of the last evaluation)."""
    m = len(v)
    v = np.array(v, dtype=float)
    J = np.array(J, dtype=float) if J is not None else np.full((m, 3, 3), np.nan)
    err = np.full(m, np.inf)
    e_prev = np.full(m, np.inf)
    P = np.zeros((m, CUR_STEPS + 1, 3))
    Tg = np.zeros((m, CUR_STEPS + 1, 3))
    fresh = ~np.isfinite(J).all(axis=(1, 2))
    act = np.arange(m)
    for rnd in range(CUR_ROUNDS + 1):
        if not len(act):
            break
        n = len(act)
        need = act[fresh[act]]
        dv = _FD * np.maximum(1.0, np.abs(v[need]))
        Vn = v[need][:, None, :] + dv[:, :, None] * np.eye(3)[None]
        V = np.concatenate([v[act], Vn.reshape(-1, 3)])
        ri = np.concatenate([act, np.repeat(need, 3)])
        top, Pn, Tn = _cur_top(V, S[ri], u[ri], nl[ri], L[ri], R, U[ri], c, honest)
        res = top[:n] - T[act]
        e = np.linalg.norm(res, axis=1)
        err[act] = e
        P[act], Tg[act] = Pn[:n], Tn[:n]
        stale = ~fresh[act]
        if len(need):
            base = top[:n][np.searchsorted(act, need)]
            J[need] = (top[n:].reshape(-1, 3, 3) - base[:, None, :]) / dv[:, :, None]
            fresh[need] = False
        done = (e < CUR_TOL) | ~np.isfinite(e)
        slow = ~done & stale & (e > 0.25 * e_prev[act])          # (a stale Jacobian that no longer helps: a new one)
        fresh[act[slow]] = True
        e_prev[act] = e
        if rnd == CUR_ROUNDS:
            break
        go = ~done & ~slow
        if go.any():
            g = act[go]
            try:
                step = np.linalg.solve(np.swapaxes(J[g], 1, 2), -res[go][..., None])[..., 0]
            except np.linalg.LinAlgError:
                step = np.zeros((len(g), 3))
                for i, j in enumerate(g):
                    try:
                        step[i] = np.linalg.solve(J[j].T, -res[go][i])
                    except np.linalg.LinAlgError:
                        err[j] = np.inf
                go_ok = np.isfinite(err[g])
                g, step = g[go_ok], step[go_ok]
            # (steps kept within half of a, 0.3 rad and a fifth of the span – a slack hang has a small a and metres to go)
            room = np.stack([0.5 * np.maximum(v[g, 0], 0.5), np.full(len(g), 0.3),
                             np.maximum(1.0, 0.2 * (L[g] - v[g, 2]))], axis=1)
            lim = np.maximum(1.0, (np.abs(step) / room).max(axis=1))
            new = v[g] + step / lim[:, None]
            new[:, 0] = np.maximum(new[:, 0], 1e-3)
            new[:, 2] = np.clip(new[:, 2], 0.0, L[g] - 1e-3)
            new[:, 1] = np.clip(new[:, 1], -0.95 * math.pi, 0.95 * math.pi)
            v[g] = new
        act = act[~done & np.isfinite(err[act])]
    return v, err, J, P, Tg


def _cur_valid(v, err, L):
    """Answers taken: landed, something lies on the seabed and something hangs, the tension on the seabed pointing
    towards the vessel's side (a piled-up cable has no touching-down answer: Newton may find one bent back past T)."""
    return (err < CUR_OK) & (v[:, 2] > 0.0) & (v[:, 2] < L - 1e-6) & (np.abs(v[:, 1]) < 0.5 * math.pi) & (v[:, 0] > 0.0)


def _cur_fill(res, j, v, J, P, Tg, T, S, u, nl, L, R):
    """Write the answers of the rows ``j`` into ``hang``'s dict ``res``."""
    tdp, s, d0, a = _cur_geom(v, S, u, nl, L, R)
    phi = v[:, 1]
    flat = _horiz(T - tdp)
    pl = _unit(np.cross(_Z, flat), nl)                    # square to the vertical plane through the TDP and T
    off = (P * pl[:, None, :]).sum(-1)
    far = np.argmax(np.abs(off), axis=1)
    lean = off[np.arange(len(j)), far]
    res["cur"][j] = True
    res["beta"][j] = phi
    res["lean"][j] = np.abs(lean)
    res["lean_side"][j] = pl * np.where(lean < 0.0, -1.0, 1.0)[:, None]
    res["cur_v"][j], res["cur_J"][j] = v, J
    res["cur_P"][j], res["cur_t"][j] = P, Tg
    res["a"][j] = a
    res["suspended"][j] = s
    res["laid"][j] = v[:, 2]
    res["tdp"][j] = tdp
    res["layback"][j] = np.linalg.norm(flat, axis=1)
    res["hdir"][j] = d0
    direction = -Tg[:, -1]
    res["direction"][j] = direction
    res["angle"][j] = np.arcsin(np.clip(-direction[:, 2], -1.0, 1.0))
    if R > 0.0:
        r = np.clip(np.minimum(R, 0.5 * v[:, 2]), 0.0, None)
        res["turn_phi"][j], res["turn_R"][j], res["turn_len"][j] = np.abs(phi), r, r * np.abs(phi)
    else:
        res["turn_phi"][j], res["turn_R"][j], res["turn_len"][j] = 0.0, 0.0, 0.0


def _cur_keys(res: dict, F: int) -> dict:
    res.update(cur=np.zeros(F, dtype=bool), beta=np.zeros(F), lean=np.zeros(F), lean_side=np.zeros((F, 3)),
               tdp_still=res["tdp"].copy(), cur_v=np.full((F, 3), np.nan), cur_J=np.full((F, 3, 3), np.nan),
               cur_P=np.zeros((F, CUR_STEPS + 1, 3)), cur_t=np.zeros((F, CUR_STEPS + 1, 3)), cur_scale=np.zeros(F))
    return res


def _cur_vector(current, F: int) -> np.ndarray:
    cu = np.asarray(current, dtype=float)
    U = np.zeros((F, 3))
    if cu.size:
        cu2 = cu.reshape(-1, cu.shape[-1]) if cu.ndim else np.zeros((1, 2))
        U[:, :2] = np.broadcast_to(cu2[:, :2], (F, 2))
    return U


def _hang_warm(top, start, aft, bottom_z, length, U, c, R, gv, gJ):
    """``hang_current`` straight from a warm start, without ``hang`` – or None where a moment does not land as a cable
    touching down (``hang_current`` then works it all out)."""
    T = np.asarray(top, dtype=float).reshape(-1, 3)
    F = len(T)
    S = np.broadcast_to(np.asarray(start, dtype=float), (F, 3)).copy()
    S[:, 2] = bottom_z
    u = np.tile(_unit(_horiz(np.asarray(aft, dtype=float).reshape(3))), (F, 1))
    d = _horiz(T - S)
    xi = -(d * u).sum(1)
    if not (xi > 1e-9).all():
        return None
    L = np.broadcast_to(np.asarray(length, dtype=float), (F,)).astype(float)
    nl = np.cross(_Z, -u)
    v, err, J, P, Tg = _cur_newton(gv, gJ, T, S, u, nl, L, R, U, c, True)
    if not _cur_valid(v, err, L).all():
        return None
    h = np.maximum(T[:, 2] - np.asarray(bottom_z, dtype=float), 1e-6)
    X0 = np.linalg.norm(d, axis=1)
    z = np.zeros(F)
    res = {"kind": np.full(F, NORMAL, dtype=np.int64), "h": h, "S": S, "T": T, "u": u, "L": L, "a": z.copy(),
           "suspended": z.copy(), "laid": z.copy(), "tdp": np.zeros((F, 3)), "layback": z.copy(), "angle": z.copy(),
           "direction": np.zeros((F, 3)), "excess": z.copy(), "xv": z.copy(), "hdir": np.zeros((F, 3)), "X0": X0,
           "xi": xi, "line": np.sqrt(X0 * X0 + h * h), "turn_phi": z.copy(), "turn_R": z.copy(), "turn_len": z.copy()}
    _cur_keys(res, F)
    res["tdp_still"][:] = np.nan                          # (not worked out on this way: ``tdp_still`` of the last full)
    _cur_fill(res, np.arange(F), v, J, P, Tg, T, S, u, nl, L, R)
    res["cur_scale"][:] = 1.0
    return res


def hang_current(top, start, aft, bottom_z, length, w, drag_k, current, a_min=0.0, approach=None, turn_r=0.0,
                 guess=None, honest: bool = True) -> dict:
    """``hang`` in a current (task 0403): the same dict, plus ``cur`` (F,) bool – the moments hung in the current (a
    cable that touches down, NORMAL; one piled up, lifted off its end or stretched keeps the still shape) –, ``beta``
    (F, rad) the tension's flat direction on the seabed from the lay line (towards the vessel, + to the left), ``lean``
    (F, m) how far the span leans out of the vertical plane through the touch-down and the hang-off, ``lean_side``
    (F, 3) the flat unit it leans to, ``cur_scale`` (F,) the share of the current it hangs in (1; less where no cable
    touching down can hang in all of it – a strong current against the lay pushing a slack span back past its
    touch-down), ``tdp_still`` (F, 3) the touch-down in still water (NaN when not worked out),
    ``cur_v`` (F, 3) the unknowns (a, φ, ℓ) and ``cur_J`` (F, 3, 3) their Jacobian – a warm start for the next call
    (``guess`` = {"v", "J"} or the v alone; NaN rows start cold) – and what ``points`` draws the span by (``cur_P``,
    ``cur_t``: its points and tangents at the RK4 nodes, from the touch-down).

    ``w`` the weight in water (N/m, or 1 with ``drag_k`` per weight), ``drag_k`` = ``drag_k(Ø)``, ``current`` (2,),
    (3,), (F, 2) or (F, 3) m/s in the hang's coordinates (only its flat part counts). ``honest`` False: the closed form
    (the whole current taken as across the cable – within 0.1 m across the lay up to 0.6 m/s, 30–50 % too far with or
    against it). A current of nothing gives ``hang``'s answer unchanged."""
    F = len(np.asarray(top, dtype=float).reshape(-1, 3))
    U = _cur_vector(current, F)
    c = float(drag_k) / max(float(w), 1e-300)
    R = max(float(turn_r), 0.0)
    gv = gJ = None
    if guess is not None:
        if isinstance(guess, dict):
            gv, gJ = guess.get("v"), guess.get("J")
        else:
            gv = guess
        gv = np.broadcast_to(np.asarray(gv, dtype=float).reshape(-1, 3), (F, 3))
        gJ = None if gJ is None else np.broadcast_to(np.asarray(gJ, dtype=float).reshape(-1, 3, 3), (F, 3, 3))
        if honest and c > 0.0 and approach is None and np.all(np.asarray(a_min) == 0.0) and np.isfinite(gv).all() \
                and (np.linalg.norm(U, axis=1) > CUR_MIN).all():
            fast = _hang_warm(top, start, aft, bottom_z, length, U, c, R, gv,
                              np.full((F, 3, 3), np.nan) if gJ is None else gJ)
            if fast is not None:
                return fast
    res = _cur_keys(hang(top, start, aft, bottom_z, length, a_min, approach, turn_r), F)
    sel = np.flatnonzero((res["kind"] == NORMAL) & (np.linalg.norm(U, axis=1) > CUR_MIN) & (c > 0.0)
                         & (res["suspended"] > 1e-6))
    if not len(sel):
        return res
    T, S, u, L = res["T"][sel], res["S"][sel], res["u"][sel], res["L"][sel]
    Us = U[sel]
    nl = np.cross(_Z, -u)                                  # (to the left of the way towards the vessel)
    hd = res["hdir"][sel]
    phi0 = np.arctan2((np.cross(-u, hd) * _Z).sum(1), (-u * hd).sum(1))
    v0 = np.stack([res["a"][sel], phi0, res["laid"][sel]], axis=1)
    m = len(sel)
    v, J = v0.copy(), np.full((m, 3, 3), np.nan)
    err = np.full(m, np.inf)
    P, Tg = np.zeros((m, CUR_STEPS + 1, 3)), np.zeros((m, CUR_STEPS + 1, 3))

    def solve(rows, start_v, start_J, hon, Ur=None):
        vv, ee, JJ, PP, TT = _cur_newton(start_v, start_J, T[rows], S[rows], u[rows], nl[rows], L[rows], R,
                                         Us[rows] if Ur is None else Ur, c, hon)
        return vv, np.where(_cur_valid(vv, ee, L[rows]), ee, np.inf), JJ, PP, TT

    def keep(rows, got):
        vv, ee, JJ, PP, TT = got
        better = ee < err[rows]
        r_ = rows[better]
        v[r_], err[r_], J[r_], P[r_], Tg[r_] = vv[better], ee[better], JJ[better], PP[better], TT[better]

    if gv is not None:
        g = gv[sel]
        warm = np.flatnonzero(np.isfinite(g).all(axis=1))
        if len(warm):
            keep(warm, solve(warm, g[warm], None if gJ is None else gJ[sel][warm], honest))
    cold = np.flatnonzero(~(err < CUR_OK))
    if len(cold):
        vc, ec, Jc, Pc, Tc = solve(cold, v0[cold], None, False)
        if not honest:
            keep(cold, (vc, ec, Jc, Pc, Tc))
        else:
            from_c = ec < 1e-3
            start_v = np.where(from_c[:, None], vc, v0[cold])
            start_J = np.where(from_c[:, None, None], Jc, np.nan)   # (the closed form's Jacobian: near the honest one)
            keep(cold, solve(cold, start_v, start_J, True))
            again = cold[~(err[cold] < CUR_OK)]
            if len(again):                       # (from the closed form it went astray: once more from the still answer)
                keep(again, solve(again, v0[again], None, True))
    scale = np.ones(m)
    bad = np.flatnonzero(~(err < CUR_OK))
    if len(bad) and honest:
        # (no cable touching down hangs in all of it – a strong current against the lay pushes a slack span back past
        # its touch-down –: it hangs in the largest share of it that it can, found by halving; the share eases in and
        # out with the moments, so the shape does not jump to the still one)
        lo, hi = np.zeros(len(bad)), np.ones(len(bad))
        best, best_J = v0[bad].copy(), np.full((len(bad), 3, 3), np.nan)
        for _ in range(CUR_BISECT):
            mid = 0.5 * (lo + hi)
            vv, ee, JJ, PP, TT = solve(bad, best, best_J, True, Us[bad] * mid[:, None])
            okm = ee < CUR_OK
            lo, hi = np.where(okm, mid, lo), np.where(okm, hi, mid)
            best[okm], best_J[okm] = vv[okm], JJ[okm]
            r_ = bad[okm]
            v[r_], err[r_], J[r_], P[r_], Tg[r_] = vv[okm], ee[okm], JJ[okm], PP[okm], TT[okm]
        scale[bad] = lo
    ok = np.flatnonzero(err < CUR_OK)
    if len(ok):
        _cur_fill(res, sel[ok], v[ok], J[ok], P[ok], Tg[ok], T[ok], S[ok], u[ok], nl[ok], L[ok], R)
        res["cur_scale"][sel[ok]] = scale[ok]
    return res


def _cur_points(res: dict, sel, lam):
    """The hanging part of the moments ``sel`` (hung in a current) at the arc lengths ``lam`` (n, k) from T: a cubic
    Hermite through the RK4 nodes (points and tangents)."""
    P, Tg = res["cur_P"][sel], res["cur_t"][sel]
    s = res["suspended"][sel][:, None]
    n = P.shape[1] - 1
    ds = np.maximum(s / n, 1e-300)
    sig = np.clip(s - lam, 0.0, s)
    x = sig / ds
    i = np.clip(np.floor(x).astype(np.int64), 0, n - 1)
    t = np.clip(x - i, 0.0, 1.0)[..., None]
    take = lambda M, k: np.take_along_axis(M, k[..., None], axis=1)
    p0, p1, t0, t1 = take(P, i), take(P, i + 1), take(Tg, i), take(Tg, i + 1)
    t2, t3 = t * t, t * t * t
    d = ds[..., None]
    out = ((2.0 * t3 - 3.0 * t2 + 1.0) * p0 + (t3 - 2.0 * t2 + t) * d * t0 + (3.0 * t2 - 2.0 * t3) * p1
           + (t3 - t2) * d * t1)
    return res["tdp"][sel][:, None, :] + out


class _Cur:
    """A current on a cable's hangs (task 0403): the current per moment, the drag per weight and the last answer of
    each moment with its Jacobian (a warm start for the next hang of it). ``take`` = the same for some of the moments
    (sharing the warm starts)."""

    def __init__(self, U, c: float, honest: bool = True):
        self.U, self.c, self.honest = U, float(c), honest
        self.v = np.full((len(U), 3), np.nan)
        self.J = np.full((len(U), 3, 3), np.nan)
        self.still = np.full((len(U), 3), np.nan)
        self.scale = np.ones(len(U))
        self.rows = np.arange(len(U))

    def take(self, idx):
        out = _Cur.__new__(_Cur)
        out.__dict__.update(self.__dict__)
        idx = np.asarray(idx)
        out.rows = self.rows[np.flatnonzero(idx) if idx.dtype == bool else idx.astype(np.int64)]
        return out

    def hang(self, top, start, aft, bottom_z, length, a_min=0.0, approach=None, turn_r=0.0) -> dict:
        rows = self.rows
        res = hang_current(top, start, aft, bottom_z, length, 1.0, self.c,
                           self.U[rows] * self.scale[rows][:, None], a_min, approach, turn_r,
                           guess={"v": self.v[rows], "J": self.J[rows]}, honest=self.honest)
        got = res["cur"]
        self.scale[rows[got]] *= res["cur_scale"][got]          # (a share of it, once: the warm starts are for that)
        res["cur_scale"][got] = self.scale[rows[got]]
        self.v[rows[got]] = res["cur_v"][got]
        self.J[rows[got]] = res["cur_J"][got]
        known = np.isfinite(res["tdp_still"]).all(axis=1)
        self.still[rows[known]] = res["tdp_still"][known]
        res["tdp_still"][~known] = self.still[rows[~known]]      # (a warm hang: the still touch-down of the last full one)
        return res


def _cur_of(current, drag_k, weight, F: int, honest: bool = True):
    """A ``_Cur`` for F moments, or None (no current, no drag or no weight: the still hang, bit for bit)."""
    if current is None or not float(drag_k) > 0.0 or not float(weight) > 0.0:
        return None
    cu = np.asarray(current, dtype=float)
    if cu.size == 0:
        return None
    U = np.zeros((F, 3))
    cu2 = cu.reshape(-1, cu.shape[-1]) if cu.ndim else np.zeros((1, 2))
    U[:, :2] = np.broadcast_to(cu2[:, :2], (F, 2))
    if not (np.linalg.norm(U, axis=1) > CUR_MIN).any():
        return None
    return _Cur(U, float(drag_k) / float(weight), honest)


def _hang_with(cur, rows, top, start, aft, bottom_z, length, a_min=0.0, approach=None, turn_r=0.0) -> dict:
    """``hang`` – in the current ``cur`` (a ``_Cur``; None: still water, exactly ``hang``) for its moments ``rows``
    (None: all of them)."""
    if cur is None:
        return hang(top, start, aft, bottom_z, length, a_min, approach, turn_r)
    return (cur if rows is None else cur.take(rows)).hang(top, start, aft, bottom_z, length, a_min, approach, turn_r)


def points(res: dict, lam) -> np.ndarray:
    """Points of the cable at the arc lengths ``lam`` (F, k) from T (0) towards S (``res['L']``), (F, k, 3)."""
    lam = np.asarray(lam, dtype=float)
    F = len(res["kind"])
    lam = np.broadcast_to(lam, (F,) + lam.shape[-1:]).astype(float)
    kind, a, h, s = res["kind"], res["a"], res["h"], res["suspended"]
    T, S, u, hdir, tdp = res["T"], res["S"], res["u"], res["hdir"], res["tdp"]
    zb = S[:, 2]
    out = np.zeros(lam.shape + (3,))
    z_up = np.array([0.0, 0.0, 1.0])
    # touching down (NORMAL, PILED): sigma from the TDP = s - lam on the hanging part, then laid
    sig = np.clip(s[:, None] - lam, 0.0, None)
    a2 = np.maximum(a, 1e-300)[:, None]
    xh = a2 * np.arcsinh(sig / a2)
    zh = np.sqrt(a2 * a2 + sig * sig) - a2
    hang_pts = tdp[:, None, :] + hdir[:, None, :] * xh[..., None] + z_up * zh[..., None]
    hang_pts[..., 2] = zb[:, None] + zh
    cur = res.get("cur")                        # (task 0403: hung in a current – the RK4 span)
    if cur is not None and np.any(cur):
        cs = np.flatnonzero(cur)
        hang_pts[cs] = _cur_points(res, cs, lam[cs])
    beyond = np.clip(lam - s[:, None], 0.0, None)
    # (task 0491: from the touch-down an arc onto the lay line first – none without ``turn_len``)
    arc_len = np.asarray(res.get("turn_len", np.zeros(F)), dtype=float)
    q_line = np.clip(beyond - arc_len[:, None], 0.0, None)        # along the line from where the arc ends (Q)
    arc_pts, Q = _turn_points(res, np.minimum(beyond, arc_len[:, None]))
    laid_pts = np.where((beyond <= arc_len[:, None])[..., None], arc_pts,
                        Q[:, None, :] + u[:, None, :] * q_line[..., None])
    laid_pts[..., 2] = zb[:, None]
    normal = np.where((lam <= s[:, None])[..., None], hang_pts, laid_pts)
    out[:] = normal
    pile = kind == PILED
    if pile.any():
        # straight from S along the lay line, the extra length in one bight next to the TDP (task 0248); a bight that
        # lay there when the hang-off was let go stays where it lay further on
        b = bight(res)
        q = q_line[pile]
        along, side = _laid_at(q, *(b[k][pile][:, None] for k in ("R", "theta", "length", "span", "f_R", "f_theta",
                                                                    "f_length", "f_span", "f_at")))
        n = b["side"][pile]
        pts = Q[pile][:, None, :] + u[pile][:, None, :] * along[..., None] + n[:, None, :] * side[..., None]
        pts = np.where((beyond[pile] <= arc_len[pile][:, None])[..., None], arc_pts[pile], pts)
        pts[..., 2] = zb[pile][:, None]
        hp = hang_pts[pile]
        out[pile] = np.where((lam[pile] <= s[pile][:, None])[..., None], hp, pts)
    lift = kind == LIFTED
    if lift.any():
        al, xv = a[lift][:, None], res["xv"][lift][:, None]
        L = res["L"][lift][:, None]
        sigma = np.clip(L - lam[lift], 0.0, None)          # arc length from S
        x = xv + al * np.arcsinh(sigma / al + np.sinh(-xv / al))
        z = al * (np.cosh((x - xv) / al) - np.cosh(xv / al))
        hd = res["hdir"][lift]
        p = S[lift][:, None, :] + hd[:, None, :] * x[..., None]
        p[..., 2] = zb[lift][:, None] + z
        out[lift] = p
    st = kind == STRETCHED
    if st.any():
        f = np.clip(lam[st] / np.maximum(res["L"][st][:, None], 1e-300), 0.0, 1.0)
        out[st] = T[st][:, None, :] + (S[st] - T[st])[:, None, :] * f[..., None]
    return out


def _turn_points(res: dict, q):
    """(points (F, k, 3), Q (F, 3)) of the arc onto the lay line (task 0491) at the arc lengths ``q`` (F, k) from the
    touch-down, and where it ends on the line: it starts heading away from T (−``hdir``) and turns by ``turn_phi`` on
    ``turn_R`` towards the lay direction ``u``. Without an arc every point is the touch-down (Q too)."""
    tdp, u, hdir = res["tdp"], res["u"], res["hdir"]
    F = len(tdp)
    phi = np.asarray(res.get("turn_phi", np.zeros(F)), dtype=float)
    R = np.asarray(res.get("turn_R", np.zeros(F)), dtype=float)
    d0 = _unit(-_horiz(hdir), u)
    sgn = np.sign((np.cross(d0, u) * np.array([0.0, 0.0, 1.0])).sum(1))[:, None]
    toward = np.cross(np.array([0.0, 0.0, 1.0]), d0) * np.where(sgn == 0.0, 1.0, sgn)   # (to the arc's centre)
    a = np.asarray(q, dtype=float) / np.maximum(R, 1e-300)[:, None]
    pts = tdp[:, None, :] + R[:, None, None] * (np.sin(a)[..., None] * d0[:, None, :]
                                                + (1.0 - np.cos(a))[..., None] * toward[:, None, :])
    Q = tdp + R[:, None] * (np.sin(phi)[:, None] * d0 + (1.0 - np.cos(phi))[:, None] * toward)
    none = R * phi <= 0.0
    if none.any():
        pts[none] = tdp[none][:, None, :]
        Q[none] = tdp[none]
    return pts, Q


def _sinc(t):
    t = np.asarray(t, dtype=float)
    return np.where(np.abs(t) < 1e-8, 1.0 - t * t / 6.0, np.sin(t) / np.where(np.abs(t) < 1e-8, 1.0, t))


def _theta_for(want_sinc) -> np.ndarray:
    """θ in [0, π] with sin θ / θ = ``want_sinc`` (0 … 1; it falls monotonically over [0, π])."""
    want = np.clip(np.asarray(want_sinc, dtype=float), 0.0, 1.0)
    lo, hi = np.zeros(want.shape), np.full(want.shape, math.pi)
    for _ in range(BIGHT_ROUNDS):
        mid = 0.5 * (lo + hi)
        big = _sinc(mid) > want                          # sinc still too big: turn more
        lo, hi = np.where(big, mid, lo), np.where(big, hi, mid)
    return 0.5 * (lo + hi)


def _theta_for_radius(excess, r_min) -> np.ndarray:
    """The largest θ whose bight carrying ``excess`` has the radius ``r_min``: R = e / (4 θ (1 − sinc θ)) falls as θ
    grows."""
    e, r = np.asarray(excess, dtype=float), np.asarray(r_min, dtype=float)
    lo, hi = np.zeros(e.shape), np.full(e.shape, math.pi)
    for _ in range(BIGHT_ROUNDS):
        mid = 0.5 * (lo + hi)
        g = 4.0 * mid * (1.0 - _sinc(mid))
        wide = e >= r * g                                # R(mid) >= r_min: may turn more
        lo, hi = np.where(wide, mid, lo), np.where(wide, hi, mid)
    return lo


def bight(res: dict) -> dict:
    """The bight of a piled cable on the seabed (task 0248): from the TDP along the lay line ``u`` towards S the cable
    lies in **one smooth curve to one side** and then straight on to S. The curve is four circular arcs of one radius
    R – off the line by θ, back across by 2θ, onto the line by θ – so it leaves the TDP and meets the straight in line
    (no kink), with no point of it tighter than R. It carries the extra length e = laid − (S … TDP) over the stretch
    ``span`` next to the TDP: span = length · sin θ / θ, length = 4 R θ.

    R is ``BIGHT_EASE`` x the cable's smallest bend radius ``res['r_min']``: a small extra length lies in a long, flat
    curve (θ small), a large one in a compact, rounder bight close to the touch-down (θ up to ``BIGHT_TURN_MAX``, an Ω;
    beyond that R grows instead – the feet of the Ω would cross). Without a bend radius the turn is ``BIGHT_TURN``.
    The stretch never reaches past ``res['keep']`` metres from S (the cable that lay there when its hang-off was let
    go stays where it lay) nor past S: where it would, the bight turns more – it grows sideways, up to a loop (θ = π)
    – and may then be tighter than ``r_min`` (a warned case, or a let-go whose slide forward could not take up its
    extra length). Without ``r_min`` / ``keep`` in ``res`` (NaN or missing): none / nothing kept.

    **A bight that lay there when the hang-off was let go** (``res['frozen_span']``, ``res['frozen_extra']``: its
    span and extra length then, NaN / 0: none) lies where it lay – from ``keep`` metres from S on, towards the TDP –
    and only the extra length beyond its own goes into the bight next to the TDP (in the stretch between the two).
    Should there be less extra length than it had (nothing piles up that much), it keeps its span and lies flatter.

    Returns arrays over the moments: ``R``, ``theta``, ``length`` (of the curve), ``span`` (along the line), ``side``
    (F, 3) the flat unit it bends towards; the kept bight's ``f_R``, ``f_theta``, ``f_length``, ``f_span`` and
    ``f_at`` (from the TDP along the line to its start); zeros where the cable is not piled."""
    kind = res["kind"]
    F = len(kind)
    pile = kind == PILED
    out = {k: np.zeros(F) for k in ("R", "theta", "length", "span", "f_R", "f_theta", "f_length", "f_span", "f_at")}
    u = res["u"]
    side = np.cross(np.array([0.0, 0.0, 1.0]), u)
    out["side"] = side / np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-12)
    if not pile.any():
        return out

    def per(key, default):
        v = np.asarray(res.get(key, np.full(F, default)), dtype=float)
        return np.broadcast_to(v, (F,))[pile]

    xs = np.asarray(res["xi"], dtype=float)[pile]                          # S … TDP (… Q, task 0491) along the line
    arc = np.asarray(res.get("turn_len", np.zeros(F)), dtype=float)[pile]  # (the arc onto the line: not extra)
    e = np.clip(np.asarray(res["laid"], dtype=float)[pile] - arc - xs, 0.0, None)
    r_min = per("r_min", 0.0)
    r_min = np.where(np.isfinite(r_min), np.maximum(r_min, 0.0), 0.0)
    keep = per("keep", np.nan)
    keep = np.clip(np.where(np.isfinite(keep), keep, 0.0), 0.0, xs)
    f_span, f_e = per("frozen_span", np.nan), per("frozen_extra", 0.0)
    frozen = np.isfinite(f_span) & np.isfinite(f_e) & (f_e > 1e-12) & (keep + np.nan_to_num(f_span) <= xs + 1e-9)
    f_span = np.where(frozen, np.nan_to_num(f_span), 0.0)
    f_e = np.where(frozen, np.minimum(np.nan_to_num(f_e), e), 0.0)          # (less extra than it had: it lies flatter)
    f_th = np.where(frozen, _theta_for(f_span / np.maximum(f_span + f_e, 1e-300)), 0.0)
    f_len = f_span + f_e
    out["f_R"][pile] = np.where(frozen, f_len / np.maximum(4.0 * f_th, 1e-300), 0.0)
    out["f_theta"][pile], out["f_length"][pile], out["f_span"][pile] = f_th, f_len, f_span
    out["f_at"][pile] = np.where(frozen, xs - keep - f_span, 0.0)
    e = e - f_e                                                             # what the bight next to the TDP carries
    room = np.clip(xs - keep - f_span, 0.0, xs)                             # the stretch it may use
    th = np.full(len(xs), BIGHT_TURN)
    tight = r_min > 0.0
    if tight.any():
        th[tight] = np.minimum(_theta_for_radius(e[tight], BIGHT_EASE * r_min[tight]), BIGHT_TURN_MAX)
    th = np.maximum(th, 1e-6)
    sc = _sinc(th)
    span = e * sc / np.maximum(1.0 - sc, 1e-300)
    cramped = span > room
    if cramped.any():                                    # no room for it: it turns more (sideways, up to a loop)
        th[cramped] = np.maximum(_theta_for(room[cramped] / np.maximum(room[cramped] + e[cramped], 1e-300)), th[cramped])
        span = np.where(cramped, room, span)
    length = span + e
    none = e <= 1e-12
    out["R"][pile] = np.where(none, 0.0, length / np.maximum(4.0 * th, 1e-300))
    out["theta"][pile] = np.where(none, 0.0, th)
    out["length"][pile] = np.where(none, 0.0, length)
    out["span"][pile] = np.where(none, 0.0, span)
    return out


def _laid_at(q, R, th, length, span, f_R, f_th, f_length, f_span, f_at):
    """(along, side) of the cable on the seabed at arc length ``q`` from the TDP (piled moments): the bight next to
    the TDP, straight, the kept bight (``f_*``, starting ``f_at`` along the line from the TDP), straight to S."""
    q = np.asarray(q, dtype=float)
    a1, s1 = _bight_at(np.minimum(q, length), R, th)
    along = np.where(q > length, span + (q - length), a1)
    side = np.where(q > length, 0.0, s1)
    q_f = length + np.maximum(f_at - span, 0.0)              # where the kept bight starts, along the cable
    has = f_length > 0.0
    t = q - q_f
    a2, s2 = _bight_at(np.clip(t, 0.0, f_length), f_R, f_th)
    in_f = has & (t > 0.0)
    along = np.where(in_f, f_at + np.where(t > f_length, f_span + (t - f_length), a2), along)
    side = np.where(in_f & (t <= f_length), s2, side)
    return along, side


def _bight_at(q, R, theta):
    """(along, side): the point at arc length ``q`` (…, k) along the bight of radius R and turn θ (…, 1), from its
    start at the TDP: along the line and off it."""
    q = np.asarray(q, dtype=float)
    R = np.broadcast_to(np.asarray(R, dtype=float), q.shape)
    th = np.broadcast_to(np.asarray(theta, dtype=float), q.shape)
    Rs = np.maximum(R, 1e-300)
    a1 = R * th                                           # end of the first arc, of the second (3 R θ), total 4 R θ
    a2 = 3.0 * R * th
    # first arc: heading 0 -> θ (turning towards the side)
    t1 = np.minimum(q, a1) / Rs
    x = R * np.sin(t1)
    y = R * (1.0 - np.cos(t1))
    # second arc: heading θ -> −θ
    t2 = np.clip(q - a1, 0.0, 2.0 * a1) / Rs
    x = x + R * (np.sin(th) - np.sin(th - t2))
    y = y + R * (np.cos(th - t2) - np.cos(th))
    # third arc: heading −θ -> 0
    t3 = np.clip(q - a2, 0.0, a1) / Rs
    x = x + R * (np.sin(t3 - th) + np.sin(th))
    y = y + R * (np.cos(th) - np.cos(t3 - th))
    flat = R <= 0.0
    return np.where(flat, q, x), np.where(flat, 0.0, y)


# ---------------------------------------------------------------------------
# leaving the last wheel
# ---------------------------------------------------------------------------

def _rot(rho, k, psi):
    """rho (F, 3) square to k (F, 3) turned by psi (F,) about k."""
    c, s = np.cos(psi)[:, None], np.sin(psi)[:, None]
    return rho * c + np.cross(k, rho) * s


def wheel_point(centre, axis, radius, side, arrive, psi):
    """(T, tangent): the point at the wrap ``psi`` round the wheel from the arrival point ``arrive`` and the
    cable's direction there. centre, axis, arrive (F, 3); radius (F,) or scalar; side ±1 (turns about ±axis)."""
    centre = np.asarray(centre, dtype=float).reshape(-1, 3)
    F = len(centre)
    k = _unit(np.asarray(axis, dtype=float).reshape(-1, 3) * np.asarray(side, dtype=float).reshape(-1, 1))
    k = np.broadcast_to(k, (F, 3))
    rho = np.asarray(arrive, dtype=float).reshape(-1, 3) - centre
    rho = rho - (rho * k).sum(1, keepdims=True) * k
    rho = _unit(rho)
    r = np.broadcast_to(np.asarray(radius, dtype=float), (F,))
    psi = np.broadcast_to(np.asarray(psi, dtype=float), (F,))
    rp = _rot(rho, k, psi)
    return centre + rp * r[:, None], np.cross(k, rp)


def _wrap_of(direction, k, t0):
    """The wrap at which the wheel's tangent points along ``direction`` (projected on the wheel's plane)."""
    e = direction - (direction * k).sum(1, keepdims=True) * k
    e = _unit(e)
    return np.arctan2((np.cross(t0, e) * k).sum(1), (t0 * e).sum(1))


def _in_range(want, wmax):
    """The wrap ``want`` (rad, -π … π) turned by a whole turn where that brings it nearer the range 0 … wmax: half a
    turn and a bit round a 180° chute is beyond its end (steep), not before its start (task 0125)."""
    want = np.asarray(want, dtype=float)
    best, gap = want.copy(), np.maximum(np.maximum(-want, want - wmax), 0.0)
    for turn in (2.0 * math.pi, -2.0 * math.pi):
        w = want + turn
        g = np.maximum(np.maximum(-w, w - wmax), 0.0)
        better = g < gap - 1e-12
        best, gap = np.where(better, w, best), np.where(better, g, gap)
    return best


def _way_want(res: dict, k, t0, wmax) -> np.ndarray:
    """(F,): the wrap the catenary wants to leave at (task 0172, 0374) – where the wheel's tangent points along the
    catenary's direction at T; for a wheel lying (nearly) flat (its plane holds less than ``FLAT`` of "down": a
    quadrant tipped flat) blended towards where it points along the lay direction ``u`` (from the touch-down towards
    S), fully that where it lies flat. A cable hanging straight down past a flat wheel has no direction in the wheel's
    plane worth the name: its sideways part moved the leave point from one end of the gutter to its middle and back.
    Task 0374: the two WRAPS are blended, not the two directions – where they point opposite ways (a gutter tipped about
    the lay line: "down" at its near end, the lay at its far end) a blend of directions passed through nothing and the
    leave point jumped from one end to the other in one step; the wraps' blend goes over the gutter from end to end."""
    # a piled cable reads its wrap from straight down (task 0172). (Task 0374 tried easing that in over the first metre
    # piled: it gave a second answer near "stretched" and the moments flickered between them – the slide does the job)
    d = np.where((res["kind"] == PILED)[:, None], np.array([0.0, 0.0, -1.0]), res["direction"])
    want_d = _in_range(_wrap_of(d, k, t0), wmax)
    u = res["u"]
    u_in = u - (u * k).sum(1, keepdims=True) * k
    down_in = np.sqrt(np.clip(1.0 - k[:, 2] ** 2, 0.0, 1.0))      # how much of "down" the wheel's plane holds
    w = np.clip(1.0 - down_in / FLAT, 0.0, 1.0)
    w = np.where(np.linalg.norm(u_in, axis=1) > 1e-9, w, 0.0)
    if not (w > 0.0).any():
        return want_d
    want_u = _in_range(_wrap_of(u, k, t0), wmax)
    # the cable's own wrap counts as much as its direction lies in the wheel's plane: a cable hanging (nearly) straight
    # down past a flat wheel has a wrap that turns round in no time (its few degrees off the vertical point anywhere)
    mag = np.linalg.norm(d - (d * k).sum(1, keepdims=True) * k, axis=1)
    # beyond both ends (the cable points out of the open side of a gutter): the turn nearer the lay's end
    x = _wrap_of(d, k, t0)
    best = want_d.copy()
    for turn in (0.0, 2.0 * math.pi, -2.0 * math.pi):
        c = x + turn
        out_c = np.maximum(np.maximum(-c, c - wmax), 0.0)
        out_b = np.maximum(np.maximum(-best, best - wmax), 0.0)
        nearer = np.abs(np.clip(c, 0.0, wmax) - want_u) < np.abs(np.clip(best, 0.0, wmax) - want_u) - 1e-12
        best = np.where((out_c > 0.0) & (out_b > 0.0) & nearer, c, best)
    # both taken into the wheel's range first: the blend of two ends is a point on the wheel between them
    lo, hi = -0.25 * math.pi, wmax + 0.25 * math.pi
    a, b = np.clip(best, lo, hi), np.clip(want_u, lo, hi)
    wd = (1.0 - w) * mag
    blend = (wd * a + w * b) / np.maximum(wd + w, 1e-300)
    return np.where(w > 0.0, blend, want_d)


def _bend(t, d):
    """(theta, m): the turn from the unit tangent t to the unit direction d, and the unit m square to t towards d."""
    c = np.clip((t * d).sum(1), -1.0, 1.0)
    m = d - c[:, None] * t
    n = np.linalg.norm(m, axis=1, keepdims=True)
    m = np.where(n > 1e-12, m / np.maximum(n, 1e-300), 0.0)
    return np.arccos(c), m


def _bend_low(T, t, m, r, theta) -> np.ndarray:
    """(F,): the lowest height a free bend (from T along t, turning towards m by theta on the radius r) reaches."""
    phi = theta[:, None] * np.linspace(0.0, 1.0, 33)[None, :]
    z = T[:, 2, None] + r[:, None] * (np.sin(phi) * t[:, 2, None] + (1.0 - np.cos(phi)) * m[:, 2, None])
    return z.min(axis=1)


def _bend_fit(T, t, m, r, theta, floor: float) -> np.ndarray:
    """(F,): how far (≤ theta) a free bend from T along t, turning towards m on the radius r, turns before it comes
    down to the height ``floor`` (task 0172: it ends there, on the seabed, instead of curling into it).
    Task 0374: in closed form. Its height z(φ) = z₀ + r (t_z sin φ + m_z (1 − cos φ)) is a sine in φ; the first φ
    where it comes down to the floor is where that sine first falls to a known level (before: a grid of 64 steps and a
    bisection, a third of a sea cable's solve)."""
    T, t, m = (np.asarray(x, dtype=float).reshape(-1, 3) for x in (T, t, m))
    r = np.broadcast_to(np.asarray(r, dtype=float), (len(T),))
    theta = np.asarray(theta, dtype=float)
    # z(φ) − floor = D + r A sin(φ − δ), with A sin(φ − δ) = t_z sin φ − m_z cos φ
    a_, b_ = t[:, 2], m[:, 2]
    A = np.hypot(a_, b_)
    D = T[:, 2] - floor + r * b_
    delta = np.arctan2(b_, a_)
    rA = r * A
    with np.errstate(divide="ignore", invalid="ignore"):
        lvl = np.where(rA > 1e-300, -D / rA, np.where(D <= 0.0, np.inf, -np.inf))
    out = theta.copy()
    start_below = T[:, 2] <= floor
    reach = (lvl > -1.0) & ~start_below                     # the sine can come down to the level at all
    if reach.any():
        s_ = np.clip(lvl, -1.0, 1.0)
        x0 = -delta                                          # x = φ − δ at φ = 0
        xe = math.pi - np.arcsin(s_)                         # where sin x falls through the level
        k_ = np.ceil((x0 - xe) / (2.0 * math.pi))
        phi = xe + 2.0 * math.pi * k_ + delta                # the first such x at or after x0, as φ
        out = np.where(reach & (phi <= theta), np.maximum(phi, 0.0), out)
    return np.where(start_below, 0.0, out)


def bend_points(res: dict, n: int, lo=None, hi=None):
    """(points (F, n, 3), arc lengths (F, n) from the wheel's leave point): the free bend between the wheel and the
    catenary (``hang_off``), at n steps of equal turn ending where the catenary starts (all at the leave point when
    there is no bend). Task 0408: a bend that comes onto the seabed turns three times – ``bend`` towards ``bend_m``,
    ``bend2`` towards ``bend_m2`` (level), ``bend3`` towards ``bend_m3`` (on the seabed) – drawn as one, the steps
    spread over all of it. ``lo`` / ``hi`` (F,): only the part of it between these turns (rad, 0 … ``bend_turn``),
    the n points after ``lo`` up to ``hi``."""
    theta, rb = res["bend"], res["bend_r"]
    F = len(theta)
    turns = [(theta, res["bend_m"], rb)]
    for key in ("2", "3"):
        if "bend" + key in res:
            rk = np.asarray(res.get("bend_r" + key, rb), dtype=float)
            turns.append((np.asarray(res["bend" + key], dtype=float), np.asarray(res["bend_m" + key], dtype=float), rk))
    total = sum(th for th, _m, _r in turns)
    a = np.zeros(F) if lo is None else np.asarray(lo, dtype=float)
    b = total if hi is None else np.asarray(hi, dtype=float)
    phi = a[:, None] + (b - a)[:, None] * (np.arange(1, n + 1) / max(n, 1))[None, :]
    p = np.broadcast_to(res["T_wheel"][:, None, :], (F, n, 3)).copy()
    pp, d = res["T_wheel"].copy(), res["bend_t"].copy()       # where a turn starts, its direction
    done = np.zeros(F)
    s = np.zeros((F, n))
    for th, m, rk in turns:
        part = np.clip(phi - done[:, None], 0.0, th[:, None])  # how much of this turn each point has made
        p = p + rk[:, None, None] * (np.sin(part)[..., None] * d[:, None, :]
                                     + (1.0 - np.cos(part))[..., None] * m[:, None, :])
        s = s + rk[:, None] * part
        pp, d = _arc(pp, d, m, rk, th)
        done = done + th
    return p, s


JUMP = 0.5                      # rad: the wrap of a frame this far from the frames round it is the other answer
SPIKE = 2                       # frames: at most this many frames in a row on the other answer are put back


def _rows(x, sel, F: int):
    """The rows ``sel`` of an input of ``hang_off`` that has one row per moment; shared inputs as they are."""
    a = np.asarray(x, dtype=float)
    if a.ndim == 2 and a.shape[0] == F:
        return a[sel]
    if a.ndim == 1 and a.shape[0] == F:        # (only the per-moment inputs come here: start and aft never do)
        return a[sel]
    return x


def _vec_rows(x, sel, F: int):
    """The rows ``sel`` of a point or direction given per moment ((F, 3)); one given for all ((3,)) as it is – also when
    there are exactly 3 moments (task 0374's tester: ``_rows`` took a (3,) vector for one number per moment then)."""
    a = np.asarray(x, dtype=float)
    return a[sel] if a.ndim == 2 and a.shape[0] == F else x


def hang_off_steady(centre, axis, radius, side, arrive, wrap_max, start, aft, bottom_z, length0,
                    frames=None, r_min=0.0, land=True, turn_r=0.0, current=None, drag_k=0.0, weight=0.0) -> dict:
    """``hang_off`` along an animation, each moment kept on the answer of the moment before (task 0160, bug hunt 0147
    row 21a). Where the wheel lies nearly flat (a sheave let go, settling onto the seabed) the wrap has two answers,
    and a moment worked out on its own now and then took the other one: the cable slid 0.8 m for one frame and back.
    A run of at most ``SPIKE`` moments whose wrap is more than ``JUMP`` from the moments on both sides (which agree)
    is worked out again starting from the moment before; a moment that then lands near it takes that answer.
    ``frames`` (F,): the frame number of each moment (only moments next to each other are compared).

    ``current`` / ``drag_k`` / ``weight`` (task 0403): the spans hang in that current (``hang_off``); None or a current
    of nothing: still water, the same numbers as before bit for bit. All moments are worked out at once."""
    rk = {} if np.isscalar(r_min) and float(r_min) == 0.0 else {"r_min": r_min}
    if not (np.isscalar(land) and bool(land)):
        rk["land"] = land
    tk = {"turn_r": float(turn_r)} if float(turn_r) > 0.0 else {}
    F0 = len(np.asarray(centre, dtype=float).reshape(-1, 3))
    cur = _cur_of(current, drag_k, weight, F0)
    if cur is not None:
        tk["cur"] = cur
    res = hang_off(centre, axis, radius, side, arrive, wrap_max, start, aft, bottom_z, length0, **rk, **tk)
    psi = res["psi"]
    F = len(psi)
    fr = np.arange(F) if frames is None else np.asarray(frames)
    j = 1
    while j < F - 1:
        if fr[j] != fr[j - 1] + 1 or abs(psi[j] - psi[j - 1]) <= JUMP:
            j += 1
            continue
        end = None
        for e in range(j + 1, min(F, j + SPIKE + 1)):
            if fr[e] != fr[e - 1] + 1:
                break
            if abs(psi[e] - psi[j - 1]) <= JUMP:
                end = e
                break
        if end is None:
            j += 1
            continue
        sel = np.arange(j, end)
        sub = hang_off(*(_rows(x, sel, F) for x in (centre, axis, radius, side, arrive, wrap_max)), start, aft,
                       bottom_z, _rows(length0, sel, F), psi0=np.full(len(sel), psi[j - 1]),
                       **{k: _rows(v, sel, F) for k, v in rk.items()},
                       **{k: (v.take(sel) if k == "cur" else v) for k, v in tk.items()})
        good = np.abs(sub["psi"] - psi[j - 1]) <= JUMP
        if good.any():
            for key, v in res.items():
                if isinstance(v, np.ndarray) and v.shape[:1] == (F,) and key in sub:
                    v[sel[good]] = sub[key][good]
        j = end
    wheel = (centre, axis, radius, side, arrive, wrap_max)
    if cur is None:
        res = _slide(res, fr, wheel, start, aft, bottom_z, length0, r_min, land, turn_r)
        return _ease(res, fr, wheel, start, aft, bottom_z, length0, r_min, land, turn_r)
    res = _slide(res, fr, wheel, start, aft, bottom_z, length0, r_min, land, turn_r, cur=cur)
    return _ease(res, fr, wheel, start, aft, bottom_z, length0, r_min, land, turn_r, cur=cur)


SLIDE_FOLLOW = 4.0              # … plus this many times how far the wheel and the cable's length moved in that frame
SLIDE = 0.1                     # m: the leave point moves at most this far round its wheel between neighbouring frames


def _moved(wheel, length0, F: int, length_share: float = 1.0) -> np.ndarray:
    """(F,): how far the wheel, where the cable arrives on it and the cable's length (x ``length_share``) moved since
    the moment before."""
    r = np.broadcast_to(np.asarray(wheel[2], dtype=float), (F,))
    moved = np.zeros(F)
    for x in (wheel[0], wheel[4]):
        a = np.asarray(x, dtype=float)
        if a.ndim == 2 and len(a) == F:
            moved[1:] += np.linalg.norm(np.diff(a, axis=0), axis=1)
    ax = np.asarray(wheel[1], dtype=float)
    if ax.ndim == 2 and len(ax) == F:
        moved[1:] += r[1:] * np.linalg.norm(np.diff(ax, axis=0), axis=1)
    L0 = np.asarray(length0, dtype=float)
    if L0.ndim == 1 and len(L0) == F:
        moved[1:] += length_share * np.abs(np.diff(L0))
    return moved


def _slide(res: dict, fr, wheel, start, aft, bottom_z, length0, r_min=0.0, land=True, turn_r=0.0, cur=None) -> dict:
    """Task 0374 (0172's open point 1): the leave point slides round its wheel, at most ``SLIDE`` m between
    neighbouring frames, instead of jumping. A slack cable on a gutter tipping through flat has two places to lie (its
    answer folds: the one it lies at goes away and the next is at the other end), and the moment it went its leave
    point jumped 4–7 m in one frame. Now it keeps the end it was at and slides over to the other in a few frames; the
    moments on the way are worked out at the wrap they have reached."""
    psi = res["psi"]
    F = len(psi)
    if F < 2:
        return res
    r = np.broadcast_to(np.asarray(wheel[2], dtype=float), (F,))
    # what moved between the frames (the wheel, where the cable arrives on it, the cable's length): a leave point
    # that moves because these do (a cable let go settling, a wheel swinging) is followed; only a jump while (almost)
    # nothing moved – the fold – is slid
    moved = _moved(wheel, length0, F)
    step = (SLIDE + SLIDE_FOLLOW * moved) / np.maximum(r, 1e-9)
    lim = psi.copy()
    for j in range(1, F):
        if fr[j] == fr[j - 1] + 1:
            lim[j] = min(max(psi[j], lim[j - 1] - step[j]), lim[j - 1] + step[j])
    sel = np.flatnonzero(np.abs(lim - psi) > 1e-9)
    if not len(sel):
        return res
    sub = hang_off(*(_rows(x, sel, F) for x in wheel), start, aft, bottom_z, _rows(length0, sel, F),
                   psi_fixed=lim[sel], r_min=_rows(r_min, sel, F), land=_rows(land, sel, F), turn_r=turn_r,
                   cur=None if cur is None else cur.take(sel))
    for key, v in res.items():
        if isinstance(v, np.ndarray) and v.shape[:1] == (F,) and key in sub:
            v[sel] = sub[key]
    return res


EASE = 0.25                     # m: the catenary's start moves at most this far between neighbouring frames (+ what
#                                 moved, as ``SLIDE``) – task 0408
EASE_GRID = 13                  # shares of the way to a moment's own free bend looked at …
EASE_DRY_ROUNDS = 4             # bisection steps where keeping a blend out of the seabed moved the start too far
EASE_REFINE = 1                 # … and this many times again, finer, between the two around the answer


def _ease(res: dict, fr, wheel, start, aft, bottom_z, length0, r_min=0.0, land=True, turn_r=0.0, cur=None) -> dict:
    """Task 0408 (0374's open point 1): the catenary's start never jumps. Where the free bend switches on or off (the
    cable comes to touch the wheel, the leave point comes up through the seabed) or comes onto the seabed, the
    catenary's start jumped 3–7 m in one frame while the leave point only slid. Now, between neighbouring frames, a
    moment whose start lies further than ``EASE`` (+ ``SLIDE_FOLLOW`` x what moved) from the start of the moment before
    leaves its wheel and draws its free bend part of the way from that moment's to its own (the wrap and ``_shape``'s
    numbers blended; the share by bisection, so the start moves just that far, never under the seabed) – a few frames
    later it is on its own answer."""
    T_own = res["T"]
    F = len(T_own)
    if F < 2:
        return res
    # (the cable paid out moves the start along by as much – not SLIDE_FOLLOW times as much)
    step = EASE + SLIDE_FOLLOW * _moved(wheel, length0, F, 1.0 / SLIDE_FOLLOW)
    slide = (SLIDE + SLIDE_FOLLOW * _moved(wheel, length0, F)) / np.maximum(np.broadcast_to(
        np.asarray(wheel[2], dtype=float), (F,)), 1e-9)
    nb = np.zeros(F, dtype=bool)
    nb[1:] = fr[1:] == fr[:-1] + 1
    # (not where the wheel was let go: it settles onto the seabed and the cable lies down from it as task 0248 lays it)
    nb &= np.broadcast_to(np.asarray(land, dtype=bool), (F,))
    jump = np.zeros(F, dtype=bool)
    jump[1:] = np.linalg.norm(np.diff(T_own, axis=0), axis=1) > step[1:]
    if not (jump & nb).any():
        return res
    b1, th2, th3, rb2 = _shape_of(res)
    psi = res["psi"]
    floor = float(bottom_z) + BED_GAP
    centre, axis, side, arrive = (np.asarray(wheel[k], dtype=float) for k in (0, 1, 3, 4))
    centre, axis, arrive = (np.broadcast_to(x.reshape(-1, 3), (F, 3)) for x in (centre, axis, arrive))
    side = np.broadcast_to(side.reshape(-1), (F,))
    r = np.broadcast_to(np.asarray(wheel[2], dtype=float), (F,))
    cp, cb, c2, c3, cr, T_cur = psi.copy(), b1.copy(), th2.copy(), th3.copy(), rb2.copy(), T_own.copy()
    drawn = {}
    T_raw = T_own.copy()                        # (where the blend got, before it was kept out of the seabed)
    eased = []
    src, k0, N = None, 0, 0                     # the blend under way: from (wrap, shape) src, started at k0, N frames

    def at(j, base, lam, full=False):
        """The catenary's start at moment j blended by ``lam`` (array) from ``base`` (wrap, b1, θ2, θ3, r2) to its
        own, kept out of the seabed (``_keep_dry``); ``full``: also the numbers that draw it."""
        lam = np.atleast_1d(np.asarray(lam, dtype=float))
        n = len(lam)
        p0, bb, s2, s3, q2 = base
        # (the leave point keeps to the slide's own bound, ``SLIDE`` + what moved, from where it was a frame before)
        ps = np.clip((1.0 - lam) * p0 + lam * psi[j], cp[j - 1] - slide[j], cp[j - 1] + slide[j])
        Tw, tg = wheel_point(np.broadcast_to(centre[j], (n, 3)), np.broadcast_to(axis[j], (n, 3)), r[j], side[j],
                             np.broadcast_to(arrive[j], (n, 3)), ps)
        rr = np.full(n, r[j])
        bx, x2, x3, xr = ((1.0 - lam)[:, None] * bb + lam[:, None] * b1[j], (1.0 - lam) * s2 + lam * th2[j],
                          (1.0 - lam) * s3 + lam * th3[j], (1.0 - lam) * q2 + lam * rb2[j])
        raw = _shape(Tw, tg, rr, bx, x2, x3, xr)[0]
        if full:                                # (only for the share taken: it moves the start a little at most)
            dx = _keep_dry(Tw, tg, rr, bx, x2, x3, xr, floor)
            return _shape(Tw, tg, rr, *dx)[0], (ps, bx, x2, x3, xr), dx, raw
        return raw

    lam_prev = 1.0

    def begin(j):
        """A blend from where moment j − 1 was, over as many frames as its way – measured along the blend – takes."""
        base = (cp[j - 1], cb[j - 1].copy(), c2[j - 1], c3[j - 1], cr[j - 1])
        way = at(j, base, np.linspace(0.0, 1.0, EASE_GRID))
        length = float(np.linalg.norm(np.diff(way, axis=0), axis=1).sum())
        return base, max(2, int(math.ceil(length / (0.8 * EASE))))

    def best(j, base, top):
        """The furthest share ≤ ``top`` whose start lies within the step of moment j − 1's (None: none does)."""
        grid = np.linspace(0.0, top, EASE_GRID)
        d = np.linalg.norm(at(j, base, grid) - T_raw[j - 1], axis=1)
        ok = np.flatnonzero(d <= step[j])
        if not len(ok):
            return None
        k = int(ok[-1])
        if k == EASE_GRID - 1 and top >= 1.0 and np.linalg.norm(T_own[j] - T_cur[j - 1]) > step[j]:
            k -= 1                              # (its own answer – drawn as it is – only once that is near enough too)
        if k < 0:
            return 0.0
        if k == EASE_GRID - 1:
            return top
        for _ in range(EASE_REFINE):            # (finer looks between the last share that keeps to it and the next)
            if k >= EASE_GRID - 1:
                break
            grid = np.linspace(grid[k], grid[k + 1], EASE_GRID)
            d = np.linalg.norm(at(j, base, grid) - T_raw[j - 1], axis=1)
            ok = np.flatnonzero(d <= step[j])
            k = int(ok[-1]) if len(ok) else 0
        return float(grid[k])

    for j in range(1, F):
        if not nb[j]:
            src = None
            continue
        if src is None:
            if np.linalg.norm(T_own[j] - T_raw[j - 1]) <= step[j]:
                continue
            src, N = begin(j)
            lam_prev = 0.0
        was = lam_prev
        lam = best(j, src, min(1.0, lam_prev + 1.0 / N))
        if lam is None:                         # (its own answer jumped again meanwhile: blend on from here)
            src, N = begin(j)
            lam = best(j, src, 1.0 / N)
            lam = 0.0 if lam is None else lam
            was = 0.0
        if lam >= 1.0 and abs(psi[j] - cp[j - 1]) <= slide[j] + 1e-12:
            lam_prev = lam
            src = None
            continue
        lam = min(lam, 1.0)
        # (the blend goes on from where it got, kept out of the seabed only as drawn – else it never got further;
        # where keeping it out moves the start further than the step, less far)
        e, (ps, bx, x2, x3, xr), dx, raw = at(j, src, lam, full=True)
        if np.linalg.norm(e[0] - T_cur[j - 1]) > step[j] and lam > was:
            lo, hi = was, lam
            for _ in range(EASE_DRY_ROUNDS):
                mid = 0.5 * (lo + hi)
                if np.linalg.norm(at(j, src, mid, full=True)[0][0] - T_cur[j - 1]) <= step[j]:
                    lo = mid
                else:
                    hi = mid
            lam = lo
            e, (ps, bx, x2, x3, xr), dx, raw = at(j, src, lam, full=True)
        lam_prev = lam
        cp[j], cb[j], c2[j], c3[j], cr[j] = ps[0], bx[0], x2[0], x3[0], xr[0]
        drawn[j] = tuple(np.array(x[0]) for x in dx)
        T_cur[j] = e[0]
        T_raw[j] = raw[0]
        eased.append(j)
    if not eased:
        return res
    sel = np.array(eased)
    shape = tuple(np.array([drawn[j][i] for j in eased]) for i in range(4))
    sub = hang_off(*(_rows(x, sel, F) for x in wheel), start, aft, bottom_z, _rows(length0, sel, F),
                   psi_fixed=cp[sel], r_min=_rows(r_min, sel, F), shape_fixed=shape, turn_r=turn_r,
                   cur=None if cur is None else cur.take(sel))
    for key, v in res.items():
        if isinstance(v, np.ndarray) and v.shape[:1] == (F,) and key in sub:
            v[sel] = sub[key]
    return res


def hang_off(centre, axis, radius, side, arrive, wrap_max, start, aft, bottom_z, length0, psi0=None,
             psi_fixed=None, r_min=0.0, shape_fixed=None, land=True, turn_r=0.0, current=None, drag_k=0.0,
             weight=0.0, cur=None) -> dict:
    """Where the cable leaves its last wheel into the sea, and the catenary from there.

    ``length0`` (F,): the cable's length from the arrival point on the wheel to its end S (so from T(ψ) it is
    length0 − r ψ). ``wrap_max`` (F,) or scalar: the wheel's end (a chute ends; a sheave: half a turn).
    Returns ``hang``'s result for T(ψ) plus ``psi`` (F,), ``T`` (F, 3), ``steep`` (F,) the catenary wants to leave
    beyond the wheel's end (it leaves at the end with a kink of ``kink`` rad), ``short`` (F,) it leaves before
    it arrives (it does not touch the wheel; ψ = 0). ``psi_fixed`` (F,): leave at this wrap (no search; task 0374's
    slide over time). ``r_min``: the cable's smallest bend radius (``hang``'s ``a_min``: the bottom of a piled hang).
    ``land`` (bool or (F,)): False where a bend that reaches the seabed is cut there as before 0.2.NEXT, not brought
    onto it (a wheel let go: it settles onto the seabed and the cable lies down from it, task 0248).
    ``shape_fixed`` (b1 (F, 3), θ2 (F,), θ3 (F,), r2 (F,)): the free bend's shape instead of the search (``_shape``) – task
    0408's ease over time (``hang_off_steady``). ``turn_r`` (m): the arc the cable on the seabed comes onto the lay line
    in (``hang``; task 0491). ``current`` (m/s, (2,) / (3,) or per moment), ``drag_k`` (``drag_k(Ø)``) and ``weight``
    (N/m in water): the span hangs in that current (``hang_current``, task 0403); None or nothing: still water, exactly
    as before. (``cur``: the same as a ``_Cur`` – ``hang_off_steady`` hands its own on.)

    Task 0408: the free bend also where the cable is "short" (from the wheel's tangent where it arrives) and where the
    leave point lies under the seabed level (it then goes no lower than it starts): before, it switched off there and
    the catenary's start jumped by metres in one frame. Where the bend reaches the seabed it is no longer cut there
    pointing down: it levels out onto the seabed and turns on it the way the cable lies on (``_land``, all on the
    same radius). Extra keys: ``bend2`` / ``bend_m2`` (rad, the levelling turn), ``bend3`` / ``bend_m3`` (the turn on
    the seabed), ``bend_turn`` (all three), ``bend_len`` (m, the bend's length)."""
    centre = np.asarray(centre, dtype=float).reshape(-1, 3)
    F = len(centre)
    k = _unit(np.asarray(axis, dtype=float).reshape(-1, 3) * np.asarray(side, dtype=float).reshape(-1, 1))
    k = np.broadcast_to(k, (F, 3)).copy()
    rho = np.asarray(arrive, dtype=float).reshape(-1, 3) - centre
    rho = _unit(rho - (rho * k).sum(1, keepdims=True) * k)
    r = np.broadcast_to(np.asarray(radius, dtype=float), (F,)).astype(float)
    wmax = np.broadcast_to(np.asarray(wrap_max, dtype=float), (F,)).astype(float)
    L0 = np.broadcast_to(np.asarray(length0, dtype=float), (F,)).astype(float)
    r_min = np.broadcast_to(np.asarray(r_min, dtype=float), (F,)).astype(float)
    t0 = np.cross(k, rho)
    if cur is None:
        cur = _cur_of(current, drag_k, weight, F)
    if psi0 is None:                            # where the wheel's tangent points down most
        psi = np.clip(_wrap_of(np.tile([0.0, 0.0, -1.0], (F, 1)), k, t0), 0.0, wmax)
    else:
        psi = np.clip(np.broadcast_to(np.asarray(psi0, dtype=float), (F,)).astype(float), 0.0, wmax)

    def at(p, sel=None):
        if sel is None:
            T = centre + _rot(rho, k, p) * r[:, None]
            res = _hang_with(cur, None, T, start, aft, bottom_z, L0 - r * p, r_min, turn_r=turn_r)
            return T, res, _way_want(res, k, t0, wmax)
        T = centre[sel] + _rot(rho[sel], k[sel], p) * r[sel, None]
        res = _hang_with(cur, sel, T, _vec_rows(start, sel, F), _vec_rows(aft, sel, F), bottom_z, L0[sel] - r[sel] * p,
                         _rows(r_min, sel, F), turn_r=turn_r)
        return T, res, _way_want(res, k[sel], t0[sel], wmax[sel])

    # (task 0374: each round works out only the moments still moving – the others are settled; before, every round
    # and every bisection step went over all moments, most of a sea cable's solve)
    done = np.zeros(F, dtype=bool)
    if psi_fixed is not None:
        psi = np.clip(np.broadcast_to(np.asarray(psi_fixed, dtype=float), (F,)).astype(float), 0.0, wmax)
        done[:] = True
    else:
        psi = psi.copy()
        act = np.arange(F)
        for _ in range(FIX_ROUNDS):
            _T, _res, want = at(psi[act], act)
            new = np.clip(want, 0.0, wmax[act])
            ok = np.abs(new - psi[act]) < FIX_TOL
            psi[act] = new
            done[act[ok]] = True
            act = act[~ok]
            if not len(act):
                break
    if not done.all():                          # no fixed point by rounds: bisection on want(ψ) − ψ
        act = np.flatnonzero(~done)
        lo, hi = np.zeros(len(act)), wmax[act].copy()
        for _ in range(ROUNDS):
            mid = 0.5 * (lo + hi)
            _T, _res, want = at(mid, act)
            ahead = want > mid
            lo = np.where(ahead, mid, lo)
            hi = np.where(ahead, hi, mid)
        psi[act] = 0.5 * (lo + hi)
    T, res, want = at(psi)
    steep, short = want > wmax + 1e-9, want < -1e-9
    if psi_fixed is not None:                   # (slid there: it lies on the wheel unless it is at an end – the tester)
        steep, short = steep & (psi >= wmax - 1e-12), short & (psi <= 1e-12)
    tangent = np.cross(k, _rot(rho, k, psi))
    L1 = L0 - r * psi
    # the free bend from the wheel's tangent to the catenary's direction (task 0125): the catenary starts where it ends
    theta, m = _bend(tangent, res["direction"])
    want_all = theta.copy()
    # (task 0408: also where the cable is short – it bends from the wheel's tangent where it arrives –, else the bend
    # switched on with metres of jump when the cable came to touch the wheel)
    use = theta > BEND_MIN
    # the bend never goes into the seabed – nor, from a leave point under its level (a wheel sunk into it), lower than
    # it starts (task 0408: before, no bend at all then, and one appeared with metres of jump as it came up)
    floor = np.minimum(float(bottom_z) + BED_GAP, T[:, 2])
    # (task 0491: from a wheel let go the bend may come down to the seabed itself – the cable lies on it from there.
    # Before, it stayed BED_GAP over it, so from a sheave that had come down within a few mm of the seabed it had no
    # room and was cut: the cable left the sheave at a corner of up to 90°)
    let_go = ~np.broadcast_to(np.asarray(land, dtype=bool), (F,))
    floor = np.where(let_go, np.minimum(float(bottom_z), T[:, 2]) - BED_GAP, floor)
    m_T = m.copy()
    unsettled = np.zeros(F, dtype=bool)
    if shape_fixed is not None:                 # (task 0408: the bend eased over time – drawn as given)
        b1, th2, th3, rr2 = (np.asarray(x, dtype=float) for x in shape_fixed)
        top, pieces = _shape(T, tangent, r, b1, th2, th3, rr2)
        rest = L1 - r * (pieces["theta"] + pieces["theta3"]) - rr2 * pieces["theta2"]
        res = _hang_with(cur, None, top, start, aft, _sunk(bottom_z, top), rest, r_min, turn_r=turn_r)
        res.update(_pieces_out(pieces, tangent, r))
        res["psi"], res["T_wheel"], res["steep"], res["short"], res["tangent"] = psi, T, steep, short, tangent
        return res
    else:
        # Task 0172: a wheel near the seabed (a quadrant set down on it): a whole free bend would curl into the seabed.
        # It turns as far as fits above it (then comes onto the seabed: ``_land``). Where the bend's end comes within
        # ``BED_BAND`` of the seabed its plane turns from the catenary's direction at its end (which lies flat along
        # the seabed there: no plane to bend down in) to the catenary's direction at the wheel – one plane on both
        # sides of "it reaches the seabed", no jump.
        theta = np.where(use, _bend_fit(T, tangent, m, r, theta, floor), 0.0)
        if use.any():
            act = np.flatnonzero(use)                          # the moments still being worked out
            for rnd in range(BEND_ROUNDS):
                Ta, ta, ra, th, ma = T[act], tangent[act], r[act], theta[act], m[act]
                fa = floor[act]
                top = Ta + ra[:, None] * (np.sin(th)[:, None] * ta + (1.0 - np.cos(th))[:, None] * ma)
                sub = _hang_with(cur, act, top, _vec_rows(start, act, F), aft, bottom_z, (L1 - r * theta)[act],
                                 _rows(r_min, act, F), turn_r=turn_r)
                want, m_E = _bend(ta, sub["direction"])
                beta = np.clip(1.0 - (top[:, 2] - fa) / BED_BAND, 0.0, 1.0)[:, None]
                m_new = (1.0 - beta) * m_E + beta * m_T[act]
                # (task 0491: from a wheel let go the plane leans down only as far as the room under the wheel lets
                # the whole bend turn – a sheave come down within cm of the seabed bends the cable along it; cut by
                # the seabed instead it left the sheave at a corner of 20–50°)
                lg = let_go[act]
                if lg.any():
                    dip = ra * (1.0 - np.cos(np.clip(want, 0.0, math.pi / 2)))
                    lim = 0.95 * np.maximum(Ta[:, 2] - fa, 0.0) / np.maximum(dip, 1e-12)
                    m_new[:, 2] = np.where(lg, np.maximum(m_new[:, 2], -lim * np.linalg.norm(m_new, axis=1)),
                                           m_new[:, 2])
                m_new = m_new - (m_new * ta).sum(1, keepdims=True) * ta
                m_new = np.where(np.linalg.norm(m_new, axis=1, keepdims=True) > 1e-9, _unit(m_new), m_T[act])
                new = _bend_fit(Ta, ta, m_new, ra, want, fa)
                want_all[act] = want
                done = (np.abs(new - th) < BEND_TOL) & (np.abs(m_new - ma).max(axis=1) < BEND_TOL)
                # (half steps: where the bend's end hangs over the lay line the catenary's sideways pull changes side
                # with it, and full steps went back and forth for ever; half steps settle between)
                both = ma + m_new
                m_half = np.where(np.linalg.norm(both, axis=1, keepdims=True) > 1e-9, _unit(both), m_new)
                m[act] = np.where(done[:, None], m_new, m_half)
                theta[act] = np.where(done, new, _bend_fit(Ta, ta, m[act], ra, 0.5 * (th + new), fa))
                act = act[~done]
                if rnd == LAND_ROUNDS_NEAR and len(act):
                    # (near the seabed a bend that has not settled by now goes back and forth: it comes onto the
                    # seabed – ``_land`` – instead of 80 rounds of it)
                    # (task 0491: not a bend from a wheel let go – it never lands; it settles by going on)
                    low = ((top[~done][:, 2] - floor[act]) < LAND_NEAR) & ~let_go[act]
                    unsettled[act[low]] = True
                    act = act[~low]
                if not len(act):
                    break
            unsettled[act] = True
    m = np.where(use[:, None], m, 0.0)
    # cut by the seabed – or not settled (near the seabed its direction flattens the lower the bend ends; a slack
    # cable hanging beside the lay line pulls one way or the other as the bend's end crosses it: the bend went back and
    # forth and ended up to 27–58° off) –: it comes onto the seabed (task 0408, 0172's open point 2)
    top = T + r[:, None] * (np.sin(theta)[:, None] * tangent + (1.0 - np.cos(theta))[:, None] * m)
    off = unsettled.copy()
    if off.any():                               # (slow to settle is fine; still off the catenary's direction is not)
        o = np.flatnonzero(off)
        d_end = np.cos(theta[o])[:, None] * tangent[o] + np.sin(theta[o])[:, None] * m[o]
        sub = _hang_with(cur, o, top[o], _vec_rows(start, o, F), aft, bottom_z, (L1 - r * theta)[o], r_min[o],
                         turn_r=turn_r)
        off[o] = (d_end * sub["direction"]).sum(1) < math.cos(LAND_OFF)
    # (not from a wheel let go – ``land`` False: it settles onto the seabed and the cable lies down from it as task
    # 0248 lays it)
    cut = use & ((theta < want_all - 1e-6) | off) & np.broadcast_to(np.asarray(land, dtype=bool), (F,))
    theta2, m2, theta3, m3 = np.zeros(F), np.zeros((F, 3)), np.zeros(F), np.zeros((F, 3))
    r2 = r.copy()
    top = T + r[:, None] * (np.sin(theta)[:, None] * tangent + (1.0 - np.cos(theta))[:, None] * m)
    if cut.any():
        c = np.flatnonzero(cut)
        th1, mm1, th2, mm2, rr2, th3, mm3, top_c, am, sub = _land(T[c], tangent[c], m[c], r[c], theta[c], floor[c],
                                                   _vec_rows(start, c, F), aft, bottom_z, L1[c], _rows(r_min, c, F),
                                                   float(bottom_z) + BED_GAP, turn_r=turn_r,
                                                   cur=None if cur is None else cur.take(c))
        theta[c], m[c], theta2[c], m2[c], theta3[c], m3[c], top[c] = th1, mm1, th2, mm2, th3, mm3, top_c
        r2[c] = rr2
        # (the landed ones as _land worked them out – its last hang –, the others hang from where their bend ends)
        o = np.flatnonzero(~cut)
        rest = (L1 - r * (theta + theta3) - r2 * theta2)[o]
        other = _hang_with(cur, o, top[o], _vec_rows(start, o, F), aft, _sunk(bottom_z, top[o]), rest,
                           _rows(r_min, o, F), turn_r=turn_r)
        res = {}
        for key, v in sub.items():
            v = np.asarray(v)
            if v.ndim == 0 or v.shape[0] != len(c):
                res[key] = v
                continue
            out = np.empty((F,) + v.shape[1:], dtype=v.dtype)
            out[c] = v
            out[o] = np.asarray(other[key])
            res[key] = out
    else:
        res = _hang_with(cur, None, top, start, aft, _sunk(bottom_z, top), L1 - r * (theta + theta3) - r2 * theta2,
                         r_min, turn_r=turn_r)
    res["psi"], res["T_wheel"] = psi, T
    res["steep"], res["short"] = steep, short
    res.update(_pieces_out({"theta": theta, "m": m, "theta2": theta2, "m2": m2, "r2": r2, "theta3": theta3, "m3": m3,
                            "turn": theta + theta2 + theta3}, tangent, r))
    res["tangent"] = tangent
    return res


def _sunk(bottom_z, top):
    """(F,): the seabed's level for the catenary from ``top`` – lower where the catenary starts under it (a wheel sunk
    into the seabed, task 0408): the cable lies on at the level it starts at instead of jumping up onto the seabed."""
    return np.minimum(float(bottom_z), top[:, 2])


def _pieces_out(pc: dict, tangent, r) -> dict:
    """The free bend's keys of ``hang_off``'s result from its pieces."""
    return {"kink": pc["theta"],                # the free bend's first turn (rad): 0 when the cable leaves smoothly
            "bend": pc["theta"], "bend_t": tangent, "bend_m": pc["m"], "bend_r": np.asarray(r, dtype=float).copy(),
            "bend2": pc["theta2"], "bend_m2": pc["m2"], "bend_r2": np.asarray(pc["r2"], dtype=float).copy(),
            "bend3": pc["theta3"], "bend_m3": pc["m3"], "bend_turn": pc["turn"],
            "bend_len": np.asarray(r, dtype=float) * (pc["theta"] + pc["theta3"]) + pc["r2"] * pc["theta2"]}


def _shape(T, t, r, b1, th2, th3, r2=None):
    """(end, pieces): the free bend from T along t on the radius r given by its shape (task 0408): the first turn as
    a vector ``b1`` (turn x its unit m, square to t; projected on that plane), then ``th2`` up in its vertical plane
    (levelling out; on ``r2``, r when None), then ``th3`` about the vertical (+ to the left)."""
    r2 = r if r2 is None else r2
    b1 = b1 - (b1 * t).sum(1, keepdims=True) * t
    th1 = np.linalg.norm(b1, axis=1)
    m1 = np.where((th1 > 1e-12)[:, None], b1 / np.maximum(th1, 1e-300)[:, None], 0.0)
    p1, t1 = _arc(T, t, m1, r, th1)
    m2 = _level(t1)[1]
    th2 = np.maximum(th2, 0.0)
    p2, t2 = _arc(p1, t1, m2, r2, th2)
    side = np.cross(_Z, t2)
    side = np.where(np.linalg.norm(side, axis=1, keepdims=True) > 1e-12, _unit(side), 0.0)
    m3 = side * np.where(th3 < 0.0, -1.0, 1.0)[:, None]
    p3, _t3 = _arc(p2, t2, m3, r, np.abs(th3))
    m2 = np.where((th2 > 0.0)[:, None], m2, 0.0)
    m3 = np.where((np.abs(th3) > 0.0)[:, None], m3, 0.0)
    return p3, {"theta": th1, "m": m1, "theta2": th2, "m2": m2, "r2": np.asarray(r2, dtype=float), "theta3": np.abs(th3),
                "m3": m3, "turn": th1 + th2 + np.abs(th3)}


DRY_GRID = 17                   # values looked at (twice) to keep a held bend above the seabed


def _arc_low(p, t, m, r, phi):
    """(n,): the lowest height of the arc from p along t turning towards m by phi (≥ 0) on the radius r – in closed form:
    z(φ) = z₀ + r (t_z sin φ + m_z (1 − cos φ)) is lowest at an end or where t_z cos φ + m_z sin φ = 0."""
    z0 = p[:, 2]
    a, b = t[:, 2], m[:, 2]
    z = np.minimum(z0, z0 + r * (a * np.sin(phi) + b * (1.0 - np.cos(phi))))
    star = np.mod(np.arctan2(-a, b), 2.0 * math.pi)       # a turning point of the height
    for x in (star, star - math.pi, star + math.pi):
        inside = (x > 0.0) & (x < phi)
        z = np.where(inside, np.minimum(z, z0 + r * (a * np.sin(x) + b * (1.0 - np.cos(x)))), z)
    return z


def _low(T, t, r, b1, th2, th3, r2):
    """(n,): the lowest a free bend given by ``_shape``'s numbers comes (each turn's lowest point in closed form)."""
    b1 = b1 - (b1 * t).sum(1, keepdims=True) * t
    th1 = np.linalg.norm(b1, axis=1)
    m1 = _unit(b1, _Z)
    low = _arc_low(T, t, m1, r, th1)
    p1, t1 = _arc(T, t, m1, r, th1)
    m2 = _level(t1)[1]
    th2 = np.maximum(th2, 0.0)
    low = np.minimum(low, _arc_low(p1, t1, m2, r2, th2))
    p2, t2 = _arc(p1, t1, m2, r2, th2)
    side = np.cross(_Z, t2)
    side = np.where(np.linalg.norm(side, axis=1, keepdims=True) > 1e-12, _unit(side), 0.0)
    m3 = side * np.where(th3 < 0.0, -1.0, 1.0)[:, None]
    return np.minimum(low, _arc_low(p2, t2, m3, r, np.abs(th3)))


def _grid_search(ok_of, n: int, lo, hi, first: bool):
    """(n,): per row the last (``first`` False) / first (True) value between lo and hi (each (n,)) for which
    ``ok_of(values (n, k))`` → (n, k) bool holds, by two looks of ``DRY_GRID`` values (the second between the two
    around the answer); where none holds: hi (first) / lo (last)."""
    for _ in range(2):
        x = lo[:, None] + (hi - lo)[:, None] * np.linspace(0.0, 1.0, DRY_GRID)[None, :]
        ok = ok_of(x)
        if first:
            k = np.where(ok.any(axis=1), np.argmax(ok, axis=1), DRY_GRID - 1)
            lo, hi = x[np.arange(n), np.maximum(k - 1, 0)], x[np.arange(n), k]
        else:
            last = DRY_GRID - 1 - np.argmax(ok[:, ::-1], axis=1)
            k = np.where(ok.any(axis=1), last, 0)
            lo, hi = x[np.arange(n), k], x[np.arange(n), np.minimum(k + 1, DRY_GRID - 1)]
    return hi if first else lo


def _keep_dry(T, t, r, b1, th2, th3, r2, floor):
    """(b1, θ2, θ3, r2): a free bend held over a few frames while its wheel moves (``_ease``) that would go under the
    seabed level ``floor`` turns down less – just enough less to stay above it; one that still cannot (it leaves the
    wheel too low, pointing down) levels out more as well."""
    # (a leave point under the seabed's level – a wheel sunk into it – is left as it is)
    wet = (_low(T, t, r, b1, th2, th3, r2) < floor - 1e-4) & (T[:, 2] >= floor)
    if not wet.any():
        return b1, th2, th3, r2
    w = np.flatnonzero(wet)
    n = len(w)

    def rows(x, k):
        return np.repeat(np.asarray(x)[w], k, axis=0)

    def dry_scale(x):
        k = x.shape[1]
        return (_low(rows(T, k), rows(t, k), rows(r, k), rows(b1, k) * x.reshape(-1)[:, None], rows(th2, k),
                     rows(th3, k), rows(r2, k)) >= floor - 1e-4).reshape(n, k)

    scale = _grid_search(dry_scale, n, np.zeros(n), np.ones(n), first=False)
    b1 = b1.copy()
    b1[w] = b1[w] * scale[:, None]
    still = _low(T[w], t[w], r[w], b1[w], th2[w], th3[w], r2[w]) < floor - 1e-4
    if still.any():                             # (even with no first turn: level out – as much as keeps it dry)
        v = w[still]
        w, n = v, len(v)
        a, _m2 = _level(t[v])

        def dry_level(x):
            k = x.shape[1]
            return (_low(rows(T, k), rows(t, k), rows(r, k), rows(b1, k), x.reshape(-1), rows(th3, k),
                         rows(r2, k)) >= floor - 1e-4).reshape(n, k)

        th2 = np.array(th2, dtype=float).copy()
        th2[v] = _grid_search(dry_level, n, np.array(th2[v]), a, first=True)
    return b1, th2, th3, r2


def _shape_of(res: dict):
    """(b1, θ2, θ3 signed, r2): ``_shape``'s inputs that draw ``hang_off``'s free bend."""
    th3 = res["bend3"].copy()
    t, th, m = res["bend_t"], res["bend"], res["bend_m"]
    t1 = np.cos(th)[:, None] * t + np.sin(th)[:, None] * m
    th2 = res["bend2"]
    m2 = res["bend_m2"]
    t2 = np.cos(th2)[:, None] * t1 + np.sin(th2)[:, None] * m2
    left = (np.cross(_Z, t2) * res["bend_m3"]).sum(1) >= 0.0
    return th[:, None] * m, th2.copy(), np.where(left, th3, -th3), res["bend_r2"].copy()


LAND_ROUNDS_NEAR = 8            # a bend ending within LAND_NEAR of the seabed that has not settled in this many rounds …
LAND_NEAR = 2.0                 # m
LAND_OFF = math.radians(1.0)    # a bend that does not settle, still this far off the catenary's direction, comes onto
#                                 the seabed (``_land``)
LAND_TURN_MAX = 1.9 * math.pi   # the turn on the seabed looked at …
LAND_LOOK = 13                  # … in at most this many steps
LAND_WIDEN = 1.25               # the first step: this times the angle the cable is off where the turn starts
LAND_TURN_BISECT = 26           # bisection steps on the turn on the seabed (each a hang of every landing moment)
LAND_BISECT = 48                # bisection steps on its first turn
LAND_APPROACH = math.radians(30.0)   # a cable brought onto the seabed beside the lay line goes onto it at no steeper
_Z = np.array([0.0, 0.0, 1.0])


def _level(t1):
    """(alpha, m2): the turn in the vertical plane from the unit t1 up to level (0 when t1 points level or up) and its
    unit m2 (square to t1, upwards)."""
    alpha = np.arcsin(np.clip(-t1[:, 2], -1.0, 1.0))
    m2 = _Z - t1[:, 2:3] * t1
    m2 = np.where(np.linalg.norm(m2, axis=1, keepdims=True) > 1e-12, _unit(m2), 0.0)
    return np.maximum(alpha, 0.0), m2


def _flat_turn(h, e):
    """(phi3, m3): the flat turn from the flat unit h to the flat unit e and its unit m3 (flat, square to h)."""
    phi, m3 = _bend(h, e)
    side = _unit(np.cross(_Z, h))
    m3 = np.where(np.linalg.norm(m3, axis=1, keepdims=True) > 1e-12, m3, side)
    return phi, m3


def _arc(p, t, m, r, phi):
    """(end, direction) of an arc from p along t turning towards m by phi on the radius r."""
    s, c = np.sin(phi)[:, None], np.cos(phi)[:, None]
    return p + r[:, None] * (s * t + (1.0 - c) * m), c * t + s * m


def _land(T, t, m, r, theta_cut, floor, start, aft, bottom_z, L1, r_min, level=None, turn_r=0.0, cur=None):
    """Task 0408 (0172's open point 2): a free bend from T along t, turning towards m on the radius r, that reaches the
    seabed level ``floor`` after ``theta_cut`` still pointing down (before, it was cut there and the cable folded by
    up to 50–90°). It turns by θ1 ≤ theta_cut, then levels out in its vertical plane (θ2, the other way), reaching
    the seabed level just as it lies level, and then turns on the seabed (θ3) until it points the way the cable lies
    on from there (the catenary's flat direction, towards the touch-down) – all on the same radius. θ1 by bisection
    (the end comes lower as θ1 grows), θ3 by bisection on the angle still between the two (both turn as θ3 grows).
    The cable on from there bends no tighter than r either (``hang``'s ``a_min``) and comes onto the lay line at no
    more than ``LAND_APPROACH``. Returns (θ1, m1, θ2, m2, r2 (θ2's radius: r, or less where it must level out at
    once), θ3, m3, end, the a_min used)."""
    n = len(T)
    a_min = np.maximum(np.broadcast_to(np.asarray(r_min, dtype=float), (n,)), r)
    # down in the wheel tangent's own vertical plane (its heading kept): the plane the bend had turned to – towards
    # the catenary's direction – pointed across the lay line where the cable hung beside it, and the cable went across
    # and back (m kept where t is vertical: no such plane)
    down = np.array([0.0, 0.0, -1.0]) - (-t[:, 2:3]) * t
    m = np.where(np.linalg.norm(down, axis=1, keepdims=True) > 1e-6, _unit(down), m)
    theta_cut = _bend_fit(T, t, m, r, np.full(n, math.pi), floor)

    def level_end(th, r2=r):
        p1, t1 = _arc(T, t, m, r, th)
        a, m2 = _level(t1)
        p2, t2 = _arc(p1, t1, m2, r2, a)
        return p2, t2, a, m2

    lo, hi = np.zeros(n), theta_cut.copy()
    for _ in range(LAND_BISECT):
        mid = 0.5 * (lo + hi)
        above = level_end(mid)[0][:, 2] > floor
        lo, hi = np.where(above, mid, lo), np.where(above, hi, mid)
    th = lo                                               # (the end on or just over the level)
    # leaving the wheel already pointing down so near the seabed that even levelling out at once would go into it: it
    # levels out at once, as tightly as it must (a radius r2 below r)
    r2 = r.copy()
    p0, _t0, a0, _m0 = level_end(np.zeros(n))
    under = p0[:, 2] < floor - 1e-9
    if under.any():
        th = np.where(under, 0.0, th)
        r2 = np.where(under, np.clip((T[:, 2] - floor) / np.maximum(1.0 - np.cos(a0), 1e-12), 1e-3, r), r)
    p2, t2, a, m2 = level_end(th, r2)
    h = _unit(_horiz(t2), np.array([1.0, 0.0, 0.0]))
    side = _unit(np.cross(_Z, h))                          # a flat turn to the left of h (+) or the right (−)

    def lies(phi, sel=None, full=False):
        """(end, the signed flat angle from the cable's heading there to the way it lies on from there) – of the rows
        ``sel`` (None: all)."""
        q = np.arange(n) if sel is None else sel
        sg = np.sign(phi)[:, None]
        end, head = _arc(p2[q], t2[q], side[q] * np.where(sg == 0.0, 1.0, sg), r[q], np.abs(phi))
        head = _unit(_horiz(head), h[q])
        sub = _hang_with(cur, q, end, _vec_rows(start, q, n), aft, _sunk(bottom_z, end),
                   (L1 - r * th - r2 * a)[q] - r[q] * np.abs(phi), a_min[q], LAND_APPROACH, turn_r=turn_r)
        e = _horiz(sub["direction"])
        e = np.where(np.linalg.norm(e, axis=1, keepdims=True) > 1e-9, _unit(e), head)
        ang = np.arctan2((np.cross(head, e) * _Z).sum(1), (head * e).sum(1))
        return (end, ang, sub) if full else (end, ang)

    _e0, g0 = lies(np.zeros(n))
    phi = _turn_look(lies, g0)
    sg = np.where(phi < 0.0, -1.0, 1.0)[:, None]
    end, _ang, sub = lies(phi, full=True)
    return th, m, a, m2, r2, np.abs(phi), side * sg, end, a_min, sub


def _turn_look(lies, g0):
    """The turn on the seabed (``_land``): a look along the turn and regula falsi in the step where it is passed."""
    n = len(g0)
    way = np.where(g0 >= 0.0, 1.0, -1.0)                  # the side the cable lies on to
    # the first turn at which it points the way it lies on: a look along the turn (up to nearly a whole turn – a cable
    # leaving its wheel the other way turns round on the seabed) in steps of a little more than the angle it was off
    # at the start (the way it lies on moves less than the heading: most rows are past it at the first step), then
    # regula falsi in that step
    g0w = g0 * way
    step = np.clip(np.abs(g0w) * LAND_WIDEN, LAND_TURN_MAX / (LAND_LOOK - 1), LAND_TURN_MAX)
    look = np.minimum(step[:, None] * np.arange(LAND_LOOK)[None, :], LAND_TURN_MAX)
    g_look = np.full((n, LAND_LOOK), np.inf)
    g_look[:, 0] = g0w
    open_ = np.arange(n)
    for k in range(1, LAND_LOOK):                         # (only the rows not past it yet look further)
        open_ = open_[g_look[open_, k - 1] > 0.0]
        if not len(open_):
            break
        g_look[open_, k] = lies(way[open_] * look[open_, k], open_)[1] * way[open_]
    past = g_look <= 0.0
    first = np.where(past.any(axis=1), np.argmax(past, axis=1), np.argmin(np.abs(g_look), axis=1))
    lo = look[np.arange(n), np.maximum(first - 1, 0)]
    hi = look[np.arange(n), first]
    lo = np.where(past.any(axis=1), lo, hi)
    # (regula falsi on the rows still open: the angle left changes smoothly within a step)
    glo = np.take_along_axis(g_look, np.maximum(first - 1, 0)[:, None], 1)[:, 0]
    ghi = np.take_along_axis(g_look, first[:, None], 1)[:, 0]
    act = np.flatnonzero(past.any(axis=1) & (first > 0))
    for _ in range(LAND_TURN_BISECT):
        if not len(act):
            break
        a_, b_, ga, gb = lo[act], hi[act], glo[act], ghi[act]
        den = ga - gb
        mid = np.where(np.abs(den) > 1e-15, a_ + (b_ - a_) * ga / np.where(np.abs(den) > 1e-15, den, 1.0), 0.5 * (a_ + b_))
        mid = np.clip(mid, a_ + 0.01 * (b_ - a_), b_ - 0.01 * (b_ - a_))
        gm = lies(way[act] * mid, act)[1] * way[act]
        more = gm > 0.0                                   # still turned less than the way it lies: turn more
        lo[act], hi[act] = np.where(more, mid, a_), np.where(more, b_, mid)
        glo[act], ghi[act] = np.where(more, gm, ga), np.where(more, gb, gm)
        act = act[(hi[act] - lo[act] > 1e-9) & (np.abs(gm) > 1e-10)]
    lo = np.where(past.any(axis=1), np.where(np.abs(glo) <= np.abs(ghi), lo, hi), hi)
    return way * lo


# ---------------------------------------------------------------------------
# setting the touch-down (the anchor)
# ---------------------------------------------------------------------------

def anchor(centre, axis, radius, side, arrive, wrap_max, aft, bottom_z, a=None, layback=None,
           laid: float = 0.0) -> dict:
    """Where the cable's end on the seabed must lie for the catenary to have the parameter ``a`` (from the bottom
    tension) or the ``layback`` (flat distance from where it leaves the wheel to the touch-down), with ``laid``
    metres on the seabed behind the touch-down. One moment (arrays of length 1 work too). Returns {"psi", "T",
    "start" (S), "tdp", "length0" (from the arrival point to S), "a", "layback", "suspended", "angle"}."""
    centre = np.asarray(centre, dtype=float).reshape(-1, 3)
    F = len(centre)
    k = _unit(np.asarray(axis, dtype=float).reshape(-1, 3) * np.asarray(side, dtype=float).reshape(-1, 1))
    k = np.broadcast_to(k, (F, 3)).copy()
    rho = np.asarray(arrive, dtype=float).reshape(-1, 3) - centre
    rho = _unit(rho - (rho * k).sum(1, keepdims=True) * k)
    r = np.broadcast_to(np.asarray(radius, dtype=float), (F,)).astype(float)
    wmax = np.broadcast_to(np.asarray(wrap_max, dtype=float), (F,)).astype(float)
    u = _unit(_horiz(np.asarray(aft, dtype=float).reshape(3)))
    t0 = np.cross(k, rho)
    psi = np.clip(_wrap_of(np.tile([0.0, 0.0, -1.0], (F, 1)), k, t0), 0.0, wmax)
    z = np.array([0.0, 0.0, 1.0])
    for _ in range(FIX_ROUNDS):
        T = centre + _rot(rho, k, psi) * r[:, None]
        h = np.maximum(T[:, 2] - float(bottom_z), 1e-6)
        aa = np.full(F, float(a)) if a is not None else a_for_span(np.full(F, float(layback)), h)
        s = suspended(aa, h)
        direction = _unit(u * aa[:, None] - z * s[:, None])     # from T down and aft (cos θ = a/(a+h) …)
        new = np.clip(_wrap_of(direction, k, t0), 0.0, wmax)
        if np.all(np.abs(new - psi) < FIX_TOL):
            psi = new
            break
        psi = new
    T = centre + _rot(rho, k, psi) * r[:, None]
    h = np.maximum(T[:, 2] - float(bottom_z), 1e-6)
    aa = np.full(F, float(a)) if a is not None else a_for_span(np.full(F, float(layback)), h)
    X, s = span(aa, h), suspended(aa, h)
    tdp = _horiz(T) + u * X[:, None]
    tdp[:, 2] = bottom_z
    S = tdp + u * float(laid)
    return {"psi": psi, "T": T, "start": S, "tdp": tdp, "length0": r * psi + s + float(laid), "a": aa,
            "layback": X, "suspended": s, "angle": np.arctan2(s, aa)}
