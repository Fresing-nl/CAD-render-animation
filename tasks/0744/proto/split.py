"""Study 0744 – splitting a bolted machine that hangs in cranes (prototype, findings only; plain Python + NumPy).

One machine = section A + section B, bolted at a flange. It hangs in cranes (plumb ropes, or sling legs to a hook) or
stands on a support frame (feet that only push). What this file works out:

* ``vertical``      – the rigid machine on plumb ropes and feet (forces only up; ropes may go slack, feet lift off),
                      with a stiffness and a hoist per hold: determinate cases give the rigid answer whatever the
                      stiffness, indeterminate ones follow the hoists (the load-cell target);
* ``cut``           – the force through the flange (on B from A) from the holds' forces: each section's own balance;
* ``own_targets``   – what each hold must carry for the flange to carry nothing (each section on its own holds);
* ``bolt_forces``   – from the flange force to each bolt: tension by rigid flange plates with a contact zone (bolts
                      pull, the flange faces push), shear by the elastic method (direct + torsion about the bolts'
                      centroid); ``use`` = EN 1993-1-8 Table 3.4's tension + shear interaction, static, no preload;
* ``sequence``      – bolt by bolt: the order that keeps the worst bolt lowest (greedy) against plain orders;
* ``two_body``      – the independent check: A and B as two bodies joined by bolt springs and contact springs, on rope
                      and foot springs – the bolt forces come out directly, without the cut;
* ``release``       – the moment of release in 2-D: both sections free, on elastic ropes (rope + boom give) and stiff
                      feet, large turns, a time simulation; ``spring_formula`` the hand formula beside it;
* ``hang_3d``       – the 3-D hang of the bolted machine and of each section alone with the app's own solver
                      (``fresing_render.core.lifting_hang``) and the cut in 3-D.

Units: m, kg, N inside; the report in t (tonnes force = 1000 kg x g) and t·m. World x along the machine, z up.
"""

from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass, field

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

G = 9.80665
T = 1000.0 * G                     # one tonne-force in N


def t(newton: float) -> float:
    return float(newton) / T


# =====================================================================================================================
# the machine
# =====================================================================================================================

@dataclass
class Section:
    name: str
    mass: float                    # kg
    cog: tuple                     # world, m


@dataclass
class Hold:
    """A hold on one section. ``kind``: "rope" (plumb, pulls up, may go slack), "foot" (pushes up, may lift off),
    "leg" (a sling leg from ``top`` to ``point``, pulls along itself). ``give`` = m the hold gives per tonne it
    carries (a crane: rope stretch + boom give; a frame foot: little). ``hoist`` = m its top is raised (a crane
    hoisting, a jack lifting) beyond the state where it just touches – only indeterminate cases feel it."""
    name: str
    section: str                   # "A" or "B"
    point: tuple                   # world point on the section (m)
    kind: str = "rope"
    give: float = 0.002            # m per tonne
    hoist: float = 0.0             # m
    top: tuple | None = None       # a leg's top (world, m)

    @property
    def k(self) -> float:          # N/m
        return T / self.give


@dataclass
class Flange:
    centre: tuple                  # world, m
    normal: tuple = (1.0, 0.0, 0.0)          # from A towards B
    bolt_radius: float = 1.30      # m, the bolt circle
    n_bolts: int = 24
    r_in: float = 1.18             # m, the faces touch between r_in and r_out
    r_out: float = 1.45
    bolt: str = "M30"              # size, grade 8.8
    first_deg: float = 90.0 / 24   # the first bolt's angle (0 = +y, 90 = top), half a pitch off the top

    def frame(self):
        n = np.asarray(self.normal, float)
        n = n / np.linalg.norm(n)
        up = np.array([0.0, 0.0, 1.0])
        e2 = up - (up @ n) * n                        # in the flange plane, as near to up as it gets
        e2 = e2 / np.linalg.norm(e2)
        e1 = np.cross(e2, n)                          # e1 x e2 = n
        return n, e1, e2

    def bolts(self) -> np.ndarray:
        """(n, 2) bolt places in the flange plane (e1, e2), m, round the centre."""
        a = np.radians(self.first_deg + 360.0 * np.arange(self.n_bolts) / self.n_bolts)
        return self.bolt_radius * np.stack([np.cos(a), np.sin(a)], axis=1)

    def contact(self, n_ang: int = 144, n_rad: int = 4):
        """Points and areas of the faces' contact ring (in the flange plane)."""
        r_edges = np.linspace(self.r_in, self.r_out, n_rad + 1)
        r = 0.5 * (r_edges[1:] + r_edges[:-1])
        a = 2 * math.pi * (np.arange(n_ang) + 0.5) / n_ang
        R, A = np.meshgrid(r, a)
        dA = (np.pi * (r_edges[1:] ** 2 - r_edges[:-1] ** 2) / n_ang)[None, :].repeat(n_ang, 0)
        return np.stack([R.ravel() * np.cos(A.ravel()), R.ravel() * np.sin(A.ravel())], 1), dA.ravel()


