"""One fresh Linux process per measurement. Run with town or mountain, then off or on."""
import json
from pathlib import Path
import resource
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT/'tools')]
import make_test_places as made
from fresing_render.core import mapdata, real_place, terrain, waterway_banks


def measure(scene, enabled):
    town = scene == 'town'
    m = made.big('town' if town else 'country', 1000)
    m.way([(-500, 60), (500, 60)], waterway='canal', width='14 m')
    t = terrain.Terrain.new(1000, 1000, 1.)
    x, y = t.grid(t.whole())
    ground = np.zeros_like(x) if town else .31*y+18*np.sin(x/73)
    data = mapdata.read(json.dumps(m.data()).encode())
    before = time.process_time()
    pl = real_place.make(data, made.LAT, made.LON, 1000, step=1., ground=ground)
    mid = time.process_time()
    pieces = []
    reaches = [s for s in pl.terrain.stamps if s.KIND == 'river']
    if enabled:
        for i, river in enumerate(reaches):
            tags = dict(waterway='stream' if river.width < 5 else 'canal', width=river.width, depth=river.depth)
            p = waterway_banks.build(river.id, river.points, tags, level=river.levels[0],
                                      fall=max(0., river.levels[0]-river.levels[-1]), country='NL',
                                      detail='normal', seed=i)
            pieces.extend(p.pieces)
    end = time.process_time()
    print(scene, 'on' if enabled else 'off', len(reaches), 'waters', len(pieces), 'meshes',
          round(end-before, 3), 'CPU seconds including', round(end-mid, 3), 'additional',
          round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, 1), 'MiB peak')


if __name__ == '__main__':
    measure(sys.argv[1], sys.argv[2] == 'on')
