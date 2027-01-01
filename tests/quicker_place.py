"""Reproduce the 1007l timings and compare the entire result with main (1020l).

Linux test venv, one fresh process per place. Fingerprinting is outside the timing.
    for p in village port industrial river coast farmland hill dock 1000 2000
    do OPENBLAS_NUM_THREADS=1 python tests/quicker_place.py "$p" || break
    done

The JSON comes from running this file on main 6d1a8df86 with --prebuilt
(a finished map before fitting). Each group prints its digest before comparison.
The two numbers following the name are elapsed seconds and peak MiB.
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]
import make_test_places as maps  # noqa: E402
from fresing_render.core import (mapdata, place_fit, place_land, place_region, place_street, real_place,  # noqa: E402
                                 terrain, world_check, world_draw, world_edits, world_names)


def fingerprint(obj):
    h = hashlib.sha256()

    def add(v):
        if isinstance(v, np.ndarray):
            h.update(f'{v.dtype}{v.shape}'.encode())
            h.update(np.ascontiguousarray(v).view(np.uint8))
        elif isinstance(v, dict):
            h.update(b'{')
            for k in sorted(v, key=str):
                add(k)
                add(v[k])
            h.update(b'}')
        elif isinstance(v, (tuple, list)):
            h.update(b'[')
            for x in v:
                add(x)
            h.update(b']')
        elif isinstance(v, (set, frozenset)):
            add(sorted(v, key=str))
        elif hasattr(v, 'to_data'):
            add(v.to_data())
        elif hasattr(v, '__dict__'):
            add({k: x for k, x in vars(v).items() if not k.startswith('_')})
        elif hasattr(v, '__slots__'):
            add({k: getattr(v, k) for k in v.__slots__})
        else:
            h.update(repr(v).encode() + b'\0')

    add(obj)
    return h.hexdigest()


def check(name, ready, street, land, before, after):
    pl = ready.place
    t = pl.terrain
    groups = dict(ground=(t.base, t.paint, t.channels, t.h, t.shares, t.stamps), roads=ready.ribbons,
                  extras=ready.pieces, houses=ready.parts, plants=(ready.scatter.to_data(), ready.scatter.tiles),
                  water=ready.water['water'].bodies, plans=(street, land), checks=(before, after), rails=pl.rails)
    actual = {k: fingerprint(v) for k, v in groups.items()}
    for k, v in actual.items():
        print(name, k, v, flush=True)
    expected = json.loads((ROOT / "tests/data/place/1020l.json").read_text())[name]
    differences = sorted(k for k in expected.keys() | actual.keys() if expected.get(k) != actual.get(k))
    if differences:
        raise AssertionError(f"{name} differs from main in {differences}")


def inputs(name):
    kind = {'dock': 'port', 'hill': 'village'}.get(name, name)
    town = name.isdigit()
    side = int(name) if town else maps.SIZE[kind]
    m = maps.big('town', side) if town else maps.build(kind)
    if name == 'dock':
        for y in (157, 163):
            m.way([(x, y) for x in (-470, -240, 0, 470)], railway='rail', service='siding')
        m.way([(-240, 163), (-195, 163), (-165, 180), (-140, 200)], railway='rail', service='siding')
    t = terrain.Terrain.new(side, side, 1.)
    x, y = t.grid(t.whole())
    z = (60 + .10 * y + 14 * np.sin(x / 65) * np.cos(y / 80) if name == 'hill'
         else maps.ground('farmland' if town else kind, x, y))
    return side, json.dumps(m.data()).encode(), z


def run(name):
    import resource

    start = time.perf_counter()
    cpu = time.process_time()

    def tick(*what):
        print(name, round(time.perf_counter() - start, 3), resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024,
              *what, round(time.process_time() - cpu, 3), flush=True)

    side, raw, z = inputs(name)
    data = mapdata.read(raw)
    tick('input')

    def make():
        pl = real_place.make(data, maps.LAT, maps.LON, side, step=1., ground=z, grass=True, rails=True, country='NL')
        tick('made', len(pl.workshop.rooms), len(pl.crossings), pl.seconds)
        region = place_region.for_place(pl, 'NL')
        book = world_names.catalogue(pl, data)
        written = world_draw.write(world_edits.lay(book, world_edits.Layer()), pl)
        keep.extend((region, book, written))
        return pl

    keep = []  # the catalogue and layer stay live until the second inspection
    if '--prebuilt' in sys.argv:
        pl = make()
        ready = place_fit.work_out(lambda: pl, 'NL', say=tick)
    else:
        ready = place_fit.work_out(make, 'NL', say=tick)
        pl = ready.place
    tick(ready.seconds, len(ready.pieces))
    before = world_check.inspect(ready, seed=17)
    wet = ready.water['water']
    street = place_street.build(pl, source=raw, seed=7, hour=14, country='NL', waters=wet)['pieces']
    land = place_land.build(pl, source=data, country='NL', waters=wet)['pieces']
    solids = world_check.planned(street + land, pl.terrain)
    after = world_check.inspect(ready, pieces=solids, seed=17)
    tick('done', len(street), len(land), len(before.findings), len(after.findings))
    check(name, ready, street, land, before, after)


if __name__ == '__main__':
    run(sys.argv[1])