# EN 1993-1-8 Table 3.4, grade 8.8 (f_ub = 800 MPa), gamma_M2 = 1.25; tensile stress areas ISO 898-1
BOLTS = {"M20": 245e-6, "M24": 353e-6, "M30": 561e-6, "M36": 817e-6}
F_UB, GAMMA_M2 = 800e6, 1.25


def resistance(size: str):
    """(F_t,Rd, F_v,Rd) in N for a grade 8.8 bolt, the shear plane through the thread (alpha_v = 0.6)."""
    As = BOLTS[size]
    return 0.9 * F_UB * As / GAMMA_M2, 0.6 * F_UB * As / GAMMA_M2


def bolt_k(size: str, grip: float = 0.12) -> float:
    """A bolt's axial stiffness E A_s / grip (N/m) – only the ratio to the contact and to the ropes matters."""
    return 210e9 * BOLTS[size] / grip


@dataclass
class Machine:
    A: Section
    B: Section
    flange: Flange

    def section(self, name):
        return self.A if name == "A" else self.B

    @property
    def mass(self):
        return self.A.mass + self.B.mass

    @property
    def cog(self):
        return (np.asarray(self.A.cog) * self.A.mass + np.asarray(self.B.cog) * self.B.mass) / self.mass


def example(cog_a=(2.0, 0.0, 1.5), cog_b=(8.0, 0.0, 1.5), mass_a=60e3, mass_b=40e3, bolt="M30") -> Machine:
    """The lead's example: A 60 t with its CoG at x = 2 m, B 40 t at x = 8 m, the flange at x = 5 m. Invented
    'two-part housing': two shells of Ø 3 m lying along x, A from x = 0 to 5, B from 5 to 11, a ring flange Ø 2.9 m
    with 24 bolts on a Ø 2.6 m circle, a lifting lug on top of each section (its pin 3.2 m up)."""
    return Machine(Section("A", mass_a, tuple(cog_a)), Section("B", mass_b, tuple(cog_b)),
                   Flange((5.0, 0.0, 1.5), bolt=bolt))


LUG_Z = 3.2       # m: a lug's pin over the floor of the example (the CoGs at 1.5)


def rope(name, section, x, y=0.0, give=0.002, hoist=0.0, z=LUG_Z):
    return Hold(name, section, (x, y, z), "rope", give, hoist)


def foot(name, section, x, y=0.0, give=0.00005, hoist=0.0):
    return Hold(name, section, (x, y, 0.0), "foot", give, hoist)


# =====================================================================================================================
# the rigid machine on plumb ropes and feet
# =====================================================================================================================

@dataclass
class Vertical:
    forces: dict                   # hold name -> N (up)
    active: dict                   # hold name -> bool (carries)
    tips: bool = False             # what carries cannot hold it level: it tips / rolls (statics in plan cannot say)
    words: list = field(default_factory=list)
    w: float = 0.0                 # m the machine moved down (rigid body, at its reference point)


def vertical(m: Machine, holds, extra=(), tol=1e-9) -> Vertical:
    """The machine as one rigid body on plumb holds (ropes and feet: forces only up). Small movements: the body moves
    down by w and turns by (rx, ry); a hold's force = k x (its hoist + how far the body moved down at its point),
    and only if that is above 0 (a rope that would push goes slack, a foot that would pull lifts off). ``extra`` =
    more (mass, cog) loads on the rigid body (ballast). Determinate cases come out as rigid statics, whatever the k."""
    loads = [(m.A.mass, m.A.cog), (m.B.mass, m.B.cog)] + list(extra)
    W = sum(l[0] for l in loads) * G
    Mx = sum(l[0] * G * l[1][1] for l in loads)         # sum W y
    My = sum(l[0] * G * l[1][0] for l in loads)         # sum W x
    holds = list(holds)
    pts = np.array([[h.point[0], h.point[1]] for h in holds], float)
    k = np.array([h.k for h in holds])
    s = np.array([h.hoist for h in holds])
    on = np.ones(len(holds), bool)
    ref = pts.mean(axis=0)
    for _ in range(4 * len(holds) + 4):
        # body down by w at ref, slope a along x, b along y: down at a point = w + a (x - xr) + b (y - yr)
        X = np.column_stack([np.ones(len(holds)), pts[:, 0] - ref[0], pts[:, 1] - ref[1]])
        Xa = X[on]
        K = (Xa * k[on, None]).T @ Xa
        rhs = np.array([W, My - W * ref[0], Mx - W * ref[1]]) - (Xa * (k[on] * s[on])[:, None]).sum(0)
        # f = k (s + X u) ; sum f = W, sum f x = My, sum f y = Mx
        u, *_ = np.linalg.lstsq(K, rhs, rcond=None)
        f = k * (s + X @ u)
        res = K @ u - rhs
        bad = np.where(on & (f < -tol * W))[0]
        back = np.where(~on & (f > tol * W))[0]
        if len(bad):
            on[bad[np.argmin(f[bad])]] = False
            continue
        if len(back):
            on[back[np.argmax(f[back])]] = True
            continue
        break
    f = np.where(on, np.maximum(f, 0.0), 0.0)
    out = Vertical({h.name: float(fi) for h, fi in zip(holds, f)}, {h.name: bool(a) for h, a in zip(holds, on)},
                   w=float(u[0]))
    eq = np.array([f.sum() - W, (f * pts[:, 0]).sum() - My, (f * pts[:, 1]).sum() - Mx])
    if np.max(np.abs(eq)) > 1e-6 * W * max(1.0, float(np.max(np.abs(pts)))):
        out.tips = True
        out.words.append("What carries it cannot hold it level: it tips (or rolls about the line of its holds).")
    return out


