"""The drops of the picked river on the Water step (task 0850b), drawn by ``ui_maker_water.draw`` in the river's box.

Always there for a river: the line with how many drops it has and **Make a drop** with its height; a row per drop (a click
picks it). For the picked drop: Nothing · Rapid · Waterfall · Weir, how much water, Simple / Detailed; under More stones,
mist, a weir's gate, Shuffle and what the app has to say about it. With Nothing the settings stay where they are, greyed
(the panel stays still, CLAUDE.md 6)."""

from __future__ import annotations

from . import ops_maker_falls as OF
from . import ops_maker_water as OW
from . import units_fields as UF


def _hint(layout, context, text):
    from .ui import hint
    hint(layout, context, text)


def _choice(col, mk, prop: str, text: str, on: bool = True) -> None:
    row = col.split(factor=0.24, align=True)
    row.enabled = on
    row.label(text=text)
    row.row(align=True).prop(mk, prop, expand=True)


def draw(col, context, river, more: bool) -> None:
    from ..core.words import plural
    scene, mk = context.scene, context.scene.fresing.maker
    ps = OF.places(scene, river.id)
    p = OF.picked(scene, river.id)
    c = col.column(align=True)
    c.label(text=f"The river has {plural(len(ps), 'drop')}" if ps else "The river has no drop: make one for a waterfall",
            icon="SORT_ASC")
    row = c.row(align=True)
    row.operator("fresing.fall_drop", icon="ADD", depress=OW.running() and OW._TOOL.get("kind") == "DROP")
    UF.prop(row, mk, "fall_height", text="Height")
    if p is None:
        return
    lst = col.column(align=True)
    for n, q in enumerate(ps):
        lst.operator("fresing.fall_pick", text=OF.label(q, n + 1), depress=q is p or q.fall is p.fall).n = n
    kind = p.choice.kind.upper() if p.choice is not None else "NOTHING"
    row = col.row(align=True)
    for k in OF.KINDS:
        row.operator("fresing.fall_kind", text=k.capitalize(), depress=k == kind).kind = k
    on = p.choice is not None
    c = col.column(align=True)
    _choice(c, mk, "fall_water", "Water", on)
    _choice(c, mk, "fall_detail", "Detail", on)
    if more:
        _choice(c, mk, "fall_stones", "Stones", on)
        _choice(c, mk, "fall_mist", "Mist", on)
        _choice(c, mk, "fall_gate", "Gate", on and p.choice.kind == "weir")
        c.operator("fresing.fall_shuffle", icon="FILE_REFRESH")
        for w in p.words if on else ():
            _hint(col, context, w)


def message(scene, river) -> str:
    """What the step's message row says about the picked drop when nothing else has to be said ("" = nothing)."""
    p = OF.picked(scene, river.id)
    return p.words[0] if p is not None and p.choice is not None and p.words else ""
