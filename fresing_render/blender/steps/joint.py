"""Move joint (task 0585g: moved from animation.py, ui_motion.py, ops_motion.py; number 0)."""

from __future__ import annotations

from . import STATE, Kind, OnTimeLine


def label(b) -> str:
    return b.joint or "Joint"


def bake(k, b, f0, f1) -> None:
    from .. import animation, joints
    j = k.free_joint(b)
    if j is None:
        return
    a, z = animation._block_values(j, b)
    v_from = k.jstate[j.name] if b.use_from else joints.clamp(j, a)
    k.joint_move(j, v_from, joints.clamp(j, z), f0, f1, b.easing)


def ways(w, b):
    from .. import animation, joints
    from ..real_speed import Way
    j = w.free(b.joint)
    if j is None:
        return None
    a, z = animation._block_values(j, b)
    return Way({j.name: [w.at[j.name] if b.use_from else joints.clamp(j, a), joints.clamp(j, z)]})


def draw(context, box, col, scene, a, b) -> None:
    from .. import joints
    from ..ui import MEDIUM, wrap
    from ..ui_motion import _beyond_limits, _follower_note
    s = scene.fresing
    col.prop_search(b, "joint", s, "joints", text="Joint", icon="CON_PIVOT")
    j = s.joints.get(b.joint)
    if j is not None and not _follower_note(context, box, scene, j):
        col.prop(b, "use_from", text="From where it is")
        if j.kind == "ROTATE":
            if not b.use_from:
                col.prop(b, "from_angle", text="From")
            sub = col.row(align=True)
            sub.scale_y = MEDIUM
            sub.prop(b, "to_angle", text="To")
        else:
            if not b.use_from:
                col.prop(b, "from_dist", text="From")
            sub = col.row(align=True)
            sub.scale_y = MEDIUM
            sub.prop(b, "to_dist", text="To")
        if j.use_limits:
            lo, hi = joints.limits(j)
            unit = joints.unit_label(j.kind)
            text = (f"Limits {joints.to_display(j.kind, lo):.0f} … "
                    f"{joints.to_display(j.kind, hi):.0f} {unit}")
            # task 0460 (B4 row 24): a To (or From) beyond the limits is said on this line, which is
            # always there; Build stops the joint at the limit
            beyond = _beyond_limits(j, b)
            if beyond:
                text += f" – {beyond}"
            no_go = "" if beyond else _no_go(scene, a, b, j)
            if no_go:
                text += f" – {no_go}"
            wrap(box, context, text, icon="ERROR" if beyond or no_go else "NONE", alert=bool(beyond or no_go), inset=12)
        else:
            no_go = _no_go(scene, a, b, j)
            if no_go:
                wrap(box, context, f"The boom {no_go}", icon="ERROR", alert=True, inset=12)


def _no_go(scene, a, b, j) -> str:
    """Task 0858b: what a crane's boom passes in this step ('' = nothing, or no crane's slew joint). It starts where the step
    says, else where the joint's step before it ends."""
    if j.role != "slew" or not len(scene.fresing.lifting.cranes):
        return ""
    from .. import lifting_deck
    start = b.from_angle if b.use_from else None
    if start is None:
        before = [x for x in a.blocks if x.kind == "JOINT" and x.joint == b.joint and x != b and x.start <= b.start]
        if before:
            start = max(before, key=lambda x: x.start).to_angle
    return lifting_deck.joint_way(scene, b.joint, start, b.to_angle)


def add(context, a, b) -> None:
    from .. import joints
    from ..ops_motion import _active_joint, first_free_joint
    j = first_free_joint(context.scene, a) or _active_joint(context)     # task 0480b
    if j is not None:
        b.joint = j.name
        if j.kind == "ROTATE":
            b.to_angle = joints.limits(j)[1] if j.use_limits else 0.785398
        else:
            b.to_dist = joints.limits(j)[1] if j.use_limits else 0.5


def _track(scene, b) -> tuple:
    return ("motion", b.joint) if b.joint else ()


def check_joint(scene, b) -> str:
    """Why this step's joint cannot be moved ("" = it can); Run motor asks the same."""
    if not b.joint:
        return "pick a joint first"
    j = scene.fresing.joints.get(b.joint)
    if j is None:
        return f"there is no joint '{b.joint}'"
    from .. import loops
    return f"'{j.name}' follows '{j.follows}': move that one" if j.follows else loops.why_not(scene, j)


TIME_LINE = OnTimeLine(STATE, _track, check=check_joint)

KINDS = (Kind("JOINT", 0, "Move joint", "Moves one joint from where it is (or a set value) to a value", "CON_PIVOT",
              motion=True, picks_joint=True, own_limits_line=True,
              label_of=label, bake=bake, walk=bake, ways=ways, draw=draw, add=add, time_line=TIME_LINE),)
