"""1054i. Same neighbours in input order without visiting every pair."""

SECS = 5      # until a run has recorded it (task 1022)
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


def test_repeated_walls_keep_separate_editable_shapes(monkeypatch):
    import bpy
    from fresing_render.blender import maker_workshop as mw, maker_looks as ml, maker_terrain as mt

    kind = mw.W.KIND_IDS[0]
    mat = bpy.data.materials.new("test town wall")
    coll = bpy.data.collections.new("test town")
    monkeypatch.setattr(mw, "_kept_look", lambda *args: mat)
    monkeypatch.setattr(mw, "_look_of_part", lambda *args: None)
    monkeypatch.setattr(ml, "_face_materials", lambda *args: [None])
    repeats = {}
    try:
        with mt.SlotCopies() as copies:
            for i, width in enumerate((1., 1., 1.1)):
                x = 10. * i
                p = mw.W.Part(f"wall {i}", "walls")
                p.poly([(x, 0, 0), (x+width, 0, 0), (x+width, 0, 1), (x, 0, 1)],
                       [(0, 0), (1, 0), (1, 1), (0, 1)], kind)
                ml.put_shell(coll, copies, repeats, p.name, p, None, "used")
            assert len(repeats) == 2
            a, b, c = (ob.data for ob in coll.objects)
            assert len({a, b, c}) == 3 and b.vertices[0].co.x == 10.
            b.vertices[0].co.x = 50.
            assert a.vertices[0].co.x == 0. and c.vertices[0].co.x == 20.
    finally:
        meshes = [ob.data for ob in coll.objects]
        bpy.data.batch_remove([*coll.objects, *meshes, coll, mat])


def test_paint_stamp_matches_old_projects_across_chunk_boundaries():
    import numpy as np
    from fresing_render.core import place_fit as pf

    slots = (("road", "a'b"), ("grass", 'é "green"'))
    numbers = np.arange(10000, dtype=np.float32) / 100
    single = next(x for x in numbers if b"'" in x.tobytes() and b'"' not in x.tobytes())
    for data in ([], [0., 1., 0.], [single, 0., -0., 1.], numbers, numbers[::2]):
        raw = np.round(np.asarray(data, np.float32), 2).tobytes()
        assert pf._paint_crc(data, slots, block=3) == pf._crc((raw, slots))


def test_bar_counts_details_and_street_things_even_when_they_replace_shells():
    from types import SimpleNamespace
    from fresing_render.blender.make_place import _Clock, BEFORE_SWITCH

    details = SimpleNamespace(hidden_parts=lambda: {"one"}, meshes=[0] * 100, houses={}, bridges=[])
    rd = SimpleNamespace(details=details, parts={"roof one": None}, pieces={}, ribbons=[], things=[0] * 200)
    clock = _Clock(SimpleNamespace(tile_ids=lambda: [0]), rd)
    for key in ["tiles", "holes"] + ["details"] * 100 + ["things"] * 200:
        assert clock.now < clock.up(key) < BEFORE_SWITCH


def test_due_backup_waits_a_turn_after_make_without_resetting_the_clock(monkeypatch):
    from fresing_render.blender import backups as b

    now = [1000.]
    monkeypatch.setattr(b, "_S", dict(since=10., retry_at=0.))
    monkeypatch.setattr(b.time, "time", lambda: now[0])
    monkeypatch.setattr(b, "settings", lambda: (True, 5, None, None))
    monkeypatch.setattr(b, "enabled_here", lambda: True)
    monkeypatch.setattr(b, "changed", lambda: True)
    monkeypatch.setattr(b, "make", lambda: "copy")
    b.after_make()
    assert b.tick() == "" and b._S["since"] == 10.
    now[0] += b.TICK
    assert b.tick() == "copy"
    b._S["retry_at"] = 2000.
    b.after_make()
    assert b._S["retry_at"] == 2000.
