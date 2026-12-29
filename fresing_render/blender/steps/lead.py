"""Lead motion (task 0585g; number 15; task 0309): a lead motion's slider from one position to another."""

from __future__ import annotations

from . import PLAY, STATE, Kind, OnTimeLine


def label(b) -> str:
    from .. import lead_motions
    return lead_motions.step_label(b)


def bake(k, b, f0, f1) -> None:
    from .. import lead_motions
    lead_motions.bake_step(k.scene, k.anim, b, f0, f1, k.jstate, k.jkeys, k.busy_until, k.warnings, k.merge,
                           k.lead_pos)


def ways(w, b):
    """Every joint of the lead motion while its slider goes from → to (each in its own part of the slider)."""
    from ...core import lead_motions as core
    from .. import lead_motions
    from ..real_speed import LEAD_PIECES, Way
    lm = lead_motions.find(w.scene, b.lead)
    if lm is None:
        return None
    lib = lead_motions.lib_of(w.scene)
    names = {j.name for j in lead_motions.usable(w.scene, lm, lib) if j.name in w.at}
    if not names:
        return None
    p0, off = lead_motions.step_start(w.scene, lm, b, {n: w.at[n] for n in names}, w.lead_pos)
    p1, c = lead_motions.step_to(w.scene, b, lm)[0], lead_motions.to_core(lm)
    rows = [core.step_values_from(c, p0, p1, "LINEAR", i / LEAD_PIECES, off if b.lead_use_from else {}, lib)
            for i in range(LEAD_PIECES + 1)]
    w.lead_pos[lm.name] = p1
    return Way({n: [r[n] for r in rows] for n in names if n in rows[0]})


def draw(context, box, col, scene, a, b) -> None:
    from ..ui_lead_motions import draw_step
    draw_step(context, box, scene, a, b)


def add(context, a, b) -> None:
    from .. import lead_motions
    s = context.scene.fresing
    lm = lead_motions.active(context.scene) or (s.lead_motions[0] if len(s.lead_motions) else None)
    if lm is not None:
        b.lead = lm.name
        b.duration = float(lm.seconds)
    # task 0767 (0757 point 8): the first step of a lead motion in this animation goes from 0 % to 100 % as typed (no
    # "From where it is" to untick); a later one carries on from where the one above left it, back to the other end
    before = [x for x in a.blocks if x != b and x.kind == "LEAD" and x.lead == b.lead and b.lead]
    if before:
        end = float(before[-1].lead_to)
        b.lead_use_from, b.lead_from, b.lead_to = True, end, (0.0 if end >= 50.0 else 100.0)
    else:
        b.lead_use_from, b.lead_from, b.lead_to = False, 0.0, 100.0
    b.easing = "SMOOTH"


def _role(scene, b) -> str:
    """From where it is → a stop or a % = a state; from a typed % to a % = the whole motion, played."""
    return STATE if b.lead_use_from else PLAY


def _check(scene, b) -> str:
    if not b.lead:
        return "pick a lead motion first"
    lm = scene.fresing.lead_motions.get(b.lead)
    if lm is None:
        return f"there is no lead motion '{b.lead}'"
    from ...core import lead_motions as core
    from .. import lead_motions
    if b.lead_stop and core.stop_named(lead_motions.to_core(lm), b.lead_stop) is None:
        return f"'{b.lead}' has no stop '{b.lead_stop}'"
    return ""


def _name(b) -> str:
    return f"{b.lead} {b.lead_stop or f'{b.lead_to:.0f} %'}" if b.lead and b.lead_use_from else ""


TIME_LINE = OnTimeLine(_role, ("motion",), check=_check, name_of=_name)

KINDS = (Kind("LEAD", 15, "Lead motion", "Moves a whole function of the machine – one of its lead motions (Boom up, "
              "Outriggers) – from one slider position to another: every joint in it moves, each in its own part of the "
              "slider", "CON_ACTION", label_of=label, bake=bake, walk=bake, ways=ways, draw=draw, add=add, time_line=TIME_LINE),)
