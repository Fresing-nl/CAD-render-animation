"""An all-terrain crane's hook tied to its front bumper while it drives (task 0847f, owner 28 Dec 2026): a sling from the towing eye to the
hook (two on a double hook), and the joint "<crane> · Hook tie" that takes it off.

``tie`` ties it (made the first time), ``let_go`` = off the hook, hanging at the bumper; ``values`` = the joints while tied, ``steps`` = what the
arrival needs to let it go in the film. The sling is one line mesh on the carrier with a shape per moment (``core/hook_tie.solve``), swept
round by nodes; the joint plays the shapes by a driver of plain arithmetic, so it runs in the view, a Build and the queue with scripts off.
Put in a pose of the crane or moved by the lifting plan, the crane lets go by itself (``lifting.apply_pose``, ``set_values``).
"""

from __future__ import annotations

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import crane_arrival as A
from ..core import hook_tie as HT
from . import joints, lifting, logic

JOINT = "Hook tie"
SLING = "FR hook sling "
TAG = "fr_hook_tie"                 # on the sling: the crane's name
SIZES = "fr_hook_tie_mm"            # on the sling: [the hoist while tied, the hoist while it is taken off]
FULL = 100.0                        # mm: the joint's value while tied; 0 = let go
LOOSE = FULL * HT.OFF / (HT.OFF + HT.LOWER)
BUMPER = "FRONT BUMPER"


def sling_of(scene, crane):
    """The sling's object, or None (this crane was never tied)."""
    if crane.root is None:
        return None
    j = joints.find(scene, lifting.prefix(crane) + JOINT)
    if j is None or j.motion is None:
        return None
    return next((ob for ob in j.frame.parent.children if ob.get(TAG)), None) if j.frame.parent is not None else None


def is_tied(scene, crane) -> bool:
    j = joints.find(scene, lifting.prefix(crane) + JOINT)
    return j is not None and j.motion is not None and joints.get_value(j) * 1000.0 > LOOSE - 1e-6


def let_go(scene, crane) -> None:
    j = joints.find(scene, lifting.prefix(crane) + JOINT)
    if j is not None and j.motion is not None and abs(joints.get_value(j)) > 1e-9:
        joints.set_value(j, 0.0)


def _hoist(crane) -> str:
    return (lifting.item_at(lifting.path_of(crane)).data["rig"].get("hook") or {}).get("joint", "Hoist")


def values(scene, crane) -> dict:
    """The crane's joints that differ from its travel pose while it is tied ({} = it cannot be tied)."""
    ob = sling_of(scene, crane)
    return {} if ob is None else {_hoist(crane): float(ob[SIZES][0]), JOINT: FULL}


def steps(scene, crane) -> A.Tie | None:
    ob = sling_of(scene, crane)
    return None if ob is None else A.Tie(JOINT, FULL, LOOSE, float(ob[SIZES][1]))


def tie(scene, crane) -> bool:
    """Tie the hook of a crane that stands in its travel pose. False: this one has no bumper or no hook to tie."""
    from . import lifting_hook_choice as HC
    if HC.in_use(crane):                                     # (a hook fixed to the boom's end, without a rope: task 0833e)
        return False
    name = crane.name
    if sling_of(scene, crane) is None and not _make(scene, crane):
        return False
    crane = lifting.crane_named(scene, name)                 # (the lists grew)
    pose = crane.pose
    lifting.set_values(scene, crane, values(scene, crane))
    crane.pose = pose
    return True


# ------------------------------------------------------------------------------------------------ make it

def field(parts: list, cells: int = 90000) -> HT.Field:
    """How far the places round the hook are from its steel. ``parts`` = [(points, triangles)] in the hook's frame, m."""
    from mathutils.bvhtree import BVHTree
    A = np.vstack([V for V, _T in parts])
    lo, hi = A.min(axis=0) - 0.04, A.max(axis=0) + 0.04
    cell = max(float(np.prod(hi - lo) / cells) ** (1.0 / 3.0), 0.005)
    n = np.ceil((hi - lo) / cell).astype(int) + 1
    x, y, z = (lo[k] + cell * np.arange(n[k]) for k in range(3))
    d = np.full(tuple(n), 1e9)
    up = Vector((0.0, 0.0, 1.0))
    for V, T in parts:
        tree = BVHTree.FromPolygons(V.tolist(), T.tolist())
        near, cast = tree.find_nearest, tree.ray_cast
        for i, a in enumerate(x.tolist()):
            for k, b in enumerate(y.tolist()):
                row = np.array([near((a, b, c))[3] for c in z.tolist()])
                at, cuts = Vector((a + 1.7e-5, b + 2.3e-5, z[0] - 0.01)), []
                while len(cuts) < 40:                        # what lies between an odd and an even cut is steel
                    hit = cast(at, up)[0]
                    if hit is None:
                        break
                    cuts.append(hit.z)
                    at = Vector((at.x, at.y, hit.z + 1e-5))
                row[np.searchsorted(cuts, z) % 2 == 1] *= -1.0
                d[i, k] = np.minimum(d[i, k], row)
    return HT.Field(lo, cell, d)


