"""Prototype (study 0458, part C): snapping an arrangement onto lift points – plain Python + NumPy, no Blender.

Not app code. Uses the app's own hang solver (``fresing_render/core/lifting_hang.py``, task 0232) unchanged.

* **A lift point** as the app knows it after a click in a padeye's hole: the hole's middle, its axis (``fr_axes``), its
  diameter and the plate's thickness along the axis (both read from the part's round face: radius and the face's
  length along the axis).
* **The shackle** goes on with its PIN THROUGH THE HOLE (the usual way: pin in the padeye, the sling in the bow): pin
  axis = hole axis, the pin's middle = the hole's middle (the plate in the middle of the jaw), the bow pointing along
  the leg as far as the padeye's plane lets it (the plane square to the hole's axis). What is left over is the SIDE
  ANGLE: how far the leg leaves the padeye's plane – a side load on the shackle and on the padeye.
* **Fit**: the pin must go through the hole; a hole much larger than the pin is loose; the plate must fit in the jaw
  and should fill most of it (else spacers / cheek plates).
* **Legs**: the leg's bottom = the bow's inner crown. Lengths are solved so the CoG hangs under the hook with every leg
  taut (``level_lengths``), rounded to whole chain links (a shortening clutch); what the rounding leaves is shown by the
  hang solver: which leg is slack, the tilt.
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

# typical maker guidance for shackles loaded at an angle to the bow's plane (side load): angle -> share of the WLL.
# (Most public catalogues print 0° 100 %, 45° 70 %, 90° 50 %; the maker's own table rules – to be confirmed.)
SIDE_TABLE = ((0.0, 1.0), (5.0, 1.0), (45.0, 0.7), (90.0, 0.5))
LOOSE_MM = 3.0      # a hole more than max(3 mm, 6 % of the pin) larger than the pin: "loose" (amber)
LOOSE_REL = 0.06
FILL = 0.75         # the plate should fill at least 75 % of the jaw, else spacers (a common padeye design rule)


@dataclass
class LiftPoint:
    name: str
    centre: np.ndarray          # m, world
    axis: np.ndarray            # unit, the hole's axis
    hole: float                 # m, diameter
    plate: float                # m, thickness along the axis
    rim: float = 0.0            # m, from the hole's middle to the plate's edge (towards the leg); 0 = unknown


@dataclass
class Shackle:
    wll: float                  # t
    pin: float                  # m
    jaw: float                  # m, inside width
    inside: float               # m, inside length (pin middle to the bow's inner crown)

    @classmethod
    def of_wll(cls, wll: float) -> "Shackle":
        """The built-in sample's numbers (core/lifting_gear.py: pin 9.8 mm x sqrt(WLL), width 1.6 x, length 3.9 x)."""
        p = 9.8 * math.sqrt(wll) / 1000.0
        return cls(wll, p, 1.6 * p, 3.9 * p)


SHACKLES = (2.0, 3.25, 4.75, 6.5, 8.5, 9.5, 12.0, 13.5, 17.0, 25.0, 35.0, 55.0)


def side_factor(angle: float) -> float:
    for (a0, f0), (a1, f1) in zip(SIDE_TABLE, SIDE_TABLE[1:]):
        if angle <= a1:
            return f0 + (f1 - f0) * (angle - a0) / (a1 - a0)
    return SIDE_TABLE[-1][1]


@dataclass
class Snap:
    point: str
    frame: np.ndarray           # 4 x 4: x = pin axis, z = bow direction (towards the leg), y = z x x; origin = pin
    crown: np.ndarray           # where the leg starts (m)
    side_angle: float           # degrees out of the padeye's plane
    fit: list                   # (status, words)


def fit_words(p: LiftPoint, s: Shackle) -> list:
    out = []
    if s.pin > p.hole + 1e-6:
        out.append(("red", f"{p.name}: the pin ({s.pin * 1000:.0f} mm) does not go through the hole "
                           f"({p.hole * 1000:.0f} mm) – a smaller shackle, or a bigger hole."))
    elif p.hole - s.pin > max(LOOSE_MM / 1000.0, LOOSE_REL * s.pin):
        out.append(("amber", f"{p.name}: the hole ({p.hole * 1000:.0f} mm) is {(p.hole - s.pin) * 1000:.0f} mm larger "
                             f"than the pin ({s.pin * 1000:.0f} mm) – loose: a bigger shackle fits better."))
    if p.plate > s.jaw + 1e-6:
        out.append(("red", f"{p.name}: the plate ({p.plate * 1000:.0f} mm) is thicker than the jaw "
                           f"({s.jaw * 1000:.0f} mm) – a bigger shackle."))
    elif p.plate < FILL * s.jaw:
        out.append(("amber", f"{p.name}: the plate ({p.plate * 1000:.0f} mm) fills {p.plate / s.jaw:.0%} of the jaw "
                             f"({s.jaw * 1000:.0f} mm) – spacers or cheek plates keep the shackle in line."))
    if p.rim and p.rim + s.pin / 2 > s.inside - 0.1 * s.pin:
        out.append(("red", f"{p.name}: the padeye's rim ({p.rim * 1000:.0f} mm from the hole) does not fit inside the "
                           f"bow ({s.inside * 1000:.0f} mm)."))
    return out


