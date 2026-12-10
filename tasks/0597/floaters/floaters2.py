"""Anything floats and can be hit – batched (study 0597, piece F). No Blender; NumPy over ALL bodies at once.

Plain data in, plain data out:

* :class:`Bodies` – what each floating thing is (a box: size, mass, centre of gravity, drag numbers) and its
  **patches**: each of the box's six faces cut into ``n x n`` small rectangles (default 3 x 3 = 54 patches). A patch
  has a middle, an outward normal, an area and two half-sides (body frame, measured from the centre of gravity).
* :class:`State` – where each body is: position (m), rotation matrix, velocity (m/s), turn rate in the body's own
  frame (rad/s).
* :class:`Water` – the sea read **as drawn** from a ``core/sea.Drawn``: height (crest push undone by Newton steps,
  mode "exact") or plain sines (mode "plain"), the orbital velocity at each patch's depth below the drawn surface
  (finite depth: cosh / sinh; deep: e^(kz); the depth is measured from the local surface – Wheeler's stretching), the
  current, and optionally the Stokes drift of the waves (``stokes=True``; off by default since round 2: a body that
  follows the water gets the waves' drift by itself).
* :func:`step` – one fixed step of all bodies: ``state, info = step(bodies, state, water, t, dt, ...)``.

Forces per patch (all bodies, all patches at once):

* **water pressure** (round 2) p = rho g (-z + sum_r a_r sin(phase_r) f_r(z)) on the wet part of the patch: hydrostatic
  to the still level plus each row's wave part falling off with depth (Froude-Krylov; f = cosh k(z+h) / cosh kh,
  deep e^(kz), the depth measured from the drawn surface as for the orbital speed); the wet part reaches the drawn
  height (+ the vessels' own Kelvin waves, whose pressure is not decayed), integrated over the patch's vertical extent
  in closed form – so a body floats any way up, and a box's draught is Archimedes' exactly when level. (Round 1 took
  rho g (eta - z) all the way down: a false wave drift of ~0.5 m/s.)
* **water drag** on patches moving into the water (relative to the water's orbital velocity + current + Stokes
  drift): 0.5 rho Cd A s^2 along the normal (Cd ~ 1: a box's drag);
* **wind drag** on the dry part of patches moving into the wind: 0.5 rho_air Cd_air A s^2.

Per body: gravity; **roll / pitch damping** = linear (wave-making, a share ``zeta`` of critical) + quadratic (eddies
shed at the sharp bilges: the strip formula of a plate turning about the centre of gravity, ``cd_eddy``) – see
``damping_numbers``; slow surge / sway / yaw damping (time constant ``TAU_SLOW``, relative to the water); **added mass**
kept simple: + 0.5 rho V_wet sideways, + 1.0 rho V_wet up and down, + 20 % of the inertia for turning (our numbers,
stated: no frequency dependence), in momentum form: d/dt [m v + ma (v - u_water)] = F. A guard stops the run on a body
with no number (its id in the message) and clamps speeds past ``V_MAX`` / ``W_MAX``.

Hits (:func:`hits`): a vessel is a moving waterline outline on a track (t, x, y, psi) – it is not moved by a hit;
floaters are their waterline rectangles. Broad phase: sort-and-sweep along x (not N^2), narrow phase: separating axes
of the two outlines, then one impulse per contact (restitution, friction, the yaw it gives) in a fixed order (by the
bodies' ids). Linear momentum is kept exactly in a floater <-> floater hit.

Deterministic: every per-body sum runs along the last (contiguous) axis of a (bodies, patches) or (points, rows)
array, so a body's numbers do not depend on how many other bodies are in the batch or where it sits in it; hits are
handled in the order of the bodies' ids. The same inputs give bit-identical keys (tests).
"""

from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass, field, replace

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from fresing_render.core import sea as sea_core  # noqa: E402
from fresing_render.core import vessel_work  # noqa: E402

RHO = 1025.0
RHO_AIR = 1.225
G = 9.81
DT = 1.0 / 60.0
CA_SIDE = 0.5            # added mass sideways, x rho V_wet (ours)
CA_HEAVE = 1.0           # added mass up / down, x rho V_wet (ours)
CA_TURN = 0.2            # added inertia, x the body's inertia (ours)
TAU_SLOW = 60.0          # slow surge / sway / yaw damping: a slide relative to the water halves in ~42 s (ours)
BODY_MODE_MAX = 10.0     # mode "body": bodies longer than this (m) read the water exactly (results/water_read.json)
V_MAX = 15.0             # guard: largest speed relative to the water, m/s (clamped)
W_MAX = 6.0              # guard: largest turn rate, rad/s (clamped)
ZETA_HEAVE = 0.1         # linear heave damping (wave-making), share of critical (ours)


# ---- bodies ---------------------------------------------------------------------------------------------------------

@dataclass
class Bodies:
    uid: np.ndarray          # (N,) int: the order hits are handled in
    size: np.ndarray         # (N, 3) box size m
    mass: np.ndarray         # (N,) kg
    cg: np.ndarray           # (N, 3) centre of gravity from the box's middle (body frame, m)
    inertia: np.ndarray      # (N, 3) about the centre of gravity, body axes (kg m^2)
    cd: np.ndarray           # (N,) water drag per patch
    cd_air: np.ndarray       # (N,) wind drag per patch
    zeta: np.ndarray         # (N,) linear roll / pitch damping, share of critical
    cd_eddy: np.ndarray      # (N,) eddy roll / pitch damping coefficient (sharp bilges)
    pc: np.ndarray           # (N, P, 3) patch middles from the centre of gravity
    pn: np.ndarray           # (N, P, 3) outward normals
    pa: np.ndarray           # (N, P) areas
    h1: np.ndarray           # (N, P, 3) half-side 1
    h2: np.ndarray           # (N, P, 3) half-side 2
    c44: np.ndarray = None   # (N, 2) still-water restoring of roll, pitch (N m / rad)
    b1: np.ndarray = None    # (N, 2) linear damping (N m s)
    b2: np.ndarray = None    # (N, 2) quadratic damping (N m s^2), on top of the patches' own drag
    v_still: np.ndarray = None   # (N,) displaced volume floating still (m^3)
    bh: np.ndarray = None        # (N,) linear heave damping (N s/m), on the motion relative to the water

    def __len__(self):
        return len(self.mass)

    def take(self, idx):
        idx = np.asarray(idx)
        return Bodies(**{k: (None if v is None else v[idx]) for k, v in self.__dict__.items()})


