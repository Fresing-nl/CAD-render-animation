"""Task 0842c: the test beach as the tour and the PC check make it – each ground wet its own way, no line where the terrain ends
and the coast goes on, the live ground wet as the sand round it, strokes on dry land and in the water."""
from __future__ import annotations

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.blender import (maker_coast, maker_terrain as MT, ops_maker_terrain as OT, shore, shore_example,  # noqa: E402
                                    shore_maps, shore_sand, soil_draw, surroundings)
from fresing_render.core import wet_sand as WS  # noqa: E402
from test_shore_scene import cache, new_sea  # noqa: E402,F401


@pytest.fixture(scope="module")
def scene(cache):  # noqa: F811
    import fresing_render
    sc = new_sea()
    shore_example.set_up(sc)
    root = surroundings.root_object()                     # as over a machine whose middle is not the world's
    root.location.x, root.location.y = root.location.x + 4.0, root.location.y + 1.5
    bpy.context.view_layer.update()
    assert shore_maps.sync(sc)
    yield sc
    fresing_render.unregister()


def test_the_test_beach_is_wet_in_three_ways(scene):
    said = shore_example.check(scene)
    assert "sand wet" in said and "gravel wet" in said and "rock wet" in said


def test_no_line_where_the_coast_goes_on(scene):
    t, info = MT.current(scene), shore.INFO[scene.name]
    me = maker_coast.beyond_object(scene).data
    co, v = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.vertices) * 4, np.float32)
    me.attributes["position"].data.foreach_get("vector", co)
    me.attributes[WS.ATTR].data.foreach_get("color", v)
    co, v = co.reshape(-1, 3), v.reshape(-1, 4)
    x0, y0, x1, _y1 = t.rect
    own, n = shore_example._carried(scene), 0
    for x in (x0, x1):
        on = (np.abs(co[:, 0] - x) < 1e-3) & (co[:, 1] > y0 - 1e-3)
        i = 0 if x == x0 else own.shape[1] - 1
        j = np.round((co[on, 1] - y0) / t.step).astype(int)
        assert np.allclose(v[on][:, 1:3], own[j, i][:, 1:3], atol=2e-3)
        near = own[j, i][:, 0] < 2.0
        assert near.any() and np.allclose(v[on][near, 0], own[j, i][near, 0], atol=0.02)
        n += int(on.sum())
    assert n > 200
    # it goes out towards the rim of the maps, and further on there is nothing of it
    assert v[:, 3].max() >= 1.0 and not v[co[:, 0] > x1 + 250.0].any()
    # the sea reads the ground beyond as it is: no deep water with a straight edge beside the beach
    gr = info["ground"]
    gx, gy = gr["x0"] + info["at"][0], gr["y0"] + info["at"][1]              # (the maps count from the sea's own place)
    assert gx < x0 - 30.0 and gx + (gr["a"].shape[1] - 1) * gr["step"] > x1 + 30.0
    c = maker_coast.current(scene)
    X = gx + np.arange(gr["a"].shape[1]) * gr["step"]
    j = gr["a"].shape[0] // 2
    out = X > x1 + 1.0
    want = c.height(X[out], np.full(out.sum(), gy + j * gr["step"])) - info["maps"].level
    assert np.allclose(gr["a"][j, out, 0], want, atol=1e-3)


def test_the_drawn_waves_run_on_the_ground_that_is_there(scene):
    """The sea lies under the machine's middle, not at the world's zero: its waves ran on a beach 4 m beside the real one, and
    the sand turned wet before the water came (0842c, the second AI's review)."""
    t, info, sea = MT.current(scene), shore.INFO[scene.name], shore.sea_of(scene)
    at = np.array(sea.matrix_world.translation)
    assert np.allclose(info["at"], at[:2], atol=1e-3) and np.hypot(*info["at"]) > 4.0
    was = scene.frame_current
    try:
        for frame in (38, 190):
            scene.frame_set(frame)
            me = sea.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()

            def read(name):
                a = np.empty(len(me.vertices) * 3, np.float32)
                me.attributes[name].data.foreach_get("vector", a)
                return a.reshape(-1, 3)
            z, a, f, rest = (read(n) for n in ("position", shore.ATTRS[0], shore.ATTRS[1], "fr_rest"))
            on = (a[:, 0] > 0.99) & (f[:, 2] > 0.95) & (np.abs(a[:, 2]) < 0.15)          # the water's edge on the beach
            assert on.sum() > 500
            under = (z[:, 2] + at[2] - a[:, 2])[on]                                      # what the water stands on
            off = np.abs(under - t.height(rest[on, 0] + at[0], rest[on, 1] + at[1]))
            assert off.mean() < 0.01 and np.percentile(off, 95) < 0.03, "the water stands on another ground"
            assert np.abs(under - t.height(rest[on, 0], rest[on, 1])).mean() > 0.05, "(here one can tell)"
    finally:
        scene.frame_set(was)
    sand = next(ng for ng in shore_sand._have() if ng[shore_sand.TREE] == "wet")
    assert [sand.nodes[k].outputs[0].default_value for k in shore_sand.AT] == pytest.approx(info["at"], abs=1e-3)


def test_the_live_ground_carries_the_wet_sand(scene):
    t = MT.current(scene)
    look = soil_draw.Look(scene, t, 0.05)
    x, y = maker_coast.current(scene).place("WATER_LINE")
    tile = (int(x // look.size), int((y - 2.0) // look.size))
    pic, k = look.picture(tile), look.k + 1
    assert pic.shape == (soil_draw.BLOCKS * k, k, 4)
    a = np.arange(k) * look.size / look.k
    X, Y = np.meshgrid(a + tile[0] * look.size, a + tile[1] * look.size)
    got = pic[6 * k:]
    assert got[..., 3].min() >= 1.0
    ox, oy = shore.INFO[scene.name]["at"]
    want = WS.values(shore.INFO[scene.name]["atlas"], X - ox, Y - oy, t.height(X, Y) - shore.INFO[scene.name]["maps"].level)
    assert np.abs(got[..., 0] - want[..., 0]).max() < 0.1 and np.abs(got[..., 1:3] - want[..., 1:3]).max() < 0.02


def test_a_stroke_on_dry_land_leaves_the_waves_alone_and_one_in_the_water_does_not(scene):
    c, was = maker_coast.current(scene), shore.INFO[scene.name]["maps"].key

    def stroke(where):
        x, y = c.place(where)
        assert OT.brush_stroke(scene, [(x, y), (x + 4.0, y)], "RAISE", 5.0, 0.5) > 0
        sig, t, sh, level, spec = shore_maps._signature(scene)
        job = shore_maps._job(scene, sig, t, sh, level, spec)
        job.run()
        assert not job.error
        return job
    assert not stroke("INLAND").working
    assert stroke("IN_WATER").working
    shore_maps.sync(scene)
    assert shore.INFO[scene.name]["maps"].key != was
    shore_example.check(scene)


def test_nothing_of_it_is_in_the_project(scene, tmp_path):
    path = str(tmp_path / "beach.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    with bpy.data.libraries.load(path, link=True) as (src, dst):
        dst.meshes = list(src.meshes)
    try:
        assert not [m.name for m in bpy.data.meshes if m.library is not None and m.attributes.get(shore_sand.ATTR) is not None]
    finally:
        for lib in list(bpy.data.libraries):
            bpy.data.libraries.remove(lib)
