"""Task 0838d: the hollow and the rooster tail in Geometry Nodes against ``core/wake_fast.shape``, on a plain flat net (no
sea, no model)."""

from __future__ import annotations

SECS = 17      # until a run has recorded it (task 1022)

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix  # noqa: E402

from fresing_render.core import wake_fast as F  # noqa: E402
from test_wake_fast import CREW, RIB  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def evaluated(boat, kn, X, Y, sign=1.0, mid=(0.0, 0.0), rig=None):
    """A flat net of points X, Y with the app's modifier on it: (its points now, the attribute, the hollow)."""
    from fresing_render.blender import wake_fast as WF
    h = F.hollow(boat, kn)
    n = X.shape
    i = np.arange(n[0] * n[1]).reshape(n)
    me = bpy.data.meshes.new("net")
    me.from_pydata(np.stack([X, Y, 0.0 * X], axis=-1).reshape(-1, 3).tolist(), [],
                   np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], axis=-1).reshape(-1, 4).tolist())
    ob = bpy.data.objects.new("net", me)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new(WF.MOD, "NODES")
    mod.node_group = WF.group()
    ids = WF._ids(mod.node_group)
    for name, v in zip(WF.DRIVEN + WF.FIXED, (h.depth, h.long, h.tail, h.wet, h.beam, h.vee, *mid, sign, 0.0, boat.stern, boat.side)):
        WF._put(mod, ids[name], float(v))
    if rig is not None:
        WF._put(mod, ids["Vessel"], rig)
    ob.update_tag()
    bpy.context.view_layer.update()
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    p = np.empty(3 * len(ev.vertices), np.float32)
    ev.vertices.foreach_get("co", p)
    a = ev.attributes.get(WF.ATTR)
    c = np.zeros(4 * len(ev.vertices), np.float32)
    if a is not None:
        a.data.foreach_get("color", c)
    bpy.data.objects.remove(ob)
    return p.reshape(-1, 3), c.reshape(-1, 4), h


def net(boat, kn, sign=1.0, mid=(0.0, 0.0), n=(36, 24)):
    """A net that reaches past everything the boat does to the water."""
    before, back, side = F.reach(F.hollow(boat, kn))
    X, Y = np.meshgrid(np.linspace(-back - 4.0, before + 4.0, n[0]) + boat.stern, np.linspace(-side - 3.0, side + 3.0, n[1]),
                       indexing="ij")
    return evaluated(boat, kn, mid[0] + sign * X, mid[1] + sign * Y, sign, mid)


@pytest.mark.parametrize("boat,kn,sign,mid", [(RIB, 20.0, 1.0, (0.0, 0.0)), (RIB, 35.0, -1.0, (6.0, -3.0)),
                                               (CREW, 25.0, 1.0, (-2.0, 1.0))])
def test_the_nodes_make_the_shape_of_the_core(boat, kn, sign, mid):
    p, c, h = net(boat, kn, sign, mid)
    x, y = boat.stern - (p[:, 0] - mid[0]) * sign, (p[:, 1] - mid[1]) * sign - boat.side
    z, white, glass = F.shape(x, y, h)
    assert len(p) > 3 * 36 * 24                                       # cut finer near it
    assert np.abs(p[:, 2] - z).max() < 0.02
    near = np.abs(c).max(axis=1) > 0.0
    assert np.abs(c[near, 2] - white[near]).max() < 0.01 and np.abs(c[near, 3] - glass[near]).max() < 0.01
    assert white[~near].max() < 0.06                                 # nothing is cut off at the edge of the finer part
    e = 0.03 * boat.beam
    dx = (F.shape(x - sign * e, y, h)[0] - z) / e                     # along the sea's own x
    assert np.abs(c[near, 0] - dx[near]).max() < 0.03


def test_it_goes_where_the_vessel_goes():
    rig = bpy.data.objects.new("rig", None)
    bpy.context.scene.collection.objects.link(rig)
    rig.matrix_world = Matrix.Translation((30.0, 5.0, 0.4)) @ Matrix.Rotation(0.5, 4, "Z")
    bpy.context.view_layer.update()
    M = np.array(rig.matrix_world)
    at = M[:2, :2] @ np.array([RIB.stern, 0.0]) + M[:2, 3]
    side = np.linspace(-14.0, 14.0, 60)
    p, _c, h = evaluated(RIB, 25.0, *np.meshgrid(at[0] + side, at[1] + side, indexing="ij"), rig=rig)
    q = np.linalg.inv(M) @ np.column_stack([p[:, :2], np.zeros(len(p)), np.ones(len(p))]).T
    z = F.shape(RIB.stern - q[0], q[1], h)[0]
    assert np.abs(p[:, 2] - z).max() < 0.03 and p[:, 2].min() < -0.8 * h.depth
    bpy.data.objects.remove(rig)


def test_a_slow_boat_leaves_the_net_as_it_is():
    p, c, h = net(RIB, 5.0, n=(20, 20))
    assert h.depth == 0.0 and len(p) == 400 and np.abs(p[:, 2]).max() == 0.0 and np.abs(c).max() == 0.0


def test_the_spray_flies_beside_her_and_falls_back():
    from fresing_render.blender import wake_fast as WF
    much, aft, out = F.spray(RIB, 30.0)
    assert much == pytest.approx(1.0) and 5.0 < aft < 15.5 and 1.0 < out <= 5.0
    me = bpy.data.meshes.new("spray")
    ob = bpy.data.objects.new("spray", me)
    sc = bpy.context.scene
    sc.collection.objects.link(ob)
    mod = ob.modifiers.new(WF.MOD, "NODES")
    mod.node_group = WF.spray_group()
    ids = WF._ids(mod.node_group)
    vals = {"Much": much, "Aft": aft, "Out": out, "Wet": 2.5, "Beam": RIB.beam, "Vee": math.tan(math.radians(20.0)),
            "Middle X": 0.0, "Middle Y": 0.0, "Bow X": 1.0, "Bow Y": 0.0, "Transom": RIB.stern, "Side": 0.0}
    for k, v in vals.items():
        WF._put(mod, ids[k], float(v))

    def points(frame):
        sc.frame_set(frame)
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        p = np.empty(3 * len(ev.vertices), np.float32)
        ev.vertices.foreach_get("co", p)
        return p.reshape(-1, 3)
    a = points(10)
    assert 2000 < len(a) <= 6 * WF.SHEET["n"][0] * WF.SHEET["n"][1]
    assert np.abs(a[:, 1]).min() > 0.4 * RIB.beam and np.abs(a[:, 1]).max() < 0.5 * RIB.beam + 5.0      # beside her, near
    assert 0.1 < a[:, 2].max() < 1.5 and a[:, 2].min() > -0.31
    assert a[:, 0].max() <= RIB.stern + 2.6 and (a[:, 1] > 0).sum() == pytest.approx(len(a) / 2, rel=0.2)
    b = points(200)
    assert len(a) != len(b) or np.abs(a - b).max() > 0.01            # it moves
    assert np.array_equal(points(10), a)                            # and any frame looks the same every time
    WF._put(mod, ids["Much"], 0.0)
    ob.update_tag()
    assert len(points(11)) == 0
    bpy.data.objects.remove(ob)
