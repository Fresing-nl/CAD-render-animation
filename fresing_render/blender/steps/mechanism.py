"""Lift height (task 0585g; number 7): a scissor lift's platform height eases from -> to."""

from __future__ import annotations

from . import STATE, Kind, OnTimeLine


def label(b) -> str:
    return f"Lift {b.mechanism}" if b.mechanism else "Lift height"


def bake(k, b, f0, f1) -> None:
    """Keys for a Lift height step: the platform's height eases from -> to, the drive joint gets its value
    on every frame (worked out by the mechanism's solver, walking along)."""
    from ...core import linkages as K
    from ...core import units
    from .. import animation, joints, linkages
    scene, warnings, jstate = k.scene, k.warnings, k.jstate
    block_label = animation.block_label
    m = linkages.find(scene, b.mechanism) if b.mechanism else None
    if m is None:
        warnings.append(f"'{block_label(b)}': mechanism '{b.mechanism}' not found" if b.mechanism else
                        f"'{block_label(b)}': pick a mechanism")
        return
    if not linkages.is_valid(m) or not linkages.has_height(m):
        warnings.append(f"'{block_label(b)}': '{m.name}' has no platform height (only scissor lifts do)"
                        if linkages.is_valid(m) else f"'{block_label(b)}': '{m.name}' is broken")
        return
    j = linkages.input_joint(scene, m)
    if j.follows:
        warnings.append(f"'{block_label(b)}': '{j.name}' follows another joint: move that one instead")
        return
    from .. import loops
    if loops.is_worked(j):
        warnings.append(f"'{block_label(b)}': {loops.why_not(k.scene, j)}")
        return
    if k.busy_until.get(j.name, 0) > f0:
        warnings.append(f"Two steps move '{j.name}' at the same time; the later one takes over")
    span = max(1, f1 - f0)
    k.busy_until[j.name] = max(k.busy_until.get(j.name, 0), f0 + span)
    k.jwin.setdefault(j.name, []).append((f0, f0 + span))
    k.jsid.setdefault(j.name, []).append(k.cur_step[0])
    _lk, h, sign = linkages.linkage_of(m)
    lo, hi = sorted(sign * x for x in joints.limits(j))
    sol = linkages.solver(m).copy()
    try:
        sol.solve(sign * jstate[j.name])
    except K.Unreachable:
        pass
    h0 = h.of(sol.poses) if b.use_from else b.from_height
    keys = k.jkeys.setdefault(j.name, [(1, jstate[j.name], "CONSTANT", "AUTO")])
    short = ""
    v = sign * sol.value
    go = animation.ease_of(b, span / animation.fps_of(k.anim))
    for f in range(f0, f0 + span + 1):
        target = h0 + (b.to_height - h0) * go((f - f0) / span)
        try:
            v = sign * sol.value_for(h, target, lo, hi)
        except K.Unreachable as exc:
            short = short or str(exc)
            v = sign * sol.value
        k.merge(keys, f, v, "LINEAR" if f < f0 + span else "CONSTANT")
    jstate[j.name] = v
    if short:
        warnings.append(f"'{block_label(b)}': the platform cannot reach "
                        f"{units.show(b.to_height, 'size', mdec=0)} ({short}); it stops at "
                        f"{units.show(h.of(sol.poses), 'size', mdec=0)}")


def ways(w, b):
    """The lift's drive joint while its platform goes up or down."""
    from ...core import linkages as K
    from ...core.real_speed import PIECES
    from .. import joints, linkages
    from ..real_speed import Way
    m = linkages.find(w.scene, b.mechanism) if b.mechanism else None
    if m is None or not linkages.is_valid(m) or not linkages.has_height(m):
        return None
    j = linkages.input_joint(w.scene, m)
    if w.free(j.name) is None:
        return None
    _lk, h, sign = linkages.linkage_of(m)
    lo, hi = sorted(sign * x for x in joints.limits(j))
    sol = linkages.solver(m).copy()
    values = []
    try:
        sol.solve(sign * w.at[j.name])
        h0 = h.of(sol.poses) if b.use_from else b.from_height
        for i in range(PIECES + 1):
            values.append(sign * sol.value_for(h, h0 + (b.to_height - h0) * i / PIECES, lo, hi))
    except K.Unreachable:
        values += [sign * sol.value] * (PIECES + 1 - len(values))      # (it stops there)
    return Way({j.name: values})


def draw(context, box, col, scene, a, b) -> None:
    from .. import linkages
    from ..ui import MEDIUM, split_props, wrap
    from ..ui_motion import _mm
    s = scene.fresing
    col.prop_search(b, "mechanism", s, "mechanisms", text="Lift", icon="SORT_DESC")
    m = s.mechanisms.get(b.mechanism)
    if m is not None:
        if not linkages.is_valid(m) or not linkages.has_height(m):
            wrap(box, context, "Only a scissor lift has a height: pick one" if linkages.is_valid(m)
                 else "This mechanism is broken", icon="ERROR", alert=True, inset=12)
        else:
            col = split_props(box)
            col.prop(b, "use_from", text="From where it is")
            if not b.use_from:
                col.prop(b, "from_height", text="From")
            sub = col.row(align=True)
            sub.scale_y = MEDIUM
            sub.prop(b, "to_height", text="To")
            lo, hi = linkages.height_range(scene, m)
            box.label(text=f"Height {_mm(lo)} … {_mm(hi)}")


def add(context, a, b) -> None:
    from .. import linkages
    s = context.scene.fresing
    lifts = [m for m in s.mechanisms if linkages.is_valid(m) and linkages.has_height(m)]
    if 0 <= s.mechanisms_index < len(s.mechanisms) and s.mechanisms[s.mechanisms_index] in lifts:
        lifts.insert(0, s.mechanisms[s.mechanisms_index])
    if lifts:
        m = lifts[0]
        b.mechanism = m.name
        lo, hi = linkages.height_range(context.scene, m)
        now = linkages.height_now(context.scene, m)
        b.from_height = now
        b.to_height = hi if now < (lo + hi) / 2 else lo


def _drive(scene, b):
    """(the joint that raises the lift, "") or (None, why not)."""
    from .. import linkages
    m = scene.fresing.mechanisms.get(b.mechanism) if b.mechanism else None
    if m is None:
        return None, f"there is no scissor lift '{b.mechanism}'" if b.mechanism else "pick a scissor lift first"
    if not linkages.is_valid(m) or not linkages.has_height(m):
        return None, f"'{m.name}' has no height to go to"
    j = linkages.input_joint(scene, m)
    if j is not None and j.follows:
        return None, f"'{j.name}' (drives '{m.name}') follows '{j.follows}': move that one"
    from .. import loops
    if loops.is_worked(j):
        return None, loops.why_not(scene, j)
    return (j, "") if j is not None else (None, f"the joint that drives '{m.name}' is gone")


def _track(scene, b) -> tuple:
    j, _why = _drive(scene, b)
    return ("motion", j.name) if j is not None else ()


def _check(scene, b) -> str:
    return _drive(scene, b)[1]


TIME_LINE = OnTimeLine(STATE, _track, check=_check)

KINDS = (Kind("MECHANISM", 7, "Lift height", "Raises or lowers a scissor lift's platform (height from - to); every arm "
              "follows", "SORT_DESC", motion=True, label_of=label, bake=bake, walk=bake, ways=ways, draw=draw, add=add,
              time_line=TIME_LINE),)
