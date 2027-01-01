"""Task 0838d, round 2: a vessel's waves are real height in the sea's mesh – the core's, at every speed of the slider without a
build –, the modifier comes and goes with her wake, stands between the sea's own waves and a fast boat's hollow and leaves no
crack."""

from __future__ import annotations

SECS = 133      # until a run has recorded it (task 1022)

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix  # noqa: E402

import sail_scenes as S  # noqa: E402
from fresing_render.core import wake as W  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def app():
    import fresing_render
    fresing_render.register()
    yield
    fresing_render.unregister()


def scene(size=1.0, kn=10.0, level=4.0):
    sc = S.empty()
    root = S.model()
    root.matrix_basis = Matrix.Scale(size, 4) @ root.matrix_basis
    S.update()
    sc.fresing.weather.bow = "POS_X"
    S.sea(sc, level=level * size)
    sc.fresing.vessel_work.mode = "AHEAD"
    sc.fresing.weather.vessel_speed = kn
    eye = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    eye.location = (-40.0 * size, 0.0, 40.0 * size)
    sc.collection.objects.link(eye)
    sc.camera = eye
    S.update()
    return sc


def sea():
    return next(o for o in bpy.data.objects if o.type == "MESH" and o.modifiers.get("Horizon"))


def points():
    ob = sea()
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    co = np.empty(3 * len(me.vertices), np.float32)
    me.vertices.foreach_get("co", co)
    share = None
    if "fr_ww" in me.attributes:
        share = np.empty(len(me.vertices), np.float32)
        me.attributes["fr_ww"].data.foreach_get("value", share)
        if "fr_wr" in me.attributes:                            # (a piece's rim goes straight: ``test_its_edge_leaves_no_crack``)
            rim = np.empty(len(me.vertices), np.float32)
            me.attributes["fr_wr"].data.foreach_get("value", rim)
            share[rim > 0.5] = 0.0
    ob.to_mesh_clear()
    return co.reshape(-1, 3), share


def as_a_render(sc):
    """The modifier as a render works it out (Blender as a module only has the 3D view's way)."""
    from fresing_render.blender import wake_waves
    ng = sea().modifiers[wake_waves.MOD].node_group
    (n,) = [n for n in ng.nodes if n.bl_idname == "GeometryNodeIsViewport"]
    for lk in list(n.outputs[0].links):
        to = lk.to_socket
        ng.links.remove(lk)
        to.default_value = False if to.type == "BOOLEAN" else 0.0
    S.update()


def flat(sc, on):
    """Only her waves: the sea's own and the hollow switched off."""
    from fresing_render.blender import wake_fast, wake_waves
    for m in sea().modifiers:
        m.show_viewport = m.name == "Horizon" or on and m.name == wake_waves.MOD
    assert wake_fast.MOD != wake_waves.MOD
    S.update()


@pytest.mark.parametrize("render", [False, True])
@pytest.mark.parametrize("size, kn, least", [(1.0, 8.0, 0.03), (1.0, 14.0, 0.15), (0.25, 30.0, 0.1)])
def test_the_mesh_has_the_cores_waves(size, kn, least, render):
    from fresing_render.blender import vessel_work, wake_waves
    sc = scene(size, 6.0)
    mod = sea().modifiers[wake_waves.MOD]
    ng = mod.node_group
    sc.fresing.weather.vessel_speed = kn                       # the slider: no build, no new nodes
    S.update()
    assert sea().modifiers[wake_waves.MOD].node_group == ng
    flat(sc, False)
    n = len(points()[0])
    flat(sc, True)
    if render:
        as_a_render(sc)
    co, share = points()
    assert len(co) > 2 * n if render else len(co) == n              # (the view cuts nothing: it plays as fast as before)
    lay = vessel_work.stored_layout(sc)
    hull = W.Hull(length=2 * lay["hl"], hb=lay["hb"])
    p = W.passages(W.ahead([0.0], [kn], 0.0, *lay["mid"]), hull)
    f = W.fields(p, co[:, 0].astype(float), co[:, 1].astype(float), 0.0, hull)
    want = f["kelvin"] + f["bow"]
    close = np.hypot(co[:, 0], co[:, 1]) < 400.0              # (farther out the sea curves down with the earth)
    whole = (share > 0.9999) & close if render else np.abs(co[:, 2] - want) < 0.003
    assert whole.sum() > (1000 if render else 300) and np.abs(want[whole]).max() > (least if render else 0.5 * least)
    assert np.abs(co[whole, 2] - want[whole]).max() < 0.003
    off = np.where(close & (share > 0.0) if render else close, np.abs(co[:, 2]) - np.abs(want), 0.0)
    i = int(np.argmax(off))
    assert off[i] <= 0.02, (co[i], want[i], share[i], off[i])
    flat(sc, False)
    co, _none = points()
    assert np.abs(co[np.hypot(co[:, 0], co[:, 1]) < 400.0, 2]).max() < 0.05


