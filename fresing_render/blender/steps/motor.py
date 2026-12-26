"""Run motor (task 0585g; number 5): a joint at a set speed for a while, with ramps."""

from __future__ import annotations

import math

from . import PLAY, Kind, OnTimeLine


def label(b) -> str:
    return f"Run {b.joint}" if b.joint else "Run motor"


def bake(k, b, f0, f1) -> None:
    j = k.free_joint(b)
    if j is None or b.duration <= 0.0:          # (a run of 0 s does nothing)
        return
    _run(k, j, b, f0, f1)


def _run(k, j, b, f0, f1) -> None:
    """Keys for a Run motor step: one per frame while the speed changes, two for the even part."""
    from .. import animation, joints
    busy_until, jstate = k.busy_until, k.jstate
    if busy_until.get(j.name, 0) > f0:
        k.warnings.append(f"Two steps move '{j.name}' at the same time; the later one takes over")
    busy_until[j.name] = max(f1, f0 + 1)
    k.jwin.setdefault(j.name, []).append((f0, max(f1, f0 + 1)))
    k.jsid.setdefault(j.name, []).append(k.cur_step[0])
    keys = k.jkeys.setdefault(j.name, [(1, jstate[j.name], "CONSTANT", "AUTO")])
    v0 = jstate[j.name]
    speed, total = animation.motor_speed(j, b), max(0.0, float(b.duration))
    up, down = animation.motor_ramps(b)
    span = max(1, f1 - f0)
    fps = animation.fps_of(k.anim)
    frames = {f0, f0 + span}
    if up > 0.0 or down > 0.0:
        n_up, n_down = int(math.ceil(up * fps)) + 1, int(math.ceil(down * fps)) + 1
        frames |= {f for f in range(f0, f0 + span + 1) if f - f0 <= n_up or f0 + span - f <= n_down}
    lo, hi = joints.limits(j)

    def value_at(f):
        t = (f - f0) / span * total             # the step ends exactly on its last frame
        return v0 + animation.motor_distance(speed, total, up, down, t)

    stopped = any(not lo <= value_at(f) <= hi for f in frames)
    if stopped:                                 # a key on every frame: it really stops at the limit
        frames = set(range(f0, f0 + span + 1))
    rows = [(f, min(max(value_at(f), lo), hi)) for f in sorted(frames)]
    for f, v in rows[:-1]:
        k.merge(keys, f, v, "LINEAR")
    k.merge(keys, rows[-1][0], rows[-1][1], "CONSTANT")
    jstate[j.name] = rows[-1][1]
    if stopped:
        hint = " (tick 'Motor' on it in 4 Motion to let it turn without end)" if j.kind == "ROTATE" else ""
        k.warnings.append(f"'{animation.block_label(b)}': '{j.name}' reaches its limit and stops there{hint}")


def ways(w, b):
    from .. import animation, joints
    from ..real_speed import Way
    j = w.free(b.joint)
    if j is None or b.duration <= 0.0:
        return None
    lo, hi = joints.limits(j)
    z = w.at[j.name] + animation.motor_total(j, b)
    return Way({j.name: [w.at[j.name], min(max(z, lo), hi)]}, pace={j.name: animation.motor_speed(j, b)})


def draw(context, box, col, scene, a, b) -> None:
    from ...core import units
    from ...core.words import plural
    from .. import animation, joints, paths
    from .. import units_fields as UF
    from ..ui import MEDIUM, split_props, where, wrap
    from ..ui_motion import _follower_note
    s = scene.fresing
    col.prop_search(b, "joint", s, "joints", text="Joint", icon="FORCE_VORTEX")
    j = s.joints.get(b.joint)
    if j is not None and not _follower_note(context, box, scene, j):
        col = split_props(box)
        sub = col.row(align=True)
        sub.scale_y = MEDIUM
        if j.kind == "ROTATE":
            UF.prop(sub, b, "speed_rpm", text="Speed")
            turns = animation.motor_total(j, b) / joints.TURN
            text = f"{turns:.2f} turns in this step"
            if not joints.is_motor(j) and abs(turns) > 0.5:
                text += f". Tick 'Motor' on the joint in {where('joints')} so it can turn without end"
        elif paths.is_cable_joint(scene, j):       # a cable's speed is given in m/min (task 0078)
            UF.prop(sub, b, "speed_mmin", text="Speed")
            text = f"{animation.motor_total(j, b):.2f} m of cable in this step"
        else:
            UF.prop(sub, b, "speed_mms", text="Speed")
            text = f"{units.show(animation.motor_total(j, b), 'size', mdec=0)} in this step"
        wrap(box, context, text, icon="INFO", inset=12)
        n = len(joints.all_followers(scene, j))
        if n:
            wrap(box, context, f"{plural(n, 'joint')} follow{'s' if n == 1 else ''} it",
                 icon="LINKED", inset=12)


def draw_motion(col, b) -> None:
    col.prop(b, "easing", text="Motion")
    if b.easing != "LINEAR":
        col.prop(b, "ramp", text="Ramp (s)")


def add(context, a, b) -> None:
    from .. import joints, loops
    from ..ops_motion import _active_joint
    s = context.scene.fresing
    # the selected joint when it is a motor, else the first motor, else the selected joint
    j = _active_joint(context)
    if j is None or not joints.is_motor(j) or j.follows or loops.is_worked(j):
        motor = next((x for x in s.joints if joints.is_motor(x) and not x.follows and not loops.is_worked(x)), None)
        j = motor or (j if j is not None and not j.follows and not loops.is_worked(j) else None)
    if j is not None:
        b.joint = j.name
    b.duration = 5.0
    b.easing = "SMOOTH"


def _track(scene, b) -> tuple:
    return ("motor", b.joint) if b.joint else ()


def _covers(scene, b) -> tuple:
    """A motor runs on while the machine goes to a pose; a Move joint step of the same joint is in its way."""
    return (("motion", b.joint),) if b.joint else ()


def _check(scene, b) -> str:
    from .joint import check_joint
    return check_joint(scene, b)


TIME_LINE = OnTimeLine(PLAY, _track, covers=_covers, check=_check)

KINDS = (Kind("MOTOR", 5, "Run motor", "Turns a motor (or slides a joint) at a set speed for a while; joints that follow "
              "it move along", "FORCE_VORTEX", motion=True, picks_joint=True,
              label_of=label, bake=bake, walk=bake, ways=ways, own_speed=True, draw=draw,
              draw_motion=draw_motion, add=add, time_line=TIME_LINE),)
