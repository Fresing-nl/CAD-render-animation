"""The Outdoor tab's **Buildings** step (task 0630b), drawn by ``ui_maker_outdoor.draw`` with a terrain.

Top to bottom: Add building ▾ and Draw yard, the list (buildings, then yards; a click picks one), the picked one's
settings – a building: Floor level + Fit to the ground with its line, Place and Turn, Edit in the Workshop tab, Remove;
a yard: its surface, Fit, Remove – and **one message row that is always drawn** (the last change's words, else the
first problem, else "No problems": the panel stays still, CLAUDE.md 6). More adds every problem at the bottom. The
**Simple** page has Add building and the list only – a building is moved by dragging it in the view.
"""

from __future__ import annotations

from ..core.words import plural
from . import maker_site as MS
from . import ops_maker_site as OS
from . import ops_maker_water as OW
from . import ui_maker_generate
from . import units_fields as UF

TITLE = "Buildings"
SURFACE_ICONS = {"concrete": "MESH_PLANE", "asphalt": "MESH_PLANE", "gravel": "MESH_PLANE"}


def _box_title(col, number, title, state=""):
    from .ui_maker import _box_title as bt
    bt(col, number, title, state)


def _hint(layout, context, text):
    from .ui import hint
    hint(layout, context, text)


def counts(scene) -> str:
    b, y = MS.buildings(scene), MS.yards(scene)
    return " · ".join(plural(len(x), w) for x, w in ((b, "building"), (y, "yard")) if x) or "none yet"


def message(scene) -> tuple[str, bool]:
    text, bad = OS.said(scene)
    if text:
        return text, bad
    words = MS.problems(scene)
    return (words[0], True) if words else ("No problems", False)


def draw_list(col, scene) -> None:
    sid = scene.fresing.maker.site_pick
    lst = col.column(align=True)
    for b in MS.buildings(scene):
        op = lst.operator("fresing.site_pick", text=f"{b.name} · floor at {MS._show(b.level)}", icon="HOME",
                          depress=sid == b.stamp_id)
        op.sid = b.stamp_id
    for y in MS.yards(scene):
        op = lst.operator("fresing.site_pick", text=f"{MS.yard_name(y)} · {y['surface']}, {MS.yard_words(y)}",
                          icon="MESH_PLANE", depress=sid == f"yard {y['id']}")
        op.sid = f"yard {y['id']}"


def draw_building(box, context, b) -> None:
    scene = context.scene
    mk = scene.fresing.maker
    held = bool(MS.machines_in(scene, b))
    c = box.column(align=True)
    row = c.row(align=True)
    row.enabled = not held
    UF.prop(row, mk, "site_level")
    row = c.row(align=True)
    row.operator("fresing.site_fit", icon="TRIA_DOWN_BAR")
    row = c.row()                                        # always drawn: what the fit moved, or why the floor stays
    row.active = False
    row.label(text=MS.held_words(scene, b) if held
              else MS.FIT_WORDS.get(b.stamp_id, "The ground under it follows its floor"))
    c = box.column(align=True)
    row = c.row(align=True)
    UF.prop(row, mk, "site_x", text="X")
    UF.prop(row, mk, "site_y", text="Y")
    row = c.row(align=True)
    row.prop(mk, "site_turn")
    row.operator("fresing.site_turn", text="", icon="LOOP_FORWARDS").degrees = -15.0
    row.operator("fresing.site_turn", text="", icon="LOOP_BACK").degrees = 15.0
    box.operator("fresing.site_edit", icon="GREASEPENCIL")
    box.operator("fresing.site_remove", icon="TRASH")


def draw_yard(box, context, y) -> None:
    mk = context.scene.fresing.maker
    box.row(align=True).prop(mk, "site_surface", expand=True)
    box.operator("fresing.site_fit", icon="TRIA_DOWN_BAR")
    box.operator("fresing.site_remove", icon="TRASH")


def draw(col, context, number, more: bool) -> None:
    scene = context.scene
    _box_title(col, str(number), TITLE, counts(scene))
    row = col.row(align=True)
    row.scale_y = 1.3
    row.menu("FRESING_MT_site_add", icon="ADD")
    if more:
        row.operator("fresing.yard_draw", icon="MESH_PLANE",
                     depress=OW.running() and OW._TOOL.get("kind") == "YARD")
    ui_maker_generate.outdoors(col, context)             # task 0860b
    col.operator("fresing.area_workshop", icon="IPO_LINEAR")     # task 0860h: a pad under it and a road to its door
    _hint(col, context, "Drag a building in the view to move it; press R while you drag to turn it. The ground, its "
                        "doors' aprons and the plants follow when you let go.")
    draw_list(col, scene)
    if more:
        kind, it = MS.picked(scene)
        if it is not None:
            (draw_building if kind == "bld" else draw_yard)(col.box().column(), context, it)
    text, bad = message(scene)                          # always drawn: the panel stays still
    row = col.row()
    row.alert = bad
    row.active = bad or bool(OS.said(scene)[0])
    row.label(text=text[:90] + ("…" if len(text) > 90 else ""), icon="ERROR" if bad else "CHECKMARK")
    if more:
        for w in MS.problems(scene)[0 if OS.said(scene)[0] else 1:]:
            _hint(col, context, w)