def test_it_comes_and_goes_with_her_wake_and_stands_in_its_place():
    from fresing_render.blender import wake_fast, wake_waves
    sc = scene(0.25, 30.0)
    names = [m.name for m in sea().modifiers]
    assert names.index(wake_waves.MOD) == names.index(wake_fast.MOD) - 1 == len(names) - 2
    n = len(bpy.data.node_groups)
    sc.fresing.vessel_work.mode = "STILL"
    S.update()
    assert sea().modifiers.get(wake_waves.MOD) is None
    ad = sea().animation_data
    assert ad is None or not [d for d in ad.drivers if wake_waves.MOD in d.data_path]
    sc.fresing.vessel_work.mode = "AHEAD"
    S.update()
    assert sea().modifiers.get(wake_waves.MOD) is not None and len(bpy.data.node_groups) <= n + 1


def test_its_edge_leaves_no_crack():
    """The faces that are cut finer lie beside others, cut less: every point on the rim of a piece lies on the rim of another one,
    also where the points of the two do not meet."""
    sc = scene(1.0, 12.0)
    flat(sc, True)
    as_a_render(sc)
    ob = sea()
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    rim = [[tuple(v.co) for v in e.verts] for e in bm.edges if e.is_boundary]
    bm.free()
    ob.to_mesh_clear()
    e = np.array([k for k in rim if max(math.hypot(*p[:2]) for p in k) < 2000.0])        # (the far edge of the sea is one too)
    a, d = e[:, 0], e[:, 1] - e[:, 0]
    long2 = np.maximum((d[:, :2] ** 2).sum(1), 1e-12)
    worst, seams = 0.0, 0
    for i, p in enumerate(e.reshape(-1, 3)):
        u = ((p[:2] - a[:, :2]) * d[:, :2]).sum(1) / long2
        on = (np.abs(p[:2] - a[:, :2] - u[:, None] * d[:, :2]).max(1) < 2e-3) & (u > -1e-4) & (u < 1.0 + 1e-4)
        on[i // 2] = False
        if on.any():
            gap = float(np.abs(a[on, 2] + u[on] * d[on, 2] - p[2]).max())
            worst, seams = max(worst, gap), seams + 1
    assert seams > 1000 and worst < 0.004, (seams, worst)


def test_a_sea_made_again_by_itself_has_them_and_a_creeping_ship_costs_no_points():
    from fresing_render.blender import surroundings, vessel_work, wake_waves
    sc = scene(1.0, 12.0)
    as_a_render(sc)
    n = len(points()[0])
    surroundings._rebuild_sea(sc, sc.fresing, sc.fresing.background, surroundings._root(sc))        # (another ocean type, the fine sea)
    assert sea().modifiers.get(wake_waves.MOD) is not None
    as_a_render(sc)
    assert len(points()[0]) == n
    sc.fresing.weather.vessel_speed = 0.4
    S.update()
    assert vessel_work.stored_layout(sc) and len(points()[0]) < n


def test_detailed_contact_stays_after_both_wakes_on_sync_undo_and_open(tmp_path):
    """1026d: a direct sync used to put the fast boat after an already up-to-date edge."""
    from fresing_render.blender import moving_water_harbour, surroundings, wake_fast, wake_waves, water_edge
    sc = scene(0.25, 25.0)
    sc.fresing.env_detail = "DETAILED"
    sc.fresing.water_edge = True
    moving_water_harbour.barge(sc, (0, 9, surroundings.waterline(sc)), 0.0)
    S.update()
    surroundings.ensure(sc, sc.fresing, replace=True)
    order = ["Horizon", "Waves", wake_waves.MOD, wake_fast.MOD, water_edge.MOD]

    def check():
        S.update()
        assert list(sea().modifiers.keys()) == order
        return points()[0]

    for kn in (6.0, 25.0, 35.0, 25.0):
        sc.fresing.weather.vessel_speed = kn
        S.update()
        bpy.ops.ed.undo_push(message=str(kn))
    expected = check()
    for module in (water_edge, wake_waves, wake_fast, water_edge):
        module.sync(sc)
        assert np.array_equal(check(), expected)
    for op in (bpy.ops.ed.undo, bpy.ops.ed.redo):
        assert op() == {"FINISHED"}
        check()
    assert np.array_equal(check(), expected)
    path = str(tmp_path / "fast.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    assert np.array_equal(check(), expected)
