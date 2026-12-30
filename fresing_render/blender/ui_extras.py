"""The fold "Bridges, quays, fences, gardens" of the page Real place (task 1015a): pick a piece in the view, change or remove
it, all gardens away. The rows stand still: without a picked piece they are grey."""

from __future__ import annotations

from ..core import extra_pieces as X
from . import ops_extras as OX


def draw(layout, context, still: bool) -> None:
    from . import ui
    from . import maker_extras as MX
    scene = context.scene
    n = len(MX.objects(scene))
    if not n:
        return
    body = ui.fold(layout, "fr_place_pieces", "Bridges, quays, fences, gardens", icon="MOD_BUILD", state=str(n))
    if body is None:
        return
    col = body.column()
    col.enabled = still
    running = OX.FRESING_OT_extra_pick.RUNNING["op"] is not None
    col.operator("fresing.extra_pick", text="Click a piece · Esc ends" if running else "Click a piece in the view",
                 icon="RESTRICT_SELECT_OFF", depress=running)
    st = OX.picked(scene)
    name = f" · {st.name}" if st is not None and getattr(st, "name", "") and isinstance(st, X.Bridge) else ""
    col.label(text=X.words(st) + name if st is not None else "No piece picked")
    row = col.row(align=True)
    sub = row.row(align=True)
    sub.enabled = st is not None and bool(OX.fields(st))
    sub.operator("fresing.extra_change", icon="PREFERENCES")
    row.operator("fresing.extra_remove", icon="X")
    col.operator("fresing.extra_no_gardens", icon="TRASH")
