"""Task 0847f: a crane's hook is tied to its front bumper while it drives – the sling on the four all-terrain cranes, its joint, and when it
lets go (``core/hook_tie``, ``blender/hook_tie``)."""

SECS = 178      # until a run has recorded it (task 1022)

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, hook_tie as T, joints, lifting, lifting_wrap, logic, vehicle_presets as VP, workspaces  # noqa: E402
from fresing_render.core import hook_tie as HT  # noqa: E402

LIB = os.path.join(os.path.dirname(fresing_render.__file__), "data", "lifting")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def ready(name, at=(3.0, 2.0, 0.0), heading=0.4):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    c = lifting.place(bpy.context, os.path.join(LIB, name), location=at, heading=heading)
    VP.ready(scene, c)
    return scene, lifting.crane_named(scene, name)


def points(ob):
    """The sling's line as Blender has it now (world, m)."""
    ob.modifiers[0].show_viewport = False
    bpy.context.view_layer.update()
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    P = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get("co", P)
    M = np.array(ev.matrix_world, float)
    ev.to_mesh_clear()
    ob.modifiers[0].show_viewport = True
    return P.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


def meshes(crane, *names):
    out = []
    for ob in logic.subtree(crane.root):
        if ob.type == "MESH" and str(ob.get(build.PROP_NAME, "")).startswith(names):
            V, F = lifting_wrap.mesh_local(ob)
            M = np.array(logic.world(ob), float)
            out.append((np.asarray(V, float) @ M[:3, :3].T + M[:3, 3], np.asarray(F)))
    return out


def gap(P, V, F) -> float:
    """m from the points to a part's surface, negative inside it (counted along three rays: a far point's nearest normal may lie)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons(V.tolist(), F.tolist())

    def inside(p, way):
        n, q = 0, p
        while n < 60:
            hit = tree.ray_cast(q, way)[0]
            if hit is None:
                break
            n, q = n + 1, hit + way * 1e-6
        return n % 2 == 1
    out = []
    for p in map(Vector, P.tolist()):
        d = tree.find_nearest(p)[3]
        ways = Vector((0.31, 0.22, 0.925)).normalized(), Vector((-0.52, 0.77, 0.37)).normalized(), Vector((0.12, -0.71, -0.55)).normalized()
        out.append(-d if all(inside(p, w) for w in ways) else d)
    return min(out)


@pytest.mark.parametrize("name", ["AT-40", "AT-100", "AT-250", "AT-500"])
def test_the_sling_holds_the_hook_and_comes_off(name):
    scene, c = ready(name)
    ob, step = T.sling_of(scene, c), T.steps(scene, c)
    assert T.is_tied(scene, c) and c.pose == "Travel" and ob is not None
    r = next(
        n for n in ob.modifiers[0].node_group.nodes if n.bl_idname == "GeometryNodeCurvePrimitiveCircle").inputs["Radius"].default_value
    slings = 2 if name in ("AT-250", "AT-500") else 1
    n = len(ob.data.vertices) // slings
    hook, bumper = meshes(c, "HOOK BLOCK HOOK"), meshes(c, "FRONT BUMPER")[0][0]
    P = points(ob)
    up = P[:, 2]
    assert up.min() > 0.10 if name != "AT-500" else up.min() > 0.02
    for k in range(slings):
        Q = P[k * n:(k + 1) * n]
        assert min(gap(Q, V, F) for V, F in hook) == pytest.approx(r, abs=0.4 * r)                 # it lies on the hook's steel
        assert np.linalg.norm(bumper - Q[0], axis=1).min() < 0.10                                  # and starts at the towing eye
        if name != "AT-500":                                                                       # (that one's hook hangs low: a little loose)
            L = Q[HT.MAIN] - Q[0]
            off = np.linalg.norm(np.cross(Q[:HT.MAIN + 1] - Q[0], L / np.linalg.norm(L)), axis=1)
            assert off.max() < 0.002                                                               # taut
    long = np.linalg.norm(np.diff(P[:HT.MAIN + 1], axis=0), axis=1).sum()
    hoist = next(k for k in T.values(scene, c) if k != T.JOINT)
    lifting.set_values(scene, c, {hoist: step.slack, T.JOINT: step.loose})
    for v in np.linspace(step.loose, 0.0, 9):
        lifting.set_values(scene, c, {hoist: step.slack, T.JOINT: float(v)})
        P = points(ob)
        steel = min(gap(P, V, F) for V, F in meshes(c, "HOOK BLOCK HOOK"))
        assert steel > -0.6 * r and P[:, 2].min() > 0.5 * r, f"{v:.0f}: {steel * 1000:.0f} mm"      # never through the hook or the ground
        assert np.linalg.norm(np.diff(P[:HT.MAIN + 1], axis=0), axis=1).sum() == pytest.approx(long, rel=0.12)
    assert steel > 0.3 and not T.is_tied(scene, c)                                                  # off the hook, at the bumper
    assert np.linalg.norm((P - bumper.mean(axis=0))[:, :2], axis=1).max() < 0.5 * np.ptp(bumper, axis=0)[:2].max()


def test_it_lets_go_by_itself_and_is_made_once():
    scene, c = ready("AT-40")
    ob, n = T.sling_of(scene, c), len(scene.fresing.joints)
    assert joints.find(scene, "AT-40 · Hook tie").use_limits
    assert lifting.apply_pose(scene, c, "Working") and not T.is_tied(scene, c)                       # a pose of the crane
    VP.ready(scene, c)
    c = lifting.crane_named(scene, "AT-40")
    assert T.is_tied(scene, c) and T.sling_of(scene, c) == ob and len(scene.fresing.joints) == n
    lifting.set_values(scene, c, {"Luff": 40.0})                                                     # the lifting plan moves it
    assert not T.is_tied(scene, c)
    lifting.remove(scene, c)
    assert not [o.name for o in bpy.data.objects if o.get(T.TAG)] and not len(scene.fresing.joints)


def test_a_crane_without_a_bumper_drives_as_before():
    scene, c = ready("AT-40")
    lifting.remove(scene, c)
    c = lifting.place(bpy.context, os.path.join(LIB, "AT-40"), location=(0.0, 0.0, 0.0), heading=0.0)
    ob = next(o for o in logic.subtree(c.root) if o.get(build.PROP_NAME) == T.BUMPER)
    ob[build.PROP_NAME] = "SOMETHING ELSE"
    VP.ready(scene, c)
    c = lifting.crane_named(scene, "AT-40")
    assert not T.is_tied(scene, c) and T.values(scene, c) == {} and T.steps(scene, c) is None
    assert all(abs(v) < 1e-6 for v in lifting.values(scene, c).values())
