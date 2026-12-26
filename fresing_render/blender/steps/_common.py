"""What several step kinds share (task 0585g): the picked subassembly's row and the + / Use selected taking it."""

from __future__ import annotations


def target_row(box, b) -> None:
    """The subassembly a step works on and the button that takes the selected one (Show, Hide, Fade, sequence)."""
    row = box.row(align=True)
    row.label(text=b.target_name or "Nothing picked", icon="OBJECT_DATA")
    row.operator("fresing.block_target", text="Use selected", icon="EYEDROPPER")


def take_target(context, b) -> None:
    """The + of a step that works on a subassembly: the one ``ops_motion._target_subassembly`` picks, when any."""
    from .. import build
    from ..ops_motion import _target_subassembly
    ob = _target_subassembly(context)
    if ob is not None:
        b.target_uid = ob.get(build.PROP_UID, ob.name)
        b.target_name = ob.get(build.PROP_NAME, ob.name)


def easing_row(col, b) -> None:
    """The default rows under Lasts: how it moves."""
    col.prop(b, "easing", text="Motion")
    if b.easing == "MACHINE":                 # task 0856e: its ramp, 15 % of the step until a time is typed
        col.prop(b, "ramp_typed", text="Ramp (s)")
