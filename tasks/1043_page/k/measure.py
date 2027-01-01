"""Run from the root with the project venv. 0863a maps, twenty random streets and close edges."""
from collections import Counter
import math
import random
import sys

import numpy as np

sys.path[:0] = [".", "tests", "tools"]
import test_nasty_maps as bad
from fresing_render.core import building_shape as shape, place_details, place_fit, world_check


def street(m, seed):
    r = random.Random(seed)
    m.street([(-90, -20), (90, -20)], "residential")
    m.way([(-90, 51), (90, 51)], waterway="river", width=9)
    for x, use in zip((-50, 0, 50), ("church", "mosque", "townhall")):
        w, d, h = r.randint(13, 23), r.randint(20, 32), r.randint(9, 15)
        m.area(m.box(x, 8, w, d), building=use, height=h)
        m.area(m.box(x, 8, w, d), building__part="wing", height=h,
               roof__shape=r.choice(("gabled", "hipped", "flat")))
        m.area(m.box(x, 11 - d/2, 6, 6), building__part="tower", height=h+12, roof__height=7,
               roof__shape="cone" if use == "mosque" else "spire")


def check():
    options = place_details.Options(frozenset({"outlines", "worship"}))
    for name, (draw, ground) in bad.MAPS.items():
        ready = place_fit.work_out(lambda: bad.make(draw, ground), details=options)
        print(name, len(ready.details.houses), Counter(f.code for f in world_check.check(ready)), flush=True)
    found = Counter()
    for seed in range(20):
        ready = place_fit.work_out(lambda: bad.make(lambda m: street(m, seed), size=180), details=options)
        found.update(f.code for f in world_check.check(ready, seed=seed))
        assert len(ready.details.houses) == 3
        # The world check sees workshop footprints. Check the actual projecting trim too.
        for pack, level, _ in ready.details.houses.values():
            assert np.isfinite(pack.V).all() and np.isfinite(pack.UV).all()
            assert pack.V[:, 1].min() > -15 and pack.V[:, 1].max() < 45
            assert np.ptp(pack.V[:, 0]) < 30
            assert -.31 <= pack.V[:, 2].min() <= .001  # 1018 foundations run 30 cm below grade.
    print("Random", found)


def edges():
    from render import towns
    for name, rows in towns():
        for i, ring in enumerate(rows[0]["rings"]):
            segments = shape.edges(ring)
            u = [shape.direction(e) for e in segments]
            smallest = min(math.degrees(math.acos(np.clip(-np.dot(v, u[j-1]), -1, 1))) for j, v in enumerate(u))
            print(name, i, round(max(map(shape.length, segments)), 2), round(smallest, 1))


if __name__ == "__main__":
    check()
    edges()
