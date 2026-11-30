"""Prototype (study 0458, part D): a manual chain hoist as a HOOK PROVIDER, and two hoists in tandem – plain Python.

Not app code. Uses the app's hang solver (``core/lifting_hang.py``) unchanged for one hoist, and a 30-line extension of
it (fixed top points: ``top = (-1, point)``) for two hoists – the change the build task would make in the solver.

**Hook provider.** Today ``blender/lifting_rig.py`` asks a CRANE for its hook (``lifting._hook_block_world``,
``_hook_motion``: the hoist joint's motion empty). A provider is anything with: a name, the hook point now, the object
the hang empty rides on, its WLL (a crane: its chart at the radius – C1; a hoist: one number), its own checks, and the
joint that moves the hook (a crane: hoist role; a hoist: "chain out"). The hang, the drawn rigging, Set down, the lift
path's checks per moment and the 3D page then work for both.

**The hoist** hangs from a SUSPENSION point on assembly A (a lift point / padeye with a shackle, a beam clamp or a
beam trolley on a beam part). It swings free about that point, so its chain hangs plumb under it (no side pull on the
hoist itself while it hangs free and alone) – the support takes the force, and its direction matters there (a beam
clamp is rated straight down only). The hook = suspension - (headroom + chain out) along the vertical; chain out is
the hoist's JOINT (m, + = hook down, 0 = closed up to the headroom), so Move joint steps, poses, animations and the 3D
page move it like any joint. The load chain's slack end comes out of the body by falls x the hook's travel up.
"""

from __future__ import annotations

import math
import os
import sys
import time
from dataclasses import dataclass

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from fresing_render.core import lifting_hang as HG  # noqa: E402

G = 9.80665

# invented size classes, in public catalogue ranges (EN 13157 hand-powered; EN 14492-2 powered):
# class: (kind, WLL t, falls, headroom m (top hook to bottom hook, closed), standard lift m, own mass kg,
#         load chain d mm, hand pull daN at the WLL / speed m/min)
HOISTS = {
    "CH-0.5": ("chain_hoist", 0.5, 1, 0.27, 3.0, 9.0, 5, 23),
    "CH-1": ("chain_hoist", 1.0, 1, 0.32, 3.0, 12.0, 6, 31),
    "CH-2": ("chain_hoist", 2.0, 1, 0.38, 3.0, 17.0, 8, 33),
    "CH-3": ("chain_hoist", 3.0, 1, 0.47, 3.0, 24.0, 10, 36),
    "CH-5": ("chain_hoist", 5.0, 2, 0.60, 3.0, 38.0, 10, 39),
    "CH-10": ("chain_hoist", 10.0, 4, 0.70, 3.0, 70.0, 10, 40),
    "CH-20": ("chain_hoist", 20.0, 8, 0.90, 3.0, 165.0, 10, 42),
    "LH-0.75": ("lever_hoist", 0.75, 1, 0.26, 1.5, 6.5, 5, 20),
    "LH-1.5": ("lever_hoist", 1.5, 1, 0.30, 1.5, 9.5, 7, 25),
    "LH-3": ("lever_hoist", 3.0, 1, 0.38, 1.5, 15.0, 9, 32),
    "LH-6": ("lever_hoist", 6.0, 2, 0.48, 1.5, 26.0, 9, 34),
    "EH-0.5": ("electric_chain_hoist", 0.5, 1, 0.45, 6.0, 40.0, 5, 8.0),
    "EH-2": ("electric_chain_hoist", 2.0, 1, 0.60, 6.0, 75.0, 8, 6.0),
    "EH-5": ("electric_chain_hoist", 5.0, 2, 0.80, 6.0, 160.0, 10, 4.0),
}