def box_patches(size, cg, n: int = 3):
    """The six faces of a box cut into n x n patches: middles (from the centre of gravity), normals, areas,
    half-sides (body frame)."""
    sx, sy, sz = size
    half = np.array([sx, sy, sz]) / 2.0
    out_c, out_n, out_a, out_h1, out_h2 = [], [], [], [], []
    g = (np.arange(n) + 0.5) / n * 2.0 - 1.0          # -1 … 1 middles of n strips
    for ax in range(3):
        a1, a2 = [i for i in range(3) if i != ax]
        for sgn in (-1.0, 1.0):
            for u in g:
                for v in g:
                    c = np.zeros(3)
                    c[ax] = sgn * half[ax]
                    c[a1] = u * half[a1]
                    c[a2] = v * half[a2]
                    nn = np.zeros(3)
                    nn[ax] = sgn
                    e1 = np.zeros(3)
                    e1[a1] = half[a1] / n
                    e2 = np.zeros(3)
                    e2[a2] = half[a2] / n
                    out_c.append(c - np.asarray(cg, float))
                    out_n.append(nn)
                    out_a.append(4.0 * e1[a1] * e2[a2])
                    out_h1.append(e1)
                    out_h2.append(e2)
    return (np.array(out_c), np.array(out_n), np.array(out_a), np.array(out_h1), np.array(out_h2))


def damping_numbers(size, mass, cg_z, zeta, cd_eddy, cd_patch, inertia, n: int = 3):
    """Still-water roll and pitch restoring C (N m/rad), linear damping B1 = 2 zeta sqrt((I + Ia) C) and the extra
    quadratic eddy damping B2 of a box floating level.

    B2 is a plate's drag turned about the centre of gravity, summed over the wetted bottom and both wetted sides
    (strip formula): B2 = 0.5 rho Cd L (B^4 / 32 + 2 int_{-T}^{0} |z - zg|^3 dz), with Cd = cd_eddy minus what the
    patches already give (half the wetted plate moves into the water at any moment: cd_patch / 2)."""
    sx, sy, sz = size
    out_c, out_b1, out_b2 = [], [], []
    v = mass / RHO
    for ax, (L, B) in enumerate(((sx, sy), (sy, sx))):          # roll: about x (beam = sy); pitch: about y
        T = min(v / (sx * sy), sz)
        kb = T / 2.0
        bm = B * B / (12.0 * T)
        kg = sz / 2.0 + cg_z
        gm = kb + bm - kg
        c = RHO * G * v * gm
        i_eff = inertia[ax] * (1.0 + CA_TURN)
        b1 = 2.0 * zeta * math.sqrt(max(i_eff * c, 0.0))
        zg = kg - T                                           # centre of gravity above the waterline
        zz = np.linspace(-T, 0.0, 201)
        side = float(np.trapezoid(np.abs(zz - zg) ** 3, zz))
        cd = max(cd_eddy - 0.5 * cd_patch, 0.0)
        b2 = 0.5 * RHO * cd * L * (B ** 4 / 32.0 + 2.0 * side)
        out_c.append(c)
        out_b1.append(b1)
        out_b2.append(b2)
    return np.array(out_c), np.array(out_b1), np.array(out_b2)


def make_bodies(specs, n: int = 3) -> Bodies:
    """``specs``: list of dicts {size, mass, cg_z=0, cd=1.0, cd_air=1.0, zeta=0.03, cd_eddy=4.0, uid=i}."""
    cols = {k: [] for k in ("uid", "size", "mass", "cg", "inertia", "cd", "cd_air", "zeta", "cd_eddy", "pc", "pn",
                            "pa", "h1", "h2", "c44", "b1", "b2", "v_still", "bh")}
    for i, s in enumerate(specs):
        size = np.array(s["size"], float)
        m = float(s["mass"])
        cg = np.array([0.0, 0.0, float(s.get("cg_z", 0.0))])
        sx, sy, sz = size
        inertia = m / 12.0 * np.array([sy * sy + sz * sz, sx * sx + sz * sz, sx * sx + sy * sy])
        pc, pn, pa, h1, h2 = box_patches(size, cg, n)
        cd = float(s.get("cd", 1.0))
        zeta = float(s.get("zeta", 0.03))
        cde = float(s.get("cd_eddy", 4.0))
        c44, b1, b2 = damping_numbers(size, m, cg[2], zeta, cde, cd, inertia, n)
        for k, v in (("uid", int(s.get("uid", i))), ("size", size), ("mass", m), ("cg", cg), ("inertia", inertia),
                     ("cd", cd), ("cd_air", float(s.get("cd_air", 1.0))), ("zeta", zeta), ("cd_eddy", cde),
                     ("pc", pc), ("pn", pn), ("pa", pa), ("h1", h1), ("h2", h2), ("c44", c44), ("b1", b1),
                     ("b2", b2), ("v_still", m / RHO),
                     ("bh", 2.0 * float(s.get("zeta_heave", ZETA_HEAVE)) * math.sqrt(
                         (m + CA_HEAVE * m) * RHO * G * sx * sy))):
            cols[k].append(v)
    return Bodies(**{k: np.array(v) for k, v in cols.items()})


@dataclass
class State:
    pos: np.ndarray      # (N, 3) centre of gravity, m
    R: np.ndarray        # (N, 3, 3) body -> world
    vel: np.ndarray      # (N, 3) m/s
    wb: np.ndarray       # (N, 3) turn rate in the body frame, rad/s
    ma: np.ndarray = None   # (N, 3) the added mass of the last step (kg; x, y, z) – for its momentum (None: not yet)
    uw: np.ndarray = None   # (N, 3) the water's mean velocity at the body at the last step (m/s)

    def copy(self):
        c = lambda a: None if a is None else a.copy()
        return State(self.pos.copy(), self.R.copy(), self.vel.copy(), self.wb.copy(), c(self.ma), c(self.uw))

    def take(self, idx):
        idx = np.asarray(idx)
        c = lambda a: None if a is None else a[idx].copy()
        return State(self.pos[idx].copy(), self.R[idx].copy(), self.vel[idx].copy(), self.wb[idx].copy(), c(self.ma),
                     c(self.uw))