# =====================================================================================================================
# the cut: the force through the flange
# =====================================================================================================================

@dataclass
class Cut:
    F: np.ndarray                  # N, on B from A (world)
    M: np.ndarray                  # N·m, on B from A about the flange centre (world)
    tension: float                 # N: A pulls B towards itself (+) / presses (−), along the normal
    shear: np.ndarray              # N, in the flange plane (e1, e2) – e2 is "up"
    torsion: float                 # N·m about the normal
    bending: np.ndarray            # N·m, about e1 (top-bottom bending, "sagging/hogging") and e2 (side to side)

    @property
    def shear_t(self):
        return t(float(np.linalg.norm(self.shear)))

    @property
    def bending_tm(self):
        return t(float(np.linalg.norm(self.bending)))

    def words(self) -> str:
        return (f"{self.shear_t:.2f} t across, {self.bending_tm:.1f} t·m bending, {t(abs(self.torsion)):.2f} t·m "
                f"twist, {t(self.tension):+.2f} t along")


def cut(m: Machine, forces, b_poses=None) -> Cut:
    """The flange force on B from A = what B's own balance needs: −(the holds' forces on B + B's weight).
    ``forces``: list of (section, point, force vector N). ``b_poses``: B's CoG where it is now (default at rest)."""
    c = np.asarray(m.flange.centre, float)
    cogb = np.asarray(b_poses if b_poses is not None else m.B.cog, float)
    Wb = np.array([0.0, 0.0, -m.B.mass * G])
    F = Wb.copy()
    M = np.cross(cogb - c, Wb)
    for sec, p, f in forces:
        if sec == "B":
            f = np.asarray(f, float)
            F += f
            M += np.cross(np.asarray(p, float) - c, f)
    F, M = -F, -M
    n, e1, e2 = m.flange.frame()
    return Cut(F, M, float(-(F @ n)), np.array([F @ e1, F @ e2]), float(M @ n), np.array([M @ e1, M @ e2]))


def cut_vertical(m: Machine, holds, v: Vertical) -> Cut:
    return cut(m, [(h.section, h.point, (0.0, 0.0, v.forces[h.name])) for h in holds])


def own_targets(m: Machine, holds):
    """What each hold must carry for the flange to carry nothing: each section on its own holds (plumb). Returns
    ({hold: N}, words) – words say why a section cannot be balanced on its own holds (no hold, one hold beside its
    CoG, its CoG outside its holds)."""
    out, words = {}, []
    for sec in (m.A, m.B):
        hs = [h for h in holds if h.section == sec.name]
        if not hs:
            words.append(f"Section {sec.name} has no hold of its own: the flange carries all of it – it falls when "
                         "the bolts go.")
            continue
        sub = Machine(Section(sec.name, sec.mass, sec.cog), Section("-", 0.0, sec.cog), m.flange)
        v = vertical(sub, [Hold(h.name, h.section, h.point, h.kind, h.give, h.hoist) for h in hs])
        if v.tips or len(hs) == 1 and np.hypot(hs[0].point[0] - sec.cog[0], hs[0].point[1] - sec.cog[1]) > 1e-6:
            off = min(math.hypot(h.point[0] - sec.cog[0], h.point[1] - sec.cog[1]) for h in hs)
            words.append(f"Section {sec.name} cannot hang level on its own holds (its CoG is {off:.2f} m in plan from "
                         "them): it tilts when it is free.")
        out.update(v.forces)
    return out, words


# =====================================================================================================================
# the bolts
# =====================================================================================================================

@dataclass
class BoltForces:
    tension: np.ndarray            # N per present bolt
    shear: np.ndarray              # N per present bolt (magnitude)
    use: np.ndarray                # EN 1993-1-8 Table 3.4: Fv/Fv,Rd + Ft/(1.4 Ft,Rd) – static, no preload
    open_: bool = False            # the faces open all round (only bolts carry the tension)
    lever: float = 0.0             # m: the bolt in most tension to the middle of the contact force


