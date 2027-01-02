"""The Outdoor tab's **Generate a yard, quay or field…** (above step 1) and its step **Surfaces, quays, fences** (task 0860h). The
work is ``ops_maker_area.py`` and ``maker_area.py``.

The Generate page, closed: one button. Open, from top to bottom: three kinds as tiles with a picture, the size, the fold **Hold
what matters**, Keep my workshop, the number and the blue **Generate**, Again | Back, and one line that is always drawn.
"""

from __future__ import annotations

import os

import bpy

from ..core import area_gen as G
from ..core.words import plural
from . import ops_maker_area as OA
from . import ops_maker_water as OW
from . import units_fields as UF

TITLE = "Surfaces, quays, fences"
TILE = 5.0
SHORT = {"yard": "Yard", "quay": "Quay", "field": "Field"}
_PICTURES: dict = {"coll": None}


def picture_file(kind: str) -> str:
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "generator", f"area_{kind}.jpg")


def picture(kind: str) -> int:
    """The icon id of a kind's tile (0 in a background run, or when the picture cannot be read)."""
    if bpy.app.background:
        return 0
    try:
        from bpy.utils import previews
        if _PICTURES["coll"] is None:
            _PICTURES["coll"] = previews.new()
        coll = _PICTURES["coll"]
        return (coll.get(kind) or coll.load(kind, picture_file(kind), "IMAGE")).icon_id
    except Exception:  # noqa: BLE001 – the name is under it
        return 0


def free_pictures() -> None:
    if _PICTURES["coll"] is not None:
        from bpy.utils import previews
        previews.remove(_PICTURES["coll"])
        _PICTURES["coll"] = None


def generate(layout, context) -> None:
    if not OA.OPEN["on"]:
        row = layout.row()
        row.scale_y = 1.3
        row.operator("fresing.area_page", icon="SHADERFX")
        return
    from .ui import fold, wrap
    scene = context.scene
    mk = scene.fresing.maker
    OA._fill(scene)
    col = layout.box().column()
    row = col.row(align=True)
    row.label(text="Generate a place round your machine")
    row.operator("fresing.area_page", text="", icon="X", emboss=False)
    grid = col.grid_flow(row_major=True, columns=3, even_columns=True, even_rows=True, align=False)
    for k in G.KINDS:
        cell = grid.column(align=True)
        icon = picture(k)
        if icon:
            cell.template_icon(icon_value=icon, scale=TILE)
        cell.operator("fresing.area_kind", text=SHORT[k], depress=OA.FORM["kind"] == k).kind = k
    col.row(align=True).prop(mk, "area_size", expand=True)
    col.prop(mk, "area_busy", slider=True)
    inner = fold(col, "FRESING_FOLD_maker_area", "Hold what matters", state=OA.held_words())
    if inner is not None:
        c = inner.column(align=False)
        for w in G.wishes(OA.FORM["kind"]):
            row = c.split(factor=0.42, align=True)
            row.label(text=w.words)
            row.prop(mk, "area_w_" + w.key, text="")
    row = col.row()
    from . import maker_area as M
    row.active = bool(M.own_buildings(scene))              # always drawn: the page stays still
    row.prop(mk, "area_keep")
    col.row(align=True).prop(mk, "area_number")
    row = col.row()
    row.scale_y = 1.4
    row.operator("fresing.area_generate", icon="WORLD", depress=True)
    row = col.row(align=True)
    row.operator("fresing.area_again", icon="FILE_REFRESH")
    row.operator("fresing.area_back", icon="LOOP_BACK")
    text, bad = OA.SAID["text"], OA.SAID["bad"]
    out = wrap(col, context, text or _stands(scene))       # last: it may take more lines without moving a button
    out.alert = bad
    out.active = bool(text)


def _stands(scene) -> str:
    from . import build, maker_area as M
    if M.record(scene) is not None:
        return "It is made of ordinary pieces: change each in the steps below."
    if build.model_roots(scene):
        return "Your machine stays where it stands; the place is laid round it."
    return "Pick a kind and press Generate."


def _tool(row, kind, icon, text) -> None:
    row.operator("fresing.area_draw", text=text, icon=icon, depress=OW.running() and OW._TOOL.get("kind") == f"AREA {kind}").kind = kind


def draw_settings(col, mk, st, more: bool) -> None:
    c = col.column(align=True)
    if st.KIND == "surface":
        c.row(align=True).prop(mk, "area_surface", expand=True)
        c.prop(mk, "area_edge")
        if more:
            c.prop(mk, "area_drain")
        UF.prop(c, mk, "area_z")
    elif st.KIND == "ground_pad":
        UF.prop(c, mk, "area_z")
    elif st.KIND == "quay":
        c.row(align=True).prop(mk, "area_wall", expand=True)
        for k in ("top", "level", "depth") + (("bollards", "fenders", "ladders") if more else ()):
            UF.prop(c, mk, "area_" + k)
    else:
        c.row(align=True).prop(mk, "area_style", expand=True)
        UF.prop(c, mk, "area_height")
        row = col.row(align=True)
        _tool(row, "GATE", "IMPORT", "Gate…")
        row.operator("fresing.area_no_gates", text="No gates", icon="X")
    row = col.row(align=True)
    _tool(row, "MOVE", "EMPTY_ARROWS", "Move…")
    row.operator("fresing.area_turn", icon="FILE_REFRESH")
    row.operator("fresing.area_remove", icon="TRASH")


def draw(col, context, number, more: bool) -> None:
    from .ui_maker_site import _box_title, _hint
    from . import maker_area as M
    scene = context.scene
    rows = OA.rows(scene)
    _box_title(col, str(number), TITLE, plural(len(rows), "piece") if rows else "none yet")
    row = col.row(align=True)
    row.scale_y = 1.3
    _tool(row, "SURFACE", "MESH_PLANE", "Surface…")
    _tool(row, "QUAY", "MOD_OCEAN", "Quay…")
    _tool(row, "FENCE", "MOD_LATTICE", "Fence…")
    if not rows:
        _hint(col, context, "Draw a paved surface, a quay wall or a fence with clicks on the ground.")
    pid = scene.fresing.maker.area_pick
    at = next((st for st in rows if st.id == pid), None)
    lst = col.column(align=True)
    for st, label in zip(rows, OA.labels(rows)):
        lst.operator("fresing.area_pick", text=label, icon=OA.KIND_ICONS[st.KIND], depress=st.id == pid).pid = st.id
    if at is not None:
        draw_settings(col.box().column(), scene.fresing.maker, at, more)
    text, bad = OA.PSAID["text"], OA.PSAID["bad"]
    if not text and at is not None:
        probs = M.problems(scene, at.id)
        text, bad = (probs[0], True) if probs else ("", False)
    row = col.row()                                       # always drawn: the panel stays still
    row.alert = bad
    row.active = bool(text)
    text = text or "No problems"
    row.label(text=text[:90] + ("…" if len(text) > 90 else ""), icon="ERROR" if bad else "CHECKMARK")
