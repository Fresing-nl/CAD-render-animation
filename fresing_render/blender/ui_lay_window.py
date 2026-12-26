"""The "Lay line" window's page (task 0532e): the cable, its stations from the carousel to the sea, what is wrong between
which two, the water, the lengths, and Make the cable. The list and the check are ``lay_window.py``'s; every row and
button here only reads them.

What does not apply now stays in its place, grey (CLAUDE.md, "the panel stays still"): the water rows while the line does
not end in the sea, the picked row's buttons while none is picked, "Add the missing station" while none is missing; the
check's sentence keeps its three lines. **The second end's block** (task 0532g) is there while its quadrant has a row, and
then always whole: three rows and two lines of words, "–" for what is not known yet.
"""

from __future__ import annotations

import textwrap

from ..core import lay_list as L
from ..core import offshore_units as U
from ..core import units_text as ut
from . import lay_window as W, units_fields as UF
from .ui import _chars_per_line, big, gap, hint, primary, wrap

ICONS = {L.SPOOL: "MESH_TORUS", L.START: "EMPTY_SINGLE_ARROW", L.TENSIONER: "SNAP_MIDPOINT", L.SHEAVE: "MESH_CIRCLE",
         L.ROLLER: "MESH_CYLINDER", L.CHUTE: "SPHERECURVE", L.END: "PINNED", L.SEA: "MOD_OCEAN",
         L.SECOND: "SPHERECURVE"}
MIN_ROWS = 6                            # the list keeps this height at least
SAYS = 3                                # … and the check's sentence this many lines
SECOND_SAYS = 2                         # … and what is said of the second end this many
ADD_SECOND = "Add as the second end's quadrant"
NONE = "–"                              # a number nobody knows yet
MARK = [None]                           # a button (its operator id) drawn red: the real-app test finds it by it
LIST = 0.60                             # the station's share of a row; bend and pull take the rest


def view(scene) -> dict:
    """What the page shows, as plain data (a test reads it): {"rows": [(number, icon, text, bend, bend low, pull, marked,
    picked)], "sentence", "state" ("ok" | "tight": it can be made but bends tighter than
    allowed somewhere | "wrong" | "wait"), "add": a fix button's text or "", "lengths", "short",
    "sea": the line ends there, "drawn", "changed", "note", "second": the second end's quadrant (``_second_view``) or
    None}."""
    p = W.plan(scene)
    got = W.check(scene, p)
    fault = got.fault
    marked = set(fault.rows) if fault is not None and not fault.wait else set()
    numbers = W.station_numbers(scene, p) if fault is None else {}
    rows = []
    for i, row in enumerate(p.rows):
        n = numbers.get(i)
        bend = pull = NONE
        if n is not None and n["r"] is not None:
            bend = "R " + U.show("bend", n["r"])
        elif fault is None and not (n is not None and n.get("passed")):     # (the second end has run past it: nothing there)
            bend = "straight" if row.kind != L.SEA else NONE
        if n is not None and n["pull"] is not None:
            pull = U.show("tension", n["pull"])
        rows.append((i + 1, ICONS.get(row.kind, "DOT"), _text(row), bend, bool(n and n["low"]), pull, i in marked,
                     i == p.picked))
    lengths, short = L.reel_words(got.total, got.reel) if fault is None else ("Route  –", False)
    if fault is None:
        sentence, state = L.ok_words(p.rows, got.low), "tight" if got.low else "ok"
    else:
        sentence, state = fault.text, "wait" if fault.wait else "wrong"
    return {"rows": rows, "sentence": sentence, "state": state, "add": f"Add '{fault.add[1]}' there" if fault is not None
            and fault.add is not None else "", "lengths": lengths, "short": short, "sea": bool(p.rows) and
            p.rows[-1].kind == L.SEA, "drawn": p.drawn, "changed": p.edited, "cable": p.cable, "note": p.note,
            "second": _second_view(scene, p, numbers.get(W.SECOND))}


