"""The Outdoor tab's **Roads** step (task 0629c), drawn by ``ui_maker_outdoor.draw`` with a terrain.

Top to bottom: Add road (a menu: the kind first, then the clicks in the view), the list of roads (a click picks one),
the picked road's settings – Kind, Width, Kerbs and pavements, Markings, Follow the ground, one of its points with its
height, the pin and Delete; More: kerb height, pavement width – and Remove, then **the message, two rows that are always drawn**:
the last change's words, else the picked road's first warning, else "No problems" (the panel stays still, CLAUDE.md 6).
More shows every warning at the bottom of the box.
"""

from __future__ import annotations

import textwrap

from . import ops_maker_roads as OR
from . import units_fields as UF

TITLE = "Roads"
ICON = "IPO_LINEAR"


def _hint(layout, context, text):
    from .ui import hint
    hint(layout, context, text)


def draw_settings(col, context, r, more: bool) -> None:
    mk = context.scene.fresing.maker
    big = r.kind == "motorway"                           # task 0629e: its lanes, lines and rails are what a motorway has
    ribbon = r.surface == "ribbon" and not big
    c = col.column(align=True)
    c.prop(mk, "road_kind", text="")
    row = c.row(align=True)
    if big:                                              # task 0629f
        row.prop(mk, "motorway_lanes")
    else:
        UF.prop(row, mk, "road_width")
    for up, down in OR.bridges_at(context.scene, r):
        row = c.row(align=True)
        row.label(text=f"Bridge over {down}" if up == r.id else f"Under {up}", icon="MOD_ARRAY")
        for action, icon in (("SWAP", "UV_SYNC_SELECT"), ("CROSSING", "X")):
            op = row.operator("fresing.road_bridge", text="", icon=icon)
            op.action, op.up, op.down = action, up, down
    c = col.column(align=True)
    c.enabled = ribbon                                   # a gravel track is painted: no kerbs, no lines
    c.prop(mk, "road_kerb")
    if more:
        sub = c.column(align=True)
        sub.active = r.kerb_h > 0
        UF.prop(sub, mk, "road_kerb_h")
        UF.prop(sub, mk, "road_walk")
    row = c.row(align=True)
    row.label(text="Lines")
    row.prop(mk, "road_markings", text="")
    c.prop(mk, "road_cycle")
    col.prop(mk, "road_follow")
    # one of its points: its height, the pin, Delete
    i = OR.point_of(context.scene, r)
    k = OR.end_of(r, i)
    joined = r.joins[k] if k is not None else ""
    c = col.column(align=True)
    row = c.row(align=True)
    row.prop(mk, "road_point", text=f"Point (of {len(r.points)})")
    row.operator("fresing.road_point_remove", text="", icon="X")
    row = c.row(align=True)
    row.active = not joined
    UF.prop(row, mk, "road_height", text=f"Height of {joined}"[:24] if joined else "Height")
    pinned = OR.pinned(context.scene, r, i)
    row.operator("fresing.road_pin", text="", icon="PINNED" if pinned else "UNPINNED", depress=pinned)


def draw_junction(col, context, j, more: bool) -> None:
    """The picked crossing's or roundabout's settings (task 0629d)."""
    mk = context.scene.fresing.maker
    col.row(align=True).prop(mk, "junction_kind", expand=True)
    c = col.column(align=True)
    if j.kind == "roundabout":
        UF.prop(c, mk, "junction_size")
        if more:
            UF.prop(c, mk, "junction_ring")
            UF.prop(c, mk, "junction_apron")
    if more:
        UF.prop(c, mk, "junction_corner")
    c = col.column(align=True)
    c.active = bool(j.country)                       # (a plain one has none of these)
    row = c.row(align=True)
    row.active = OR.town(context.scene, j)
    row.prop(mk, "junction_cycle")
    c.prop(mk, "junction_zebra")
    c.prop(mk, "junction_signs")
    if j.kind == "roundabout":
        c.prop(mk, "junction_plants")
        col.prop(mk, "junction_splitters")
    else:
        row = col.row(align=True)
        row.label(text="Stop lines")
        row.prop(mk, "junction_stops", text="")
    col.prop(mk, "junction_follow")
    UF.prop(col.column(align=True), mk, "junction_height", text="Height")