def bolt_forces(fl: Flange, c: Cut, present=None, contact_ratio: float = 100.0) -> BoltForces:
    """From the flange force to each bolt. Tension: the flange plates are rigid; a bolt pulls where the faces want to
    part (a spring, only in tension), the contact ring pushes where they want to close (compression only, ``contact_
    ratio`` times stiffer per ring than all bolts together) – the 'rigid plate with a compression zone' method (as for
    column base plates / ring flanges without preload). Shear: the elastic method – the shear shared equally, plus the
    twist about the present bolts' centroid shared by distance (AISC Manual Part 7, Shigley ch. 8)."""
    P = fl.bolts()
    idx = np.arange(len(P)) if present is None else np.asarray(sorted(present), int)
    Pb = P[idx]
    n = len(Pb)
    Cp, dA = fl.contact()
    kb = 1.0
    kc = contact_ratio * kb * n / dA.sum()            # per area
    # unknowns: separation u, turns a (about e1 -> varies with e2), b; a face point (y, z) parts by d = u + b y - a z
    # forces on B from A (along n): bolts pull B back (−k d where d > 0), contact pushes (−kc dA d where d < 0)
    # equilibrium: sum f = −tension (on B along n), sum f e2 = bending[0] (M·e1 = Σ f z), −sum f e1 = bending[1]
    target = np.array([-c.tension, c.bending[0], -c.bending[1]])

    def forces(x):
        u, a, b = x
        db = u + b * Pb[:, 0] - a * Pb[:, 1]
        dc = u + b * Cp[:, 0] - a * Cp[:, 1]
        fb = np.where(db > 0, -kb * db, 0.0)
        fc = np.where(dc < 0, -kc * dA * dc, 0.0)
        return fb, fc, db, dc

    def resid(x):
        fb, fc, _, _ = forces(x)
        r = np.array([fb.sum() + fc.sum(), (fb * Pb[:, 1]).sum() + (fc * Cp[:, 1]).sum(),
                      -(fb * Pb[:, 0]).sum() - (fc * Cp[:, 0]).sum()])
        return r - target

    scale = max(1.0, float(np.abs(target).max()))
    x = np.array([0.0, 0.0, 0.0])
    # start from the all-bolts-in-tension guess when the load pulls, else from a small contact state
    for it in range(200):
        fb, fc, db, dc = forces(x)
        r = resid(x)
        if np.max(np.abs(r)) < 1e-10 * scale:
            break
        # Jacobian of the piecewise-linear system at x
        Jb = np.where(db > 0, -kb, 0.0)
        Jc = np.where(dc < 0, -kc * dA, 0.0)
        cols_b = np.stack([np.ones(n), -Pb[:, 1], Pb[:, 0]], 1)
        cols_c = np.stack([np.ones(len(Cp)), -Cp[:, 1], Cp[:, 0]], 1)
        rows_b = np.stack([np.ones(n), Pb[:, 1], -Pb[:, 0]], 1)
        rows_c = np.stack([np.ones(len(Cp)), Cp[:, 1], -Cp[:, 0]], 1)
        J = (rows_b * Jb[:, None]).T @ cols_b + (rows_c * Jc[:, None]).T @ cols_c
        if np.linalg.matrix_rank(J) < 3:
            J = J + np.eye(3) * (-1e-6 * kb * max(n, 1))
        dx = np.linalg.solve(J, -r)
        # damped step (the system is piecewise linear: a full step can jump over a kink)
        lam = 1.0
        r0 = np.abs(r).max()
        while lam > 1e-4 and np.abs(resid(x + lam * dx)).max() > r0 * (1 - 1e-4 * lam):
            lam *= 0.5
        x = x + lam * dx
    fb, fc, db, dc = forces(x)
    Tn = -fb                                           # bolt tension, N (>= 0)
    # shear: elastic method about the centroid of the present bolts
    cen = Pb.mean(axis=0)
    rr = Pb - cen
    J2 = float((rr ** 2).sum())
    # the twist about the centroid: torsion about the flange centre + the shear's moment about the centroid
    V = c.shear
    Tq = c.torsion - (cen[0] * V[1] - cen[1] * V[0])   # moment of V acting at the centre about cen (e1 x e2 = n)
    fs = np.tile(V / n, (n, 1))
    if J2 > 1e-12:
        fs = fs + Tq / J2 * np.stack([-rr[:, 1], rr[:, 0]], 1)
    S = np.linalg.norm(fs, axis=1)
    Ft, Fv = resistance(fl.bolt)
    use = S / Fv + Tn / (1.4 * Ft)
    lever = 0.0
    if Tn.max() > 0 and fc.sum() > 0:
        cc = (fc[:, None] * Cp).sum(0) / fc.sum()
        lever = float(np.linalg.norm(Pb[np.argmax(Tn)] - cc))
    return BoltForces(Tn, S, use, bool(fc.sum() <= 0 and Tn.sum() > 0), lever)


