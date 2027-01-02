"""Reproduce the 0863a placement check and 1 km² cost with the test venv."""
import json
import resource
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(ROOT / "tools")]
import make_test_places as made
import test_nasty_maps as nasty
from test_ways_small import row, _samples
from fresing_render.core import mapdata, real_place, ways_small, world_check


def maps():
    # 0863a's ten fixtures have no walking strips. Supply a fitted walk and
    # cycle path on each. Keep the rivers, road mesh, houses and grade.
    for name in nasty.MAPS:
        pl = nasty.place(name)
        y = {"lakes": 65, "decks": -30, "far_and_wide": 95}.get(name, 155)
        rows = [row("1035c/"+hw, hw,
                    [(x, v, nasty.at(pl, x, v)) for x in range(120, 177, 4)], surface="asphalt")
                for v, hw in ((y, "footway"), (y+5, "cycleway"))]
        out = ways_small.build(rows, country="NL")
        samples = list(_samples(out["pieces"]))
        assert len(samples) == 28
        bad = [f for f in world_check.check(pl, pieces=samples)
               if f.severity == "wrong" and ("1035c/" in f.piece or "1035c/" in f.other)]
        print(name, len(samples), len(bad), bad[:1], flush=True)
        assert not bad
        if name == "decks":
            # Keep the first failed placement as a control, over the north road.
            wrong = row("control", line=[(120, 130, 0), (176, 130, 0)], surface="asphalt")
            stood = list(_samples(ways_small.build([wrong])["pieces"]))
            assert any(f.code == "street" and f.piece.startswith("control/")
                       for f in world_check.check(pl, pieces=stood))


def cost():
    town = made.big("town", 1000)
    pts = dict(zip(town.nodes.values(), town.nodes))
    rows = [dict(id=str(i), tags=tags, urban=True, line=[(*pts[k], 0.) for k in ids])
            for i, (ids, tags) in enumerate(town.ways) if "highway" in tags]
    for i, r in enumerate(rows):
        if i % 4 == 0:
            r["tags"]["cycleway:right"] = "track"
    data = mapdata.read(json.dumps(town.data()).encode())
    before = time.perf_counter()
    pl = real_place.make(data, made.LAT, made.LON, 1000)
    base = time.perf_counter()-before
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    before = time.perf_counter()
    out = ways_small.build(rows, country="NL")
    extra = time.perf_counter()-before
    after = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(pl.counts, len(rows), len(out["pieces"]), base, extra, peak, after, 1+extra/base, after/peak)
    assert out["pieces"] and not out["left_out"]


if __name__ == "__main__":
    cost() if "cost" in sys.argv else maps()