def rot_zyx(roll, pitch, yaw):
    cr, sr, cp, sp, cy, sy = (np.cos(roll), np.sin(roll), np.cos(pitch), np.sin(pitch), np.cos(yaw), np.sin(yaw))
    R = np.empty(np.broadcast(roll, pitch, yaw).shape + (3, 3))
    R[..., 0, 0] = cy * cp
    R[..., 0, 1] = cy * sp * sr - sy * cr
    R[..., 0, 2] = cy * sp * cr + sy * sr
    R[..., 1, 0] = sy * cp
    R[..., 1, 1] = sy * sp * sr + cy * cr
    R[..., 1, 2] = sy * sp * cr - cy * sr
    R[..., 2, 0] = -sp
    R[..., 2, 1] = cp * sr
    R[..., 2, 2] = cp * cr
    return R


def euler_of(R):
    """(roll, pitch, yaw) of rotation matrices (Blender's XYZ Euler)."""
    roll = np.arctan2(R[..., 2, 1], R[..., 2, 2])
    pitch = -np.arcsin(np.clip(R[..., 2, 0], -1.0, 1.0))
    yaw = np.arctan2(R[..., 1, 0], R[..., 0, 0])
    return roll, pitch, yaw


def start_state(bodies: Bodies, xy, yaw=None, roll=None, water=None, t: float = 0.0) -> State:
    """Bodies floating at their Archimedes draught (level), at ``xy`` (N, 2). With ``water``: already moving with the
    water at their middle (orbital velocity + current): a body dropped at rest into moving water keeps the
    difference as a slow drift for minutes (the drag on a small relative speed is weak)."""
    n = len(bodies)
    xy = np.asarray(xy, float).reshape(n, 2)
    yaw = np.zeros(n) if yaw is None else np.asarray(yaw, float)
    roll = np.zeros(n) if roll is None else np.asarray(roll, float)
    draught = np.minimum(bodies.mass / (RHO * bodies.size[:, 0] * bodies.size[:, 1]), bodies.size[:, 2])
    z = -draught + bodies.size[:, 2] / 2.0 + bodies.cg[:, 2]
    pos = np.column_stack([xy, z])
    vel = np.zeros((n, 3))
    if water is not None:
        draught_mid = -0.5 * draught
        h, u, v, w = water.read(pos[:, 0].copy(), pos[:, 1].copy(), np.zeros(n), t)
        h, u, v, w = water.read(pos[:, 0].copy(), pos[:, 1].copy(), h + draught_mid, t)
        vel = np.column_stack([u, v, w])
        pos[:, 2] += h
    return State(pos, rot_zyx(roll, np.zeros(n), yaw), vel, np.zeros((n, 3)))


# ---- the water ------------------------------------------------------------------------------------------------------

