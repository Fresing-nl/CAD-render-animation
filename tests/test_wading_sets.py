"""Task 0949b: track sets that tilt on pins go into the sea too – the machine of test_tracksets.step (four sets of two tracks, nothing
that digs) on the beach of blender/wading_example.py. The box on two tracks: test_wading_app.py."""

from __future__ import annotations

import os

import numpy as np
import pytest

pytest.importorskip("bpy")

HERE = os.path.dirname(os.path.abspath(__file__))


@pytest.fixture(scope="module")
def film():
    """A film of 5 s that begins in 0.5 m of water. (scene, what ``set_up`` gives)"""
    import addon_utils
    import bpy

    import fresing_render
    fresing_render.register()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    from fresing_render.blender import moving_water as MW
    from fresing_render.blender import wading_example as X
    assert "FINISHED" in bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", "test_tracksets.step"), quality="draft")
    scene = bpy.context.scene
    got = X.set_up(scene, seconds=5.0, before=-1.2, frame="DECK", share=False)
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    yield scene, got
    MW.forget()
    fresing_render.unregister()


def test_every_track_stays_on_the_ground_under_water(film):
    from fresing_render.blender import maker_terrain as MT
    from fresing_render.blender import ops_track_ride, surroundings
    scene, got = film
    r = ops_track_ride.test_check(scene, got["rig"], np.linspace(1, scene.frame_end, 4).astype(int))
    assert r["went"] > 5.0
    assert r["sinks"] < 0.06 and r["hangs"] < 0.06, r
    at = got["machine"].matrix_world.translation
    assert MT.current(scene).height(at.x, at.y) < surroundings.waterline(scene) - 0.5


def test_the_sea_goes_round_eight_tracks_each_one_body(film):
    from fresing_render.blender import moving_water as MW
    from fresing_render.blender import wading
    from fresing_render.blender import wading_machine as WM
    scene, _got = film
    MW.prepare(scene)
    scene.frame_set(scene.frame_end)
    rt = MW.runtime(scene)
    a = next(a for a in rt.areas if a.win.body == wading.SEA)
    assert 0.005 < np.abs(np.asarray(a.pic["z"], float)).max() < 1.0
    assert 0 < sum("TRACK LINK" in p.ob.name for p in rt.parts) <= 8
    links = [o for o in scene.objects if "TRACK LINK" in o.name]
    assert len(links) == 8 * 28 and all(abs(o[WM.SAND] - 0.5) < 1e-6 for o in links)


def test_every_link_is_asked_where_it_is_drawn(film):
    """Short tracks do not hang: all 224 links, all round, to the millimetre."""
    import bpy

    from fresing_render.blender import tracks
    from fresing_render.blender import wading_machine as WM
    scene, got = film
    links = [o for o in WM.parts_of(got["machine"]) if o.get(tracks.TAG)]
    where = WM._links(scene, links, scene.frame_start, int(scene.frame_end - scene.frame_start + 1))
    assert len(where) == len(links) == 224
    f = scene.frame_end - 7
    scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    for o in links:
        e, c = o.evaluated_get(dg), where[o][0]
        a, b = (np.array([v.co[:] for v in m.vertices]) for m in (o.data, e.data))
        W, M = np.array(e.matrix_world), np.array(c.matrix_world) @ where[o][1][f - scene.frame_start]
        assert np.abs((b @ W[:3, :3].T + W[:3, 3]) - (a @ M[:3, :3].T + M[:3, 3])).max() < 1e-3, o.name