def _second_view(scene, p, n: dict | None) -> dict | None:
    """The quadrant's row – {"on", "text", "bend", "low", "pull", "picked"} – and its block: "off" (m, None = not typed),
    "held", "frame", their texts "held_text" and "go_text", "says", "alert", "ready"."""
    b = W.second_block(scene, p)
    if b is None:
        return None
    return {"on": p.second.on, "picked": p.picked == W.SECOND, "icon": ICONS[L.SECOND],
            "text": f"{p.second.word if p.second.on else ADD_SECOND}  –  {p.second.name}",
            "bend": "R " + U.show("bend", n["r"]) if n is not None and n["r"] is not None else NONE,
            "low": bool(n and n["low"]),
            "pull": U.show("tension", n["pull"]) if n is not None and n["pull"] is not None else NONE,
            **{k: b[k] for k in ("ready", "off", "held", "frame", "says", "alert")},
            "held_text": f"Held by {p.second.name} after  {ut.m(b['held'], 1) if b['held'] is not None else NONE}",
            "go_text": f"Let go at frame  {b['frame'] if b['frame'] >= 0 else NONE}"}


def _text(row: L.Row) -> str:
    if row.kind == L.SEA:
        return "Sea  –  down to the seabed"
    return f"{row.word}  –  {row.name}" + ("  (other side)" if row.flip else "")


def _button(row, idname: str, **kw):
    if MARK[0] == idname:
        row = row.row(align=True)
        row.alert = True
    return row.operator(idname, **kw)


def draw(layout, context, form) -> None:
    """The page. ``form``: the window's operator (its properties are the list's numbers)."""
    scene = context.scene
    v = view(scene)
    p = W.plan(scene)

    # -- which cable
    col = layout.column(align=True)
    col.use_property_split = True
    col.use_property_decorate = False
    col.prop(form, "cable")
    sub = col.column(align=True)
    sub.enabled = v["drawn"]
    sub.prop(form, "cable_name")
    sub.prop(form, "diameter", text=UF.label("Cable Ø", "size"))
    gap(layout)

    # -- its stations
    row = layout.row(align=True)
    row.scale_y = 1.2
    _button(row, "fresing.lay_find", icon="VIEWZOOM")
    _button(row, "fresing.lay_pick", icon="EYEDROPPER")
    _button(row, "fresing.lay_add", icon="ADD")
    _button(row, "fresing.lay_sea", icon="MOD_OCEAN")
    if v["drawn"]:
        hint(layout, context, "In the order the cable runs, from the carousel to the sea. A new station comes after the row you "
             "picked.")
    else:
        hint(layout, context, "Read from the CAD file: its path is the CAD cable's, so its stations are only shown here.")
    _rows(layout, v)
    _row_buttons(layout, p)
    if v["second"] is not None:
        _second_block(layout, context, form, v["second"])
    wrap(layout, context, v["note"] or " ", icon="INFO" if v["note"] else "NONE")

    # -- is it right
    box = layout.box()
    icon = {"ok": "CHECKMARK", "tight": "ERROR", "wrong": "ERROR", "wait": "INFO"}[v["state"]]
    col = wrap(box, context, v["sentence"], icon=icon, alert=v["state"] == "wrong", inset=16)
    for _ in range(SAYS - len(textwrap.wrap(v["sentence"], _chars_per_line(context, 16 + 22)))):
        col.label(text="")
    sub = box.column()
    sub.enabled = bool(v["add"])
    sub.alert = MARK[0] == "fresing.lay_fix"
    big(sub, "fresing.lay_fix", v["add"] or "Add the missing station", "ADD")
    gap(layout)

    # -- the water, the lengths
    col = layout.column(align=True)
    col.use_property_split = True
    col.use_property_decorate = False
    col.enabled = v["sea"] and v["drawn"]
    col.prop(form, "depth", text=UF.label("Water depth", "distance"))
    col.prop(form, "layback", text=UF.label("Layback", "distance"))
    wrap(layout, context, v["lengths"], icon="ERROR" if v["short"] else "DRIVER_DISTANCE", alert=v["short"])
    gap(layout)
    end = layout.column()
    end.alert = MARK[0] == "fresing.lay_make"
    primary(end, "fresing.lay_make", "Update the cable" if v["cable"] else "Make the cable", "CHECKMARK")


