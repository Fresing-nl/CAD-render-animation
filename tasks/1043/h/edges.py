"""Measure the generated edges in metres and degrees. Run from the repository root."""
from collections import defaultdict
from pathlib import Path
import sys
from unittest.mock import patch

import bpy
import numpy as np

sys.path.insert(0, str(Path.cwd()))
from fresing_render.blender.maker_area_use import _strip
from fresing_render.core import area_gen as G, area_gen_uses as U, barrier_kinds as BK, extra_pieces as X
from fresing_render.core import fence_rules, place_forecourt as fc, terrain
from fresing_render.core.barrier_kinds import _hedge

peak = defaultdict(lambda: np.zeros(2))


def measure(key, points):
    segments = np.diff(points, axis=0)
    lengths = np.linalg.norm(segments, axis=1)
    assert np.all(lengths > 0)
    directions = segments / lengths[:, None]
    cos = (directions[1:] * directions[:-1]).sum(axis=1)
    angle = np.degrees(np.arccos(cos.clip(-1, 1))).max(initial=0)
    peak[key] = np.maximum(peak[key], [lengths.max(), angle])


def checks():
    # Capture the actual outer and inner lofts, before adding leaf clusters.
    surface = _hedge._surface

    class Measured(Exception):
        pass

    def trace(*args):
        p, n, v, thin = surface(*args)
        for side in (0, len(p[0])//2, -1):
            measure("hedge "+cut, p[:, side])
        if args[-1]:
            raise Measured
        return p, n, v, thin

    t = terrain.Terrain.new(25, 25, .5)
    with patch.object(_hedge, "_surface", trace):
        for cut in ("square", "round", "high", "wild"):
            for name in fence_rules.PLANTS:
                st = X.Barrier(points=((-4, 0), (4, 0)), style=name, height=1.38, details={"cut": cut})
                try:
                    X.shape(t, st, BK.CLOSE)
                except Measured:
                    pass
    for phase in np.linspace(0, 2*np.pi, 100):
        for length in (4, 5.8, 10, 11, 16, 36):
            measure("gravel", fc._shoulder(0., 1, 0., length, phase))
    print(dict(peak), flush=True)
    if "--front" in sys.argv:
        return
    total = 0
    for kind in G.KINDS:
        for use in G.uses_for(kind):
            routes = set()
            for n in range(5, 11):
                p = G.make(kind, "L", n, fixed={"use_"+kind: use}).data
                routes.add(p["access"])
                assert not G.faults(p), (kind, use, n, G.faults(p))
                assert all((kind, use) in U.BELONGS[t["good"]] for t in p["goods"])
                for way in p["ways"]:
                    measure(kind+" axle", way)
                for mark in p["marks"]:
                    if mark[0] != "strip" or mark[1] not in (
                            "gravel", "gravel_new", "rut", "tyre", "concrete_old", "concrete_new", "asphalt_new", "asphalt_old"):
                        continue
                    for edge in _strip(mark[2], mark[3])[:2]:
                        label = "rail foundation" if mark[1] == "concrete_new" and len(edge) == 2 else mark[1]
                        measure(kind+" "+label, edge)
                total += 1
            assert routes == set(U.ROUTES), (kind, use, routes)
            print(total, kind, use, flush=True)
    for name in sorted(peak):
        print(name, *np.round(peak[name], 4))


if __name__ == "__main__":
    checks()
