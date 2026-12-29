"""5 Scene & Render > Vehicles, and the pages of its windows (task 0836g). The work: ``ops_vehicles.py``.

``draw_page`` draws the choices of whatever vehicle is picked: every heading its fields name is a fold of its own, every field is drawn by its
``sort``. Who adds choices to a kind of vehicle adds nothing here (``tasks/0836/PAGE.md``)."""
from __future__ import annotations

import textwrap

import bpy

from ..core.vehicles import many as M, page as PG, paint, spec as SP
from ..core.words import plural
from . import lock, ops_vehicles as O, vehicle_pictures as VP, vehicle_sets as S, vehicles as B
from .ui import _Panel, big, fold, gap, header_status, hint, missing, steps, wrap

PANEL = "FRESING_PT_road_vehicles"
FEW = 4                                    # options that stand beside each other as buttons; more: a menu


def lock_button(row, name: str) -> None:
    on = name in O.page().locks
    row.operator("fresing.veh_lock", text="", icon="LOCKED" if on else "UNLOCKED", depress=on, emboss=on).name = name


def _menu(layout, path: str, text: str, act: str = "SET", menu: str = "FRESING_MT_veh_options", icon: str = "NONE") -> None:
    r = layout.row(align=True)
    r.context_string_set("fr_vpath", path)
    r.context_string_set("fr_vact", act)
    r.menu(menu, text=text, icon=icon)


def _one(row, path: str, f, now, why=lambda o: "") -> None:
    if len(f.options) <= FEW and sum(len(o.label) for o in f.options) <= 34:
        r = row.row(align=True)
        for o in f.options:
            c = r.row(align=True)
            c.active = not why(o.id)
            op = c.operator("fresing.veh_set", text=o.label, depress=o.id == now)
            op.path, op.value = path, o.id
    else:
        _menu(row, path, PG.label(f, now) or "Choose")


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
        _menu(row, f.id, "Add…", "ADD", icon="ADD")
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
                if g.sort == "number":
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
    elif f.sort == "one":
        _one(row, f.id, f, SP.value(sp, f.id), lambda o: SP.why_not(sp, f.id, o))
    else:
        row.label(text=PG.said_of(sp, f.id))
    lock_button(row, f.id)


def draw_types(layout) -> None:
    p, there = O.page(), M.groups()
    row = layout.row(align=True)
    row.scale_y = 1.3
    for g, t in SP.GROUPS.items():
        c = row.row(align=True)
        c.active = g in there or g == p.group
        c.operator("fresing.veh_pick", text=t, depress=g == p.group).group = g


def draw_designs(layout, width: int) -> None:
    """A picture of every design of the type, side by side."""
    p = O.page()
    grid = layout.grid_flow(row_major=True, columns=max(2, min(6, int(width / 128))), even_columns=True, even_rows=True, align=True)
    for d in PG.designs(p.group, p.sp["design"]):
        box = grid.box().column(align=True)
        icon = VP.icon_id(PG.sample(d))
        if icon:
            box.template_icon(icon_value=icon, scale=3.7)
        else:
            c = box.column()
            c.scale_y = 3.7
            c.label(text="No picture" if VP.failed(PG.sample(d)) else "Drawing…", icon="IMAGE_DATA")
        lines = (textwrap.wrap(d.title, 18) + [""])[:2]
        for i, t in enumerate(lines):
            box.operator("fresing.veh_pick", text=t or " ", depress=d.id == p.sp["design"], emboss=d.id == p.sp["design"] or i == 0).design = d.id


def draw_paint(layout, context) -> None:
    p, wm = O.page(), context.window_manager
    pt = p.sp.get("paint") or {}
    s = pt.get("scheme", "white")
    if p.ready():                                                       # (task 0894b: colours that go together, chosen for this body)
        row = layout.split(factor=.34, align=True)
        row.label(text="Ready paints")
        _menu(row, "", p.is_ready() or "Choose…", menu="FRESING_MT_veh_ready")
    grid = layout.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
    for name in paint.schemes(p.sp):
        if name == "company":
            _menu(grid, "", f"Company: {pt['kit']}" if s == name and pt.get("kit") else "Company colours", menu="FRESING_MT_veh_kits")
        else:
            grid.operator("fresing.veh_paint", text=PG.scheme_label(p.sp, name), depress=s == name).scheme = name
    n = PG.SCHEME_COLOURS.get(s, 0)
    words = {"cab": ("Frame" if p.group == "trailer" else "Cab", "Body"), "line": ("Colour", "Below", "Line")}.get(s, ("Colour", "Second", "Third"))
    for i in range(3):                                                  # (always three rows: what is under them stays where it is)
        row = layout.split(factor=.34, align=True)
        row.enabled = i < n
        row.label(text=words[i] if i < len(words) else "Third")
        r = row.row(align=True)
        r.prop(wm, f"fr_v_c{i + 1}", text="")
        r.prop(wm, f"fr_v_c{i + 1}_ral", text="")
        _menu(r, f"c{i + 1}", "", menu="FRESING_MT_veh_colours", icon="DOWNARROW_HLT")
    for word, label in p.painted().items():                             # what has a colour of its own on this body: a drum
        row = layout.split(factor=.34, align=True)
        row.label(text=label)
        r = row.row(align=True)
        r.prop(wm, f"fr_v_{word}", text="")
        r.prop(wm, f"fr_v_{word}_ral", text="")
        _menu(r, word, "", menu="FRESING_MT_veh_colours", icon="DOWNARROW_HLT")
    row = layout.split(factor=.34, align=True)
    row.label(text="Logo or name")
    r = row.row(align=True)
    r.prop(wm, "fr_v_name", text="")
    _menu(r, "", "", menu="FRESING_MT_veh_logos", icon="DOWNARROW_HLT")
    row = layout.split(factor=.34, align=True)
    row.enabled = bool(pt.get("kit"))
    row.label(text="Stands on")
    r, on = row.grid_flow(row_major=True, columns=3, even_columns=True, align=True), p.logo_at()
    for k, words in p.places().items():
        r.operator("fresing.veh_paint", text=words, depress=k in on).where = k


