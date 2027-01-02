"""1020e. Measurements on the drawn ground, with no change to the driving surface."""

SECS = 74      # until a run has recorded it (task 1022)

import json
from types import SimpleNamespace

import numpy as np

from fresing_render.core import ground_wear as wear
from fresing_render.core import mapdata, real_place, roads, terrain
from fresing_render.core.area_pieces import Fence
from fresing_render.core.extra_pieces import Garden
from fresing_render.core.workshop_site import BuildingStamp


def test_pools_prefer_hollows_not_a_grade_or_a_peak():
    t = terrain.Terrain.new(100, 100, 1.0)
    x, y = t.grid(t.whole())
    for z in (x * 0.08, -0.01 * (x * x + y * y), 0.01 * (x * x + y * y)):
        t.h[:] = z
        p = wear.pools(t, t.whole())
        assert (p[x == 0][len(p) // 2] > 0.8) == (z[0, 0] > 0)
        assert np.isfinite(p).all()
        assert np.all(p[(abs(x) > 10) | (abs(y) > 10)] < 0.1)


def test_tread_follows_a_move_and_matches_at_tile_borders():
    t = terrain.Terrain.new(100, 100, 1.0)
    t.add_stamp(roads.new("farm", ((-35, 0), (35, 0))))
    before = terrain.store_text(t)
    a = wear.marks(t, (-1, 0))
    b = wear.marks(t, (0, 0))
    assert np.array_equal(a[:, -1], b[:, 0])
    assert b[1, 8, 2] > 0.5 and b[9, 8, 2] == 0
    assert b[1, 8, 1] > b[0, 8, 1]
    assert terrain.store_text(t) == before
    t.remove_stamp(t.stamps[0].id)
    assert not wear.marks(t, (0, 0))[..., 2].any()


def test_doors_gates_and_walls():
    t = terrain.Terrain.new(100, 100, 0.5)
    t.add_stamp(BuildingStamp(polys=(((1, 1), (8, 1), (8, 5), (1, 5)),)))
    t.add_stamp(Garden(door=(4, 5, 0, 1), outline=((3, 6), (8, 6), (8, 9), (3, 9))))
    t.add_stamp(Fence(points=((2, 12), (16, 12)), gates=((7, 1.8, "swing", 1.0),)))
    a = wear.marks(t, (0, 0))
    assert a[12, 8, 0] > 0.45 and a[24, 18, 0] > 0.6
    assert a[11, 12, 3] > a[14, 12, 3] and a[14, 12, 3] == 0
    assert a[24, 6, 0] == 0


def test_map_destinations_and_shortcut():
    from fresing_render.core import geo

    loc = geo.Local(44, -30)
    nodes = []
    for i, tags in enumerate(
        ({"amenity": "bench"}, {"highway": "bus_stop"}, {"playground": "swing"}, {"barrier": "gate"}, {}, {}, {})
    ):
        lat, lon = loc.ll(i * 8, 0 if i < 6 else 12)
        nodes.append({"type": "node", "id": i + 1, "lat": float(lat), "lon": float(lon), "tags": tags})
    data = nodes + [{"type": "way", "id": 12, "nodes": [5, 6, 7], "tags": {"highway": "footway"}}]
    pl = real_place.make(mapdata.read(json.dumps({"elements": data}).encode()), 44, -30, 120, step=1.0)
    wear.from_map(pl)
    a = wear.marks(pl.terrain, (0, 0))
    assert min(a[0, 0:32:8, 0]) > 0.3
    assert a[0, 4, 0] == 0
    restored = terrain.from_store(terrain.store_text(pl.terrain))
    assert np.array_equal(a, wear.marks(restored, (0, 0)))


def test_sweep_uses_wheels_not_body_and_does_not_span_a_gap():
    from fresing_render.core.drive_swept import Leg

    t = terrain.Terrain.new(100, 100, 0.5)
    x = np.arange(-12.0, 13.0)
    wheel = np.ones_like(x)
    wheel[abs(x - 6) < 3] = np.nan
    leg = Leg(False, 0.0, 1.0, 24.0, x + 12, np.column_stack((x, x * 0)), x * 0, wheel * 3, -wheel * 3, wheel, -wheel)
    traces = wear.swept_tiles(t, [SimpleNamespace(legs=[leg])])
    assert traces[0, 0][2, 0] > 0.8 and traces[0, -1][-3, 0] > 0.8
    assert traces[0, 0][6, 0] == 0 and traces[0, 0][2, 12] == 0
    assert np.array_equal(traces[0, 0][:, 0], traces[-1, 0][:, -1])
    assert not wear.swept_tiles(t, [])


def test_lip_and_grit_follow_kinds_and_care_not_slot_order():
    from fresing_render.core import ground_looks

    kinds = ["concrete", "gravel", "sand", "grass", "asphalt", "snow"]
    levels = np.eye(6, dtype=np.float32)
    places = np.zeros((6, 4), np.float32)
    kept = ground_looks.contacts(levels, kinds, places)
    aged = ground_looks.contacts(levels, kinds, places + 1.0)
    assert np.array_equal(kept, ground_looks.contacts(levels[::-1], kinds[::-1], places))
    assert np.all(aged[:5].max(axis=1) > kept[:5].max(axis=1))
    assert not kept[5].any()
    assert np.array_equal(aged[[3, 1, 2, 4]], np.eye(4))


def test_a_painted_corner_is_cut_and_a_straight_path_keeps_its_tread():
    from fresing_render.core import mapdata

    t = terrain.Terrain.new(100, 100, 1.0)
    q = np.array([(1.0, 0.0), (10.0, 0.0), (10.0, 10.0)])
    raw = SimpleNamespace(map=mapdata.MapData(), strips=[(q, 1.5, False)], own=None)
    pl = SimpleNamespace(terrain=t, raw=raw, lat=44.0, lon=-30.0)
    wear.from_map(pl)
    a = wear.marks(t, (0, 0))
    assert a[2, 8, 0] > 0.8 and a[3, 1, 0] == 0 and a[0, 1, 0] > 0.4
    raw.own = np.ones(t.shape, bool)
    t.channels.clear()
    wear.from_map(pl)
    assert wear.marks(t, (0, 0))[2, 8, 0] == 0


def test_diagonal_road_ribbon_hides_the_teeth_of_the_paint():
    from fresing_render.core import ground_looks as looks

    t = terrain.Terrain.new(100, 100, 1.0)
    r = roads.new("lane", ((-20.0, -10.0), (40.0, 20.0)))
    t.add_stamp(r)
    win = t.tile_window(0, 0)
    kinds = [s.kind for s in t.slots]
    levels = looks.levels(t.shares, win, kinds, t.step)
    before = levels.copy()
    wear.marks(t, (0, 0), levels, {0, 1, 3})
    s, o, _, near = r.locate(*t.grid(win), r.edge + 1.0)
    edge = near & (abs(o) >= r.edge - 0.3) & (abs(o) <= r.edge + 0.25) & (s < r.line().length - 2)
    assert np.max(before[r.slot][edge]) > 0.6
    assert np.max(levels[r.slot][edge]) < 0.02
    assert np.all(levels[r.shoulder_slot][edge] >= before[r.shoulder_slot][edge])
    assert np.array_equal(before[:, 5, 10], levels[:, 5, 10])
    assert np.all(levels.max(axis=0) >= 0.49)


def test_gate_on_closing_side_of_fence_clears_the_other_tile_too():
    t = terrain.Terrain.new(100, 100, 0.5)
    fence = Fence(points=((2, 1), (12, 1), (12, 11), (2, 11)), closed=True, gates=((35, 3.6, "swing", 1.0),))
    t.add_stamp(fence)
    assert wear.marks(t, (-1, 0))[12, -3, 2] > 0
    assert not wear.changed_entries(t)
    t.remove_stamp(fence.id)
    assert (-1, 0) in wear.changed_entries(t)
    assert not wear.marks(t, (-1, 0))[..., 2].any()


def test_bays_and_turning_wear_stay_on_the_lot_and_clear_of_an_island():
    from fresing_render.core import geo

    loc = geo.Local(44, -30)

    def square(r):
        xy = np.array([[-r, -r], [r, -r], [r, r], [-r, r]], float)
        return np.column_stack(loc.ll(*xy.T))

    t = terrain.Terrain.new(100, 100, 1.0)
    x, y = t.grid(t.whole())
    for kind in ("parking", "construction"):
        lot = mapdata.Thing("a", "land", kind, {}, rings=[square(22), square(3)])
        raw = SimpleNamespace(map=mapdata.MapData([lot]), strips=[], own=None)
        t.channels.clear()
        wear.from_map(SimpleNamespace(terrain=t, raw=raw, lat=44.0, lon=-30.0))
        field = t.channels[wear.TRACE]
        d = np.maximum(abs(x), abs(y))
        assert not field[(d < 3) | (d > 22)].any()
        assert field.max() > 0.5
        if kind == "construction":
            assert not field[d < 7].any()


def test_truck_swept_way_draws_then_clears_without_repainting_faces():
    import pytest

    bpy = pytest.importorskip("bpy")
    import fresing_render
    from fresing_render.blender import (
        combo_room,
        drive,
        maker_terrain,
        vehicle_combos,
        vehicles,
        workspaces,
    )

    bpy.ops.wm.read_factory_settings(use_empty=True)
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    try:
        sc = bpy.context.scene
        workspaces.switch(sc, "All functions")
        # A tractor and a trailer, as in the swept-way tool's own test.
        tractor = vehicles.add(sc, vehicles.SP.new("truck", body="tractor"), (0.0, 0.0, 0.0), 0.0, parts=True, lights=False)
        trailer = vehicles.add(sc, vehicles.SP.new("semi_curtain"), (-25.0, 0.0, 0.0), 0.0, parts=True, lights=False)
        vehicle_combos.couple(sc, tractor, trailer)
        item = drive.add(sc, tractor, [(0, 0), (20, 0), (34, 8), (40, 24), (40, 40)], 0.0)
        item.speed = 4.0
        drive.add_step(sc, item)
        combo_room.make(sc, item)
        maker_terrain.make(sc, made=terrain.Terrain.new(100, 100, 1.0))
        t = maker_terrain.current(sc)
        mesh = maker_terrain._tile_map(maker_terrain.collection(sc))[0, 0].data
        mesh.polygons[0].material_index = 2

        def read():
            maker_terrain.swept_ways(sc, t)
            a = np.empty(len(mesh.vertices) * 4, np.float32)
            mesh.attributes[wear.USE].data.foreach_get("color", a)
            return a[::4]

        assert read().max() > 0.5
        drive.remove(sc, item)
        assert not read().any()
        assert mesh.polygons[0].material_index == 2
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if mine:
            fresing_render.unregister()


def test_a_concrete_apron_loses_stray_asphalt_but_keeps_its_painted_parking():
    t = terrain.Terrain.new(100, 100, 1.0)
    t.paint[:] = 0.0
    t.paint[4] = 1.0
    x, _ = t.grid(t.whole())
    t.paint[4, x == 10] = 0.0
    t.paint[3, x == 10] = 1.0
    t.refresh_all()
    r = roads.new("lane", ((-20.0, 0.0), (40.0, 0.0)))
    t.add_stamp(r)
    win = t.tile_window(0, 0)
    _, y = t.grid(win)
    levels = t.shares[(slice(None), *win)].copy()
    levels[3, y == 4] = 0.86
    levels[4, y == 4] = 0.34
    wear.marks(t, (0, 0), levels, {1, 3, 4})
    assert levels[3, 4, 9] == 0 and levels[4, 4, 9] == 1
    assert levels[3, 4, 10] > 0.8


def test_town_wall_wear_matches_whole_tile(monkeypatch):
    from fresing_render.core import workshop_site

    t = terrain.Terrain.new(128, 128, 1.)
    poly = (((-1.6, 8), (9, -3), (3, 10), (0, 14)),)
    t.add_stamp(BuildingStamp(polys=poly))
    full = workshop_site.poly_dist
    counts = []

    def measured(x, y, polys):
        counts.append(x.size)
        return full(x, y, polys)

    monkeypatch.setattr(workshop_site, "poly_dist", measured)
    for tile in t.tile_ids():
        x, y = t.grid(t.tile_window(*tile))
        expected = np.clip(1.22 - full(x, y, poly), 0, 1).astype(np.float32)
        assert np.array_equal(wear.marks(t, tile)[..., 3], expected)
    assert counts and max(counts) < x.size // 4
