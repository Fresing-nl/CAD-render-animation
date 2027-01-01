"""5 Scene & Render > Vehicles, and the window for many (task 0836g). The work: ``ops_vehicles.py``; the page where one
is put together: ``ui_truck_page.py``, with ``field_row`` = one choice of a vehicle drawn by its ``sort`` from here."""
from __future__ import annotations

import bpy

from ..core.vehicles import many as M, page as PG, spec as SP
from ..core.words import plural
from . import lock, ops_vehicles as O, vehicle_sets as S, vehicles as B
from .ui import _Panel, big, fold, gap, header_status, hint, missing, steps, wrap

PANEL = "FRESING_PT_road_vehicles"
FEW = 4                                    # options that stand beside each other as buttons; more: a menu


def lock_button(row, name: str) -> None:
    on = name in O.page().locks
    row.operator("fresing.veh_lock", text="", icon="LOCKED" if on else "UNLOCKED", depress=on, emboss=on).name = name


def _menu(layout, path: str, text: str, act: str = "SET", menu: str = "", icon: str = "NONE") -> None:
    r = layout.row(align=True)
    r.context_string_set("fr_vpath", path)
    r.context_string_set("fr_vact", act)
    r.menu(menu, text=text, icon=icon)


def _pictures(row, path: str, text: str, act: str = "SET", icon: str = "IMAGE_DATA") -> None:
    """Opens the options as pictures, on the page's left."""
    from .ops_truck_page import shown
    s = shown()
    o = row.operator("fresing.veh_show", text=text, icon=icon, depress=s["what"] == "field" and s["arg"] == path)
    o.what, o.arg, o.act = "field", path, act


def _one(row, path: str, f, now, why=lambda o: "") -> None:
    if len(f.options) <= FEW and sum(len(o.label) for o in f.options) <= 34:
        r = row.row(align=True)
        for o in f.options:
            c = r.row(align=True)
            c.active = not why(o.id)
            op = c.operator("fresing.veh_set", text=o.label, depress=o.id == now)
            op.path, op.value = path, o.id
        _pictures(r, path, "")
    else:
        _pictures(row, path, PG.label(f, now) or "Choose")


def _number(row, path: str, auto: bool, f) -> None:
    name = O.prop_of(path)
    if hasattr(bpy.context.window_manager, name):
        r = row.row(align=True)
        r.prop(bpy.context.window_manager, name, text=f.unit, slider=True)
        op = r.operator("fresing.veh_set", text="Auto", depress=auto)
        op.path, op.act = path, "AUTO"


def field_row(layout, sp: dict, f) -> None:
    """One choice, by its sort."""
    if f.sort == "several":
        row = layout.row(align=True)
        row.label(text=f"{f.label}: {'nothing' if not SP.value(sp, f.id) else ''}".rstrip(": ") if SP.value(sp, f.id) else f"{f.label}: nothing")
        _pictures(row, f.id, "Add…", "ADD", "ADD")
        lock_button(row, f.id)
        for i, (_id, own, o) in enumerate(PG.entries(sp, f.id)):
            many = o is not None and len(o.fields) > 3                    # a door in a wall: each of its choices gets a row of its own
            r = layout.split(factor=.34, align=True)
            r.label(text="   " + (o.label if o is not None else _id))
            r = r.row(align=True)
            if o is None or not o.fields or many:
                r.label(text="")
            for g in o.fields if o is not None else ():
                path = f"{f.id}.{i}.{g.id}"
                cell = r
                if many:
                    cell = layout.split(factor=.34, align=True)
                    cell.label(text="      " + g.label)
                    cell = cell.row(align=True)
                if g.sort == "text":
                    cell.prop(bpy.context.window_manager, O.prop_of(path), text="",
                              placeholder="" if many else g.label)
                elif g.sort == "number":
                    _number(cell, path, g.id not in own, g)
                else:
                    _one(cell, path, g, own.get(g.id, g.ids()[0]))
            op = r.operator("fresing.veh_set", text="", icon="X")
            op.path, op.act = f"{f.id}.{i}", "TAKE"
        return
    split = layout.split(factor=.34, align=True)
    split.label(text=f.label)
    row = split.row(align=True)
    if f.sort == "number":
        _number(row, f.id, sp.get(f.id) is None, f)
    elif f.sort == "text":
        row.prop(bpy.context.window_manager, O.prop_of(f.id), text="", placeholder="Nothing" if f.blank else "As it comes")
        if f.blank:
            op = row.operator("fresing.veh_set", text="Auto", depress=sp.get(f.id) is None)
            op.path, op.act = f.id, "AUTO"
    elif f.sort == "one":
        _one(row, f.id, f, SP.value(sp, f.id), lambda o: O.page().why_not(f.id, o))
    else:
        row.label(text=PG.said_of(sp, f.id))
    lock_button(row, f.id)


def draw_types(layout) -> None:
    p, there = O.page(), PG.types()
    row = layout.row(align=True)
    row.scale_y = 1.3
    for g, t in SP.GROUPS.items():
        c = row.row(align=True)
        c.active = g in there or g == p.lead
        c.operator("fresing.veh_pick", text=t, depress=g == p.lead).group = g


def draw_page(op, context) -> None:
    """The whole page (``ui_truck_page.py``)."""
    from . import ui_truck_page
    ui_truck_page.draw_page(op, context)


def _short(sp: dict, fs) -> str:
    t = PG.said_of(sp, fs[0].id) if fs else ""
    return t if len(t) <= 26 else t[:25] + "…"