def draw_interchange(col, context, iv, more: bool) -> None:
    """The picked interchange's settings (task 0629e)."""
    mk = context.scene.fresing.maker
    alone = iv.form in OR.I.ALONE                         # (what a shape has no use for stays in its place, greyed out)
    c = col.column(align=True)
    c.prop(mk, "interchange_form", text="")
    c.operator("fresing.interchange_fits", icon="VIEWZOOM").place = False
    c = col.column(align=True)
    row = c.row(align=True)
    row.label(text="Made for")
    row.prop(mk, "interchange_speed", text="")
    c.prop(mk, "interchange_size")
    c.prop(mk, "interchange_turn")
    row = c.row(align=True)
    row.enabled = not alone
    row.prop(mk, "interchange_angle")
    c = col.column(align=True)
    c.prop(mk, "interchange_lanes")
    row = c.row(align=True)
    row.enabled = not alone
    if iv.form in OR.I.SIDE_ROAD:
        UF.prop(row, mk, "interchange_width2")
    else:
        row.prop(mk, "interchange_lanes2")
    if more:
        c = col.column(align=True)
        c.enabled = not alone
        c.prop(mk, "interchange_level", text="")
        c.prop(mk, "interchange_top", text="")
        c.prop(mk, "interchange_below", text="")
        UF.prop(c, mk, "interchange_up")
    col.prop(mk, "interchange_follow")
    UF.prop(col.column(align=True), mk, "interchange_height", text="Height")


def message(scene, r) -> tuple[str, bool]:
    """(the message row's words, red)."""
    text, bad = OR.said(scene)
    if text:
        return text, bad
    words = OR.problems(scene, r)
    return (words[0], True) if words else ("No problems", False)


def two_rows(text: str, width: int = 44) -> tuple[str, str]:
    """The message on two rows of the page, never cut in the middle of a row."""
    rows = textwrap.wrap(text, width) or [""]
    if len(rows) > 2:
        rows[1] = textwrap.shorten(" ".join(rows[1:]), width, placeholder=" …")
    return rows[0], rows[1] if len(rows) > 1 else ""


def draw(col, context, number, more: bool) -> None:
    from ..core.words import plural
    from .ui_maker import _box_title
    scene = context.scene
    rds, js = OR.MR.roads(scene), OR.MR.junctions(scene)
    _box_title(col, number, TITLE, plural(len(rds), "road") if rds else "")
    row = col.row(align=True)
    row.scale_y = 1.3
    row.menu("FRESING_MT_road_add", text="Add road", icon="ADD")
    row.operator("fresing.roundabout_draw", icon="MESH_CIRCLE")
    row = col.row(align=True)
    row.menu("FRESING_MT_interchange_add", icon="PMARKER")
    row = col.row(align=True)
    row.label(text="Country")
    row.prop(scene.fresing.maker, "road_country", text="")
    r, j, iv = OR.picked(scene), OR.picked_junction(scene), OR.picked_interchange(scene)
    ivs = OR.MR.interchanges(scene)
    if not rds and not js and not ivs:
        _hint(col, context, "Pick a kind, then click along the road in the view. Enter ends it.")
    else:
        _hint(col, context, "In the view: drag its middle or its edge, right click on the middle pins the height."
              if j is not None else "In the view: drag its middle, or the dot on a slip road for its size. Add road draws on from its ends."
              if iv is not None else "In the view: drag a point, press on the line to add one, X deletes, right click "
                                    "pins the height.")
        lst = col.column(align=True)
        for b in rds:
            op = lst.operator("fresing.road_pick", text=OR.label(b), icon=OR.ICONS.get(b.kind, ICON),
                              depress=r is not None and b.id == r.id)
            op.rid = b.id
        for b in js:
            op = lst.operator("fresing.road_pick", text=OR.label(b), depress=j is not None and b.id == j.id,
                              icon="MESH_CIRCLE" if b.kind == "roundabout" else "ADD")
            op.rid = b.id
        for b in ivs:
            lst.operator("fresing.road_pick", text=OR.label(b), icon="PMARKER",
                         depress=iv is not None and b.id == iv.id).rid = b.id
    if iv is not None:
        box = col.box().column()
        draw_interchange(box, context, iv, more)
        box.operator("fresing.interchange_remove", icon="TRASH")
    if j is not None:
        box = col.box().column()
        draw_junction(box, context, j, more)
        row = box.row()
        row.active = j.kind == "roundabout"              # a crossing goes with one of its roads
        row.operator("fresing.roundabout_remove", icon="TRASH")
    if r is not None:
        box = col.box().column()
        draw_settings(box, context, r, more)
        box.operator("fresing.road_remove", icon="TRASH")
    r = r or j or iv
    text, bad = message(scene, r)                       # two rows, always drawn: the panel stays still
    c = col.column(align=True)
    c.scale_y = 0.8
    c.alert = bad
    c.active = bad or bool(OR.said(scene)[0])
    first, second = two_rows(text)
    c.label(text=first, icon="ERROR" if bad else "CHECKMARK")
    c.label(text=second or " ", icon="BLANK1")
    if more and r is not None:
        for w in OR.problems(scene, r):
            _hint(col, context, w)
