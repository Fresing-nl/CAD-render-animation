"""The reeved hoist rope (task 0232, ``lifting_rope.py``) for the web 3D page (task 0613c): read from Blender.

The rope "FR rope <crane>" is a line whose points **Hook** modifiers tie to the motion empties of the crane's
joints (the slew, the boom and its guides, the hook swing, the hoist); Geometry Nodes sweep a tube along it. ``read`` finds, for each hook, a
part of the page that rides on the same empty with nothing between that moves by itself – the sheaves are children of
exactly those empties, the drum's point rides on any part of the superstructure – and writes the points in that
part's coordinates (``core/web3d_rope.entry``). So the rope follows on the page whatever moves the crane there: lead
motions, a multi-crane lift, the animation, the Film. A rope one of whose hooks has no part on the page (its
superstructure hidden) is left out and counted.

Task 1023j: on a rope with moving contacts the hooks carry the wheel centres. Read the centres, lanes,
signed radii and head directions from the saved geometry nodes, and the winding from its own page node.

Task 0813: a leg of a multi-crane lift (``lifting_multi_gear``) turns between a hook and the load, which move against
each other: it goes on the page the same way, a line from what hangs in the hook to the lift point.
"""

from __future__ import annotations

import bpy
import numpy as np

from ..core import web3d_rope as core

MOVES = ("location", "rotation", "scale", "delta_")      # channels that move an object by itself


def ropes(scene, film: bool = False) -> list:
    """The reeved ropes shown in the view; ``film``: those the built animation shows later too (task 0735)."""
    from . import animation, lifting_rope, web3d
    film = film and animation.has_keys(scene)
    return [ob for ob in scene.objects
            if ob.get(lifting_rope.TAG) and ob.type == "MESH" and any(m.type == "HOOK" for m in ob.modifiers)
            and (web3d._visible(ob) or (film and web3d.appears(scene, ob)))]


def _by_itself(ob) -> bool:
    """Does something move ``ob`` on its parent: a constraint, a key or a driver on its place?"""
    if any(not c.mute for c in ob.constraints):
        return True
    ad = ob.animation_data
    if ad is None:
        return False
    if any(d.data_path.startswith(MOVES) for d in ad.drivers):
        return True
    if ad.action is None:
        return False
    try:
        from bpy_extras import anim_utils
        bag = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    except Exception:  # noqa: BLE001 - an action without a slot moves nothing
        return False
    return bag is not None and any(fc.data_path.startswith(MOVES) for fc in bag.fcurves)


def _riders(obs: list, targets: set) -> dict:
    """{target empty: [index into ``obs``]}: the parts carried by each of these empties and by nothing nearer."""
    carrier: dict = {}                                   # object -> the first target above it (None: it moves itself)

    def up(ob):
        chain = []
        x = ob
        found = None
        while x is not None:
            if x in targets:
                found = x
                break
            if x in carrier:
                found = carrier[x]
                break
            chain.append(x)
            hung = [c.target for c in x.constraints if not c.mute]
            if len(hung) == 1 and hung[0] in targets and x.constraints[0].type == "CHILD_OF":
                found = hung[0]                 # (a multi-crane lift's load on its hang empty)
                break
            if _by_itself(x) or _joint_empty(x):
                break
            x = x.parent
        for c in chain:
            carrier[c] = found
        return found

    out: dict = {}
    for k, ob in enumerate(obs):
        t = up(ob)
        if t is not None:
            out.setdefault(t, []).append(k)
    return out


def _joint_empty(ob) -> bool:
    from . import joints
    return ob.type == "EMPTY" and joints.VALUE in ob


def _hook_world(ob, hook) -> np.ndarray:
    """What a Hook modifier (falloff none, strength 1) does to a vertex: its place in the world."""
    return np.array(hook.object.matrix_world) @ np.array(hook.matrix_inverse)