def draw_many(op, context) -> None:
    layout, scene = op.layout, context.scene
    col = layout.column(align=True)
    grid = col.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
    for w in M.WAYS:
        grid.prop_enum(op, "way", w)
    why = S.why_not(scene, op.way)
    wrap(layout, context, why or {"ROAD": "They drive on the lanes of the terrain's roads",
                                  "QUEUE": "Then click the gate, and where the tail goes. On a road the queue follows its lane",
                                  "BAYS": "Then click both ends of the line the bays lie along",
                                  "QUAY": "They stand along the back of the quay, where nothing else stands",
                                  "YARD": "Then click both ends of the first row; the others lie beside it",
                                  "TRACKS": "They stand on the yard, port and factory tracks, clear of the turnouts"}[op.way], icon="ERROR" if why else "INFO", alert=bool(why))
    col = layout.column(align=True)
    if op.way == "ROAD":
        col.prop(op, "road")
        col.prop(op, "gap")
    elif op.way == "QUEUE":
        col.prop(op, "number")
    elif op.way in M.RAILS:
        col.prop(op, "filled", slider=True, text="Rows taken" if op.way == "YARD" else "Tracks taken")
        if op.way == "YARD":
            col.prop(op, "tracks")
            col.prop(op, "apart")
            col.prop(op, "other_side")
        gap(layout)
        layout.label(text="Which wagons")
        layout.row(align=True).prop(op, "wagons", expand=True)
        layout.prop(op, "seed")
        return
    else:
        col.prop(op, "filled", slider=True)
        col.prop(op, "bay")
        if op.way == "BAYS":
            col.prop(op, "deep")
            col.prop(op, "angle", slider=True)
            col.prop(op, "other_side")
    gap(layout)
    layout.label(text="Which vehicles")
    row = layout.row(align=True)
    row.prop(op, "only", expand=True)
    layout.row(align=True).prop(op, "paint", expand=True)
    row = layout.row(align=True)
    if op.paint == "KIT":
        _k = O.kits()
        row.prop(op, "kit")
        hint(layout, context, "Your brand kits: " + ", ".join(k.name for k in _k) if _k else "No brand kit yet: make one in 6 Animation > Product video")
    else:
        row.enabled = op.paint == "ONE"
        row.prop(op, "colour")
    layout.prop(op, "seed")


class FRESING_PT_road_vehicles(_Panel, bpy.types.Panel):
    bl_label = "Vehicles"
    bl_parent_id = "FRESING_PT_scene"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="AUTO")

    def draw_header_preset(self, context):
        n = count(context.scene)
        header_status(self.layout, str(n) if n else "none")

    def draw(self, context):
        layout, scene = self.layout, context.scene
        if lock.ON[0]:
            missing(layout, context, lock.MESSAGE, icon="LOCKED")
            return
        got = O.selected(context)
        steps(layout, context, ["Add vehicle…: pick a design from the pictures, or press Random",
                                "Click in the 3D view where it goes. R turns it, Esc stops",
                                "Click a vehicle later and press Change…: it keeps its place"], key="fr_how_vehicles", used=bool(count(scene)))
        big(layout, "fresing.veh_page", "Add vehicle…", "ADD").change = False
        layout.operator("fresing.veh_many", icon="DUPLICATE").sid = ""
        gap(layout)
        layout.label(text=(B.spec(got[0]) and SP.title(B.spec(got[0]))[:44] if len(got) == 1 else f"{plural(len(got), 'vehicle')} selected") if got
                     else "Click a vehicle to change it", icon="RESTRICT_SELECT_OFF")
        col = layout.column(align=True)
        row = col.row(align=True)
        row.operator("fresing.veh_page", text="Change…", icon="PREFERENCES").change = True
        row.operator("fresing.veh_another", icon="FILE_REFRESH")
        row = col.row(align=True)
        row.menu("FRESING_MT_veh_lamps", icon="LIGHT")
        row.operator("fresing.veh_remove", icon="TRASH")
        row = col.row(align=True)
        row.operator("fresing.veh_train_select", icon="RESTRICT_SELECT_OFF")
        col.menu("FRESING_MT_veh_inside", icon="CAMERA_DATA")
        if any(O.is_old(sp) for sp in (B.spec(r) for r in got[:50]) if sp):
            col.operator("fresing.veh_newest", icon="MODIFIER")
        there = S.sets(scene)
        if there:
            gap(layout)
            layout.label(text="Many at once")
            by = _by_set(scene)
            for sid in there:
                b = layout.box().column(align=True)
                b.label(text=S.title(scene, sid, by.get(sid, 0)), icon="AUTO")
                r = b.row(align=True)
                r.operator("fresing.veh_shuffle", icon="FILE_REFRESH").sid = sid
                r.operator("fresing.veh_many", text="Settings…", icon="PREFERENCES").sid = sid
                r.operator("fresing.veh_set_select", text="", icon="RESTRICT_SELECT_OFF").sid = sid
                r.operator("fresing.veh_set_remove", text="", icon="TRASH").sid = sid
        if S.quay_has_cars(scene):
            gap(layout)
            layout.operator("fresing.veh_swap_quay", icon="AUTO")
        elif not scene.fresing.quay_cars:
            gap(layout)
            layout.prop(scene.fresing, "quay_cars", text="Plain vehicles on the quay")


def _objects(scene) -> list:
    col = bpy.data.collections.get("FR Vehicles")
    return [o for o in (col.all_objects if col is not None else ()) if B.TEXT in o]


def count(scene) -> int:
    return len(_objects(scene))


def _by_set(scene) -> dict:
    out: dict = {}
    for o in _objects(scene):
        s = S.by(o)[0]
        out[s] = out.get(s, 0) + 1
    return out


CLASSES = (FRESING_PT_road_vehicles,)
