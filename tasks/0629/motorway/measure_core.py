"""Task 0629e, findings: what today's road core costs at motorway size (one 29 m wide road, 2 km, as a stand-in for the
motorway's section). Run: ~/venv/bin/python tasks/0629/motorway/measure_core.py <step m>"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import numpy as np                                                    # noqa: E402

from fresing_render.core import roads as R                            # noqa: E402
from fresing_render.core import terrain as T                          # noqa: E402

step = float(sys.argv[1])
t = T.Terrain.new(2100, 700, step=step)
t.hills(amp=6.0, scale=200, seed=7, keep_flat=0)
t.take_dirty()
print(f"step {step} m: {t.points:,} points, {len(t.tile_ids())} tiles (budget {T.POINT_BUDGET:,})")


def clock(name, f, *a, **k):
    t0 = time.perf_counter()
    out = f(*a, **k)
    print(f"  {name:34s} {time.perf_counter() - t0:6.2f} s   tiles touched {len(t.take_dirty())}", flush=True)
    return out


xs = np.linspace(-1000, 1000, 9)
pts = [(float(x), float(60 * np.sin(x / 500.0))) for x in xs]
r = clock("motorway stand-in added", R.add, t, R.new("road", pts, id="m", width=29.0, lanes=4, max_grade=0.04))
clock("a point dragged", R.drag_point, t, "m", 4, (pts[4][0], pts[4][1] + 10))
m = clock("its ribbon", R.mesh, r, R.roads(t), t)
print("  ribbon faces", len(m["faces"]), " length", round(r.line().length))
for i, (x, y0, y1) in enumerate(((-600, 45, 300), (600, -45, -300))):      # four slip-road sized roads
    clock(f"slip road {i + 1} added", R.add, t, R.new("lane", [(x, y0 + (60 if y0 > 0 else -60)), (x + 200, y1 * .7), (x + 350, y1)],
                                                      id=f"s{i}", width=5.5))
print("  store", round(len(T.store_text(t)[0] if isinstance(T.store_text(t), tuple) else str(T.store_text(t))) / 1e6, 2), "MB")
