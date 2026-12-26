"""Task 0920: the deep, narrow slot with everything round it – the invented slot digger of test_slot.step (tools/make_test_slot.py) from the
beach into the sea: its chain on a boom that tilts, the cable shoe behind it, three cables, the water, the tracks beside the slot."""

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import soil  # noqa: E402
from fresing_render.blender import slot_example as X  # noqa: E402
from fresing_render.blender import tour as _tour  # noqa: E402,F401  (before a file of its sets)
from fresing_render.blender.tour_sets import slot as tour  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


@pytest.fixture(scope="module")
def film(tmp_path_factory):
    """(scene, what ``set_up`` gives, the numbers of its last picture)"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    assert "FINISHED" in bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", X.MODEL), quality="draft")
    sc = bpy.context.scene
    got = X.set_up(sc, **X.SHORT)
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    yield sc, got, X.result(sc)
    from fresing_render.blender import moving_water
    moving_water.forget()
    soil._RUNS.clear()
    fresing_render.unregister()


def test_the_test_model_is_the_same_twice():
    with open(os.path.join(HERE, "data", X.MODEL), "rb") as a, open(os.path.join(HERE, "..", "fresing_render", "data", X.MODEL), "rb") as b:
        assert a.read() == b.read()


def test_the_chain_was_ticked_with_the_defaults_of_a_slot(film):
    _sc, got, _r = film
    row = got["row"]
    assert row.slot and row.slot_own and row.slot_heaps == "BOTH" and abs(row.slot_up - 10.0) < 1e-6


def test_the_slot_and_the_cables_in_it(film):
    sc, _got, r = film
    assert not tour.say(r), tour.say(r)
    assert abs(r["deep"] - r["chain"]) < 0.2                                             # as deep as the chain's lowest tooth
    level = r["at"] > 3.9
    assert np.percentile(np.abs(r["lies"][level]), 95) < 0.03                            # 3 cm (the brief)
    run = soil.run_of(sc)
    assert not run.said and not run.refused and not run.fault and not run.deep


def test_it_shuts_over_the_cables(film):
    """Behind the shoe it is open, further back they lie under metres of soil."""
    _sc, _got, r = film
    level = r["at"] > 3.9
    assert r["cover"][level].min() < 0.0                                                  # seen where it is still open
    deep = r["cover"][r["at"] > 1.0]
    assert (deep > 1.0).mean() > 0.3


def test_the_tracks_stand_on_the_ground_beside_it(film, monkeypatch):
    from fresing_render.blender import ops_track_ride, tracks
    sc, got, _r = film
    every = tracks.items
    monkeypatch.setattr(tracks, "items", lambda s: [i for i in every(s) if i.name != X.CHAIN])
    r = ops_track_ride.test_check(sc, got["rig"], [sc.frame_start + 100, sc.frame_end])
    assert r["sinks"] < 0.05 and r["hangs"] < 0.05, r


def test_the_sea_has_no_hole_over_the_slot(film):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    from fresing_render.blender import moving_water, surroundings, wading
    sc, _got, _r = film
    sc.frame_set(sc.frame_end)
    soil.sync_for_render(sc)
    moving_water.prepare(sc)
    sc.frame_set(sc.frame_end)
    sea = wading.sea_object(sc)
    tree = BVHTree.FromObject(sea, bpy.context.evaluated_depsgraph_get())
    nose = X.named(sc, "NOSE WHEEL")
    m = nose.matrix_world @ (sum((Vector(c) for c in nose.bound_box), Vector()) / 8.0)
    d = X.named(sc, "HIGH DECK").matrix_world.to_3x3().col[0]
    inv, level = sea.matrix_world.inverted(), surroundings.waterline(sc)
    run = soil.run_of(sc)
    n = 0
    for k in np.arange(0.0, 6.0, 0.5):
        at = m - d * k
        if float(run.look.t.height(at.x, at.y)) > level - 0.2:
            continue                                                                    # (the beach: dry there)
        hit = tree.ray_cast(inv @ Vector((at.x, at.y, level + 20.0)), inv.to_3x3() @ Vector((0, 0, -1)))[0]
        assert hit is not None, f"a hole in the sea {k} m behind the nose"
        assert abs((sea.matrix_world @ hit).z - level) < 1.0
        n += 1
    assert n >= 4


def test_a_jump_shows_what_playing_shows(film):
    sc, _got, _r = film

    def ground(f):
        sc.frame_set(f)
        soil.sync_for_render(sc)
        sc.frame_set(f)
        return {q: np.stack(t[:2]).copy() for q, t in soil.run_of(sc).sim.f.tiles.items()}
    want = ground(sc.frame_end - 5)
    ground(50)
    got = ground(sc.frame_end - 5)
    assert want.keys() == got.keys() and all(np.array_equal(want[q], got[q]) for q in want)
