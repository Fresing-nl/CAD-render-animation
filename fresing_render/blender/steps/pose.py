"""Go to pose (task 0585g; number 1)."""

from __future__ import annotations

from . import STATE, Kind, OnTimeLine


def label(b) -> str:
    return f"To pose {b.pose}" if b.pose else "To pose"


def _joints(k, b, values: dict, f0, f1) -> None:
    from .. import joints, loops
    for j in k.s.joints:
        if j.follows or loops.is_worked(j):     # (a pose saved before it followed another joint or came into a ring)
            continue
        if j.name in values and abs(values[j.name] - k.jstate[j.name]) > 1e-9:
            k.joint_move(j, k.jstate[j.name], joints.clamp(j, values[j.name]), f0, f1, b.easing)


def walk(k, b, f0, f1) -> None:
    pose = k.s.poses.get(b.pose)
    if pose is not None:
        _joints(k, b, {v.joint: v.value for v in pose.joints}, f0, f1)


def bake(k, b, f0, f1) -> None:
    from .. import animation, joints, loops, states
    s = k.s
    pose = s.poses.get(b.pose)
    if pose is None:
        k.warnings.append(f"'{animation.block_label(b)}': pose '{b.pose}' not found")
        return
    values, deltas = states.pose_targets(k.scene, pose)
    ostate, ident = k.ostate, k.ident
    if f1 <= f0 <= 1:                                     # 0 s at the very start: it stands so from the first picture (task 0847f)
        for j in k.s.joints:
            v = joints.clamp(j, values[j.name]) if j.name in values and not (j.follows or loops.is_worked(j)) else None
            if v is not None and j.name not in k.jkeys and abs(v - k.jstate[j.name]) > 1e-9:
                k.jkeys[j.name] = [(1, v, "CONSTANT", "AUTO")]
                k.jwin.setdefault(j.name, []).append((1, 2))
                k.jsid.setdefault(j.name, []).append(k.cur_step[0])
                k.jstate[j.name] = v
    _joints(k, b, values, f0, f1)
    for name in (() if pose.joints_only else set(ostate) | set(deltas)):   # a crane's pose: joints only
        d_from, d_to = ostate.get(name, ident), deltas.get(name, ident)
        if any(abs(d_from[r][c] - d_to[r][c]) > 1e-9 for r in range(4) for c in range(4)):
            k.object_move(name, d_from, d_to, f0, f1, b.easing)


def ways(w, b):
    from .. import joints
    from ..real_speed import Way
    pose = w.s.poses.get(b.pose)
    if pose is None:
        return None
    return Way({j.name: [w.at[j.name], joints.clamp(j, float(v.value))]
                for v in pose.joints for j in (w.free(v.joint),) if j is not None})


def draw(context, box, col, scene, a, b) -> None:
    col.prop_search(b, "pose", scene.fresing, "poses", text="Pose", icon="ARMATURE_DATA")


def add(context, a, b) -> None:
    s = context.scene.fresing
    if len(s.poses):
        b.pose = s.poses[min(s.poses_index, len(s.poses) - 1)].name


def _covers(scene, b) -> tuple:
    """A full pose puts every other moved part back: also the pieces of an exploded view and of an Assembly sequence."""
    pose = scene.fresing.poses.get(b.pose)
    return () if pose is not None and pose.joints_only else (("xview",), ("parts",))


def _check(scene, b) -> str:
    if not b.pose:
        return "pick a saved pose first"
    return "" if scene.fresing.poses.get(b.pose) is not None else f"there is no pose '{b.pose}'"


TIME_LINE = OnTimeLine(STATE, ("motion",), covers=_covers, check=_check, name_of=lambda b: b.pose)

KINDS = (Kind("POSE", 1, "Go to pose", "Moves every joint and moved subassembly to a saved pose (e.g. an exploded view)",
              "ARMATURE_DATA", motion=True, label_of=label, bake=bake, walk=walk, ways=ways, draw=draw, add=add, time_line=TIME_LINE),)
