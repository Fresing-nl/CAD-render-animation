"""Task 0629a: a 1 km road on a 1 km site – add, a point dragged, width changed, a dab beside it, a stroke-end refit.
Run: ~/venv/bin/python tasks/0629/measure_1km.py  (web machine, 4 cores; prints seconds)."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np                                                    # noqa: E402

from fresing_render.core import roads as R                            # noqa: E402
from fresing_render.core import terrain as T                          # noqa: E402


def clock(f, *a, **k):
    t0 = time.perf_counter()
    f(*a, **k)
    return time.perf_counter() - t0


t = T.Terrain.new(1050, 1050)
t.hills(amp=12.0, scale=120, seed=7, keep_flat=0)
t.take_dirty()
print(f"site: {t.points:,} points, {len(t.tile_ids())} tiles")
xs = np.linspace(-480, 480, 13)
pts = [(float(x), float(140 * np.sin(x / 160.0))) for x in xs]           # ~1.05 km, gentle bends, diagonal pieces
road = R.new("road", pts, id="r")
out = {"add": clock(R.add, t, road)}
print(f"road length {road.line().length:.0f} m, levels {len(road.levels)}, reach {road.reach} m, "
      f"tiles marked {len(t.take_dirty())}")
out["drag a point"] = clock(R.drag_point, t, "r", 9, (pts[9][0], pts[9][1] + 15))
print(f"  tiles marked by the drag {len(t.take_dirty())}")
out["width, no refit"] = clock(R.move, t, "r", refit=False, width=7.5)
t.take_dirty()
ln = road.line()
i = len(ln.s) // 2
p = ln.xy[i] + np.array([-ln.t[i, 1], ln.t[i, 0]]) * (road.outer + 4)
out["dab beside it"] = clock(t.dab, "raise", float(p[0]), float(p[1]), 3.0, 0.3)
out["stroke end refit"] = clock(R.fit_stale, t)
side = R.new("street", [(float(ln.xy[i, 0]) + 2, float(ln.xy[i, 1]) + 8), (float(ln.xy[i, 0]) + 20, 300)], id="s")
out["side road add"] = clock(R.add, t, side)
out["join"] = clock(R.join, t, "s", 0, "r")
out["main dragged with a side road"] = clock(R.drag_point, t, "r", 2, (pts[2][0], pts[2][1] - 10))
X, Y = np.meshgrid(np.linspace(-500, 500, 1000), np.linspace(-500, 500, 1000))
out["height_fine 1 M points"] = clock(t.height_fine, X, Y)
for k, v in out.items():
    print(f"{k:32s} {v:6.2f} s")