class Water:
    """A ``core/sea.Drawn`` read at many points at once (rows along the last axis). ``mode``: "exact" (the drawn
    height: the rest point by ``steps`` Newton steps, as ``Drawn.height``) or "plain" (sines at the point itself, no
    crest push) or "body" (one Newton solve per body at its centre, its patches' rest points by the drawn map's
    Jacobian there)."""

    def __init__(self, drawn, mode: str = "exact", steps: int = 4, stokes: bool = False, wind=(0.0, 0.0),
                 refine: int = 1):
        r = np.array([tuple(row) for row in drawn.rows], float).reshape(-1, len(drawn.rows[0]) if drawn.rows else 6)
        self.amp, self.dx, self.dy, self.k, self.ph = (r[:, i].copy() for i in range(5))
        self.om = np.array([sea_core.row_omega(row) for row in drawn.rows], float)
        self.lam = float(drawn.lam)
        self.depth = float(drawn.depth)
        self.cur = np.array(drawn.current, float)
        self.om_w = self.om - self.k * (self.dx * self.cur[0] + self.dy * self.cur[1])
        self.mode, self.steps, self.stokes = mode, steps, stokes
        self.refine = refine        # mode "body": Newton steps per patch after the body's linear guess
        self.wind = np.array(wind, float)
        self.nrows = len(self.amp)
        if self.depth > 0.0:
            kh = np.minimum(self.k * self.depth, 350.0)
            self._e2 = np.exp(-2.0 * kh)
        self.time_reading = 0.0

    # rows along the last axis of (points, rows) arrays; every sum over the rows is an einsum along that axis (the same
    # order of additions for every point, whatever the number of points: no BLAS)
    def _coeffs(self):
        if getattr(self, "_c", None) is None:
            inv = 1.0 / (1.0 - self._e2) if self.depth > 0.0 else 1.0
            aw = self.amp * self.om_w
            ak = self.amp * self.k
            self._c = dict(kx=self.k * self.dx, ky=self.k * self.dy, pdx=self.amp * self.dx, pdy=self.amp * self.dy,
                           sxx=-ak * self.dx * self.dx, sxy=-ak * self.dx * self.dy, syy=-ak * self.dy * self.dy,
                           cu=aw * self.dx * inv, cv=aw * self.dy * inv, cw=-aw * inv,
                           au=-aw * self.om_w * self.dx * inv, av=-aw * self.om_w * self.dy * inv,
                           aww=-aw * self.om_w * inv)
        return self._c

    def _phase(self, x0, y0, t):
        c = self._coeffs()
        p = np.multiply.outer(x0, c["kx"])
        p += np.multiply.outer(y0, c["ky"])
        p += self.ph - self.om * t
        return p

    def rest(self, x, y, t, start=None, steps=None):
        x0, y0 = (x.copy(), y.copy()) if start is None else (start[0].copy(), start[1].copy())
        if not self.lam:
            return x0, y0
        lam, c = self.lam, self._coeffs()
        for _ in range(self.steps if steps is None else steps):
            p = self._phase(x0, y0, t)
            cs = np.cos(p)
            sn = np.sin(p, out=p)
            px = lam * np.einsum("pr,r->p", cs, c["pdx"])
            py = lam * np.einsum("pr,r->p", cs, c["pdy"])
            a = 1.0 + lam * np.einsum("pr,r->p", sn, c["sxx"])
            b = lam * np.einsum("pr,r->p", sn, c["sxy"])
            d = 1.0 + lam * np.einsum("pr,r->p", sn, c["syy"])
            rx, ry = x0 + px - x, y0 + py - y
            det = a * d - b * b
            x0 = x0 - (d * rx - b * ry) / det
            y0 = y0 - (a * ry - b * rx) / det
        return x0, y0

    def rest_linear(self, X, Y, cx, cy, t):
        """Mode "body": the rest points of a body's patches (X, Y: (N, P)) from ONE Newton solve at the body's centre
        (cx, cy: (N,)) and the drawn map's 2 x 2 Jacobian there: x0 = x0_c + J^-1 (x - x_c)."""
        x0c, y0c = self.rest(cx, cy, t)
        if not self.lam:
            return X, Y
        c = self._coeffs()
        sn = np.sin(self._phase(x0c, y0c, t))
        a = 1.0 + self.lam * np.einsum("pr,r->p", sn, c["sxx"])
        b = self.lam * np.einsum("pr,r->p", sn, c["sxy"])
        d = 1.0 + self.lam * np.einsum("pr,r->p", sn, c["syy"])
        det = a * d - b * b
        ex, ey = X - cx[:, None], Y - cy[:, None]
        return (x0c[:, None] + (d[:, None] * ex - b[:, None] * ey) / det[:, None],
                y0c[:, None] + (a[:, None] * ey - b[:, None] * ex) / det[:, None])

    def height(self, x, y, t):
        x, y = np.asarray(x, float).ravel(), np.asarray(y, float).ravel()
        if self.mode == "exact":
            x0, y0 = self.rest(x, y, t)
        else:
            x0, y0 = x, y
        return np.einsum("pr,r->p", np.sin(self._phase(x0, y0, t)), self.amp)

    def read(self, x, y, z, t, rest=None, accel=False, fk=False):
        """Height (m) and the water's velocity (u, v, w) m/s at world points (1-D arrays), each at its own depth below
        the drawn surface (Wheeler: z - eta; points above the water read the surface's). ``rest``: the points' rest
        points when already known (mode "body"). ``accel``: also the water's acceleration (ax, ay, az) m/s^2 (the
        orbital velocity's change at the point)."""
        if rest is not None:
            x0, y0 = rest
        elif self.mode == "exact":
            x0, y0 = self.rest(x, y, t)
        else:
            x0, y0 = x, y
        c = self._coeffs()
        p = self._phase(x0, y0, t)
        sn = np.sin(p)
        cs = np.cos(p, out=p)
        h = np.einsum("pr,r->p", sn, self.amp)
        zr = np.minimum(z - h, 0.0)
        ez = np.exp(np.multiply.outer(zr, self.k))
        if self.depth > 0.0:
            em = self._e2 / ez                    # e^(-k(z + 2h))
            horiz = ez + em
            ez -= em
            vert = ez
        else:
            horiz = vert = ez
        if fk:
            # the wave part of the pressure head at the point (Froude-Krylov): each row's a sin(phase) falls off with
            # depth like its horizontal orbital speed: cosh k(z+h) / cosh kh (finite depth), e^(kz) (deep)
            prof = horiz / (1.0 + self._e2) if self.depth > 0.0 else horiz
            head = np.einsum("pr,r->p", sn * prof, self.amp)
        if accel:
            ch = cs * horiz                       # d/dt of sin -> -omega cos (horizontal), of cos -> omega sin
            sv = sn * vert
            ax = np.einsum("pr,r->p", ch, c["au"])
            ay = np.einsum("pr,r->p", ch, c["av"])
            az = np.einsum("pr,r->p", sv, c["aww"])
        sn *= horiz
        cs *= vert
        u = np.einsum("pr,r->p", sn, c["cu"]) + self.cur[0]
        v = np.einsum("pr,r->p", sn, c["cv"]) + self.cur[1]
        w = np.einsum("pr,r->p", cs, c["cw"])
        out = (h, u, v, w)
        if accel:
            out = out + (ax, ay, az)
        if fk:
            out = out + (head,)
        return out

    def stokes_at(self, depth_below):
        """Stokes drift (ux, uy) m/s of the waves ``depth_below`` m under the surface (one value per body):
        deep: sum a^2 omega k e^(-2kd) d; finite depth: sum a^2 omega k cosh(2k(h-d)) / (2 sinh^2 kh) d."""
        d = np.asarray(depth_below, float)[:, None]
        if self.depth > 0.0:
            kh = np.minimum(self.k * self.depth, 350.0)
            f = np.cosh(np.minimum(2.0 * self.k * (self.depth - d), 700.0)) / (2.0 * np.sinh(kh) ** 2)
        else:
            f = np.exp(-2.0 * self.k * d)
        s = self.amp * self.amp * self.om_w * self.k * f
        return (s * self.dx).sum(-1), (s * self.dy).sum(-1)


class FlatWater(Water):
    def __init__(self, wind=(0.0, 0.0), current=(0.0, 0.0)):
        super().__init__(sea_core.as_drawn([(0.0, 1.0, 0.0, 0.1, 0.0, 0.0)], current=current), "plain", wind=wind)


# ---- vessels --------------------------------------------------------------------------------------------------------

