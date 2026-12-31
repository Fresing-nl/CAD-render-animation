"""Does light come through the joints of a truck cab (task 1017a)? Rays through the joints between its panels, from up to 40 directions all round.

    ~/venv/bin/python tools/cab_light.py long_round high full [points]

``nothing`` = a ray that meets nothing at all on its way: a real gap. ``backs`` = one that only meets sheets from behind: here they are drawn, a game that
draws one side of a sheet shows daylight there. ``along`` = it runs in the groove itself or cuts
an edge of the cab, never deeper than 9 cm: that is no hole.
"""
from __future__ import annotations

import os
import sys
from collections import Counter
from dataclasses import dataclass, field

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
EDGE = .09                               # m: a ray that never comes deeper than this into the cab runs in the groove, or cuts the corner beside it
LAMPS = ("lens", "reflector", "white", "led")


@dataclass
class Light:
    points: int = 0
    rays: int = 0
    along: int = 0
    nothing: Counter = field(default_factory=Counter)
    backs: Counter = field(default_factory=Counter)
    where: dict = field(default_factory=dict)       # (which, panel) -> (point, direction) of the first one


def directions(n: int = 40):
    """Even over the ball, without those from right above."""
    import numpy as np
    k = np.arange(n) + .5
    up, round_ = np.arccos(1 - 2 * k / n), np.pi * (1 + 5 ** .5) * k
    D = np.stack([np.cos(round_) * np.sin(up), np.sin(round_) * np.sin(up), np.cos(up)], 1)
    return D[D[:, 2] < .75]


def light(kind: str, size: str = "", level: str = "full", points: int = 1500, **choices) -> Light:
    import numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from fresing_render.core.vehicles import cab_kit as K
    bodies, joints, init = [], [], K.Shell.__init__

    def noted(self, cab, body, *a, **k):
        bodies.append(body)
        init(self, cab, body, *a, **k)
    K.JOINTS, K.Shell.__init__ = joints, noted
    try:
        m = K.cab(kind, size, level, **choices)
    finally:
        K.JOINTS, K.Shell.__init__ = None, init
    V, n = np.concatenate([p.V for p in m.parts]).astype(float), np.cumsum([0] + [len(p.V) for p in m.parts])
    T, mats = np.concatenate([p.T + k for p, k in zip(m.parts, n)]), [p.mat for p in m.parts for _ in range(len(p.T))]
    tree = BVHTree.FromPolygons(V.tolist(), T.tolist(), all_triangles=True)
    out_of = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    P, N, O, A = [], [], [], []
    for name, q, nn, r in joints:                                        # the middle of the joint: 1.5 mm outside the rolled edge, 4 mm deep
        o = np.cross(np.roll(q, -1, 0) - np.roll(q, 1, 0), nn)
        o /= np.maximum(np.linalg.norm(o, axis=1, keepdims=True), 1e-9)
        P.append(q + o * (r + .0015) - nn * .004), O.append(o), N.append(nn), A.extend([name] * len(q))
    P, N, O = (np.concatenate(q) for q in (P, N, O))
    got, D = Light(), directions()
    for i in np.random.default_rng(1).permutation(len(P))[:points]:
        if tree.ray_cast(Vector(P[i]), Vector(O[i]), .016)[0] is None:   # no other panel beside it: an edge, no joint
            continue
        got.points += 1
        for d in D[D @ N[i] < -.15]:
            got.rays += 1
            at, way, back = Vector(P[i] - d * 6), Vector(d), 0
            while True:
                loc, _n, f, _far = tree.ray_cast(at, way)
                if loc is None or out_of[f] @ d < 0 or mats[f] in K.GLASS or mats[f].startswith(LAMPS):
                    break
                back, at = back + 1, loc + way * 1e-4
            if loc is not None:
                continue
            line = P[i] + d * np.linspace(-.6, 2.5, 125)[:, None]
            if min(b.field(line).min() for b in bodies) > -EDGE:
                got.along += 1
                continue
            which = "backs" if back else "nothing"
            getattr(got, which)[A[i]] += 1
            got.where.setdefault((which, A[i]), (P[i].round(3).tolist(), d.round(2).tolist()))
    return got


if __name__ == "__main__":
    import bpy                                                           # noqa: F401 (mathutils)
    g = light(*sys.argv[1:4], *(int(a) for a in sys.argv[4:5]))
    print(*sys.argv[1:4], f"points {g.points} rays {g.rays} along {g.along} | nothing {sum(g.nothing.values())} {dict(g.nothing)} | only backs {sum(g.backs.values())} {dict(g.backs)}")
    for k, v in g.where.items():
        print("   ", k, v)
