"""Task 0859c in the scene (Blender as a module): bolts put into the holes of a real part from its own round faces, each one a
screw of its own that turns out about its own middle, and in the group its name says."""

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, parts, workspaces, xviews  # noqa: E402
from fresing_render.core.parts import fasteners as F  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    workspaces.use_all(bpy.context.scene)
    yield
    fresing_render.unregister()


def meshes(root):
    bpy.context.view_layer.update()
    return [o for o in root.children_recursive if o.type == "MESH"]


def world(ob):
    v = np.array([tuple(p.co) for p in ob.data.vertices])
    m = np.array(ob.matrix_world)
    return v @ m[:3, :3].T + m[:3, 3]


def test_bolts_in_a_flange_that_leans():
    """What 0859b's button does: a hole of a part is clicked, its round faces give the others."""
    sc = bpy.context.scene
    flange = parts.make(sc, "pipe", at=parts.frame_on(Vector((1, 2, 0.5)), Vector((0.3, -0.4, 0.8))))
    ob, i = None, None
    for o in meshes(flange):
        ax = np.array(o.data.get("fr_axes", []), float).reshape(-1, 7)
        for k in range(len(ax)):
            if len(F.same_holes(ax, k)) in (8, 12, 16) and ax[k, 6] < 0.02:
                ob, i = o, k
                break
        if ob:
            break
    assert ob, "the pipe has a flange with holes"
    m = np.array(ob.matrix_world)
    rows = np.array(ob.data["fr_axes"], float).reshape(-1, 7)
    got = F.same_holes(rows, i)
    p = rows[got, :3] @ m[:3, :3].T + m[:3, 3]
    n = m[:3, :3] @ rows[i, 3:6]
    v = (world(ob) - p[0]) @ n                                           # the face the heads stand on: here the far end of the flange
    face = p[0] + n * v.max()
    holes = [(*(1000 * q), 2000 * r) for q, r in zip(p, rows[got, 6])]
    t, frame = F.for_holes(1000 * face, n, holes, 30)
    root = parts.make(sc, "bolt_set", t.s, at=parts.to_m(frame))
    mine = [o for o in meshes(root) if o[build.PROP_NAME] == F.HEX_BOLT]
    assert len(mine) == len(got) == t.s["n"]
    for o in mine:
        mid = np.array(o.matrix_world @ Vector(o.data["fr_axes"][:3]))
        off = (mid - p) - ((mid - p) @ n)[:, None] * n
        assert np.linalg.norm(off, axis=1).min() < 2e-5
    for o in meshes(root):                                               # nothing but the bolts in or behind the clicked face
        h = (world(o) - face) @ n
        assert h.max() < 1e-6 - 0.03 + 1e-5 or h.min() > -1e-5 or o[build.PROP_NAME] == F.HEX_BOLT


@pytest.mark.parametrize("head", ["hex", "socket", "stud"])
def test_every_bolt_turns_out_about_its_own_middle(head):
    sc = bpy.context.scene
    root = parts.make(sc, "bolt_set", {"n": 6, "d": 16, "circle": 240, "head": head})
    want = {F.HEX_BOLT, F.SOCKET_SCREW, F.STUD}
    seen = 0
    for o in meshes(root):
        if o[build.PROP_NAME] not in want | {F.HEX_NUT}:
            continue
        spin = xviews.spin_for(o, (0, 0, 0.1))
        assert spin is not None, o[build.PROP_NAME]
        at = np.array(o.matrix_world @ Vector(np.array(spin[0]).tolist())) - np.array(root.matrix_world.translation)
        assert np.hypot(at[0], at[1]) == pytest.approx(0.12, abs=1e-4)
        seen += 1
    assert seen == 12
