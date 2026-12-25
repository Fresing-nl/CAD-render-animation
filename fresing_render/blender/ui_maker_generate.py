"""The **Generate…** page (task 0860b): on the Workshop tab's Simple page and in the Outdoor tab's step Buildings. The work is
``ops_maker_generate.py``.

Closed it is one button. Open, from top to bottom: which hall is meant (Outdoor), seven kinds as tiles with a picture, the
size, the fold **Hold what matters**, the number and the blue **Generate**, then Again | Back and Only the looks | Only the
things, the detail, and one line that is always drawn – what was made, and what was asked for and did not fit.
"""

from __future__ import annotations

import os

import bpy

from ..core import workshop_gen as G
from ..core import workshop_kinds as K
from . import maker_site as MS
from . import maker_workshop as MW
from . import ops_maker_generate as OG
from . import units_fields as UF

COLUMNS = 4
TILE = 3.7                                  # the picture's size (in icons' heights)
SHORT = {"small": "Small shop", "machine": "Machine", "fabrication": "Fabrication", "assembly": "Assembly",
         "shipyard": "Shipyard"}            # the names that fit under a tile (the tooltip has the whole name)
FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "generator")
_PICTURES: dict = {"coll": None}


def picture_file(kind: str) -> str:
    return os.path.join(FOLDER, kind + ".jpg")


def picture(kind: str) -> int:
    """The icon id of a kind's tile (0 in a background run, or when the picture cannot be read)."""
    if bpy.app.background:
        return 0
    try:
        from bpy.utils import previews
        if _PICTURES["coll"] is None:
            _PICTURES["coll"] = previews.new()
        coll = _PICTURES["coll"]
        pv = coll.get(kind) or coll.load(kind, picture_file(kind), "IMAGE")
        return pv.icon_id
    except Exception:  # noqa: BLE001 – the name is under it
        return 0


def _tiles(col) -> None:
    grid = col.grid_flow(row_major=True, columns=COLUMNS, even_columns=True, even_rows=True, align=False)
    for k in K.ORDER:
        cell = grid.column(align=True)
        icon = picture(k)
        if icon:
            cell.template_icon(icon_value=icon, scale=TILE)
        cell.operator("fresing.ws_generate_kind", text=SHORT.get(k, K.table()[k]["words"]),
                      depress=OG.FORM["kind"] == k).kind = k


def _wishes(col, f) -> None:
    for w in G.WISHES:
        if w.key in ("length", "width"):
            continue
        row = col.split(factor=0.42, align=True)
        if w.what in ("choice", "tick", "crane"):
            row.label(text=w.words)
            right = row.row(align=True)
            right.prop(f, "w_" + w.key, text="")
            if w.what == "crane" and f.w_crane == "TONNES":
                UF.prop(right, f, "crane_t", text="")
            continue
        row.prop(f, "h_" + w.key)
        right = row.row(align=True)
        if getattr(f, "h_" + w.key):
            UF.prop(right, f, "w_" + w.key, text="")
        else:
            right.active = False
            right.label(text=OG.AS_IT_COMES)


def _which(col, scene) -> None:
    """Outdoors: the hall that is meant (the row is always there)."""
    b = OG.target(scene)
    row = col.row(align=True)
    if b is None:
        row.label(text="A further hall beside the others" if MS.buildings(scene) else "The first hall", icon="ADD")
        return
    row.label(text=b.name, icon="HOME")
    row.operator("fresing.ws_generate_new", icon="ADD")


def body(col, context) -> None:
    from .ui import fold, wrap
    scene = context.scene
    f = OG.form(context)
    OG._fill(scene)
    row = col.row(align=True)
    row.label(text="Generate a workshop")
    row.operator("fresing.ws_generate_page", text="", icon="X", emboss=False)
    if OG.outdoor(scene):
        _which(col, scene)
    _tiles(col)
    col.row(align=True).prop(f, "size", expand=True)
    c = col.column(align=True)
    c.enabled = f.size == OG.TYPED
    UF.prop(c, f, "length")
    UF.prop(c, f, "width")
    inner = fold(col, "FRESING_FOLD_maker_generate", "Hold what matters", state=OG.held_words())
    if inner is not None:
        _wishes(inner.column(align=False), f)
    row = col.row(align=True)
    row.prop(f, "number")
    row = col.row()
    row.scale_y = 1.4
    row.operator("fresing.ws_generate", icon="HOME", depress=True)
    c = col.column(align=True)
    row = c.row(align=True)
    row.operator("fresing.ws_generate_again", text="Again", icon="FILE_REFRESH").what = "everything"
    row.operator("fresing.ws_generate_back", icon="LOOP_BACK")
    row = c.row(align=True)
    row.operator("fresing.ws_generate_again", text="Only the looks").what = "looks"
    row.operator("fresing.ws_generate_again", text="Only the things").what = "things"
    col.row(align=True).prop(scene.fresing.maker, "detail", expand=True)
    text, bad = OG.said(scene)
    out = wrap(col, context, text or _stands(scene))       # last: it may take more lines without moving a button
    out.alert = bad
    out.active = bool(text)


def _stands(scene) -> str:
    if OG.hall(scene) is not None:
        return "It is an ordinary workshop: change it in More."
    if OG.target(scene) is not None:
        return "Generate replaces the workshop that is there."
    if MW.machine_roots(scene) and not MS.buildings(scene):
        return "The workshop will stand round your machine."
    return "Pick a kind and press Generate."


def simple(layout, context) -> bool:
    """The Workshop tab's Simple page: the one button, or the page (True: the rest of the Simple page is not drawn)."""
    if OG.OPEN["on"]:
        body(layout.box().column(), context)
        return True
    row = layout.row()
    row.scale_y = 1.3
    row.operator("fresing.ws_generate_page", icon="SHADERFX")
    return False


def outdoors(col, context) -> None:
    """The Outdoor tab's step Buildings: the same button and page under Add building."""
    if OG.OPEN["on"]:
        body(col.box().column(), context)
    else:
        col.operator("fresing.ws_generate_page", icon="SHADERFX")