def draw_page(op, context) -> None:
    """The whole page: type, designs, the vehicle as it is now, its choices."""
    layout, p = op.layout, O.page()
    if p is None or SP.design_of(p.sp) is None:
        wrap(layout, context, "Close this window and press Add vehicle… again", icon="INFO")
        return
    O.declare_numbers(p.sp)
    sp, region = p.sp, context.region
    scale = context.preferences.system.ui_scale
    width = region.width / max(.5, scale)
    draw_types(layout)
    layout.separator(factor=.5)
    if width > 820:                                                     # wide: the designs on the left, the vehicle and its choices beside them
        page = layout.split(factor=.50)
        draw_designs(page.column(), width * .5)
        layout, width = page.column(), width * .5
    else:
        draw_designs(layout, width)
        gap(layout)
    split = layout.split(factor=.40)
    left, right = split.column(), split.column()
    icon = VP.icon_id(sp, live=True)
    if icon:
        S_["last"], S_["of"] = icon, sp["design"]
    if S_["last"] and S_.get("of") == sp["design"]:                      # (another design's picture beside this one's name would mislead)
        left.template_icon(icon_value=S_["last"], scale=9.5)
    else:
        c = left.column()
        c.scale_y = 9.5
        c.label(text="No picture" if VP.failed(sp) else "First time: drawing…", icon="IMAGE_DATA")
    chars = max(22, int(width * .40 / 7.0))
    for t in (textwrap.wrap(SP.title(sp), chars) + ["", ""])[:2]:
        left.label(text=t)
    left.label(text=PG.size_words(sp))
    said = textwrap.wrap(p.said[0], chars) if p.said else []            # its place is always there: nothing jumps
    for i in range(3):
        left.label(text=said[i] if i < len(said) else "", icon="INFO" if said and i == 0 else "NONE")
    row = left.row(align=True)
    row.scale_y = 1.5
    row.operator("fresing.veh_random", icon="FILE_REFRESH")
    row = left.row(align=True)
    row.label(text="Keep:")
    for name, text in (("group", "Type"), ("design", "Design")):
        row.operator("fresing.veh_lock", text=text, icon="LOCKED" if name in p.locks else "UNLOCKED", depress=name in p.locks).name = name
    if len(p.change) > 1:
        left.prop(op, "each")
    for heading, fs in PG.groups_of(sp):
        body = fold(right, f"fr_vehicle_{heading}", heading, closed=heading not in ("Choices", PG.groups_of(sp)[0][0]),
                    state=_short(sp, fs))
        if body is not None:
            col = body.column(align=True)
            for f in fs:
                field_row(col, sp, f)
    body = fold(right, "fr_vehicle_paint", "Paint", closed=False, state=PG.scheme_label(sp, (sp.get("paint") or {}).get("scheme", "white")))
    if body is not None:
        col = body.column(align=True)
        draw_paint(col, context)
        row = body.row(align=True)
        row.label(text="Random keeps the paint")
        lock_button(row, "paint")
    body = fold(right, "fr_vehicle_use", "Dirt and lamps", closed=False)
    if body is not None:
        row = body.row(align=True)
        row.prop(context.window_manager, "fr_v_dirt", slider=True)
        lock_button(row, "dirt")
        grid = body.grid_flow(row_major=True, columns=3, even_columns=True, align=True)
        for s in SP.STATES:
            o = grid.operator("fresing.veh_set", text=O.state_words(s)[0], depress=sp.get("state", "AUTO") == s)
            o.path, o.value = "state", s


S_: dict = {"last": 0}


def _short(sp: dict, fs) -> str:
    t = PG.said_of(sp, fs[0].id) if fs else ""
    return t if len(t) <= 26 else t[:25] + "…"


def draw_many(op, context) -> None:
    layout, scene = op.layout, context.scene
    col = layout.column(align=True)
    col.prop(op, "way", expand=True)
    why = S.why_not(scene, op.way)
    wrap(layout, context, why or {"ROAD": "They drive on the lanes of the terrain's roads",
                                  "QUEUE": "Then click the gate, and where the tail goes. On a road the queue follows its lane",
                                  "BAYS": "Then click both ends of the line the bays lie along",
                                  "QUAY": "They stand along the back of the quay, where nothing else stands"}[op.way], icon="ERROR" if why else "INFO", alert=bool(why))
    col = layout.column(align=True)
    if op.way == "ROAD":
        col.prop(op, "road")
        col.prop(op, "gap")
    elif op.way == "QUEUE":
        col.prop(op, "number")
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
