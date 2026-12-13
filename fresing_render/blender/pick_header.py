"""The level row and the breadcrumb in the 3D view's header (task 0553b, study 0553 – owner's picks q1, q4, q7).

``Pick: Part · Sub · 1 · 2 · 3 · Top`` = the user's level (``prefs.pick_level``, kept per user over a restart by
``settings_store`` – no file of its own), then the picked part's chain as buttons: the picked level depressed, names cut
at 22 characters, the crumbs that do not fit folded into one "…" button that opens a small menu of them (the top, the
picked crumb and the last two stay). The room is worked out from the header's width, the text widths measured with
``blf`` at the UI scale and what the header's own buttons take (Blender's whole header in Full access, the quiet one
outside it). Appended to ``VIEW3D_HT_header`` (``quiet.swap`` keeps appended items), so it shows in every workspace and
in the Client view. Object Mode only. Nothing is stored in the project.
"""

from __future__ import annotations

import bpy

from ..core import pick as core
from . import build

BUTTON_PX = 22                    # a button's padding round its text at UI scale 1 (measured)
SEP_PX = 20                       # the "›" label between two crumbs
LABEL_PX = 60                     # "Pick:" + the row's six buttons are measured; this is the rest (spacing)
OTHERS_QUIET_PX = 450             # the quiet header's own items + Make's row, UI scale 1 (measured, task 0553b)
OTHERS_FULL_PX = 1060             # Blender's whole header in Full access, UI scale 1 (measured, task 0553b)
EDGE_PX = 40                      # kept free at the header's right edge


def text_px(text: str, scale: float = 1.0) -> float:
    """How wide ``text`` draws in a button at UI scale ``scale`` (Blender's UI font, ``blf``)."""
    try:
        import blf
        pts = bpy.context.preferences.ui_styles[0].widget.points
        blf.size(0, pts * scale * bpy.context.preferences.system.dpi / 72.0)
        return blf.dimensions(0, text)[0] / max(scale, 0.5)
    except Exception:  # noqa: BLE001 – no font (a background Blender): a guess
        return 7.0 * len(text)


def room_px(context, row_px: float) -> float:
    """What the breadcrumb may take, in pixels at UI scale 1: the header's width less its own buttons and the row."""
    from . import lock
    area = context.area
    scale = max(context.preferences.system.ui_scale, 0.5)
    others = OTHERS_FULL_PX if lock._SHOWN[0] else OTHERS_QUIET_PX
    return (area.width / scale) - others - row_px - EDGE_PX


def plan(context, chain, depth) -> tuple:
    """(shown, folded) for the breadcrumb of ``chain`` with ``depth`` picked, fitted to the header."""
    names = [o.get(build.PROP_NAME) or o.name for o in chain]
    row_px = sum(text_px(label) + BUTTON_PX for _i, label, _v in core.ROW) + text_px("Pick:") + LABEL_PX
    room = room_px(context, row_px)
    cost = lambda t: text_px(t) + BUTTON_PX + SEP_PX      # the button + the "›" before it  # noqa: E731
    return core.plan(names, depth, room, cost=cost), names


class FRESING_MT_pick_folded(bpy.types.Menu):
    bl_idname = "FRESING_MT_pick_folded"
    bl_label = "Levels"

    def draw(self, context):
        from . import pick
        got = pick.picked_depth(context)
        if got is None:
            return
        _part, chain, depth = got
        (_shown, folded), names = plan(context, chain, depth)
        for i in folded:
            op = self.layout.operator("fresing.pick_crumb", text=f"{i}  {core.short(names[i])}")
            op.depth = i


def _draw(self, context):
    area = context.area
    if area is None or area.type != "VIEW_3D" or context.mode != "OBJECT":
        return
    from . import pick, prefs
    p = prefs.get()
    if p is None:
        return
    layout = self.layout
    row = layout.row(align=True)
    row.label(text="Pick:")
    row.prop(p, "pick_level", expand=True)
    got = pick.picked_depth(context)
    if got is None:
        return
    _part, chain, depth = got
    (shown, _folded), names = plan(context, chain, depth)
    row = layout.row(align=True)
    for k, (i, text) in enumerate(shown):
        if k:
            row.label(text="›")
        if i < 0:
            row.menu("FRESING_MT_pick_folded", text="…")
            continue
        op = row.operator("fresing.pick_crumb", text=text, depress=(i == depth))
        op.depth = i


CLASSES = (FRESING_MT_pick_folded,)


def register() -> None:
    if not bpy.app.background:
        unregister()
        bpy.types.VIEW3D_HT_header.append(_draw)


def unregister() -> None:
    try:
        bpy.types.VIEW3D_HT_header.remove(_draw)
    except Exception:  # noqa: BLE001
        pass
