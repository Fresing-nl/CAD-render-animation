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
    ribbon = r.surface == "ribbon"
    c = col.column(align=True)
    c.prop(mk, "road_kind", text="")
    UF.prop(c, mk, "road_width")
    c = col.column(align=True)
    c.active = ribbon                                    # a gravel track is painted: no kerbs, no lines
    c.prop(mk, "road_kerb")
    if more:
        sub = c.column(align=True)
        sub.active = r.kerb_h > 0
        UF.prop(sub, mk, "road_kerb_h")
        UF.prop(sub, mk, "road_walk")
    row = c.row(align=True)
    row.label(text="Lines")
    row.prop(mk, "road_markings", text="")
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
    pinned = i in dict(r.pins) and not joined
    row.operator("fresing.road_pin", text="", icon="PINNED" if pinned else "UNPINNED", depress=pinned)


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
    rds = OR.MR.roads(scene)
    _box_title(col, number, TITLE, plural(len(rds), "road") if rds else "")
    row = col.row()
    row.scale_y = 1.3
    row.menu("FRESING_MT_road_add", text="Add road", icon="ADD")
    r = OR.picked(scene)
    if not rds:
        _hint(col, context, "Pick a kind, then click along the road in the view. Enter ends it.")
    else:
        _hint(col, context, "In the view: drag a point, press on the line to add one, X deletes, right click pins "
                            "the height.")
        lst = col.column(align=True)
        for b in rds:
            op = lst.operator("fresing.road_pick", text=OR.label(b), icon=OR.ICONS.get(b.kind, ICON),
                              depress=r is not None and b.id == r.id)
            op.rid = b.id
    if r is not None:
        box = col.box().column()
        draw_settings(box, context, r, more)
        box.operator("fresing.road_remove", icon="TRASH")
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