@dataclass
class Vessel:
    """A vessel that moves on its track and is not moved by a hit: waterline outline (body frame, x to the bow,
    convex, anticlockwise), its track (t, x, y, psi arrays), its length (Kelvin waves from the bow)."""
    outline: np.ndarray
    t: np.ndarray
    x: np.ndarray
    y: np.ndarray
    psi: np.ndarray
    length: float
    kelvin: bool = True

    def at(self, t):
        i = int(np.clip(np.searchsorted(self.t, t), 1, len(self.t) - 1))
        dt = max(self.t[i] - self.t[i - 1], 1e-9)
        f = min(max((t - self.t[i - 1]) / dt, 0.0), 1.0)
        x = self.x[i - 1] + f * (self.x[i] - self.x[i - 1])
        y = self.y[i - 1] + f * (self.y[i] - self.y[i - 1])
        h = self.psi[i - 1] + f * (self.psi[i] - self.psi[i - 1])
        return (np.array([x, y]), h, np.array([(self.x[i] - self.x[i - 1]) / dt, (self.y[i] - self.y[i - 1]) / dt]),
                (self.psi[i] - self.psi[i - 1]) / dt)

    def waves(self, x, y, t):
        """The vessel's own Kelvin waves (``core/vessel_work.kelvin``) at world points."""
        c, psi, v, _ = self.at(t)
        knots = float(np.hypot(*v)) / sea_core.KNOT
        ca, sa = math.cos(psi), math.sin(psi)
        rx, ry = x - c[0], y - c[1]
        u = ca * rx + sa * ry
        w = -sa * rx + ca * ry
        return vessel_work.kelvin(self.length / 2.0 - u, w, knots)


def hull_outline(length: float, beam: float, bow_share: float = 0.3, n: int = 24) -> np.ndarray:
    """0312's convex waterline: parallel sides and a rounded bow."""
    pts = []
    for i in range(n + 1):
        a = -math.pi / 2 + math.pi * i / n
        pts.append((length / 2 - bow_share * length + bow_share * length * math.cos(a), beam / 2 * math.sin(a)))
    pts = [(-length / 2, -beam / 2)] + pts + [(-length / 2, beam / 2)]
    return np.array(pts, float)


def straight_track(x0, y0, psi, knots, seconds, dt=0.1):
    t = np.arange(0.0, seconds + dt, dt)
    v = knots * sea_core.KNOT
    return t, x0 + v * math.cos(psi) * t, y0 + v * math.sin(psi) * t, np.full(len(t), psi)


# ---- one step -------------------------------------------------------------------------------------------------------

def _rot_apply(R, v):
    """R (N,3,3) applied to body vectors v (N,P,3) -> three (N,P) arrays (no BLAS: the same rounding at any N)."""
    return tuple(R[:, i, 0, None] * v[..., 0] + R[:, i, 1, None] * v[..., 1] + R[:, i, 2, None] * v[..., 2]
                 for i in range(3))


def _orthonormal(R):
    x = R[:, :, 0]
    x = x / np.sqrt((x * x).sum(-1))[:, None]
    y = R[:, :, 1] - (R[:, :, 1] * x).sum(-1)[:, None] * x
    y = y / np.sqrt((y * y).sum(-1))[:, None]
    z = np.stack([x[:, 1] * y[:, 2] - x[:, 2] * y[:, 1], x[:, 2] * y[:, 0] - x[:, 0] * y[:, 2],
                  x[:, 0] * y[:, 1] - x[:, 1] * y[:, 0]], -1)
    return np.stack([x, y, z], -1)


