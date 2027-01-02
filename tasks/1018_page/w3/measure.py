"""Run from either checkout with Python, one street index per process. See README."""
import json
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.getcwd())
from fresing_render.core import building_draw as D, building_gen as G, building_rows as R, building_styles as ST
from fresing_render.core.building_pieces import STEP, WHATS, shell

STYLES = ("nl_thirties", "gb_thirties", "it_old_town", "plain")
STREETS = list(zip(STYLES, ("row", "semi", "row", "row"))) + [("plain", "shop"), ("it_old_town", "shop")]
OWN = "wall gable plinth reveal step ledge lintel surround balcony rail band corner vent fence gate hinge path".split()


def street(index):
    if index == 6:
        houses = []
        for i in range(200):
            b = G.make("row row shop shop row shop flats row shop row".split()[i % 10], 1000+i, STYLES[i//10 % 4])
            if i % 10 in (3, 5):
                b.plot.update(front=4.5, fence="none")
            houses.append(b)
        return houses
    style, kind = STREETS[index]
    return R.street([(0, 0), (3000, 0)], 1018, {kind: 1}, {style: 1}, width=9, sides=(1,)).buildings[:200]


def size(pack):
    return sum(getattr(pack, k).nbytes for k in pack.KEYS if getattr(pack, k) is not None)


def resident(new):
    from fresing_render.core import building as B
    packs = {}
    levels = []
    for house in street(0):
        b = shell.new_front(house) if new else house
        d = min(math.dist((14, 3.5), q) for o in B.outline(b) for q in o)
        level = "close" if d < 8 else "full" if d < 16 else "light" if d < 70 else "block"
        drawn = D.draw(b, level)
        levels.append(level)
        for pack in [drawn.mesh, *(p.pack for p in drawn.puts)]:
            for k in pack.KEYS:
                a = getattr(pack, k)
                if a is not None:
                    packs[id(a)] = a
    print({k: levels.count(k) for k in sorted(set(levels))}, sum(a.nbytes for a in packs.values()) / 2**20)


def measure(b):
    # Measure extra wall relief only when the drawer actually added faces.
    from fresing_render.core.building_pieces import stone
    relief = set()
    if hasattr(stone, "_dress"):
        original = stone._dress

        def watch(sh, i, slot):
            n = len(sh.m.N)
            original(sh, i, slot)
            if slot == "main/0" and len(sh.m.N) > n:
                relief.add(sh.sections["wall"])

        stone._dress = watch
    start = time.process_time()
    try:
        d = D.draw(b, "close")
    finally:
        if hasattr(stone, "_dress"):
            stone._dress = original
    seconds = time.process_time() - start
    assert not d.said and d.level == D.CLOSE, (b.name, d.said)
    p = d.mesh
    counts = np.bincount(p.tag % STEP, weights=p.N - 2, minlength=STEP)
    own = sum(int(counts[WHATS.index(k)]) for k in OWN)
    names, words, steps = {}, {}, {}
    for tag in np.unique(p.tag):
        place, what = d.place(int(tag))
        if place == "plot" or place == "main/0" or place.startswith("main/0/"):
            names.setdefault(place, set()).add(what)
    peak = shared = 0
    for put in d.puts:
        peak = max(peak, put.pack.triangles())
        if put.key[0] in ("balcony", "door", "shop", "window", "gallery"):
            tags = put.pack.tag % STEP
            shared = max(shared, int((put.pack.N[np.isin(tags, [WHATS.index(k) for k in OWN])] - 2).sum()))
        place = d.slots[put.tag // STEP]
        if place.startswith("main/0/"):
            if put.key[0] in ("balcony", "window", "door", "shop"):
                words[place] = put.key[:9]
            if put.key[0] == "door":
                points = put.pack.V[np.repeat(put.pack.tag % STEP == WHATS.index("step"), put.pack.N)]
                if len(points):
                    steps[place] = [float(points[:, 1].min()), len(points)]
            names.setdefault(place, set()).update(WHATS[t] for t in np.unique(put.pack.tag % STEP))
    return dict(number=b.made["number"], seconds=seconds, own=own, total=p.triangles(), peak=peak, shared=shared,
                relief=sorted(relief), words=words, steps=steps,
                tags={k: sorted(set(v).intersection(OWN + ["timber"])) for k, v in names.items()},
                body=size(p), largest=max((size(q.pack) for q in d.puts), default=0))


if __name__ == "__main__":
    if sys.argv[1] == "resident":
        resident("--new" in sys.argv)
        sys.exit()
    for house in street(int(sys.argv[1])):
        if "--new" in sys.argv:
            house = shell.new_front(house)
        print(json.dumps(measure(house)), flush=True)
