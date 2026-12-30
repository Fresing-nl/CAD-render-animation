"""Task 0629f: grade and free height along every slip road on sloping ground, read back from what is DRAWN (rays on the ribbon and the
bridges), and how long one change takes. Run: ~/venv/bin/python tasks/0629/motorway/measure_shapes.py <slope %> <shapes …>"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import bpy                                                            # noqa: E402,F401  (mathutils comes with it)
import numpy as np                                                    # noqa: E402
from mathutils.bvhtree import BVHTree                                 # noqa: E402

from fresing_render.core import road_interchange as I                 # noqa: E402
from fresing_render.core import terrain as T                          # noqa: E402

slope = float(sys.argv[1]) / 100.0
for form in sys.argv[2:] or I.SHAPES:
    b = I.Interchange(form=form, speed=100).layout().box
    half = [float(int(max(abs(v) for v in (b[k], b[k + 2])) / 64 + 1.6) * 64) for k in (0, 1)]
    t = T.Terrain.new(2 * half[0], 2 * half[1], step=2.0)
    X, Y = np.meshgrid(t.rect[0] + t.step * np.arange(t.base.shape[1]), t.rect[1] + t.step * np.arange(t.base.shape[0]))
    t.base[:] = slope * (0.8 * X + 0.6 * Y)
    t.h[:] = t.base
    t0 = time.perf_counter()
    iid = I.add(t, form, (0.0, 0.0), speed=100, country="NL")
    put = time.perf_counter() - t0
    iid = getattr(iid, "id", iid)
    iv = next(s for s in t.stamps if s.id == iid)
    t0 = time.perf_counter()
    I.move(t, iid, at=(4.0, 2.0))
    change = time.perf_counter() - t0
    iv = next(s for s in t.stamps if s.id == iid)
    ribbon, bridges = iv.meshes()

    def tree(m):
        F = [tuple(f) for f in np.asarray(m["faces"]).tolist()] + [tuple(f) for f in np.asarray(m["tris"]).tolist()]
        return BVHTree.FromPolygons(np.asarray(m["co"]).tolist(), F)
    R, B = tree(ribbon), tree(bridges) if bridges and len(bridges["co"]) else None
    worst, least, off, km = 0.0, 99.0, 0.0, 0.0
    for s in iv.layout().slips:
        q = np.arange(s.span[0], s.span[1], 4.0)
        P = s.place(q, np.maximum(0.0, 2.4 - s.of("right", q)))
        want = iv.plane(P[:, 0], P[:, 1]) + s.of("h", q)
        z = np.full(len(q), np.nan)
        for i, (p, h) in enumerate(zip(P, want)):
            hit = R.ray_cast((p[0], p[1], h + 0.6), (0, 0, -1), 1.5)
            if hit[0] is not None:
                z[i] = hit[0].z
            if B is not None:
                up = B.ray_cast((p[0], p[1], h + 1.6), (0, 0, 1), 40.0)
                if up[0] is not None:
                    least = min(least, up[0].z - h)
        ok = ~np.isnan(z)
        off = max(off, float(np.abs(z - want)[ok].max()))
        g = np.abs(z[5:] - z[:-5]) / np.hypot(*(P[5:] - P[:-5]).T)
        worst = max(worst, float(np.nanmax(g)))
        km += (q[-1] - q[0]) / 1000.0
        if (~ok).any():
            print("   no road drawn at", s.name, q[~ok][:5])
    print(f"{form:12s} slip roads {km:5.2f} km | steepest {100 * worst:4.2f} % | least free height "
          f"{'  –  ' if least > 98 else f'{least:5.2f} m'} | drawn against worked out {1000 * off:3.0f} mm | put {put:4.2f} s, a change "
          f"{change:4.2f} s | {I.problems(t, iv)[1:]}", flush=True)