def forces(b: Bodies, s: State, water: Water, t: float, vessels=()):
    """Force (N, 3) world and moment (N, 3) body frame on each body, and its wetted volume share."""
    import time as _time
    n, P = b.pc.shape[:2]
    R = s.R
    rx, ry, rz = _rot_apply(R, b.pc)                       # patch middle - centre of gravity, world
    X, Y, Z = s.pos[:, 0, None] + rx, s.pos[:, 1, None] + ry, s.pos[:, 2, None] + rz
    nx, ny, nz = _rot_apply(R, b.pn)
    e1 = _rot_apply(R, b.h1)[2]
    e2 = _rot_apply(R, b.h2)[2]
    e = np.abs(e1) + np.abs(e2)                            # the patch's half height in the world
    t0 = _time.perf_counter()
    if water.mode == "body":
        x0, y0 = water.rest_linear(X, Y, s.pos[:, 0], s.pos[:, 1], t)
        x0, y0 = x0.ravel(), y0.ravel()
        if water.refine:
            x0, y0 = water.rest(X.ravel(), Y.ravel(), t, start=(x0, y0), steps=water.refine)
        big = np.repeat(np.maximum(b.size[:, 0], b.size[:, 1]) > BODY_MODE_MAX, P)
        if big.any():                                        # a long body: the exact reading (more Newton steps)
            xb, yb = water.rest(X.ravel()[big], Y.ravel()[big], t, start=(x0[big], y0[big]), steps=water.steps)
            x0, y0 = x0.copy(), y0.copy()
            x0[big], y0[big] = xb, yb
        got = water.read(X.ravel(), Y.ravel(), Z.ravel(), t, rest=(x0, y0), accel=True, fk=True)
    else:
        got = water.read(X.ravel(), Y.ravel(), Z.ravel(), t, accel=True, fk=True)
    water.time_reading += _time.perf_counter() - t0
    h, uw, vw, ww, axw, ayw, azw, head = (a.reshape(n, P) for a in got)
    for ves in vessels:
        if ves.kelvin:
            kw = ves.waves(X, Y, t)
            h = h + kw
            head = head + kw                                 # the Kelvin waves' pressure without decay (kept simple)
    d = h - Z
    es = np.maximum(e, 1e-6)
    pav = np.where(d >= es, d, np.where(d <= -es, 0.0, (d + es) ** 2 / (4.0 * es)))
    wet = np.clip((d + es) / (2.0 * es), 0.0, 1.0)
    v_wet = (-pav * b.pa * nz).sum(-1)                       # the volume under the drawn surface
    # the pressure head on the wet part: hydrostatic to the still level + each row's wave part falling off with depth
    # (Froude-Krylov); at the drawn surface the two agree (head = h there), so only the wet part's head changes
    pav = pav + wet * (head - h)
    pf = -RHO * G * pav * b.pa                               # along the normal
    Fx, Fy, Fz = pf * nx, pf * ny, pf * nz
    # the patches' own velocity: v + w x r (w in the world)
    wx, wy, wz = (R[:, i, 0] * s.wb[:, 0] + R[:, i, 1] * s.wb[:, 1] + R[:, i, 2] * s.wb[:, 2] for i in range(3))
    vx = s.vel[:, 0, None] + wy[:, None] * rz - wz[:, None] * ry
    vy = s.vel[:, 1, None] + wz[:, None] * rx - wx[:, None] * rz
    vz = s.vel[:, 2, None] + wx[:, None] * ry - wy[:, None] * rx
    # water drag: Stokes drift at the body's half draught as a slow current
    if water.stokes:
        draught = b.mass / (RHO * b.size[:, 0] * b.size[:, 1])
        sxs, sys_ = water.stokes_at(0.5 * draught)
        uw = uw + sxs[:, None]
        vw = vw + sys_[:, None]
    sn = (vx - uw) * nx + (vy - vw) * ny + (vz - ww) * nz
    fd = -0.5 * RHO * b.cd[:, None] * b.pa * wet * np.where(sn > 0.0, sn * sn, 0.0)
    Fx, Fy, Fz = Fx + fd * nx, Fy + fd * ny, Fz + fd * nz
    sa = (vx - water.wind[0]) * nx + (vy - water.wind[1]) * ny + vz * nz
    fa = -0.5 * RHO_AIR * b.cd_air[:, None] * b.pa * (1.0 - wet) * np.where(sa > 0.0, sa * sa, 0.0)
    Fx, Fy, Fz = Fx + fa * nx, Fy + fa * ny, Fz + fa * nz
    F = np.stack([Fx.sum(-1), Fy.sum(-1), Fz.sum(-1) - b.mass * G], -1)
    Mw = np.stack([(ry * Fz - rz * Fy).sum(-1), (rz * Fx - rx * Fz).sum(-1), (rx * Fy - ry * Fx).sum(-1)], -1)
    Mb = (R[:, 0, :] * Mw[:, 0, None] + R[:, 1, :] * Mw[:, 1, None] + R[:, 2, :] * Mw[:, 2, None])   # R^T M
    share = np.clip(v_wet / np.maximum(b.v_still, 1e-9), 0.0, 1.0)
    wa = b.pa * wet
    wsum = np.maximum(wa.sum(-1), 1e-12)
    w_water = (ww * wa).sum(-1) / wsum                       # the water's mean up-down speed at the body
    # the water surface's own turn rate at the body (rad/s, world x / y): a plane fitted to the up-down speeds over the
    # wet patches, w ~ w0 + gx dx + gy dy  ->  turn about x = gy, about y = -gx
    mx, my = (rx * wa).sum(-1) / wsum, (ry * wa).sum(-1) / wsum
    ex, ey, ew = rx - mx[:, None], ry - my[:, None], ww - w_water[:, None]
    sxx, sxy, syy = (wa * ex * ex).sum(-1), (wa * ex * ey).sum(-1), (wa * ey * ey).sum(-1)
    sxw, syw = (wa * ex * ew).sum(-1), (wa * ey * ew).sum(-1)
    det = sxx * syy - sxy * sxy
    ok = det > 1e-12 * np.maximum(sxx * syy, 1e-30)
    det = np.where(ok, det, 1.0)
    gx = np.where(ok, (syy * sxw - sxy * syw) / det, 0.0)
    gy = np.where(ok, (sxx * syw - sxy * sxw) / det, 0.0)
    turn_w = np.stack([gy, -gx, np.zeros_like(gx)], -1)
    turn_b = R[:, 0, :] * turn_w[:, 0, None] + R[:, 1, :] * turn_w[:, 1, None]        # R^T turn
    acc = np.stack([(axw * wa).sum(-1), (ayw * wa).sum(-1), (azw * wa).sum(-1)], -1) / wsum[:, None]
    # the water's mean velocity at the body (for the added mass's momentum and the slow damping): kept on the water
    # object so that the 7 numbers returned stay as they were
    water.wet_mean = np.stack([(uw * wa).sum(-1) / wsum, (vw * wa).sum(-1) / wsum, w_water], -1)
    return F, Mb, v_wet, share, w_water, turn_b, acc


