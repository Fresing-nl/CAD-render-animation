"""Cut the ground (task 0869b; number 20): the look into the ground opens or shuts."""

from __future__ import annotations

from . import STATE, Kind, OnTimeLine


def label(b) -> str:
    if abs(b.ground_to - b.ground_from) < 0.5:
        return f"Ground stays {b.ground_to:.0f} % open"
    if b.ground_to < 0.5:
        return "Shut the ground"
    return "Cut the ground open" if b.ground_to > 99.5 else f"Cut the ground {b.ground_to:.0f} % open"


def bake(k, b, f0, f1) -> None:
    """Its keys are the window's: ``blender/ground_cut.py`` writes them at the end of Build, from all these steps at once."""
    from .. import ground_cut
    if not ground_cut.wanted(k.scene):
        k.warnings.append(f"'{b.name or label(b)}': tick Cut the ground open in 4 Motion > Look into the ground")


def draw(context, box, col, scene, a, b) -> None:
    from .. import ground_cut
    from ..ui import split_props, where, wrap
    col = split_props(box)
    row = col.row(align=True)
    row.prop(b, "ground_from", text="From", slider=True)
    row.prop(b, "ground_to", text="To", slider=True)
    on = ground_cut.wanted(context.scene)
    wrap(box, context, "0 % = shut, 100 % = as long and wide as chosen in Look into the ground" if on
         else f"Tick Cut the ground open first: {where('ground_cut')}", icon="INFO" if on else "ERROR", inset=12)


def _before(b, above) -> float:
    return next((float(o.ground_to) for o in reversed(list(above)) if o.kind == "GROUND"), 0.0)


def add(context, a, b) -> None:
    b.ground_from = _before(b, [o for o in a.blocks if o != b])
    b.ground_to = 0.0 if b.ground_from > 50.0 else 100.0


def _link(scene, b, above, write: bool) -> bool:
    now = _before(b, above)
    if write and abs(b.ground_from - now) > 1e-6:
        b.ground_from = now
    return abs(b.ground_from - now) < 1e-3


KINDS = (Kind("GROUND", 20, "Cut the ground", "Opens the ground beside the machine, or shuts it again: a look at the slot, the "
              "cable and the layers", "MOD_BOOLEAN", new_duration=2.0, label_of=label, bake=bake, draw=draw, add=add,
              time_line=OnTimeLine(STATE, ("ground",), link=_link, name_of=lambda b: f"{b.ground_to:.0f} % open")),)
