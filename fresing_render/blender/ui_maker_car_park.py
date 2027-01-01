"""The Outdoor tab's **Car parks** step (task 0895c), drawn by ``ui_maker_outdoor`` with and without a terrain.

Top to bottom: Add car park ▾ and Draw, Slots here…, the list, the picked one's settings (Simple: for whom, bays, size, how full; More: everything
else) and one message row that is always drawn, so the panel stays still."""

from __future__ import annotations

from ..core import car_parks as C
from ..core.words import plural
from . import maker_car_park as M
from . import ops_maker_car_park as OC
from . import ops_maker_water as OW
from . import units_fields as UF

TITLE = "Car parks"


def _tool(row, kind, icon, text=None):
    kw = {"text": text} if text else {}
    row.operator("fresing.car_park_draw", icon=icon, depress=OW.running() and OW._TOOL.get("kind") == f"PARK {kind}",
                 **({"text": OC.FRESING_OT_car_park_draw.bl_label} | kw)).kind = kind


def message(scene, probs) -> tuple:
    text, bad = M.said(scene)
    if text:
        return text, bad
    return (probs[0], True) if probs else ("No problems", False)


def draw_settings(box, mk, s, more: bool) -> None:
    kind = s["kind"]
    c = box.column(align=True)
    if kind != "storeys":
        c.row(align=True).prop(mk, "car_park_use", expand=True)
        c.row(align=True).prop(mk, "car_park_angle", expand=True)
    else:
        c.prop(mk, "car_park_floors")
        c.row(align=True).prop(mk, "car_park_ramp", expand=True)
    row = box.row(align=True)
    row.prop(mk, "car_park_fill", slider=True)
    row.operator("fresing.car_park_shuffle", text="", icon="FILE_REFRESH")
    if kind != "own":
        c = box.column(align=True)
        row = c.row(align=True)
        UF.prop(row, mk, "car_park_length")
        if kind == "yard":
            UF.prop(row, mk, "car_park_width")
        else:
            row.prop(mk, "car_park_modules")
        row = c.row(align=True)
        UF.prop(row, mk, "car_park_x", text="X")
        UF.prop(row, mk, "car_park_y", text="Y")
        c.prop(mk, "car_park_turn")
    if more:
        c = box.column(align=True)
        row = c.row(align=True)
        row.prop(mk, "car_park_accessible")
        row.prop(mk, "car_park_charging")
        g = box.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
        for k in ("trees", "lamps", "barriers", "arrows"):
            if k == "arrows" or kind == "yard" or kind == "storeys" and k != "trees":
                g.prop(mk, f"car_park_{k}")
        if kind == "yard":
            box.row(align=True).prop(mk, "car_park_surface", expand=True)
        if kind != "storeys":
            _tool(box.row(), "GATE", "IMPORT", "Move the way in")
    box.operator("fresing.car_park_remove", icon="TRASH")


def draw(col, context, number, more: bool) -> None:
    from .ui_maker_site import _box_title, _hint
    scene = context.scene
    parks = M.parks(scene)
    _box_title(col, str(number), TITLE, plural(len(parks), "car park") if parks else "none yet")
    row = col.row(align=True)
    row.scale_y = 1.3
    row.menu("FRESING_MT_car_park_add", icon="ADD")
    _tool(row, "DRAW", "GREASEPENCIL", "Draw…")
    _tool(col.row(), "SURFACE", "MESH_GRID", "Slots here…")
    _hint(col, context, "Slots here… lays bays and lanes on a deck, floor or yard of your own model: click it, then where one comes in.")
    at = M.picked(scene)
    lst = col.column(align=True)
    for s in parks:
        try:
            p = M.plan(s)
            text = f"{M.name_of(s)} · {plural(len(p.bays), 'bay')}, {len(C.standing(p))} taken"
        except C.ParkError:
            text = M.name_of(s)
        lst.operator("fresing.car_park_pick", text=text, icon="HOME" if s["kind"] == "storeys" else "AUTO", depress=at is not None and s["id"] == at["id"]).pid = s["id"]
    if at is not None:
        draw_settings(col.box().column(), scene.fresing.maker, at, more)
    probs = M.problems(scene)
    text, bad = message(scene, probs)
    row = col.row()
    row.alert = bad
    row.active = bad or bool(M.said(scene)[0])
    row.label(text=text[:90] + ("…" if len(text) > 90 else ""), icon="ERROR" if bad else "CHECKMARK")
