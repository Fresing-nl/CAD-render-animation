"""Lead motion (task 0585g; number 15; task 0309): a lead motion's slider from one position to another."""

from __future__ import annotations

from . import Kind


def label(b) -> str:
    from .. import lead_motions
    return lead_motions.step_label(b)


def bake(k, b, f0, f1) -> None:
    from .. import lead_motions
    lead_motions.bake_step(k.scene, k.anim, b, f0, f1, k.jstate, k.jkeys, k.busy_until, k.warnings, k.merge,
                           k.lead_pos)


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


KINDS = (Kind("LEAD", 15, "Lead motion", "Moves a whole function of the machine – one of its lead motions (Boom up, "
              "Outriggers) – from one slider position to another: every joint in it moves, each in its own part of the "
              "slider", "CON_ACTION", label_of=label, bake=bake, draw=draw, add=add),)