@dataclass
class Hoist:
    name: str
    cls: str
    suspension: np.ndarray        # m, world: where its top hook hangs (on assembly A)
    chain_out: float = 0.0        # the joint: m below the closed position
    support_wll: float | None = None   # t: what the suspension point is rated for (beam clamp, padeye, trolley)
    support_kind: str = "beam_clamp"   # beam_clamp | beam_trolley | padeye | eye_bolt

    @property
    def spec(self):
        return HOISTS[self.cls]

    @property
    def wll(self) -> float:
        return self.spec[1]

    @property
    def lift(self) -> float:
        return self.spec[4]

    def hook(self) -> np.ndarray:
        """The hook point now (plumb under the suspension)."""
        return self.suspension - np.array([0.0, 0.0, self.spec[3] + self.chain_out])

    def slack_chain(self) -> float:
        """m of load chain hanging out of the body on the free side: falls x the hook's travel above its lowest."""
        return self.spec[2] * (self.lift - self.chain_out)

    def own_mass(self) -> float:
        kg_m = {5: 0.55, 6: 0.8, 7: 1.1, 8: 1.4, 9: 1.8, 10: 2.2}[self.spec[6]]
        return self.spec[5] + kg_m * self.spec[2] * self.lift      # body + its load chain (hand chain in the body)

    def checks(self, hook_force_n: float, chain_dir: np.ndarray | None = None) -> list:
        """(id, title, use, words) – H1 hoist WLL, H2 the support (load + hoist), H3 side pull (only when the chain is
        pulled out of plumb: tandem, a guided load)."""
        out = []
        t = hook_force_n / G / 1000.0
        out.append(("H1", f"Hoist {self.cls} WLL", t / self.wll, f"{t:.2f} t on {self.wll:g} t"))
        sup = t + self.own_mass() / 1000.0
        if self.support_wll:
            out.append(("H2", f"Support ({self.support_kind.replace('_', ' ')})", sup / self.support_wll,
                        f"{sup:.2f} t (load + hoist {self.own_mass():.0f} kg) on {self.support_wll:g} t"))
        if chain_dir is not None:
            d = np.asarray(chain_dir, float)
            ang = math.degrees(math.acos(min(1.0, abs(d[2]) / np.linalg.norm(d))))
            out.append(("H3", "Side pull", ang / 6.0,
                        f"the load chain {ang:.1f}° out of plumb (app limit: amber from 3°, red above 6° – "
                        "to be confirmed: makers say 'no side pull')"))
        return out


# ---------------------------------------------------------------------------------------------------------------------
# two or more fixed tops: the solver extension (top = (-1, world point))

class _Fixed(HG._System):
    def point(self, end, R=None, c=None, x=None):
        if end is not None and end[0] == -1:
            return np.asarray(end[1], float)
        return super().point(end, R, c, x)

    def gradient(self, x):
        n = len(self.bodies)
        g = np.zeros(6 * n)
        for b in range(n):
            g[6 * b + 2] += self.w[b]
        g[5] += HG.YAW * self.yaw(x)
        for lg in self.legs:
            P, Q = self.point(lg.top, x=x), self.point(lg.bottom, x=x)
            d = P - Q
            L = float(np.linalg.norm(d))
            s = L - float(lg.length)
            if s <= 0 or L < 1e-15:
                continue
            f = HG.STIFF * s * d / L
            for end, sign, X in ((lg.top, 1.0, P), (lg.bottom, -1.0, Q)):
                if end is None or end[0] == -1:
                    continue
                b = end[0]
                cb = self.c[b] + x[6 * b:6 * b + 3]
                g[6 * b:6 * b + 3] += sign * f
                g[6 * b + 3:6 * b + 6] += np.cross(X - cb, sign * f)
        return g


def solve_fixed(bodies, legs):
    """``HG.solve`` with legs whose top may be a fixed world point (-1, p): two hoists, a hoist + a crane."""
    was = HG._System
    HG._System = _Fixed
    try:
        hook = next(np.asarray(lg.top[1]) for lg in legs if lg.top is not None and lg.top[0] == -1)
        return HG.solve(bodies, legs, hook)
    finally:
        HG._System = was


# ---------------------------------------------------------------------------------------------------------------------

