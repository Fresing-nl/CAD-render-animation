"""Task 0976a: the 288 m film of the plain box, built once: the slot stays open round the cable guide in every piece, also in the wide bend, and no
cable bends tighter than it may."""

import os

import numpy as np
import pytest

pytest.importorskip("bpy")
HERE = os.path.dirname(os.path.abspath(__file__))


@pytest.fixture(scope="module")
def wide():
    import addon_utils
    import bpy

    import fresing_render
    fresing_render.register()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    from fresing_render.blender import cable_run_example as X
    assert "FINISHED" in bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", X.MODEL), quality="draft")
    scene = bpy.context.scene
    yield scene, X.set_up(scene)
    from fresing_render.blender import soil
    soil._RUNS.clear()
    fresing_render.unregister()


def test_the_open_length_reaches_the_guide_before_anything_moved(wide):
    """The arm is as wide as it is long and hangs on a level-less slide: the machine's own way ahead says what is across."""
    from fresing_render.blender import cable_run as R
    from fresing_render.blender import soil
    scene, got = wide
    row = R.digging(scene, got["machine"])[0]
    lay = R.lay_of(scene, got["machine"])
    assert 3.4 < row.slot_hold < 4.0
    assert [tuple(np.round(np.abs(s.slot.across), 2)) for s in soil.shapes(scene) if s.slot is not None] == [(0.0, 1.0, 0.0)]
    was = row.slot_hold
    try:
        row.slot_hold = 0.0                                                       # (the cables came later than the slot)
        assert R.stays_open(scene, got["machine"]) == "" and row.slot_hold == pytest.approx(was)
        row.slot_hold = 1.0                                                       # his own number stays, and he is told
        said = R.stays_open(scene, got["machine"])
        assert row.slot_hold == 1.0 and lay.guide.name.split(".")[0] in said and "Stays open" in said
    finally:
        row.slot_hold = was


def test_no_point_of_the_guide_is_under_the_soil_and_no_cable_bends_too_tight(wide):
    from fresing_render.blender import animation, live_made, maker_terrain, soil
    from fresing_render.blender import cable_run as R
    scene, got = wide
    said = animation.bake(scene, got["animation"])["warnings"]
    assert not [w for w in said if "bends to R" in str(w) or "falls shut" in str(w)], said
    q, _rows = R.kept(scene)
    run, t = soil.run_of(scene), maker_terrain.current(scene)
    run.stale = run.check_path = True
    with live_made.updating():
        run.setup(scene)
        run.sync_path(scene)
    guide = R.lay_of(scene, got["machine"]).guide
    parts = soil._meshes(scene, guide)
    P = [np.c_[soil._arrays(o)[0], np.ones(len(o.data.vertices))] for o in parts]
    pieces = q["pieces"][1:7]                                                      # (the first is in the water, at the last it is out)
    want = {f for a, b in pieces for f in np.linspace(a + 1, b, 5).astype(int).tolist()}
    over = {}
    for f in range(1, max(want) + 1):
        run.work(run.picture_of(scene, f), None)
        if f in want:
            scene.frame_set(f)
            W = np.concatenate([p @ np.array(o.matrix_world).T[:, :3] for p, o in zip(P, parts)])
            over[f] = float((np.asarray(t.height(W[:, 0], W[:, 1])) + soil.dug(scene, W[:, 0], W[:, 1], f) - W[:, 2]).max())
    assert max(over.values()) < 0.01, over                                         # (it was 1.6 m)


def test_the_cables_lie_on_the_bottom_though_the_guide_ends_over_it(wide):
    """They lay as high as the guide's foot: 15 cm in the air all along the slot, and in the pit."""
    from fresing_render.blender import cable_run as R
    from fresing_render.blender import cable_run_example as X
    from fresing_render.blender import maker_terrain, paths_ground
    scene, _got = wide                                                             # (built by the test before)
    r = X.result(scene)
    assert r["air"] < 0.01 and r["sunk"] < 0.06 and r["ends"] == 2
    q, rows = R.kept(scene)
    t = maker_terrain.current(scene)
    scene.frame_set(q["pieces"][5][1])                                             # inland, 5 to 15 m behind the machine
    x, y = rows[q["pieces"][5][1] - q["f0"], :2]
    for it in X.cables_of(scene):
        p = np.asarray(paths_ground.shape_now(scene, it)[0], float)
        d = np.hypot(p[:, 0] - x, p[:, 1] - y)
        p = p[(d > 10.0) & (d < 20.0) & (p[:, 2] < np.asarray(t.height(p[:, 0], p[:, 1])) - 0.5)]      # (before it they lie on the grass)
        under = np.asarray(t.height(p[:, 0], p[:, 1])) - p[:, 2] + 0.5 * float(it.diameter)
        assert len(p) > 5 and np.abs(under - 2.2).max() < 0.06, under