def _rows(layout, v: dict) -> None:
    box = layout.box()
    head = box.split(factor=LIST)
    head.active = False
    head.label(text="Station")
    right = head.split(factor=0.5)
    right.label(text="Bends it to")
    right.label(text="Pull" if v["cable"] else "Pull (once made)")
    col = box.column(align=True)
    at = len(v["rows"]) - (1 if v["sea"] else 0)        # (the quadrant's row: behind the last station, before the sea)
    for n, icon, text, bend, low, pull, marked, picked in v["rows"][:at]:
        _station(col, n, icon, text, bend, low, pull, marked, picked)
    if v["second"] is not None:
        _second_row(col, v["second"])
    for n, icon, text, bend, low, pull, marked, picked in v["rows"][at:]:
        _station(col, n, icon, text, bend, low, pull, marked, picked)
    for _ in range(MIN_ROWS - len(v["rows"]) - (v["second"] is not None)):
        col.label(text="")


def _numbers(line, bend: str, low: bool, pull: str) -> None:
    right = line.split(factor=0.5)
    r = right.row()
    r.alert = low
    r.label(text=bend, icon="ERROR" if low else "BLANK1")
    right.label(text=pull)


def _second_row(col, s: dict) -> None:
    line = col.split(factor=LIST, align=True)
    left = line.row(align=True)
    num = left.row(align=True)
    num.ui_units_x = 1.4
    _button(num, "fresing.lay_second", text="", icon="CHECKBOX_HLT" if s["on"] else "CHECKBOX_DEHLT", emboss=False)
    left.operator("fresing.lay_row", text=s["text"], icon=s["icon"], depress=s["picked"]).index = W.SECOND
    _numbers(line, s["bend"], s["low"], s["pull"])


def _second_block(layout, context, form, s: dict) -> None:
    """The second end: when it comes off, what holds it, when it is let go – always these three rows and two lines."""
    box = layout.box()
    col = box.column(align=True)
    col.enabled = s["ready"]

    def row(active: bool):
        line = col.row(align=True).split(factor=LIST, align=True)
        left = line.row(align=True)
        left.active = active
        return left, line.row(align=True)

    left, right = row(s["off"] is not None)
    left.label(text=UF.label("The end comes off after", "distance"))
    field = right.row(align=True)
    field.active = s["off"] is not None                 # (grey = nothing typed yet: all that is wound; it takes a number)
    field.prop(form, "end_off", text="")
    x = right.row(align=True)
    x.enabled = s["off"] is not None
    x.operator("fresing.lay_end_off", text="", icon="X").never = True

    left, right = row(s["held"] is not None)
    left.label(text=s["held_text"])
    _button(right, "fresing.lay_end_hold", text="Hold the end here", icon="PINNED")
    x = right.row(align=True)
    x.enabled = s["held"] is not None
    x.operator("fresing.lay_end_hold", text="", icon="X").free = True

    left, right = row(s["frame"] >= 0)
    left.label(text=s["go_text"])
    _button(right, "fresing.lay_end_go", icon="UNLINKED")
    x = right.row(align=True)
    x.enabled = s["frame"] >= 0
    x.operator("fresing.lay_end_go", text="", icon="X").again = True

    wrap(box, context, s["says"], icon="ERROR" if s["alert"] else "INFO", alert=s["alert"], inset=16)
    for _ in range(SECOND_SAYS - len(textwrap.wrap(s["says"], _chars_per_line(context, 16 + 22)))):
        box.label(text="")


def _station(col, n, icon, text, bend, low, pull, marked, picked) -> None:
    line = col.split(factor=LIST, align=True)
    left = line.row(align=True)
    left.alert = marked
    num = left.row(align=True)
    num.ui_units_x = 1.4
    num.label(text=str(n))
    left.operator("fresing.lay_row", text=text, icon="ERROR" if marked else icon, depress=picked).index = n - 1
    _numbers(line, bend, low, pull)


def _row_buttons(layout, p) -> None:
    row = layout.row(align=True)
    row.operator("fresing.lay_move", text="", icon="TRIA_UP").step = -1
    row.operator("fresing.lay_move", text="", icon="TRIA_DOWN").step = 1
    _button(row, "fresing.lay_remove", text="Remove", icon="REMOVE")
    row.operator("fresing.lay_side", icon="ARROW_LEFTRIGHT")
    row.operator("fresing.lay_show", icon="HIDE_OFF")
