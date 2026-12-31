"""1035k. Run with the test environment on Linux. No network or Blender."""
import json
import resource
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "tests")]

import make_test_places as places
from fresing_render.core import mapdata, real_parts as rp, real_place, world_check as wc
from real_parts_examples import sites


def rss():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def town():
    # Keep the existing blocks too. 1035z can omit them when it draws the new parts.
    raw = json.dumps(places.big("town", 1000).data()).encode()
    start = time.perf_counter()
    pl = real_place.make(mapdata.read(raw), places.LAT, places.LON, 1000, step=1.)
    baseline = time.perf_counter()-start
    peak = rss()
    print("Town s and MiB", baseline, peak, flush=True)
    buildings = []
    start = time.perf_counter()
    for site in wc.pieces_of(pl):
        if site.kind != "building" or site.holes:
            continue
        x, y = site.at[:2]
        ring = list(site.outline)
        left = [(x-16, y-16), (x, y-16), (x, y+16), (x-16, y+16)]
        outline = dict(id=site.name, rings=[ring], tags={"building": "house", "height": "6"})
        part = dict(id=site.name+"/a", rings=[left], tags={"height": "9", "roof:shape": "gabled"})
        b = rp.make(outline, [part])
        solids = [rp.solid(b, p).to_mesh64() for p in b.parts]
        buildings.append((b, solids))
        if len(buildings) == 200:
            break
    delta = time.perf_counter()-start
    print(len(buildings), "buildings added s", delta, "time ratio", 1+delta/baseline,
          "peak MiB", rss(), "memory ratio", rss()/peak, flush=True)


def examples():
    cases = list(sites())
    durations = []
    for i in range(200):
        name, rows = cases[i % len(cases)]
        start = time.perf_counter()
        b = rp.make(*rows)
        solids = [rp.solid(b, p).to_mesh64() for p in b.parts]
        durations.append(time.perf_counter()-start)
        assert not b.left_out and all(len(s.tri_verts) for s in solids)
        if i < len(cases):
            print(name, round(durations[-1]*1000, 2), "ms", len(b.parts), "parts")
    print("200 examples s", sum(durations), "slowest s", max(durations))


def nasty():
    import test_nasty_maps as maps
    for name in maps.MAPS:
        count = 0
        for site in wc.pieces_of(maps.place(name)):
            if site.kind != "building":
                continue
            x, y = site.at[:2]
            left = [(x-80, y-80), (x, y-80), (x, y+80), (x-80, y+80)]
            outline = dict(id=site.name, rings=[site.outline, *site.holes], tags={"height": "6"})
            b = rp.make(outline, [dict(id="a", rings=[left], tags={"height": "9", "roof:shape": "gabled"})])
            assert b.parts
            for p in b.parts:
                assert rp.solid(b, p).volume() > 0
            count += 1
        print(name, count, flush=True)


if __name__ == "__main__":
    for key in sys.argv[1:] or ("town", "examples", "nasty"):
        {"town": town, "examples": examples, "nasty": nasty}[key]()
