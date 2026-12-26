"""Move cylinder (task 0585g; number 6): the stroke eases from -> to, the arm's joint follows on every frame."""

from __future__ import annotations

from . import STATE, Kind, OnTimeLine


def label(b) -> str:
    return f"Move {b.cylinder}" if b.cylinder else "Move cylinder"


def _outside(stroke, full):
    return stroke < -1e-6 or stroke > full + 1e-6


def bake(k, b, f0, f1) -> None:
    """Keys for a Move cylinder step: the stroke eases from -> to, the arm's joint gets its value on
    every frame (exact: the joint's angle is not a straight line of the stroke)."""
    from ...core import units
    from .. import animation, cylinders, joints
    scene, warnings, jstate = k.scene, k.warnings, k.jstate
    block_label = animation.block_label
    c = cylinders.find(scene, b.cylinder) if b.cylinder else None
    if c is None:
        warnings.append(f"'{block_label(b)}': cylinder '{b.cylinder}' not found" if b.cylinder else
                        f"'{block_label(b)}': pick a cylinder")
        return
    j, reason = cylinders.arm_joint(scene, c)
    if j is None:
        warnings.append(f"'{block_label(b)}': {reason}")
        return
    try:
        d = cylinders.drive(scene, c, j)
    except RuntimeError as exc:
        warnings.append(f"'{block_label(b)}': {exc}")
        return
    if k.busy_until.get(j.name, 0) > f0:
        warnings.append(f"Two steps move '{j.name}' at the same time; the later one takes over")
    span = max(1, f1 - f0)
    k.busy_until[j.name] = max(k.busy_until.get(j.name, 0), f0 + span)
    k.jwin.setdefault(j.name, []).append((f0, f0 + span))
    k.jsid.setdefault(j.name, []).append(k.cur_step[0])
    closed, full = c.closed_length, c.full_stroke
    s0 = d.length_at(jstate[j.name]) - closed if b.use_from else b.from_stroke
    s1 = b.to_stroke
    if _outside(s0, full) or _outside(s1, full):
        warnings.append(f"'{block_label(b)}': the stroke goes beyond 0 … {units.show(full, 'size', mdec=0)}; it stops "
                        "at the end of the cylinder")
    s0, s1 = min(max(s0, 0.0), full), min(max(s1, 0.0), full)
    keys = k.jkeys.setdefault(j.name, [(1, jstate[j.name], "CONSTANT", "AUTO")])
    v = jstate[j.name]
    go = animation.ease_of(b, span / animation.fps_of(k.anim))
    for f in range(f0, f0 + span + 1):
        stroke = s0 + (s1 - s0) * go((f - f0) / span)
        v = joints.clamp(j, d.value_for(closed + stroke))
        k.merge(keys, f, v, "LINEAR" if f < f0 + span else "CONSTANT")
    jstate[j.name] = v


def ways(w, b):
    """The arm's joint while the rod goes its way (its angle is no straight line of the stroke)."""
    from ...core.real_speed import PIECES
    from .. import cylinders, joints
    from ..real_speed import Way
    c = cylinders.find(w.scene, b.cylinder) if b.cylinder else None
    j = cylinders.arm_joint(w.scene, c)[0] if c is not None else None
    if j is None or w.free(j.name) is None:
        return None
    try:
        d = cylinders.drive(w.scene, c, j)
    except RuntimeError:
        return None
    closed, full = c.closed_length, c.full_stroke
    s0 = d.length_at(w.at[j.name]) - closed if b.use_from else b.from_stroke
    s0, s1 = min(max(s0, 0.0), full), min(max(b.to_stroke, 0.0), full)
    return Way({j.name: [joints.clamp(j, d.value_for(closed + s0 + (s1 - s0) * i / PIECES)) for i in range(PIECES + 1)]})


def draw(context, box, col, scene, a, b) -> None:
    from .. import cylinders
    from ..ui import MEDIUM, split_props, wrap
    from ..ui_motion import _mm
    s = scene.fresing
    col.prop_search(b, "cylinder", s, "cylinders", text="Cylinder", icon="CON_STRETCHTO")
    c = s.cylinders.get(b.cylinder)
    if c is not None:
        j, reason = cylinders.arm_joint(scene, c)
        if j is None:
            wrap(box, context, reason, icon="ERROR", alert=True, inset=12)
        else:
            col = split_props(box)
            col.prop(b, "use_from", text="From where it is")
            if not b.use_from:
                col.prop(b, "from_stroke", text="From")
            sub = col.row(align=True)
            sub.scale_y = MEDIUM
            sub.prop(b, "to_stroke", text="To")
            wrap(box, context, f"Stroke 0 … {_mm(c.full_stroke)}; moves '{j.name}'", inset=12)


def add(context, a, b) -> None:
    from .. import cylinders
    s = context.scene.fresing
    if 0 <= s.cylinders_index < len(s.cylinders):
        c = s.cylinders[s.cylinders_index]
        b.cylinder = c.name
        try:
            now = cylinders.stroke_now(context.scene, c)
        except Exception:
            now = 0.0
        b.from_stroke = min(max(now, 0.0), c.full_stroke)
        b.to_stroke = c.full_stroke if now < c.full_stroke / 2 else 0.0


def _arm(scene, b):
    """(the joint the cylinder moves, "") or (None, why not)."""
    from .. import cylinders
    c = scene.fresing.cylinders.get(b.cylinder) if b.cylinder else None
    if c is None:
        return None, f"there is no cylinder '{b.cylinder}'" if b.cylinder else "pick a cylinder first"
    return cylinders.arm_joint(scene, c)


def _track(scene, b) -> tuple:
    j, _why = _arm(scene, b)
    return ("motion", j.name) if j is not None else ()


def _check(scene, b) -> str:
    return _arm(scene, b)[1]


TIME_LINE = OnTimeLine(STATE, _track, check=_check)

KINDS = (Kind("CYLINDER", 6, "Move cylinder", "Moves a cylinder's rod in or out (stroke from - to); the arm moves with "
              "it", "CON_STRETCHTO", motion=True, label_of=label, bake=bake, walk=bake, ways=ways, draw=draw, add=add,
              time_line=TIME_LINE),)
