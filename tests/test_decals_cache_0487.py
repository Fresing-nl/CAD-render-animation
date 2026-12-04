"""Task 0487: a decal is cut to its part's shape as it is NOW, never to a shape read a moment before.

``decals._mesh_arrays`` keeps a part's triangles a few seconds (moving a decal with the mouse reads the same part
again and again). It was kept by the mesh's memory address and its counts: a model update frees the changed box's
mesh and makes the new one – often at the same address, with the same counts (every box is 24 points, 12
triangles) – and the decal was cut to the old box (test_update_reuse's "4 vs 2" on GitHub, a dozen tasks' runs).
The same happened when a mesh's points changed in place. Now it is kept by ``session_uid`` and the points + corners.
"""

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, decals  # noqa: E402

DECALS_A = os.path.join(os.path.dirname(__file__), "data", "test_decals_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def box():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=DECALS_A, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    return next(o for o in build.iter_parts(sc) if o.get(build.PROP_NAME) == "BOX")


def _points(me):
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def test_points_changed_in_place_are_read_again(box):
    """The same mesh (same address, same uid, same counts) with its points moved: the triangles are the new ones –
    failed before (the 5 s cache gave the old box)."""
    me = box.data
    before, _n = decals.face_triangles(me, 0)
    co = _points(me) * 1.2
    me.vertices.foreach_set("co", co.reshape(-1))
    me.update()
    after, _n = decals.face_triangles(me, 0)
    assert len(after) == len(before)
    assert np.allclose(after, before * 1.2, atol=1e-6), "face_triangles gave the shape before the change"


def test_a_decal_on_a_changed_box_is_cut_to_the_new_box(box):
    """A decal rebuilt right after its part's face changed in its own plane is the decal a fresh read gives."""
    from mathutils import Vector
    me = box.data
    tri, _n = decals.face_triangles(me, 0)
    a, b, c = (tri[0][i] for i in range(3))
    n = Vector(np.cross(b - a, c - a)).normalized()
    it = decals.add(box, 0, Vector((a + b + c) / 3.0), n, "TEXT", text="CACHE")
    it.width = 0.08
    old = _points(it.mesh).copy()
    co = _points(me)
    co[:, 1:] = co[:, 1:] * 0.6 + co[:, 1:].mean(0) * 0.4     # the box gets thinner in y and z: face 0 stays in its plane
    me.vertices.foreach_set("co", co.reshape(-1))
    me.update()
    decals.rebuild(it)
    got = _points(it.mesh).copy()
    decals._ARRAYS.clear()
    decals.rebuild(it)
    want = _points(it.mesh)
    assert got.shape == want.shape and np.allclose(got, want, atol=1e-6), "the decal was cut to the old face"
    assert got.shape != old.shape or not np.allclose(got, old, atol=1e-6)


def test_two_meshes_of_the_same_size_keep_their_own_triangles(box):
    """Two different boxes with the same counts, read one after the other, each give their own triangles."""
    me = box.data
    other = me.copy()
    other.vertices.foreach_set("co", (_points(me) + np.float32(0.5)).reshape(-1))
    other.update()
    t1, _n = decals.face_triangles(me, 0)
    t2, _n = decals.face_triangles(other, 0)
    t3, _n = decals.face_triangles(me, 0)
    assert np.allclose(t2, t1 + 0.5, atol=1e-6) and np.array_equal(t1, t3)
    bpy.data.meshes.remove(other)
