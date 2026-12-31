"""The numbers of a cab's front slots, worked out from its own curves (task 0903b): ``at``, ``outline``, ``bow`` and ``lean`` of a ``slots.Slot`` as text to
paste into ``cabs/<kind>.py``. Run it again when a cab's front changes.

    ~/venv/bin/python tools/cab_slots.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np                                                                                                       # noqa: E402


def nice(v):
    v = round(float(v), 3) + 0.0
    return f"{v:.3f}".rstrip("0").rstrip(".").replace("0.", ".", 1) if abs(v) < 1 and v else f"{v:g}"


def row(P):
    return "(" + ", ".join(f"({nice(a)}, {nice(b)})" for a, b in P) + ")"


def corners_of(o, at, whole):
    """An outline with few corners; ``whole`` = both halves alike."""
    from manifold3d import CrossSection
    o = np.asarray(o, float) - at
    if not whole:
        c = CrossSection([o]).simplify(.003).to_polygons()[0]
        return np.roll(c, -int(np.lexsort((c[:, 0], c[:, 1]))[0]), 0)
    half = CrossSection([o]) ^ CrossSection.square((9, 18)).translate((0, -9))
    c = half.simplify(.003).to_polygons()[0]
    r = c[c[:, 0] > 1e-4]
    r = r[np.argsort(r[:, 1], kind="stable")]
    return np.concatenate([r, (r * [-1, 1])[::-1]])


def of(body, name, outline, y0=0.0, edge=.02, zc=None):
    """One slot on the front of a body, seen from the front."""
    o = np.asarray(outline, float)
    zc = round(float((o[:, 1].min() + o[:, 1].max()) / 2), 3) if zc is None else zc
    x = round(float(body.front_at(y0, zc)), 3)
    a, (b0, b1) = np.abs(o[:, 0] - y0).max(), (o[:, 1].min() - zc, o[:, 1].max() - zc)
    share = np.array([0, .35, .6, .75, .85, .92, .97, 1.0]) if a > .5 else np.linspace(0, 1, 6)
    y = np.unique(np.concatenate([-a * share, a * share]))
    bow = body.front_at(y + y0, zc) - x
    z = np.linspace(b0 + edge, b1 - edge, 6)
    lean = body.front_at(y0, z + zc) - x
    print(f'    Slot("{name}", ({nice(x)}, {nice(y0)}, {nice(zc)}), {row(corners_of(o, (y0, zc), abs(y0) < 1e-6))},\n         bow={row(zip(y, bow))}, lean={row(zip(z, lean))}),')


def main():
    import bpy                                                                                                           # noqa: F401
    from fresing_render.core.vehicles.cabs import long_round as A, site as S
    box = lambda w, z0, z1: [(-w, z0), (w, z0), (w, z1), (-w, z1)]                                                          # noqa: E731
    B = A.body("high")
    P, Q = B.piece(1.13, 2.045, 1.118, A.HATCH, wide=.004, rt=.014, rl=.016, rows=(2.02,)), B.piece(.245, 1.094, .98, A.BUMPER, wide=.004, rt=.018, rl=.045, rows=(.35,))
    print("long_round")
    of(Q, "bumper", box(1.21, .245, 1.094), edge=.07), of(Q, "intake", A.MOUTH), of(Q, "headlamps", A.LAMP, 1.03), of(Q, "foglamps", A.FOG, .98)
    of(P, "hatch", box(1.222, 1.13, 2.045), edge=.04), of(P, "grille", A.SLOT), of(B, "visor", box(1.105, 2.975, 3.10))
    B = S.body("day")
    P, Q = B.piece(1.205, 1.868, 1.06, S.HATCH, wide=.004, rt=.014, rl=.012), B.piece(.37, 1.170, .88, S.BUMPER, wide=.010, rt=.012, rl=.045, rows=(.46,), corner=.05)
    print("site")
    of(Q, "bumper", box(1.23, .37, 1.17), edge=.07), of(Q, "intake", S.MOUTH), of(Q, "headlamps", S.LAMP, .97), of(Q, "foglamps", [(.8, .575), (1.04, .575), (1.04, .69), (.8, .69)], .92)
    of(P, "hatch", box(1.19, 1.205, 1.868), edge=.04), of(P, "grille", S.MASK), of(B, "visor", box(1.065, 2.66, 2.78))


if __name__ == "__main__":
    main()