def step(b: Bodies, s: State, water: Water, t: float, dt: float = DT, vessels=(), damping: str = "new"):
    """One fixed step of every body. ``damping``: "new" (heave: linear on the motion relative to the water; roll and
    pitch: linear + eddy on the turn relative to the water surface's own turn, ``damping_numbers``), "none" (the patches' drag only)."""
    F, Mb, v_wet, share, w_water, turn_b, acc = forces(b, s, water, t, vessels)
    uw = water.wet_mean
    ma = RHO * v_wet[:, None] * np.array([CA_SIDE, CA_SIDE, CA_HEAVE])
    m_up = b.mass + ma[:, 2]
    # the added mass in momentum form: d/dt [m v + ma (v - u_water)] = F. The water's acceleration then pushes the
    # added mass by itself (ma du/dt), and a wetted volume that changes in time changes the momentum, not the speed
    ma0 = ma if s.ma is None else s.ma
    uw0 = uw if s.uw is None else s.uw
    vel = (b.mass[:, None] * s.vel + ma0 * (s.vel - uw0) + dt * F + ma * uw) / (b.mass[:, None] + ma)
    I = b.inertia * (1.0 + CA_TURN * share[:, None])
    w = s.wb
    gyro = np.stack([w[:, 1] * w[:, 2] * (I[:, 1] - I[:, 2]), w[:, 2] * w[:, 0] * (I[:, 2] - I[:, 0]),
                     w[:, 0] * w[:, 1] * (I[:, 0] - I[:, 1])], -1)
    wb = w + dt * (Mb + gyro) / I
    if damping == "new":
        # heave damping on the motion relative to the water, implicit
        ch = b.bh * share * dt / m_up
        vel[:, 2] = (vel[:, 2] + ch * w_water) / (1.0 + ch)
        # roll / pitch damping on the turn relative to the water surface's own turn, implicit (stable for light
        # bodies): w <- (w + c dt / I w_water) / (1 + c dt / I),  c = B1 + B2 |w - w_water|
        rel = wb[:, :2] - turn_b[:, :2]
        c = (b.b1 + b.b2 * np.abs(rel)) * share[:, None] * dt / I[:, :2]
        wb = wb.copy()
        wb[:, :2] = (wb[:, :2] + c * turn_b[:, :2]) / (1.0 + c)
        # slow surge / sway / yaw damping (skin friction and the wave-making of slow motions; ours): relative to the
        # water, so it brakes a slide after a drop or a hit but not a drift with the current
        cl = share * dt / TAU_SLOW
        vel[:, :2] = (vel[:, :2] + cl[:, None] * uw[:, :2]) / (1.0 + cl[:, None])
        wb[:, 2] = wb[:, 2] / (1.0 + cl)
    # guard: a body that went wrong stops the run with its id; a speed past the limits is clamped (and counted)
    bad = ~(np.isfinite(vel).all(-1) & np.isfinite(wb).all(-1) & np.isfinite(s.pos).all(-1))
    if bad.any():
        raise FloatingPointError("floaters: no number for bodies %s at %.3f s" % (b.uid[bad].tolist(), t))
    rv = vel - uw
    sp = np.sqrt((rv * rv).sum(-1))
    over_v = sp > V_MAX
    vel = np.where(over_v[:, None], uw + rv * (V_MAX / np.maximum(sp, 1e-12))[:, None], vel)
    wn = np.sqrt((wb * wb).sum(-1))
    over_w = wn > W_MAX
    wb = np.where(over_w[:, None], wb * (W_MAX / np.maximum(wn, 1e-12))[:, None], wb)
    pos = s.pos + dt * vel
    # R <- R exp([wb dt]x)  (Rodrigues, body frame)
    ang = np.sqrt((wb * wb).sum(-1)) * dt
    safe = np.where(ang > 1e-12, ang, 1.0)
    k = wb * dt / safe[:, None]
    sa, ca = np.sin(ang), 1.0 - np.cos(ang)
    K = np.zeros((len(ang), 3, 3))
    K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -k[:, 2], k[:, 1], k[:, 2], -k[:, 0], \
        -k[:, 1], k[:, 0]
    KK = np.stack([np.stack([(K[:, i, :] * K[:, :, j]).sum(-1) for j in range(3)], -1) for i in range(3)], -2)
    E = np.eye(3)[None] + sa[:, None, None] * K + ca[:, None, None] * KK
    E = np.where((ang > 1e-12)[:, None, None], E, np.eye(3)[None])
    Rn = np.stack([np.stack([(s.R[:, i, :] * E[:, :, j]).sum(-1) for j in range(3)], -1) for i in range(3)], -2)
    return State(pos, _orthonormal(Rn), vel, wb, ma, uw), {"v_wet": v_wet, "share": share,
                                                          "clamped": int(over_v.sum() + over_w.sum())}


# ---- hits -----------------------------------------------------------------------------------------------------------

def footprints(b: Bodies, s: State):
    """Each body's waterline outline: its box's rectangle (sx x sy) turned by its heading, around its centre (N,4,2)."""
    yaw = np.arctan2(s.R[:, 1, 0], s.R[:, 0, 0])
    hx, hy = b.size[:, 0] / 2.0, b.size[:, 1] / 2.0
    loc = np.stack([np.stack([-hx, -hy], -1), np.stack([hx, -hy], -1), np.stack([hx, hy], -1),
                    np.stack([-hx, hy], -1)], 1)
    ca, sa = np.cos(yaw)[:, None], np.sin(yaw)[:, None]
    gx = ca * loc[..., 0] - sa * loc[..., 1] + s.pos[:, 0, None]
    gy = sa * loc[..., 0] + ca * loc[..., 1] + s.pos[:, 1, None]
    return np.stack([gx, gy], -1)


def sat(A, B):
    """Separating axes of two convex outlines. None, or (depth, unit normal from A to B, contact point = the vertex
    reaching deepest into the other outline)."""
    cA, cB = A.mean(0), B.mean(0)
    best = None
    for P, own in ((A, "A"), (B, "B")):
        e = np.roll(P, -1, axis=0) - P
        nrm = np.column_stack([e[:, 1], -e[:, 0]])
        ln = np.hypot(nrm[:, 0], nrm[:, 1])
        nrm = nrm[ln > 1e-12] / ln[ln > 1e-12, None]
        pa, pb = A @ nrm.T, B @ nrm.T
        over = np.minimum(pa.max(0), pb.max(0)) - np.maximum(pa.min(0), pb.min(0))
        i = int(np.argmin(over))
        if over[i] <= 0.0:
            return None
        if best is None or over[i] < best[0]:
            n = nrm[i] if float(nrm[i] @ (cB - cA)) >= 0.0 else -nrm[i]
            # the edge's owner is the "face"; the other's deepest vertex is the contact
            p = B[int(np.argmin(B @ n))] if own == "A" else A[int(np.argmax(A @ n))]
            best = (float(over[i]), n, p.copy())
    return best


def _pairs(fp):
    """Candidate pairs by sort-and-sweep along x of the outlines' boxes (not N^2), then y overlap."""
    lo, hi = fp[..., 0].min(1), fp[..., 0].max(1)
    ylo, yhi = fp[..., 1].min(1), fp[..., 1].max(1)
    order = np.argsort(lo, kind="stable")
    los = lo[order]
    end = np.searchsorted(los, hi[order], side="right")
    cnt = end - np.arange(len(order)) - 1
    cnt = np.maximum(cnt, 0)
    ii = np.repeat(np.arange(len(order)), cnt)
    off = np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)
    jj = ii + 1 + off
    a, c = order[ii], order[jj]
    keep = (ylo[a] <= yhi[c]) & (ylo[c] <= yhi[a])
    return a[keep], c[keep]


def _apply(s, b, i, imp, point, m_eff):
    """Impulse ``imp`` (2-D, world) on body i at ``point``: velocity and turn about the world's up axis."""
    s.vel[i, :2] += imp / m_eff[i]
    r = point - s.pos[i, :2]
    dLz = r[0] * imp[1] - r[1] * imp[0]
    s.wb[i] += s.R[i, 2, :] * dLz / (b.inertia[i] * (1.0 + CA_TURN))      # I^-1 R^T (0, 0, dLz)


