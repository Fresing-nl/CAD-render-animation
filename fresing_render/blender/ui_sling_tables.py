"""Drawing the table window "Sling colours and sizes…" (task 0657c) – the operator's ``draw`` calls ``draw`` here.

Top to bottom, as the app's layout rules say: the table's name and where it came from, Open / Start from EN 1492, the
kind (round / web slings), the list of rows (a refused row marked), the picked row's fields, the lengths, what is
refused (red) and what is only worth a look (grey), then Save to + Save and a line that always stands there for the
last answer (the panel stays still).
"""

from __future__ import annotations

from ..core import sling_standard as SS
from . import ops_sling_tables as OT


def row_text(r) -> str:
    colour = r.label or r.colour
    bits = [f"{r.wll:g} t", colour, f"{r.width:g} × {r.thickness:g} mm"]
    if r.eye:
        bits.append(f"eye {r.eye:g}")
    if r.stripes is not None:
        bits.append(f"{r.stripes} stripes")
    return "  ·  ".join(bits) + ("   ★ default" if r.default else "")


def draw(op, context) -> None:
    lay = op.layout
    d = OT.draft()
    top = lay.row(align=True)
    top.prop(op, "name")
    top.menu("FRESING_MT_sling_open", text="Open…", icon="FILE_FOLDER")
    top.operator("fresing.sling_table_new", icon="DUPLICATE")
    src = ("A new table – not saved yet" if d.fresh else
           f"Version {d.std.version}" + (f" · {d.std.path}" if d.std.path else "") + " · saving makes it version "
           f"{d.next_version()}")
    lay.label(text=src)
    lay.separator()

    lay.prop(op, "kind", expand=True)
    bad = d.bad_rows()
    box = lay.box()
    rows = d.rows()
    if not rows:
        box.label(text="No row of this kind yet: Add row.")
    for i, r in enumerate(rows):
        line = box.row(align=True)
        pick = line.operator("fresing.sling_table_pick", text=row_text(r), emboss=(i != d.sel),
                             icon="RADIOBUT_ON" if i == d.sel else "RADIOBUT_OFF")
        pick.index = i
        if i in bad:
            line.label(text="", icon="ERROR")
    ctl = lay.row(align=True)
    ctl.operator("fresing.sling_table_add", icon="ADD")
    ctl.operator("fresing.sling_table_remove", icon="REMOVE")

    sel = d.row()
    col = lay.column(align=True)
    col.enabled = sel is not None
    col.label(text="The picked row" if sel is not None else "Pick a row to change it")
    a = col.row(align=True)
    a.prop(op, "row_wll")
    a.prop(op, "row_label")
    b = col.row(align=True)
    b.prop(op, "row_colour")
    b.prop(op, "row_swatch", text="")
    c = col.row(align=True)
    c.prop(op, "row_width")
    c.prop(op, "row_thickness")
    e = col.row(align=True)
    e.prop(op, "row_eye")
    e.prop(op, "row_stripes")
    col.prop(op, "row_default")
    lay.prop(op, "lengths")

    probs = d.problems()
    warn = d.warnings()
    notes = lay.column(align=True)
    for t in probs[:6]:
        notes.alert = True
        notes.label(text=t, icon="ERROR")
    for t in warn[:4]:
        notes.label(text=t, icon="INFO")
    lay.separator()
    save = lay.row(align=True)
    save.prop(op, "save_to", text="Save to")
    big = lay.row()
    big.scale_y = 1.3
    big.enabled = not probs
    big.operator("fresing.sling_table_save", icon="FILE_TICK")
    msg = lay.row()
    msg.alert = bool(OT._S["message"]) and OT._S["message"].startswith(("Not saved", "No folder", "A table", "Pick"))
    msg.label(text=OT._S["message"] or " ")