def line(ob) -> tuple[np.ndarray, np.ndarray, list]:
    """(points in the world (n, 3) as the hooks put them now, each point's index into the hooks, the hooks)."""
    hooks = [m for m in ob.modifiers if m.type == "HOOK" and m.object is not None]
    index = {ob.vertex_groups[m.vertex_group].index: k for k, m in enumerate(hooks) if m.vertex_group in ob.vertex_groups}
    n = len(ob.data.vertices)
    co = np.empty(n * 3, np.float32)
    ob.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3).astype(np.float64)
    group = np.array([next((index[g.group] for g in v.groups if g.group in index), -1) for v in ob.data.vertices])
    if (group < 0).any():
        raise ValueError(f"{ob.name}: a point of the rope hangs on nothing")
    M = np.array([_hook_world(ob, m) for m in hooks])[group]
    return np.einsum("nij,nj->ni", M[:, :3, :3], co) + M[:, :3, 3], group, hooks


def _tube(ob) -> tuple[float, int]:
    """(radius m, sides) of the tube the app sweeps along the rope."""
    for m in ob.modifiers:
        if m.type == "NODES" and m.node_group is not None:
            for nd in m.node_group.nodes:
                if nd.bl_idname == "GeometryNodeCurvePrimitiveCircle":
                    s = float(np.cbrt(abs(np.linalg.det(np.array(ob.matrix_world)[:3, :3]))))
                    return float(nd.inputs["Radius"].default_value) * s, int(nd.inputs["Resolution"].default_value)
    return 0.01, 8


def _look(ob) -> tuple:
    """(linear colour, metallic, roughness) of the rope: its material's plain numbers – a pattern (the zinc's
    spangle) would be a fraction of a pixel on a rope 2 cm thick."""
    from . import web3d
    mat = next((s.material for s in ob.material_slots if s.material is not None), None)
    if mat is None:
        return (0.6, 0.6, 0.6), 0.8, 0.45
    c = web3d.Look(mat).const
    return (c.get("color", tuple(mat.diffuse_color)[:3]), c.get("metal", float(mat.metallic)),
            c.get("rough", float(mat.roughness)))


def _wheels(ob, entry, group, places, nodes):
    """Read the binding made by lifting_rope._tangents, even in a saved scene without the crane library.

    The three index switches for centres, radii and lanes are in rope order. Several wheels may
    share one hook. Convert their offsets from the joint to the same part as each hook's points.
    """
    mod = ob.modifiers.get("FR rope tangents")
    if not mod or not mod.show_viewport:
        return True
    tree = mod.node_group.nodes

    def source(socket):
        return socket.links[0].from_node

    switches = [n for n in tree if n.bl_idname == "GeometryNodeIndexSwitch"]
    centres = next(n for n in switches if n.data_type == "VECTOR" and
                   source(n.inputs[1]).bl_idname == "FunctionNodeTransformPoint")
    radii = next(n for n in switches if n.data_type == "FLOAT" and n.inputs[1].is_linked)
    lanes = next(n for n in switches if n.data_type == "FLOAT" and not n.inputs[1].is_linked)
    split = next(n for n in tree if n.bl_idname == "ShaderNodeSeparateXYZ")
    coil = source(split.inputs[0]).inputs["Object"].default_value
    if coil not in nodes:
        return False

    def local(node, g, w):
        target = source(node.inputs["Transform"]).inputs["Object"].default_value
        m = np.linalg.solve(places[g], np.array(target.matrix_world))
        return (m @ np.r_[node.inputs[0].default_value[:], w])[:3].round(8).tolist()

    ids = np.empty(len(group), np.int32)
    ob.data.attributes["fr_wheel"].data.foreach_get("value", ids)
    # Wheel zero is the drum. After the head, _tangents pads the falls with zeros.
    end = int(np.flatnonzero(ids)[-1]) + 1
    wheels = []
    first = 0
    for i, count in enumerate(np.bincount(ids[:end])):
        g = int(group[first])
        centre = local(source(centres.inputs[i + 1]), g, 1)
        radius = radii.inputs[i + 1].default_value if i else source(radii.inputs[1]).inputs[0].default_value
        wheels.append([g, int(count), centre, round(radius, 7), round(lanes.inputs[i + 1].default_value, 7)])
        first += count

    rotate = next(n for n in tree if n.bl_idname == "ShaderNodeVectorRotate")
    axis = source(rotate.inputs["Axis"])
    plumb = next(n for n in tree if n.bl_idname == "ShaderNodeVectorMath" and n.operation == "NORMALIZE"
                 and n != axis and source(n.inputs[0]).bl_idname == "FunctionNodeTransformDirection")
    entry["axis"], entry["plumb"] = [local(source(n.inputs[0]), wheels[-1][0], 0) for n in (axis, plumb)]
    entry["wheels"] = wheels
    entry["nodes"].append(nodes[coil])
    # Contacts are recomputed on the page. Keep indices aligned with the falls without storing stale points.
    entry["p"][:3 * end] = [0] * (3 * end)
    return True


