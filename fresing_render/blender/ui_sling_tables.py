"""Drawing the table window "Sling colours and sizes…" (task 0657c) – the operator's ``draw`` calls ``draw`` here.

Top to bottom, as the app's layout rules say: the table's name and where it came from, Open / Start from EN 1492, the
kind (round / web slings, chains, wire ropes), the list of rows (a refused row marked), the picked row's fields, the lengths, what is
refused (red) and what is only worth a look (grey), then Save to + Save and a line that always stands there for the
last answer (the panel stays still). A chain or rope row has as many lines of fields as a sling's: nothing moves with the
kind. A question (task 0833c) puts its answers in Save's own row.
"""

from __future__ import annotations

import textwrap

from ..core import sling_standard as SS
from . import ops_sling_tables as OT
from . import ui


def row_text(r) -> str:
    if r.diameter or r.grade:                        # a chain or a rope (task 0657e)
        bits = [SS.row_words(r).replace(" · ", "  ·  ")]
        bits += [f"{n} legs {w:g} t" for n, w in (("2", r.wll2), ("3–4", r.wll4)) if w]
        if r.colour:
            from .sling_tables import colour_words
            bits.append(f"{colour_words(r.colour)} tag")
        return "  ·  ".join(bits) + ("   ★ default" if r.default else "")
    bits = [SS.row_words(r).replace(" · ", "  ·  ", 1), f"{r.width:g} × {r.thickness:g} mm"]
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
    was = f"'{d.opened_name}' stays as it is"
    src = (f"A table of its own when saved – {was}" if d.separate else "A new table – not saved yet" if d.fresh else
           f"Version {d.std.version}" + (f" · {d.std.path}" if d.std.path else "") + " · saving makes it version "
           f"{d.next_version()}")
    lay.label(text=src)
    lay.separator()

    lay.row(align=True).prop(op, "kind", expand=True)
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
    fill = ctl.row(align=True)
    fill.enabled = not rows
    fill.operator("fresing.sling_table_fill", icon="PRESET")

    sel = d.row()
    col = lay.column(align=True)
    col.enabled = sel is not None
    col.label(text="The picked row" if sel is not None else "Pick a row to change it")
    a = col.row(align=True)
    a.prop(op, "row_wll")
    a.prop(op, "row_label")
    b = col.row(align=True)
    b.prop(op, "row_colour", text="Tag colour" if d.steel else "Colour")
    b.prop(op, "row_swatch", text="")
    c = col.row(align=True)
    e = col.row(align=True)
    if d.steel:
        c.prop(op, "row_diameter")
        if d.kind == "chain":
            c.prop(op, "row_grade", text="")
        e.prop(op, "row_wll2")
        e.prop(op, "row_wll4")
    else:
        c.prop(op, "row_width")
        c.prop(op, "row_thickness")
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
    ask = OT._S["ask"]
    big = lay.row(align=ask is not None)
    big.scale_y = 1.3
    if ask is None:
        big.enabled = not probs
        big.operator("fresing.sling_table_save", icon="FILE_TICK")
    else:
        names = {k: n for k, n, _t in OT.ANSWERS}
        for k in OT.QUESTIONS[ask["kind"]]:
            big.operator("fresing.sling_table_answer", text=names[k]).answer = k
    lines = (textwrap.wrap(OT._S["message"], ui._chars_per_line(context, 22), max_lines=2, placeholder=" …")
             + ["", ""])[:2]                          # always two lines: the page stays still
    msg = lay.column(align=True)
    msg.alert = OT._S["bad"]
    for t in lines:
        msg.label(text=t or " ")
