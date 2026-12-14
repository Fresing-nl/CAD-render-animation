"""Go to pose (task 0585g; number 1)."""

from __future__ import annotations

from . import Kind


def label(b) -> str:
    return f"To pose {b.pose}" if b.pose else "To pose"


def bake(k, b, f0, f1) -> None:
    from .. import animation, joints, states
    s = k.s
    pose = s.poses.get(b.pose)
    if pose is None:
        k.warnings.append(f"'{animation.block_label(b)}': pose '{b.pose}' not found")
        return
    values, deltas = states.pose_targets(k.scene, pose)
    jstate, ostate, ident = k.jstate, k.ostate, k.ident
    for j in s.joints:
        if j.follows:                       # (a pose saved before it followed another joint)
            continue
        if j.name in values and abs(values[j.name] - jstate[j.name]) > 1e-9:
            k.joint_move(j, jstate[j.name], joints.clamp(j, values[j.name]), f0, f1, b.easing)
    for name in (() if pose.joints_only else set(ostate) | set(deltas)):   # a crane's pose: joints only
        d_from, d_to = ostate.get(name, ident), deltas.get(name, ident)
        if any(abs(d_from[r][c] - d_to[r][c]) > 1e-9 for r in range(4) for c in range(4)):
            k.object_move(name, d_from, d_to, f0, f1, b.easing)


def draw(context, box, col, scene, a, b) -> None:
    col.prop_search(b, "pose", scene.fresing, "poses", text="Pose", icon="ARMATURE_DATA")


def add(context, a, b) -> None:
    s = context.scene.fresing
    if len(s.poses):
        b.pose = s.poses[min(s.poses_index, len(s.poses) - 1)].name


KINDS = (Kind("POSE", 1, "Go to pose", "Moves every joint and moved subassembly to a saved pose (e.g. an exploded view)",
              "ARMATURE_DATA", motion=True, label_of=label, bake=bake, draw=draw, add=add),)