def hits(b: Bodies, s: State, t: float, vessels=(), e: float = 0.2, mu: float = 0.4, v_wet=None, log=None):
    """Vessel <-> floater and floater <-> floater contacts of this moment, handled in a fixed order (by the ids)."""
    s = s.copy()
    v_wet = b.v_still if v_wet is None else v_wet
    m_eff = b.mass + CA_SIDE * RHO * v_wet
    Izz = b.inertia[:, 2] * (1.0 + CA_TURN)
    fp = footprints(b, s)
    # vessels first (each in its list order), floaters by id; then floater pairs; then the vessels once more
    def vessel_pass():
        for vi, ves in enumerate(vessels):
            c, psi, vv, rr = ves.at(t)
            ca, sa = math.cos(psi), math.sin(psi)
            out = ves.outline @ np.array([[ca, sa], [-sa, ca]]) + c
            rad = float(np.hypot(*ves.outline.T).max())
            near = np.nonzero(np.hypot(s.pos[:, 0] - c[0], s.pos[:, 1] - c[1]) < rad + b.size[:, :2].max(1))[0]
            for i in near[np.argsort(b.uid[near], kind="stable")]:
                hit = sat(out, fp[i])
                if hit is None:
                    continue
                depth, n, p = hit
                s.pos[i, :2] += n * depth
                r = p - s.pos[i, :2]
                vc = vv + rr * np.array([-(p - c)[1], (p - c)[0]])
                wz = float(s.R[i, 2, :] @ s.wb[i])
                vp = s.vel[i, :2] + wz * np.array([-r[1], r[0]])
                vrel = vp - vc
                vn = float(vrel @ n)
                if vn < 0.0:
                    rn = r[0] * n[1] - r[1] * n[0]
                    j = -(1.0 + e) * vn / (1.0 / m_eff[i] + rn * rn / Izz[i])
                    tg = np.array([-n[1], n[0]])
                    vt = float(vrel @ tg)
                    rt = r[0] * tg[1] - r[1] * tg[0]
                    jt = float(np.clip(-vt / (1.0 / m_eff[i] + rt * rt / Izz[i]), -mu * j, mu * j))
                    _apply(s, b, i, j * n + jt * tg, p, m_eff)
                    if log is not None:
                        log.append(("vessel", vi, int(b.uid[i]), round(t, 3), -vn))
                fp[i] = footprints(b.take([i]), s.take([i]))[0]

    vessel_pass()
    a, c = _pairs(fp)
    if len(a):
        ua, uc = b.uid[a], b.uid[c]
        lo_i = np.where(ua < uc, a, c)
        hi_i = np.where(ua < uc, c, a)
        order = np.lexsort((b.uid[hi_i], b.uid[lo_i]))
        for i, j2 in zip(lo_i[order], hi_i[order]):
            hit = sat(fp[i], fp[j2])
            if hit is None:
                continue
            depth, n, p = hit
            wi, wj = 1.0 / m_eff[i], 1.0 / m_eff[j2]
            s.pos[i, :2] -= n * depth * wi / (wi + wj)
            s.pos[j2, :2] += n * depth * wj / (wi + wj)
            ri, rj = p - s.pos[i, :2], p - s.pos[j2, :2]
            wzi, wzj = float(s.R[i, 2, :] @ s.wb[i]), float(s.R[j2, 2, :] @ s.wb[j2])
            vrel = (s.vel[j2, :2] + wzj * np.array([-rj[1], rj[0]])) - (s.vel[i, :2] + wzi * np.array([-ri[1], ri[0]]))
            vn = float(vrel @ n)
            if vn < 0.0:
                rni, rnj = ri[0] * n[1] - ri[1] * n[0], rj[0] * n[1] - rj[1] * n[0]
                jn = -(1.0 + e) * vn / (wi + wj + rni * rni / Izz[i] + rnj * rnj / Izz[j2])
                tg = np.array([-n[1], n[0]])
                vt = float(vrel @ tg)
                rti, rtj = ri[0] * tg[1] - ri[1] * tg[0], rj[0] * tg[1] - rj[1] * tg[0]
                jt = float(np.clip(-vt / (wi + wj + rti * rti / Izz[i] + rtj * rtj / Izz[j2]), -mu * jn, mu * jn))
                imp = jn * n + jt * tg
                _apply(s, b, i, -imp, p, m_eff)
                _apply(s, b, j2, imp, p, m_eff)
                if log is not None:
                    log.append(("pair", int(b.uid[i]), int(b.uid[j2]), round(t, 3), -vn))
    fp = footprints(b, s)
    vessel_pass()                     # once more: a floater pushed by another never ends inside a hull
    return s


# ---- a run ----------------------------------------------------------------------------------------------------------

def run(b: Bodies, s: State, water: Water, seconds: float, fps: int = 30, sub: int = 2, vessels=(),
        damping: str = "new", with_hits: bool = True, log=None, t0: float = 0.0):
    """Steps of 1 / (fps x sub) s; returns keys per frame: pos (F, N, 3), R (F, N, 3, 3) and the final state."""
    dt = 1.0 / (fps * sub)
    frames = int(round(seconds * fps))
    P = np.empty((frames + 1, len(b), 3))
    Rk = np.empty((frames + 1, len(b), 3, 3))
    P[0], Rk[0] = s.pos, s.R
    t = t0
    for f in range(frames):
        for _ in range(sub):
            s, info = step(b, s, water, t, dt, vessels, damping)
            t = t0 + (f * sub + _ + 1) * dt
            if with_hits:
                s = hits(b, s, t, vessels, v_wet=info["v_wet"], log=log)
        P[f + 1], Rk[f + 1] = s.pos, s.R
    return P, Rk, s


# ---- keys -----------------------------------------------------------------------------------------------------------

def thin(values, tol):
    """Greedy thinning of one channel (frames): keep a key only where straight lines between kept keys would miss a
    frame by more than ``tol``. Returns the kept frame numbers."""
    v = np.asarray(values, float)
    n = len(v)
    keep = [0]
    i = 0
    while i < n - 1:
        j = i + 1
        while j + 1 < n:
            jj = j + 1
            f = np.arange(i, jj + 1)
            line = v[i] + (v[jj] - v[i]) * (f - i) / (jj - i)
            if np.abs(line - v[i:jj + 1]).max() > tol:
                break
            j = jj
        keep.append(j)
        i = j
    return keep
