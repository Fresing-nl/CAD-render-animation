"""0862f – the line, the hook and a cold jump on a river."""

SECS = 35      # until a run has recorded it (task 1022)

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from test_moving_water_app import blender_app, move, ready, site, thing, tick


def surface(scene, frame):
    from fresing_render.blender import moving_water as M
    scene.frame_set(frame)
    me = M.objects(scene)["runoff"].data
    v = np.empty(3*len(me.vertices), np.float32)
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    return v[np.any(v != 0, axis=1)]


@pytest.mark.parametrize("curve", [False, True])
def test_cable_thinner_than_two_cells_draws_its_wake_only(site, curve):
    s, pile = site
    if curve:
        d = bpy.data.curves.new("Sling", type="CURVE")
        d.dimensions, d.bevel_depth = "3D", .008
        u = d.splines.new("POLY")
        u.points.add(1)
        u.points[0].co, u.points[1].co = (0, 0, -4, 1), (0, 0, 4, 1)
        o = bpy.data.objects.new("Sling", d)
        s.collection.objects.link(o)
        o.location = (-1, 22.1, 0)
    else:
        o = thing("Line", (-1, 22.1, 0), r=.033, h=8)
    move(o, (-.7, 22.1, .6))
    tick(o)
    rt = ready(s)
    v = surface(s, 12)
    assert len(v) > 24*4
    assert not rt.areas[0].patch.awake
    surface(s, 21)
    np.testing.assert_allclose(v, surface(s, 12), atol=1e-6)


def test_hoist_jumps_to_wet_then_back_to_dry(site):
    from fresing_render.blender import moving_water as M, wading_machine as WM
    s, pile = site
    o = thing("Hook", (-1., 22.1, 3.), r=.25, kind="cube")
    m = bpy.data.materials.new("Paint")
    m.use_nodes = True
    o.data.materials.append(m)
    move(o, (-1., 22.1, -2.), 1, 10)
    move(o, (-1., 22.1, 3.), 11, 23)
    tick(o)
    rt = ready(s)
    f = rt.runoff
    assert len(f.lift.crowns) and len(f.lift.ribbons)
    k = int(f.lift.ribbons[0, 0])+3
    v = surface(s, k)
    assert len(v) and o[WM.FILM] > .8
    # 1041a: one spray mesh. A splash and the water leaving the hook
    # occupy it together. Count only live points, never reserved slots.
    actual = M.objects(s)["spray"].data
    xyz = np.empty(3 * len(actual.vertices), np.float32)
    actual.vertices.foreach_get("co", xyz)
    points, speeds, sizes = xyz.reshape(3, -1, 3)
    emitted = f.drops(k - rt.first)
    assert len(emitted[2]) > 0
    sources = [a.pic["spray"] for a in rt.areas if a.pic is not None] + [emitted]
    live = sizes[:, 0] > 0
    for values, expected in zip((points, speeds, sizes[:, 0]), zip(*sources)):
        np.testing.assert_allclose(values[live], np.concatenate(expected), atol=1e-5)
    s.frame_set(1)
    assert o[WM.FILM] == 0
    np.testing.assert_allclose(v, surface(s, k), atol=1.e-5)
    M.remove(s, [o])
    ready(s)
    assert WM.FILM not in o


def test_sample_the_sea_plus_its_local_displacement():
    from types import SimpleNamespace
    from fresing_render.blender import moving_water_out as out
    from test_moving_water import flat
    p = flat(10, 10, .1, 1.)
    p.drawn = np.full((10, 10), 1.24)
    rt = SimpleNamespace(areas=[SimpleNamespace(patch=p, pic={"z": np.full((11, 11), .11)})])
    q = np.array([[[.3, .5, 0.], [.7, .8, 0.]]])
    np.testing.assert_allclose(out._surface(rt, q), 1.35)