def _solved(scene, crane, bumper):
    """``core/hook_tie.Tie`` in the crane's model frame, or None."""
    from . import build, lifting_inhook, lifting_wrap
    R = np.array(crane.root.matrix_world, float)
    s = float(np.linalg.norm(R[:3, 0]))
    Ri = np.linalg.inv(R)
    F = lifting._hook_frame_world(scene, crane)
    if F is None:
        return None

    def of(ob):
        V, T = lifting_wrap.mesh_local(ob)
        M = Ri @ np.array(logic.world(ob), float)
        return np.asarray(V, float) @ M[:3, :3].T + M[:3, 3], np.asarray(T, np.int64)
    h = (Ri @ np.r_[F[:3, 3], 1.0])[:3]
    hook = lifting_inhook.hook_of(scene, crane, F)
    if not hook.measured or hook.off or abs(s - 1.0) > 1e-3 or abs(h[1]) > 0.05:
        return None
    parts = [ob for ob in logic.subtree(crane.root) if ob.type == "MESH" and str(ob.get(build.PROP_NAME, "")).upper().startswith("HOOK BLOCK HOOK")]
    if not parts:
        return None
    steel = [(V - h, T) for V, T in map(of, parts)]
    V, B = np.vstack([q[0] for q in steel]), of(bumper)[0]
    j = joints.find(scene, lifting.prefix(crane) + _hoist(crane))
    most = joints.limits(j)[1] if j is not None and j.use_limits else 1e9
    pin = (float(B[:, 0].max()) - HT.JAW[0], 0.0, float(B[:, 2].min()) + HT.JAW_UP)
    return HT.solve(pin, pin[0] - HT.JAW_OUT, float(h[2]), float(h[0]), hook, field(steel), HT.tip_of(hook, V), -float(V[:, 2].min()), most)


def _make(scene, crane) -> bool:
    from . import build
    bumper = next((ob for ob in logic.subtree(crane.root) if ob.type == "MESH" and ob.get(build.PROP_NAME) == BUMPER), None)
    if bumper is None or bumper.parent is None:
        return False
    try:
        got = _solved(scene, crane, bumper)
    except ValueError:                                       # its hook does not come down to the bumper: it drives as before
        return False
    if got is None:
        return False
    base, name, root = bumper.parent, crane.name, crane.root
    R = np.array(root.matrix_world, float)
    at = got.lines[0][-1][0]
    j = joints.create(scene, "SLIDE", [], Vector((R @ np.r_[at, 1.0])[:3].tolist()), Vector(R[:3, 2].tolist()),
                      name=lifting.prefix(crane) + JOINT, base=base, allow_empty=True)
    j.use_limits, j.min_dist, j.max_dist = True, 0.0, FULL / 1000.0
    motion = j.motion
    ob = _draw(scene, name, got, root, base, motion)
    ob[SIZES] = [got.tied * 1000.0, got.slack * 1000.0]
    joints._update(scene)
    return True


def _draw(scene, name: str, got, root, base, motion):
    from . import lifting_rig, lifting_rope
    n = got.lines[0].shape[1]
    shapes = np.concatenate(got.lines, axis=1)[::-1]         # 0 = let go … last = tied
    me = bpy.data.meshes.new(SLING + name)
    me.from_pydata(shapes[0].tolist(), [(a + k * n, b + k * n) for k in range(len(got.lines)) for a, b in got.pieces], [])
    ob = bpy.data.objects.new(SLING + name, me)
    (root.users_collection[0] if root.users_collection else scene.collection).objects.link(ob)
    ob[TAG] = name
    ob.hide_select = True
    for k, X in enumerate([shapes[0], *shapes]):             # (the first twice: the driver's result is never near 0)
        kb = ob.shape_key_add(name=f"{k}", from_mix=False)
        kb.interpolation = "KEY_LINEAR"
        kb.data.foreach_set("co", np.asarray(X, np.float32).ravel())
    key = me.shape_keys
    key.use_relative = False
    first, last = key.key_blocks[1].frame, key.key_blocks[-1].frame
    joints._scripted(key.driver_add("eval_time"), motion, joints.expression((last - first) / (FULL / 1000.0), first))
    m = ob.modifiers.new("FR sling", "NODES")
    m.node_group = lifting_rope._tube_tree(SLING + "tube " + name, got.r)
    mat = lifting_rig._mat("round", "yellow")
    if mat is not None:
        me.materials.append(None)
        ob.material_slots[0].link = "OBJECT"
        ob.material_slots[0].material = mat
    ob.parent = base
    ob.matrix_parent_inverse = Matrix((np.linalg.inv(np.array(base.matrix_world)) @ np.array(root.matrix_world)).tolist())
    return ob
