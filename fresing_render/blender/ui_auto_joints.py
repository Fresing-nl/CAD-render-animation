"""The page of the Find joints window (task 0754) and its button in 4 Motion > Joints. The state is in
``auto_joints.py``; this module only draws it."""

from __future__ import annotations

from ..core import auto_joints as AJ
from ..core import find_joints as F
from ..core.words import plural
from . import auto_joints as A
from .ops_free_way import tick
from .ui import fold, gap, hint, wrap

KIND_ICONS = {F.BALL: "MESH_UVSPHERE", AJ.SLIDE: "EMPTY_SINGLE_ARROW", AJ.TURN: "CON_ROTLIKE", AJ.CYLINDER: "MESH_CYLINDER",
              AJ.MECHANISM: "LINKED"}
PER_PAGE = 30                       # rows drawn at once: a big model gives hundreds
_PAGE = [0]


def button(layout) -> None:
    """The one button in 4 Motion > Joints."""
    layout.operator("fresing.find_joints", icon="VIEWZOOM", text="Find joints…")


def turn(by: int) -> None:
    _PAGE[0] = max(0, _PAGE[0] + by)


def groups(rows: list) -> list:
    """The rows in order; rows that are answers for one place together."""
    out, seen = [], set()
    for r in rows:
        if r.id in seen:
            continue
        g = [r]
        seen.add(r.id)
        for x in g:                                    # (grows while it is read: a chain of alternatives)
            for o in rows:
                if o.id not in seen and F.linked(x, o):
                    g.append(o)
                    seen.add(o.id)
        out.append(g)
    return out


def draw(layout, context) -> None:
    if A.running():
        row = layout.row(align=True)
        row.label(text=A.text(), icon="VIEWZOOM")
        row.operator("fresing.find_joints_stop", icon="CANCEL")
        hint(layout, context, "The joints are found. Stop shows the list with what is known so far." if A.measuring()
             else "You can go on in the main window. The list comes here when it is done.")
        return
    wrap(layout, context, A.text() or "Press Look at the whole model", icon="ERROR" if A.state() == "failed" else "NONE",
         alert=A.state() == "failed")
    if A.looked_at():
        hint(layout, context, A.looked_at())
    row = layout.row(align=True)
    row.operator("fresing.find_joints_look", text="Look at the whole model", icon="FILE_REFRESH").whole = True
    row.operator("fresing.find_joints_look", text="Look at the selection", icon="RESTRICT_SELECT_OFF").whole = False
    rows = A.rows()
    names = A.there()
    if names:
        hint(layout, context, "Already in the project, not proposed again: " + ", ".join(names[:4])
             + (f" and {len(names) - 4} more" if len(names) > 4 else ""))
    if not rows:
        _loose(layout, context)
        return
    gap(layout)
    row = layout.row(align=True)
    row.label(text="Tick what is right:")
    row.operator("fresing.find_joints_tick_all", text="All", icon="CHECKBOX_HLT").on = True
    row.operator("fresing.find_joints_tick_all", text="None", icon="CHECKBOX_DEHLT").on = False
    hint(layout, context, "Arrows on the model: green = ticked, yellow = ticked, with a doubt, red = not ticked. A ring "
                          "turns, a straight arrow slides. Click a row to see its parts.")
    gs = groups(rows)
    pages = max(1, -(-len(gs) // PER_PAGE))
    _PAGE[0] = min(_PAGE[0], pages - 1)
    at = _PAGE[0] * PER_PAGE
    for g in gs[at:at + PER_PAGE]:
        box = layout.box()
        if len(g) == 1:
            _row(box, context, g[0])
            continue
        hint(box, context, f"{plural(len(g), 'answer')} for one place: tick the right one")
        cols = box.row()
        side = int(_width(context) * (1.0 - 1.0 / len(g)))        # the texts wrap at a column's width
        for r in g:
            _row(cols.column(), context, r, side)
    if pages > 1:
        row = layout.row(align=True)
        a = row.row(align=True)
        a.enabled = _PAGE[0] > 0
        a.operator("fresing.find_joints_page", text="Before", icon="TRIA_LEFT").back = True
        row.label(text=f"Page {_PAGE[0] + 1} of {pages}")
        b = row.row(align=True)
        b.enabled = _PAGE[0] < pages - 1
        b.operator("fresing.find_joints_page", text="Next", icon="TRIA_RIGHT").back = False
    _loose(layout, context)
    gap(layout)
    row = layout.row()
    row.alignment = "LEFT"
    tick(row, "limits", "Set these ways as the limits")
    sub = row.row()
    sub.enabled = A.OPTIONS["limits"]
    tick(sub, "leave", "Leave 5 mm")
    hint(layout, context, F.LIMITS_NOTE)


def _loose(layout, context) -> None:
    """What the finder could not place: the parts that touch nothing."""
    rows = A.loose()
    if not rows:
        return
    gap(layout)
    body = fold(layout, "find_loose", F.loose_title(rows), icon="QUESTION", closed=False)
    if not body:
        return
    hint(body, context, F.LOOSE_NOTE)
    for r in rows[:F.LOOSE_SHOWN]:
        row = body.row(align=True)
        row.alignment = "LEFT" if A.picked() != r.id else "EXPAND"
        row.operator("fresing.find_joints_show", text=r.title(), icon="OBJECT_DATA", emboss=A.picked() == r.id,
                     depress=A.picked() == r.id).row = r.id
        hint(body, context, r.about(), inset=16)
    if len(rows) > F.LOOSE_SHOWN:
        hint(body, context, f"and {plural(len(rows) - F.LOOSE_SHOWN, 'more like these', 'more like these')}")


def _width(context) -> float:
    region = getattr(context, "region", None)
    return (getattr(region, "width", 0) or 400) / (context.preferences.system.ui_scale or 1.0)


def _row(box, context, r, side: int = 0) -> None:
    row = box.row(align=True)
    row.operator("fresing.find_joints_tick", text="", emboss=False,
                 icon="CHECKBOX_HLT" if r.ticked else "CHECKBOX_DEHLT").row = r.id
    show = row.row(align=True)
    show.alignment = "LEFT" if A.picked() != r.id else "EXPAND"
    show.operator("fresing.find_joints_show", text=r.title(), icon=KIND_ICONS.get(r.kind, "CON_ROTLIKE"),
                  emboss=A.picked() == r.id, depress=A.picked() == r.id).row = r.id
    hint(box, context, f"{r.about()} · {r.why}", inset=16 + side)
    w = A.way(r.id)
    if w is not None:
        hint(box, context, f"Goes {w.text(A.gap())}", inset=16 + side)
    if r.doubts:
        wrap(box, context, f"Doubt: {r.doubts}", icon="ERROR", inset=16 + side)
