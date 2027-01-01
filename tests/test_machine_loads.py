"""Put on the forks (task 0891h): the user's own model on a machine's forks – against the carriage, the forks in its pockets, and it rides along."""
import math

import bpy
import numpy as np
import pytest
from mathutils import Matrix, Vector

import fresing_render
from fresing_render.blender import build, machine_loads as L, vehicles as B
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import machine_frame as F, modular as M
from fresing_render.core.vehicles.machine_tools import forks as FK
from test_machine_tools import boxes, euro

STARTS = F.starts()


@pytest.fixture(scope="module")
def shapes(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    B.FOLDER[0] = str(tmp_path_factory.mktemp("machines"))
    yield
    B.FOLDER[0] = None
    fresing_render.unregister()


@pytest.fixture
def scene(shapes):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def model(scene, P, T, at=(6, 3, 0), heading=.7):
    """A model of one part under its root, as an import makes it."""
    me = bpy.data.meshes.new("load")
    me.from_pydata(P.tolist(), [], T.tolist())
    root, ob = bpy.data.objects.new("MODEL", None), bpy.data.objects.new("load", me)
    for o in (root, ob):
        scene.collection.objects.link(o)
    root[build.PROP_KIND] = "assembly"
    ob.parent = root
    root.matrix_basis = Matrix.Translation(at) @ Matrix.Rotation(heading, 4, "Z")
    bpy.context.view_layer.update()
    return root


def seen(machine, root):
    """Its corners from the machine's own place."""
    bpy.context.view_layer.update()
    ob = root.children[0]
    M = np.array(machine.matrix_world.inverted() @ ob.matrix_world)
    P = np.array([v.co for v in ob.data.vertices])
    return P @ M[:3, :3].T + M[:3, 3]


def face(machine):
    lay, node, at, (long, w, t, _h), apart = L._forks(B.spec(machine))
    return np.array(lay.state.at(node, at)), long, w, t, apart


@pytest.mark.parametrize("tool", ["forks", "forks_move"])
@pytest.mark.parametrize("parts", [False, True])
def test_a_pallet_goes_on_the_forks_and_rides_along(scene, tool, parts):
    sp = V.change(STARTS["diesel_3_5t"][1], tool=tool, tool_load="none")
    m = B.add(scene, sp, (2, -4, 0), 1.1, parts=parts, lights=False)
    root = model(scene, *euro())
    words = L.put_on(scene, m, root)
    assert "pockets" in words
    P, (o, long, w, t, _a) = seen(m, root), face(m)
    lo, hi = P.min(0), P.max(0)
    assert abs(lo[0] - o[0] - .006) < 2e-3                            # against the carriage
    assert abs(lo[1] + hi[1] - 2 * o[1]) < 3e-3 and hi[1] - lo[1] > hi[0] - lo[0]     # in the middle, its long side across … or its pockets the other way
    assert abs(lo[2] + .12 - (o[2] + t)) < 6e-3                       # its deck on the blades
    assert L.on_forks(scene, m) == [root]
    m.matrix_world = Matrix.Translation((0, 9, 0)) @ m.matrix_world
    assert np.allclose(seen(m, root), P, atol=1e-3)
    here = root.matrix_world.copy()
    L.take_off(scene, root)
    bpy.context.view_layer.update()
    assert np.allclose(root.matrix_world, here, atol=1e-4) and not L.on_forks(scene, m)


def test_the_forks_go_up_with_it(scene):
    m = B.add(scene, V.change(STARTS["diesel_3_5t"][1], tool_load="none"), lights=False)
    root = model(scene, *boxes(((0, 0, 0), (2.4, 1.0, .6))))
    assert "on top of them" in L.put_on(scene, m, root)
    a = seen(m, root)
    B.change(scene, m, to_lift=2.0)
    assert L.again(scene, m) == 1
    b = seen(m, root)
    assert b[:, 2].min() - a[:, 2].min() > 1.5 and np.allclose((b - a)[:, 1], 0, atol=1e-3)
    B.change(scene, m, to_tilt=-5.0)
    L.again(scene, m)
    o, _l, _w, t, _a = face(m)
    lay, node, at, *_ = L._forks(B.spec(m))
    up = np.array(lay.state.at(node, np.add(at, (0, 0, 1)))) - o
    c = seen(m, root)
    assert abs(((c - o) @ up).min() - t) < 2e-3                       # it lies on the blades, leaning with them


@pytest.mark.parametrize("i", ["diesel_3_5t", "site_17m"])
def test_forks_drawn_in_one_piece_have_the_sizes_it_counts_with(i):
    """Task 0891d: a finished machine's own forks are one shape, not two blades – what goes on them still finds them.
    (The forklift's stand 4 cm further apart than the plain ones it counts with; a load sets them itself.)"""
    sp = V.change(STARTS[i][1], tool="forks", tool_load="none")
    lay, node, at, (long, w, t, h), apart = L._forks(sp)
    one = [pc for pc in lay.pieces() if pc.module.id in FK.FINISHED.values()]
    assert len(one) == 1
    P = np.concatenate([p.V for p in M.model_of(one[0], "near", False, F.BUDGET).parts])
    blade = P[P[:, 0] > .5 * long]
    assert abs(P[:, 0].max() - long) < .03 and abs(blade[:, 2].min()) < .012 and abs(blade[:, 2].max() - t) < .015          # (drawn a centimetre above its own zero; with a load on them two plain blades are drawn)
    assert abs(np.ptp(blade[:, 1]) - apart - w) < (.045 if i == "diesel_3_5t" else .012) and abs(P[:, 2].max() - h) < .25


def test_a_pallet_goes_on_a_telehandler_s_own_forks(scene):
    m = B.add(scene, V.change(STARTS["site_17m"][1], tool="forks", tool_load="none"), lights=False)
    root = model(scene, *euro())
    assert "pockets" in L.put_on(scene, m, root)
    P, (o, _l, _w, t, _a) = seen(m, root), face(m)
    assert abs(P[:, 0].min() - o[0] - .006) < 2e-3 and abs(P[:, 1].min() + P[:, 1].max() - 2 * o[1]) < 3e-3 and abs(P[:, 2].min() + .12 - (o[2] + t)) < 6e-3


def test_a_part_drawn_off_its_origin_and_on_its_side_stands_as_it_stood(scene):
    m = B.add(scene, V.change(STARTS["diesel_3_5t"][1], tool_load="none"), lights=False)
    P, T = boxes(((50, 20, 7), (50.5, 21.4, 7.9)))
    root = model(scene, P, T, (0, 30, 0), 0)
    root.matrix_basis = Matrix.Rotation(math.pi / 2, 4, "X")
    bpy.context.view_layer.update()
    L.put_on(scene, m, root)
    Q, (o, _l, _w, t, _a) = seen(m, root), face(m)
    s = Q.max(0) - Q.min(0)
    assert np.allclose(sorted(s), sorted((.5, .9, 1.4)), atol=2e-3) and abs(s[2] - 1.4) < 2e-3 and abs(Q[:, 2].min() - o[2] - t) < 2e-3


def test_what_cannot_be_is_said_and_changes_nothing(scene):
    root = model(scene, *boxes(((0, 0, 0), (1, 1, 1))))
    d = B.add(scene, STARTS["digger_22t"][1], (0, 20, 0), lights=False)
    before = B.spec(d)
    for a, b, words in ((d, root, "."), (root, d, "machine with forks"), (d, d, "own forks")):
        with pytest.raises(ValueError, match=words):
            L.put_on(scene, a, b)
    assert B.spec(d) == before and not root.constraints
    empty = bpy.data.objects.new("EMPTY", None)
    scene.collection.objects.link(empty)
    m = B.add(scene, STARTS["diesel_3_5t"][1], lights=False)
    with pytest.raises(ValueError, match="no shape"):
        L.put_on(scene, m, empty)
