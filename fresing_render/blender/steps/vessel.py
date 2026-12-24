"""Vessel at work (task 0585g; number 14; task 0154): keyed after the loop over the steps (``vessel_work.bake``)."""

from __future__ import annotations

from . import STATE, Kind, OnTimeLine


def label(b) -> str:
    from .. import vessel_work
    return vessel_work.step_label(b)


def bake(k, b, f0, f1) -> None:
    k.vw_blocks.append(b)


def draw(context, box, col, scene, a, b) -> None:
    """The settings of a Vessel at work step (task 0154): what the vessel does at its end."""
    from ...core import vessel_work as vw_core
    from .. import units_fields as UF
    from .. import vessel_work
    from ..ui import hint, split_props, where, wrap
    st = vessel_work.state_before(scene, a, b)
    hint(box, context, "From " + vw_core.words(st).lower() + ". To:", inset=12)
    box.row(align=True).prop(b, "vw_mode", expand=True)
    col = split_props(box)
    if b.vw_mode == "AHEAD":
        UF.prop(col, b, "vw_speed", text="Speed")
    elif b.vw_mode in ("DP", "TURN"):
        col.row(align=True).prop(b, "vw_side", text="Bow to" if b.vw_mode == "TURN" else "Push to", expand=True)
        col.prop(b, "vw_thrust", text="Thrust", slider=True)
    if not len(scene.fresing.vessel_work.thrusters):
        wrap(box, context, f"No thrusters yet ({where('vessel_work')}): the water changes, no propeller "
                           "turns.", icon="INFO", inset=12)


def add(context, a, b) -> None:
    from .. import vessel_work
    b.duration = 6.0
    b.easing = "SMOOTH"
    vessel_work.step_init(context.scene, a, b)


TIME_LINE = OnTimeLine(STATE, ("vessel",))

KINDS = (Kind("VESSEL", 14, "Vessel at work", "Changes what the vessel does over the step: sail ahead, push sideways on "
              "its thrusters, turn, or lie still. The propellers, the wake and the thrusters' jets follow (5 Scene & "
              "Render > Vessel at work)", "MOD_OCEAN", label_of=label, bake=bake, draw=draw, add=add,
              time_line=TIME_LINE),)