def skid_points():
    xy = [(-1.0, -0.6), (1.0, -0.6), (1.0, 0.6), (-1.0, 0.6)]
    return [np.array([x, y, 0.55]) for x, y in xy]


def lift_b_to_a(steps=6):
    """Assembly A: a portal beam 4.2 m up. Assembly B: the 2.4 t skid on the floor. A CH-5 on a beam clamp (6 t) lifts
    B on a 4-leg chain set until its master link is 0.25 m under the hoist's bottom hook's closed place."""
    h = Hoist("Hoist 1", "CH-5", np.array([0.25, 0.0, 4.2]), support_wll=6.0)
    pts = skid_points()
    cog = np.array([0.25, 0.0, 0.3])
    L = [1.9] * 4
    rows = []
    hook_lowest = None
    for k in range(steps + 1):
        h.chain_out = h.lift - 0.75 * h.lift * k / steps
        t0 = time.perf_counter()
        hk = h.hook()
        # B stands on the floor until the legs pull: the hang is the same shape at every height, moved with the hook
        res = HG.single(2400.0, cog, pts, L, hk)
        dt = (time.perf_counter() - t0) * 1000
        z_low = float(res.cogs[0][2])
        if hook_lowest is None:
            hook_lowest = hk[2]
        f = res.weight + 60.0 * G          # the load + ~60 kg of chain set
        rows.append((h.chain_out, hk[2], z_low, h.slack_chain(), f, h.checks(f), dt))
    return h, rows


def tandem(spacing=3.0, cog_x=0.25, chain=2.2):
    """B (2.4 t) on two CH-2 hoists, each on its own beam clamp, legs straight from each hook to two lift points per
    side (a 2-leg set per hoist, 1.6 m legs). ``spacing``: the two suspension points apart (x)."""
    pts = skid_points()
    cog = np.array([cog_x, 0.0, 0.3])
    hoists = [Hoist(f"Hoist {i + 1}", "CH-2", np.array([sx, 0.0, 4.2]), chain_out=chain, support_wll=3.0)
              for i, sx in enumerate((-spacing / 2, spacing / 2))]
    legs = []
    for nm, p, hz in zip("ABCD", pts, (0, 1, 1, 0)):
        legs.append(HG.Leg(nm, (-1, hoists[hz].hook()), (0, p), 1.6))
    t0 = time.perf_counter()
    res = solve_fixed([HG.Body(2400.0, tuple(cog), "load")], legs)
    dt = (time.perf_counter() - t0) * 1000
    out = []
    for i, ho in enumerate(hoists):
        mine = [lg for lg, hz in zip(res.legs, (0, 1, 1, 0)) if hz == i]
        F = sum(lg.force * (lg.top - lg.bottom) / np.linalg.norm(lg.top - lg.bottom) for lg in mine)
        out.append((ho, F, ho.checks(float(np.linalg.norm(F)), F)))
    return res, out, dt


if __name__ == "__main__":
    h, rows = lift_b_to_a()
    print("CH-5 on a 6 t beam clamp lifts the 2.4 t skid B up to the portal beam A (4 legs, 1.9 m):")
    for co, hz, cz, slack, f, ch, dt in rows:
        print(f"  chain out {co:4.2f} m: hook at {hz:4.2f} m, B's CoG at {cz:4.2f} m, slack chain {slack:4.2f} m, "
              f"hang {dt:3.0f} ms; " + "; ".join(f"{c[0]} {c[2]:.0%}" for c in ch))
    for sp, cx in ((1.6, 0.0), (2.0, 0.0), (2.0, 0.25), (3.0, 0.25), (4.0, 0.0)):
        res, out, dt = tandem(sp, cx)
        print(f"\ntandem 2 x CH-2, suspension {sp:g} m apart, CoG {cx:+.2f} m (solve {dt:.0f} ms), tilt {res.tilts[0]:.1f}°:")
        for ho, F, ch in out:
            print(f"  {ho.name}: " + "; ".join(f"{c[0]} {c[1]}: {c[2]:.0%} ({c[3]})" for c in ch))
