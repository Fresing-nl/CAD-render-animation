"""1035h incremental time and peak resident memory, Linux test venv.
Run separately for town and mountain. Hold the original place throughout.
"""
import json
import resource
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import make_test_places as places
from fresing_render.core import geo, mapdata, real_place, river_shape, terrain


def measure(scene):
    town = scene == "town"
    raw = json.dumps(places.big("town" if town else "country", 1000).data()).encode()
    coord = geo.Local(places.LAT, places.LON)
    t = terrain.Terrain.new(1000, 1000, 1.)

    def ground(x, y):
        return 10-.001*x if town else 100-.04*x + .75*np.sin(y/20)

    heights = ground(*t.grid(t.whole()))
    start = time.perf_counter()

    def cost():
        return time.perf_counter()-start, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024

    data = mapdata.read(raw)
    place = real_place.make(data, places.LAT, places.LON, 1000, ground=heights)
    before = cost()
    plan = []
    for th in data.of("river"):
        xy = np.column_stack(coord.xy(*th.points.T))
        plan.append(river_shape.build(th.id, xy, ground(*xy.T), tags=th.tags))
    after = cost()
    print(scene, place.terrain.shape, len(plan), "streams")
    for unit, a, b in zip(("s", "MiB"), before, after):
        print(f"{a:.3f} to {b:.3f} {unit}, {b/a:.3f} times")


if __name__ == "__main__":
    measure(sys.argv[1])
