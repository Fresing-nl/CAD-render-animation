"""Prep 0553bd (prototype): the level row and the breadcrumb in the 3D view's header (owner's picks q1, q4).

``Pick: Part · Sub · 1 · 2 · 3 · Top`` = the user's level (``prefs.pick_level``, kept per user by settings_store), then
the picked part's chain as buttons – the picked level green (depressed), names cut at 22 characters, crumbs folded into
"…" when the header is narrow (``core/pick.crumbs``; the width is guessed from the area's width: Blender cannot tell
how much room the header's other buttons take). Appended to ``VIEW3D_HT_header`` (``quiet.swap`` keeps appended
items, so it shows in Full access, outside it and in the Client view alike). Object Mode only.
"""

from __future__ import annotations

import bpy

from ..core import pick as core
from . import build, logic

CHAR_PX = 7.0                     # a header character at UI scale 1 (Blender's 11 pt UI font, measured ~6.5–7.5)
OTHERS_PX = 620                   # the header's own buttons + Make + View whole + the row (Part … Top), UI scale 1


def _draw(self, context):
    area = context.area
    if area is None or area.type != "VIEW_3D" or context.mode != "OBJECT":
        return
    from . import prefs, pick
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
    part, chain, depth = got
    names = [o.get(build.PROP_NAME) or o.name for o in chain]
    scale = context.preferences.view.ui_scale
    room = (area.width / max(scale, 0.5) - OTHERS_PX) / CHAR_PX
    row = layout.row(align=True)
    for k, (i, text) in enumerate(core.crumbs(names, depth, int(room))):
        if k:
            row.label(text="›")
        if i < 0:
            row.label(text="…")
            continue
        op = row.operator("fresing.pick_crumb", text=text, depress=(i == depth))
        op.depth = i


def register() -> None:
    if not bpy.app.background:
        bpy.types.VIEW3D_HT_header.remove(_draw)
        bpy.types.VIEW3D_HT_header.append(_draw)


def unregister() -> None:
    try:
        bpy.types.VIEW3D_HT_header.remove(_draw)
    except Exception:  # noqa: BLE001
        pass