def snap(p: LiftPoint, s: Shackle, toward: np.ndarray) -> Snap:
    """The shackle on the lift point, its bow turned towards ``toward`` (the leg's other end, m) within the padeye's
    plane."""
    a = p.axis / np.linalg.norm(p.axis)
    leg = np.asarray(toward, float) - p.centre
    leg /= np.linalg.norm(leg)
    inplane = leg - a * float(leg @ a)
    n = float(np.linalg.norm(inplane))
    if n < 1e-9:                              # the leg runs along the hole: the worst case
        z = np.cross(a, [0.0, 0.0, 1.0] if abs(a[2]) < 0.9 else [1.0, 0.0, 0.0])
        z /= np.linalg.norm(z)
        side = 90.0
    else:
        z = inplane / n
        side = math.degrees(math.asin(min(1.0, abs(float(leg @ a)))))
    y = np.cross(z, a)
    F = np.eye(4)
    F[:3, 0], F[:3, 1], F[:3, 2], F[:3, 3] = a, y, z, p.centre
    crown = p.centre + z * s.inside
    return Snap(p.name, F, crown, side, fit_words(p, s))


def best_shackle(p: LiftPoint, force_t: float) -> tuple[Shackle | None, list]:
    """The smallest shackle that carries the leg AND fits the padeye (pin through the hole, plate in the jaw)."""
    tried = []
    for w in SHACKLES:
        s = Shackle.of_wll(w)
        if w < force_t:
            continue
        f = fit_words(p, s)
        tried.append((w, f))
        if not f:
            return s, tried
    ok = [Shackle.of_wll(w) for w, f in tried if not any(st == "red" for st, _ in f)]
    return (ok[0] if ok else None), tried


def level_lengths(points: list, hook: np.ndarray) -> list:
    """Each leg's length that reaches from the hook to its point with the load as it stands (level)."""
    return [float(np.linalg.norm(hook - q)) for q in points]


def round_links(lengths: list, chain_d_mm: float, longest: float | None = None) -> list:
    """Chain legs of one nominal length shortened by whole links (pitch 3 d) to the wanted lengths: the result of a
    shortening clutch. Returns the lengths the chain can give (rounded UP: a leg is never shorter than wanted)."""
    p = 3.0 * chain_d_mm / 1000.0
    L = longest if longest is not None else max(lengths)
    return [L - math.floor((L - w) / p + 1e-9) * p for w in lengths]


def skid(points_z=(0.0, 0.0, 0.0, 0.0), turned: bool = False, hole=0.024, plate=0.028):
    """An invented 2.0 x 1.2 m pump skid with 4 padeyes (2.4 t, CoG 0.25 m off the middle). ``turned`` False: the
    padeyes' plates stand along the skid's long side (holes along y) – as a welder puts them; True: each plate turned
    to face the middle (the padeye design that has no side load with legs to one hook)."""
    xy = [(-1.0, -0.6), (1.0, -0.6), (1.0, 0.6), (-1.0, 0.6)]
    pts = []
    for (x, y), z, nm in zip(xy, points_z, "ABCD"):
        if turned:
            to_mid = np.array([-x, -y, 0.0])
            ax = np.cross(to_mid, [0, 0, 1.0])
            ax /= np.linalg.norm(ax)
        else:
            ax = np.array([0.0, 1.0, 0.0])
        pts.append(LiftPoint(nm, np.array([x, y, 0.55 + z]), ax, hole, plate, rim=0.04))
    return pts, 2400.0, np.array([0.25, 0.0, 0.3])


def run_case(title, pts, mass, cog, shackle_t=4.75, chain_d=10, hook_h=2.2, hook=None, lengths=None):
    s = Shackle.of_wll(shackle_t)
    hook = np.array([cog[0], cog[1], hook_h]) if hook is None else hook
    snaps = [snap(p, s, hook) for p in pts]
    crowns = [sn.crown for sn in snaps]
    if lengths is None:
        lengths = round_links(level_lengths(crowns, hook), chain_d)
    t0 = time.perf_counter()
    h = HG.single(mass, cog, crowns, lengths, hook, [p.name for p in pts])
    ms = (time.perf_counter() - t0) * 1000
    print(f"\n{title}  (hang {ms:.0f} ms)")
    for sn, lg, L in zip(snaps, h.legs, lengths):
        f = side_factor(sn.side_angle)
        print(f"  {sn.point}: leg {L:.3f} m, {lg.force / 9.80665 / 1000:5.2f} t at {lg.angle:4.1f}°"
              f"{'' if lg.taut else ' SLACK'}; side angle {sn.side_angle:4.1f}° -> shackle {f:.0%} of its WLL")
        for st, w in sn.fit:
            print(f"     [{st}] {w}")
    print(f"  tilt {h.tilts[0]:.2f}°; notes: {h.notes}; problems: {h.problems}")
    return h, snaps


if __name__ == "__main__":
    pts, m, cog = skid()
    run_case("4 points, plates along the skid (as welded), lengths solved + rounded to 30 mm links", pts, m, cog)
    pts, m, cog = skid(turned=True)
    run_case("4 points, plates turned to the middle", pts, m, cog)
    pts, m, cog = skid(points_z=(0.0, 0.0, 0.35, 0.35))
    run_case("4 points at two heights (0.35 m step), equal legs 2.4 m", pts, m, cog, lengths=[2.4] * 4)
    run_case("4 points at two heights, lengths solved", pts, m, cog)
    pts, m, cog = skid()
    run_case("3 points (D left off)", pts[:3], m, cog)
    run_case("2 points (A, C diagonal)", [pts[0], pts[2]], m, cog)
    thin = [LiftPoint("A", np.array([0, 0, 0.5]), np.array([0, 1.0, 0]), 0.060, 0.012, 0.05)]
    print("\nfit on a thin plate with a big hole (60 mm, 12 mm plate), force 3 t:")
    s, tried = best_shackle(thin[0], 3.0)
    for w, f in tried:
        print(f"  {w:g} t: " + ("fits" if not f else "; ".join(f"[{a}] {b}" for a, b in f)))
    print("  ->", None if s is None else f"{s.wll:g} t")
