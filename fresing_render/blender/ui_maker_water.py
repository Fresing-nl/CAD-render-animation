"""The Outdoor tab's **Water** step (task 0631c), drawn by ``ui_maker_outdoor.draw`` with a terrain.

Top to bottom: the three tools in one row (Draw a pond · Draw a river · Fill a lake), the line that says where the sea
is with a button that opens 5 Scene & Render > Background & surroundings (lead item L6 – one sea, set there), the list
of the terrain's ponds, lakes and rivers (a click picks one), the picked one's settings (a lake: its level and Drag the
level; a pond: level, depth, More: banks, berm, dig; a river: level, width, depth, More: banks, then its drops, ``ui_maker_falls``) and Remove, and **one
message row that is always drawn** – the last change's words, else the picked body's first warning, else "No problems"
(the panel stays still, CLAUDE.md 6). More shows every warning at the bottom of the box.
"""

from __future__ import annotations

from ..core import water as W
from . import ops_maker_water as OW
from . import ui_maker_falls
from . import units_fields as UF

TITLE = "Water"
ICON = "MOD_OCEAN"
SEA_PANEL = "FRESING_PT_scene"     # 5 Scene & Render: its Background & surroundings rows hold the sea


def _box_title(col, number, title, state=""):
    from .ui_maker import _box_title as bt
    bt(col, number, title, state)


def _hint(layout, context, text):
    from .ui import hint
    hint(layout, context, text)


def _tool(row, kind, text, icon):
    op = row.operator("fresing.water_draw", text=text, icon=icon,
                      depress=OW.running() and getattr(OW._TOOL.get("op"), "kind", "") == kind)
    op.kind = kind


def draw_settings(col, context, st, more: bool) -> None:
    mk = context.scene.fresing.maker
    c = col.column(align=True)
    if isinstance(st, W.Lake):
        row = c.row(align=True)
        UF.prop(row, mk, "water_level")
        row.operator("fresing.water_level_drag", text="", icon="ARROW_LEFTRIGHT")
    elif isinstance(st, W.Pond):
        row = c.row(align=True)
        UF.prop(row, mk, "water_level")
        row.operator("fresing.water_level_drag", text="", icon="ARROW_LEFTRIGHT")
        UF.prop(c, mk, "water_depth")
        if more:
            c.prop(mk, "water_bank")
            UF.prop(c, mk, "water_berm")
            c.prop(mk, "water_dig")
    else:
        UF.prop(c, mk, "water_level", text="Level at its start")
        UF.prop(c, mk, "water_width")
        UF.prop(c, mk, "water_depth")
        if more:
            c.prop(mk, "water_bank")
        ui_maker_falls.draw(col, context, st, more)          # task 0850b: where it drops, what stands there


def message(scene, st) -> tuple[str, bool]:
    """(the message row's words, red): the last change's, else the picked body's first warning, else all's."""
    text, bad = OW.said(scene)
    if text:
        return text, bad
    words = OW.problems(scene, st) if st is not None else OW.problems(scene)
    if words:
        return words[0], True
    if isinstance(st, W.River) and (text := ui_maker_falls.message(scene, st)):
        return text, False
    return "No problems", False


def draw(col, context, number, more: bool) -> None:
    scene = context.scene
    bodies = OW.bodies(scene)
    _box_title(col, str(number), TITLE, OW.counts(scene) or "no water yet")
    row = col.row(align=True)
    row.scale_y = 1.3
    _tool(row, "POND", "Pond", "MESH_CIRCLE")
    _tool(row, "RIVER", "River", "MOD_OCEAN")
    _tool(row, "LAKE", "Lake", "MOD_FLUIDSIM")
    if not bodies:
        _hint(col, context, "Pond: click its outline in the view. River: click along its way, downstream, Enter ends. "
                            "Lake: click in a hollow of the ground.")
    words, has_sea = OW.sea_words(scene)                 # always drawn: where the sea is (L6: one sea, set there)
    row = col.row(align=True)
    row.active = has_sea
    row.label(text="Sea: " + ("yes" if has_sea else "none"), icon="WORLD")
    op = row.operator("fresing.next_go", text="Background & surroundings", icon="TRIA_RIGHT")
    op.panel = SEA_PANEL
    if more:
        _hint(col, context, words)
    st = OW.picked(scene)
    if bodies:
        lst = col.column(align=True)
        for b in bodies:
            op = lst.operator("fresing.water_pick", text=OW.label(b), icon=OW.ICONS.get(b.KIND, "MOD_OCEAN"),
                              depress=st is not None and b.id == st.id)
            op.sid = b.id
    if st is not None:
        box = col.box().column()
        draw_settings(box, context, st, more)
        box.operator("fresing.water_remove", text="Remove the river" if isinstance(st, W.River) else "Remove", icon="TRASH")
    text, bad = message(scene, st)                      # always drawn: the panel stays still
    row = col.row()
    row.alert = bad
    row.active = bad or bool(OW.said(scene)[0])
    row.label(text=text[:90] + ("…" if len(text) > 90 else ""), icon="ERROR" if bad else "CHECKMARK")
    if more:
        rest = (OW.problems(scene, st) if st is not None else OW.problems(scene))[1:]
        for w in rest:
            _hint(col, context, w)