def read(job) -> list:
    """``ST.ropes`` for the page of ``job`` (a ``web3d.Job`` whose parts are placed, at the pose the file holds)."""
    from . import lifting_multi_gear
    found = ropes(job.scene, film=job.animation)
    legs = lifting_multi_gear.web_legs(job.scene)
    if not found and not legs:
        return []
    bpy.context.view_layer.update()
    pairs = [(ob, node) for ob, node in job._nodes if not job._drawn.kind(ob)]
    obs = [ob for ob, _n in pairs]
    nodes = dict(pairs)
    lines = [(ob, *line(ob)) for ob in found]
    riders = _riders(obs, {m.object for _ob, _w, _g, hooks in lines for m in hooks}
                     | {e for lg in legs for e in lg.on})
    out, left = [], []
    for ob, world, group, hooks in lines:
        at = [_best(obs, riders.get(m.object, ()), world[group == k], job) for k, m in enumerate(hooks)]
        if any(a is None for a in at):
            left.append(ob.name)
            continue
        r, sides = _tube(ob)
        color, metal, rough = _look(ob)
        places = [np.array(obs[a].matrix_world, np.float64) for a in at]
        entry = core.entry(world, group, [pairs[a][1] for a in at], places, r, sides, color, metal, rough)
        if _wheels(ob, entry, group, places, nodes):
            out.append(entry)
        else:
            left.append(ob.name)
    job.result["ropes"] = len(out)          # the hoist ropes first, a multi-crane lift's slings after them
    for lg in legs:
        at = [_best(obs, riders.get(e, ()), lg.points[lg.group == k], job) for k, e in enumerate(lg.on)]
        if any(a is None for a in at):
            left.append(lg.ob.name)
            continue
        color, metal, rough = _look(lg.ob)
        out.append(core.entry(lg.points, lg.group, [pairs[a][1] for a in at],
                              [np.array(obs[a].matrix_world, np.float64) for a in at], lg.r, 8, color, metal, rough))
    job.result["slings"] = len(out) - job.result["ropes"]
    if left:
        job.result["ropes_left"] = left
    return out


def _best(obs: list, riders, world: np.ndarray, job):
    """Of the parts riding on a hook's empty the one to hold its points: the app's own sheaves first, then the part
    that reaches as far as the points (its clip's turns are kept to 1 mm at its own far end), then the nearest."""
    from . import lifting_rope
    if not len(riders):
        return None

    def score(k):
        ob = obs[k]
        far = float(np.linalg.norm(world - np.array(ob.matrix_world.translation), axis=1).max()) if len(world) else 0.0
        return (0 if ob.get(lifting_rope.TAG) else 1, max(1.0, far / max(job._reach(ob), 1e-6)), far)
    return min(riders, key=score)