def sequence(fl: Flange, c: Cut, order: str = "best"):
    """Bolt by bolt. ``order``: "best" (the order that keeps the worst bolt lowest where it matters – at the end: built
    backwards, the last bolt first: the bolt that is best alone, then the one that best joins it, …; checked against
    the forward search, which at each step takes out the bolt that leaves the worst remaining one lowest, and the
    better of the two kept), "round" (round the circle from the top), "cross" (opposite pairs in a star, as for
    tightening). Returns a list of steps: (bolts left, worst use, worst tension N, worst shear N, the bolt taken out
    next)."""
    n = fl.n_bolts
    use = lambda left: float(bolt_forces(fl, c, left).use.max())          # noqa: E731
    if order == "best":
        # backwards: grow the set of the last bolts
        kept = []
        while len(kept) < n:
            cand = [b for b in range(n) if b not in kept]
            b = min(cand, key=lambda x: (use(kept + [x]), x))
            kept.append(b)
        back = list(reversed(kept))                                        # the order they come out
        # forwards
        left, fwd = list(range(n)), []
        while len(left) > 1:
            b = min(left, key=lambda x: (use([y for y in left if y != x]), x))
            fwd.append(b)
            left.remove(b)
        fwd += left
        def profile(plan):
            lf, out = list(range(n)), []
            for b in plan:
                out.append(use(lf))
                lf = [y for y in lf if y != b]
            return out[::-1]                                               # from the last bolt up
        plan = min((back, fwd), key=profile)
    elif order == "round":
        P = fl.bolts()
        plan = list(np.argsort(-np.arctan2(P[:, 1], P[:, 0]) % (2 * np.pi)))
        top = int(np.argmax(P[:, 1]))
        plan = plan[plan.index(top):] + plan[:plan.index(top)]
    else:
        plan = []
        for i in range(n // 2):
            j = (i * 7) % (n // 2)                     # a star pattern, as for tightening a flange
            plan += [j, j + n // 2]
        seen = set()
        plan = [p for p in plan if not (p in seen or seen.add(p))]
        plan += [p for p in range(n) if p not in plan]
    left = list(range(n))
    steps = []
    for b in plan:
        bf = bolt_forces(fl, c, left)
        steps.append(dict(left=len(left), use=float(bf.use.max()), tension=float(bf.tension.max()),
                          shear=float(bf.shear.max()), out=int(b)))
        left.remove(b)
    return steps


# =====================================================================================================================
# the independent check: two bodies joined by bolt and contact springs (2-D, in the x-z plane)
# =====================================================================================================================

def two_body(m: Machine, holds, present=None, bolt_soft: float = 1.0, contact_ratio: float = 100.0):
    """A and B as two rigid bodies (each: move x, move z, turn) on spring holds (ropes, feet: vertical, unilateral;
    a little sideways stiffness so nothing slides away), joined at the flange by the present bolts (axial springs,
    tension only, + shear springs) and the contact ring (compression only). Small movements, solved with an active
    set. Gives the holds' forces and each bolt's axial and shear force directly – no cut, no bolt method.
    ``bolt_soft`` divides the bolts' stiffness (a softer joint: flange plates that bend)."""
    fl = m.flange
    xf, zc = fl.centre[0], fl.centre[2]
    P = fl.bolts()
    idx = list(range(len(P))) if present is None else sorted(present)
    zb = zc + P[idx, 1]                                 # e2 = up: the bolt's height
    Cp, dA = fl.contact()
    zcn = zc + Cp[:, 1]
    kb = bolt_k(fl.bolt) / bolt_soft
    kc = contact_ratio * kb * len(idx) / dA.sum()
    ks = kb                                            # a bolt's shear stiffness, about as its axial one
    W = {"A": m.A.mass * G, "B": m.B.mass * G}
    cogs = {"A": np.asarray(m.A.cog, float), "B": np.asarray(m.B.cog, float)}
    off = {"A": 0, "B": 3}

    def jac_point(sec, x, z):                           # d(point disp x, z)/d(dofs of sec): ux, uz, th about the CoG
        c = cogs[sec]
        J = np.zeros((2, 6))
        o = off[sec]
        J[0, o], J[1, o + 1] = 1, 1
        J[0, o + 2] = (z - c[2])                       # small turn th about +y: dx = th (z - zc), dz = −th (x − xc)
        J[1, o + 2] = -(x - c[0])
        return J

    springs = []                                       # (Jdiff row (6,), k, kind, preload term s, tag)
    for h in holds:
        J = jac_point(h.section, h.point[0], h.point[2])
        springs.append((J[1], h.k, "up", h.hoist, ("hold", h.name)))       # f_up = k (s - dz)
        springs.append((J[0], 1e-4 * h.k, "lin", 0.0, ("side", h.name)))   # a hair of sideways hold
    for i, z in zip(idx, zb):
        Ja, Jb = jac_point("A", xf, z), jac_point("B", xf, z)
        springs.append((Jb[0] - Ja[0], kb, "open", 0.0, ("bolt_ax", i)))   # B moves +x from A: the bolt pulls
        springs.append((Jb[1] - Ja[1], ks, "lin", 0.0, ("bolt_sh", i)))
    for z, a in zip(zcn, dA):
        Ja, Jb = jac_point("A", xf, z), jac_point("B", xf, z)
        springs.append((Jb[0] - Ja[0], kc * a, "close", 0.0, ("contact", None)))
    Fext = np.zeros(6)
    Fext[1], Fext[4] = -W["A"], -W["B"]
    act = [True] * len(springs)
    for _ in range(400):
        K = np.zeros((6, 6))
        f0 = np.zeros(6)
        for (j, k, kind, s, tag), a in zip(springs, act):
            if not a:
                continue
            K += k * np.outer(j, j)
            if kind == "up":
                f0 += k * s * j                     # f = k (s − j·u) acting along +j
        u = np.linalg.solve(K, Fext + f0)
        change = False
        for i, (j, k, kind, s, tag) in enumerate(springs):
            d = j @ u
            if kind == "up":
                want = s - d > 0
            elif kind == "open":
                want = d > 0
            elif kind == "close":
                want = d < 0
            else:
                want = True
            if want != act[i]:
                act[i] = want
                change = True
        if not change:
            break
    out = {"holds": {}, "bolt_tension": {}, "bolt_shear": {}, "contact": 0.0}
    for (j, k, kind, s, tag), a in zip(springs, act):
        d = j @ u
        if tag[0] == "hold":
            out["holds"][tag[1]] = k * (s - d) if a else 0.0
        elif tag[0] == "bolt_ax":
            out["bolt_tension"][tag[1]] = k * d if a else 0.0
        elif tag[0] == "bolt_sh":
            out["bolt_shear"][tag[1]] = abs(k * d)
        elif tag[0] == "contact" and a:
            out["contact"] += -k * d
    out["u"] = u
    return out


# =====================================================================================================================
# the moment of release (2-D time simulation) and the hand formula
# =====================================================================================================================

@dataclass
class Body2:
    name: str
    mass: float
    cog: np.ndarray                # x, z at rest
    k2: float                      # radius of gyration squared about the CoG (m²)
    corners: np.ndarray            # (n, 2) outline points (x, z) at rest, to draw and to find a hit
    face: np.ndarray               # (2, 2) the flange face's top and bottom at rest


def shell(name, x0, x1, mass, cog, r=1.5, zc=1.5) -> Body2:
    L = x1 - x0
    k2 = L * L / 12.0 + r * r / 2.0 * 0.75            # a shell with things inside: between a tube and a solid
    corners = np.array([[x0, zc - r], [x1, zc - r], [x1, zc + r], [x0, zc + r]])
    xf = x1 if name == "A" else x0
    return Body2(name, mass, np.array([cog[0], cog[2]], float), k2, corners, np.array([[xf, zc + r], [xf, zc - r]]))


def _rot(th):
    c, s = math.cos(th), math.sin(th)
    return np.array([[c, -s], [s, c]])


def release(m: Machine, holds, before: dict, ropes_len: float = 12.0, zeta: float = 0.02, t_end: float = 8.0,
            dt: float = 2e-4, every: int = 50, gap: float = 0.0, first: float = 2.0):
    """Both sections free from t = 0. ``before`` = each hold's force (N) while bolted (the statics). Ropes: from a
    fixed top ``ropes_len`` above the lug, elastic (k from the hold's give), only pull, damping ζ of each section's
    own bounce; feet: stiff, only push, with a stiff sideways grip while they touch. Large turns. Returns the
    sampled history and the peaks."""
    bodies = {"A": shell("A", 0.0, m.flange.centre[0], m.A.mass, m.A.cog),
              "B": shell("B", m.flange.centre[0] + gap, 11.0, m.B.mass, m.B.cog)}
    names = ["A", "B"]
    st = {n: np.array([bodies[n].cog[0], bodies[n].cog[1], 0.0, 0.0, 0.0, 0.0]) for n in names}   # x z th vx vz w
    hs = []
    for h in holds:
        b = bodies[h.section]
        r0 = np.array([h.point[0], h.point[2]]) - b.cog
        F0 = before[h.name]
        if h.kind == "rope":
            top = np.array([h.point[0], h.point[2] + ropes_len])
            L0 = ropes_len - F0 / h.k
        else:
            top = np.array([h.point[0], h.point[2]])
            L0 = -F0 / h.k                              # the foot's surface is pressed down by F0/k
        c = 2 * zeta * math.sqrt(h.k * b.mass)
        hs.append(dict(h=h, b=h.section, r0=r0, top=top, L0=L0, c=c, x0=np.array([h.point[0], h.point[2]])))

    def accel(s):
        out = {}
        loads = {}
        for n in names:
            out[n] = np.array([0.0, -bodies[n].mass * G, 0.0])
        for e in hs:
            n = e["b"]
            x, z, th, vx, vz, w = s[n]
            R = _rot(th)
            r = R @ e["r0"]
            p = np.array([x, z]) + r
            v = np.array([vx, vz]) + w * np.array([-r[1], r[0]])
            h = e["h"]
            if h.kind == "rope":
                d = e["top"] - p
                L = float(np.linalg.norm(d))
                u = d / L
                stretch = L - e["L0"]
                f = h.k * stretch - e["c"] * (v @ u)
                f = max(f, 0.0) if stretch > 0 else 0.0
                F = f * u
            else:
                pen = e["top"][1] - p[1] - e["L0"]       # how far the point is pressed into the foot
                if pen > 0:
                    fz = max(h.k * pen - e["c"] * v[1], 0.0)
                    fx = -h.k * (p[0] - e["x0"][0]) - e["c"] * v[0]
                    F = np.array([fx, fz])
                    f = fz
                else:
                    F, f = np.zeros(2), 0.0
            loads[h.name] = f
            out[n] += np.array([F[0], F[1], r[0] * F[1] - r[1] * F[0]])
        acc = {}
        for n in names:
            b = bodies[n]
            acc[n] = np.array([out[n][0] / b.mass, out[n][1] / b.mass, out[n][2] / (b.mass * b.k2)])
        return acc, loads

    def deriv(s):
        a, loads = accel(s)
        return {n: np.concatenate([s[n][3:], a[n]]) for n in names}, loads

    hist = dict(t=[], loads={h.name: [] for h in holds}, th={n: [] for n in names}, pos={n: [] for n in names},
                hit=[], energy=[])

    def energy(s):
        E = 0.0
        for n in names:
            b = bodies[n]
            x, z, th, vx, vz, w = s[n]
            E += 0.5 * b.mass * (vx * vx + vz * vz) + 0.5 * b.mass * b.k2 * w * w + b.mass * G * z
        for e in hs:
            x, z, th = s[e["b"]][:3]
            p = np.array([x, z]) + _rot(th) @ e["r0"]
            if e["h"].kind == "rope":
                st_ = float(np.linalg.norm(e["top"] - p)) - e["L0"]
            else:
                st_ = e["top"][1] - p[1] - e["L0"]
            if st_ > 0:
                E += 0.5 * e["h"].k * st_ * st_
        return E
    peak = {h.name: before[h.name] for h in holds}
    low = {h.name: before[h.name] for h in holds}
    peak1 = dict(peak)
    low1 = dict(low)
    worst_hit = 0.0
    hit_t = None
    steps = int(round(t_end / dt))
    s = {n: st[n].copy() for n in names}
    for i in range(steps + 1):
        if i % every == 0 or i == steps:
            _, loads = deriv(s)
            hist["t"].append(i * dt)
            for k_, v in loads.items():
                hist["loads"][k_].append(v)
            for n in names:
                hist["th"][n].append(math.degrees(s[n][2]))
                hist["pos"][n].append(s[n][:3].tolist())
            h_ = hit_depth(bodies, s)
            hist["hit"].append(h_)
            hist["energy"].append(energy(s))
            if h_ > worst_hit:
                worst_hit, hit_t = h_, i * dt
        if i == steps:
            break
        k1, l1 = deriv(s)
        for k_, v in l1.items():
            peak[k_] = max(peak[k_], v)
            low[k_] = min(low[k_], v)
            if i * dt <= first:
                peak1[k_] = max(peak1[k_], v)
                low1[k_] = min(low1[k_], v)
        s2 = {n: s[n] + 0.5 * dt * k1[n] for n in names}
        k2, _ = deriv(s2)
        s3 = {n: s[n] + 0.5 * dt * k2[n] for n in names}
        k3, _ = deriv(s3)
        s4 = {n: s[n] + dt * k3[n] for n in names}
        k4, _ = deriv(s4)
        s = {n: s[n] + dt / 6.0 * (k1[n] + 2 * k2[n] + 2 * k3[n] + k4[n]) for n in names}
    return dict(hist=hist, peak=peak, low=low, peak1=peak1, low1=low1, bodies=bodies, hit=worst_hit, hit_t=hit_t,
                th_end={n: hist["th"][n][-1] for n in names},
                th_max={n: max(hist["th"][n], key=abs) for n in names})


def place(b: Body2, s, pts):
    R = _rot(s[2])
    return (np.asarray(pts) - b.cog) @ R.T + np.array([s[0], s[1]])


def hit_depth(bodies, s) -> float:
    """How far a corner of one section's flange face has come into the other section (m; 0 = clear). Each shell is
    the box of its outline; a corner of A's face inside B's box (in B's frame) or B's inside A's counts."""
    worst = 0.0
    for a, b in (("A", "B"), ("B", "A")):
        pa = place(bodies[a], s[a], bodies[a].face)
        Bb = bodies[b]
        R = _rot(s[b][2])
        loc = (pa - np.array([s[b][0], s[b][1]])) @ R + Bb.cog     # back into b's rest frame
        x0, x1 = Bb.corners[:, 0].min(), Bb.corners[:, 0].max()
        z0, z1 = Bb.corners[:, 1].min(), Bb.corners[:, 1].max()
        for q in loc:
            if x0 < q[0] < x1 and z0 < q[1] < z1:
                worst = max(worst, min(q[0] - x0, x1 - q[0], q[1] - z0, z1 - q[1]))
    return worst


def spring_formula(before: float, after: float, give: float, zeta: float = 0.02, mass=None, k2=None, lug=None,
                   cog=None):
    """The hand formula. A hold's load steps from ``before`` to ``after`` (N) at once: on a spring it overshoots by
    the step times e^(−πζ/√(1−ζ²)) (undamped: by the whole step – a weight dropped on a spring), the section moves by
    the step / k (twice that at the peak). With ``lug`` / ``cog`` (x, z) the section also swings until its CoG is
    under its lug: the swing adds m ω² r at the bottom (a compound pendulum about the lug, the lug held still)."""
    dF = after - before
    ov = math.exp(-math.pi * zeta / math.sqrt(1 - zeta * zeta))
    peak = after + abs(dF) * ov if dF > 0 else after
    lowest = after - abs(dF) * ov if dF < 0 else after
    k = T / give
    swing = 0.0
    if lug is not None:
        dx = abs(cog[0] - lug[0])
        h = abs(lug[1] - cog[1])
        r = math.hypot(dx, h)
        swing = after * 2.0 * (r - h) * r / (k2 + r * r)
    return dict(peak=peak + swing, lowest=lowest, move=dF / k, move_peak=dF / k * (1 + ov), swing=swing,
                slack=lowest < 0)


# =====================================================================================================================
# 3-D: the hang with the app's own solver, and the cut in 3-D
# =====================================================================================================================

def hang_3d(m: Machine, lugs, rope_len: float = 12.0, alone: bool = False):
    """``lugs`` = [(section, point)], each hung by one rope from a fixed top right above it (plumb at rest). Bolted:
    one body (the machine). ``alone``: each section on its own (after the split). Uses
    ``fresing_render.core.lifting_hang.solve`` (task 0609's several hooks)."""
    from fresing_render.core import lifting_hang as LH
    tops = [np.asarray(p, float) + np.array([0.0, 0.0, rope_len]) for _, p in lugs]
    if not alone:
        body = LH.Body(m.mass, tuple(m.cog), "machine")
        legs = [LH.Leg(f"rope {i + 1}", LH.fixed(tp), (0, tuple(p)), rope_len) for i, ((s, p), tp) in
                enumerate(zip(lugs, tops))]
        h = LH.solve([body], legs, hook=tuple(np.mean(tops, 0)), several_hooks=True)
        forces = []
        for (sec, p), lg in zip(lugs, h.legs):
            d = lg.top - lg.bottom
            forces.append((sec, lg.bottom, lg.force * d / np.linalg.norm(d)))
        R = h.poses[0][:3, :3]
        tr = h.poses[0][:3, 3]
        cogb = R @ np.asarray(m.B.cog, float) + tr
        c = np.asarray(m.flange.centre, float)
        cnow = R @ c + tr
        # the cut, in the machine's own frame (the flange turned with it)
        F = np.array([0.0, 0.0, -m.B.mass * G])
        M = np.cross(cogb - cnow, F)
        for sec, p, f in forces:
            if sec == "B":
                F = F + f
                M = M + np.cross(p - cnow, f)
        F, M = -R.T @ F, -R.T @ M
        n, e1, e2 = m.flange.frame()
        ct = Cut(F, M, float(-(F @ n)), np.array([F @ e1, F @ e2]), float(M @ n), np.array([M @ e1, M @ e2]))
        roll = math.degrees(math.atan2(R[2, 1], R[2, 2]))
        return dict(hang=h, cut=ct, roll=roll, forces=[f for _, _, f in forces])
    out = {}
    for sec in (m.A, m.B):
        mine = [(i, p) for i, (s, p) in enumerate(lugs) if s == sec.name]
        legs = [LH.Leg(f"rope {i + 1}", LH.fixed(tops[i]), (0, tuple(p)), rope_len) for i, p in mine]
        h = LH.solve([LH.Body(sec.mass, tuple(sec.cog), sec.name)], legs,
                     hook=tuple(np.mean([tops[i] for i, _ in mine], 0)), several_hooks=True)
        R = h.poses[0][:3, :3]
        out[sec.name] = dict(hang=h, roll=math.degrees(math.atan2(R[2, 1], R[2, 2])),
                             pitch=math.degrees(math.asin(max(-1, min(1, -R[2, 0])))), tilt=h.tilts[0])
    return out
