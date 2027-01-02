"""1054i. Same neighbours in input order without visiting every pair."""
import random
from collections import Counter

from fresing_render.core.place_neighbours import Boxes
from fresing_render.pccheck import town_check


def test_town_counts_and_bounded_search():
    assert Counter(k for k, _, _ in town_check.blocks()) == dict(building=4400, road=280, water=36)
    rand = random.Random(1054)
    boxes = []
    for _ in range(1000):
        x, y = rand.randrange(-1000, 1000), rand.randrange(-1000, 1000)
        boxes.append((x, y, x + 12, y + 8))
    boxes += [(-100000, -100000, 100000, 100000), (0, 0, 32, 32), (32, 32, 48, 48)]
    index = Boxes(boxes)
    count = 0
    for x, y, u, v in boxes:
        def touches(i):
            a, b, c, d = boxes[i]
            return x <= c and u >= a and y <= d and v >= b
        near = index.near((x, y, u, v))
        count += len(near)
        assert list(filter(touches, near)) == list(filter(touches, range(len(boxes))))
    assert count < len(boxes) * 10


def test_estimate_uses_current_square_options_and_successful_make(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from fresing_render.blender import place_estimate as e

    path = tmp_path / "cost.json"
    monkeypatch.setattr(e, "_path", lambda: path)
    monkeypatch.setattr(e, "_free", lambda _: 8 * 1024**3)
    mk = SimpleNamespace(place_street="MANY", place_gardens=True, place_far=True, place_land=True)
    sq = SimpleNamespace(km2=4.)
    pic = SimpleNamespace(square=sq, counts=dict(building=4400, road=280, water=36))
    full = e.cost(mk, sq, pic)
    assert e.hint(mk, sq, pic)[1] and "Without street things" in e.hint(mk, sq, pic)[0]
    assert not e.hint(mk, SimpleNamespace(km2=1.), pic)[1]
    light = e.cost(mk, sq, pic, lighter=True)
    assert all(x < y for x, y in zip(light, full))
    e.learn(full, 120, 5120)
    words, alert = e.hint(mk, sq, pic)
    assert not alert and "2 min and 5.0 GB" in words and "last Make" in words
    mk.place_street, mk.place_gardens = "OFF", False
    assert e.cost(mk, sq, pic) == light and "Without" not in e.hint(mk, sq, pic)[0]
    mk.place_land = mk.place_far = False
    assert e.cost(mk, sq, pic)[0] < light[0]
    path.write_text("[1, NaN]")
    e._last.cache_clear()
    assert e._last(path) is None


def test_tile_workers_keep_array_order_and_close_on_cancel(monkeypatch):
    import os
    import threading
    import numpy as np
    from fresing_render.blender import maker_terrain as mt
    from fresing_render.core.terrain import Terrain

    t = Terrain.new(512., 512., 1.)
    monkeypatch.setattr(os, "process_cpu_count", lambda: 4, raising=False)
    assert len(t.tile_ids()) >= 64
    read = mt._arrays
    workers = set()

    def prepare(*args):
        workers.add(threading.current_thread())
        return read(*args)

    monkeypatch.setattr(mt, "_arrays", prepare)
    batch = mt.tile_batch(t)
    for expected in t.tile_ids()[:4]:
        tid, arrays = next(batch)
        assert tid == expected
        for key, value in read(t, *tid).items():
            assert np.array_equal(arrays[key], value), key
    batch.close()
    assert workers and all(not w.is_alive() for w in workers)


def test_road_key_matches_full_search_after_an_edit():
    from fresing_render.blender import maker_roads
    from fresing_render.core.terrain import Terrain
    from fresing_render.core.workshop_site import BuildingStamp

    t = Terrain.new(512., 512., 1.)
    road = maker_roads.R.Road(points=((-80., 0.), (80., 0.)))
    t.stamps.append(road)
    for i in range(-20, 21):
        x = float(i * 10)
        t.stamps.append(BuildingStamp(id=str(i), polys=(((x, 0.), (x+5, 0.), (x, 4.)),)))
    old = maker_roads._key(t, road)
    with t.still():
        assert maker_roads._key(t, road) == old
    t.stamps[-1].polys = t.stamps[20].polys
    updated = maker_roads._key(t, road)
    assert updated != old
    with t.still():
        assert maker_roads._key(t, road) == updated
