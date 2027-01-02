"""The Workshop tab's steps 2–7 of the Surroundings maker's page (task 0620c; designed in prep P0620,
``tasks/0620_prep/DESIGN.md`` §6). ``ui_maker.draw_window`` draws step 1 (the floor plan, 0619's) and then
``draw(layout, context)`` here.

**More**: 2 Walls · 3 Rooms · 4 Doors and windows · 5 Columns · 6 Cranes · 7 Mezzanines · 8 Floor markings (task
0624b, ``ui_maker_mezz``) · 9 The machine · 10 Building – each step a
fold, ONE open at a time (the page fits a 1080p screen at UI scale 1 and 1.25); picking a wall, a room, an opening, a
column or a crane (in the view, or a row of a list here) opens its step. Step 6 Cranes is task 0623b's
(``ops_maker_cranes``: its rows, the picked crane's ``crane_*`` fields, Add crane / a second crane / Remove / the colour
search; Lift and move is 0623c's ``fresing.ws_crane_lead``). **Simple**: the Simple page of 0620d
(``maker_simple.draw``) – until it is there, a greyed box that points to More.

The picked item's settings are the get / set fields 0620a put on ``FRMaker`` (``room_*``, ``wall_*``, ``opening_*``,
``column_*``, ``corner_*``): they read and write the workshop's one stored text, nothing is kept here. The view tools
and the page's buttons are 0620b's / 0620d's operators, drawn by their ids (DESIGN §5); a button whose operator is not
registered (yet) is drawn greyed (``fresing.ws_later``). The material rows are 0621's (``ui_maker_looks``) – until then
a plain choice field, and only when ``maker_workshop.LOOK_CHOICES`` has choices for that kind.

**The panel stays still** (CLAUDE.md 6): the problems line under the tabs is always drawn – "No workshop yet",
"No problems." or the first problem with "(and 2 more)"; the whole list is in step 10.
Lengths through ``core/units.py``. The page is drawn at every redraw: everything read here is kept per stored text by
``maker_workshop`` (``get``, ``checked``, ``heights``), and nothing walks the scene's objects.
"""

from __future__ import annotations

import bpy

from ..core import units
from ..core import workshop as W
from . import maker_workshop as MW
from . import ui

STEPS = (("1", "plan", "Floor plan"), ("2", "walls", "Walls"), ("3", "rooms", "Rooms"), ("4", "openings", "Doors and windows"),
         ("5", "columns", "Columns"), ("6", "cranes", "Cranes"), ("7", "mezz", "Mezzanines"),
         ("8", "marks", "Floor markings"), ("9", "machine", "The machine"), ("10", "building", "Building"))
FOLD = "maker_ws_step_"                    # + the step's key: the fold's id in ui.FOLDS
PICK_STEP = {"wall": "walls", "corner": "walls", "room": "rooms", "opening": "openings", "column": "columns",
             "crane": "cranes", "mezzanine": "mezz", "marking": "marks"}
LIST_ROWS = 10                           # rooms / openings listed at most (the picked one always shows)

# The operators the page calls (0620b: the view tools and the buttons; 0620d: Place the machine, Make the workshop).
OPS = {
    "draw": ("fresing.ws_draw", "Draw walls", "GREASEPENCIL"),
    "from_layer": ("fresing.ws_from_layer", "Walls from layer…", "MESH_GRID"),
    "doors_from_layer": ("fresing.ws_doors_from_layer", "Doors from layer…", "MESH_GRID"),
    "open_doors": ("fresing.maker_open_doors", "Open the doors", "PLAY"),                 # task 0622d
    "opening": ("fresing.ws_opening", "Add opening", "ADD"),
    "column": ("fresing.ws_column", "Add column", "ADD"),
    "machine": ("fresing.ws_machine", "Place the machine", "OBJECT_ORIGIN"),
    "rebuild": ("fresing.ws_rebuild", "Rebuild all", "FILE_REFRESH"),
    "remove": ("fresing.ws_remove", "Remove the workshop", "TRASH"),
    "remove_item": ("fresing.ws_remove_item", "Remove", "X"),
    "crane_add": ("fresing.ws_crane_add", "Add crane", "ADD"),                           # task 0623b
    "crane_place": ("fresing.ws_crane_place", "Add crane", "ADD"),                       # task 0626b
    "crane_second": ("fresing.ws_crane_second", "Add a second crane on this runway", "ADD"),
    "crane_remove": ("fresing.ws_crane_remove", "Remove", "X"),
    "crane_lead": ("fresing.ws_crane_lead", "Lift and move", "PLAY"),                     # task 0623c
    "lamps_set": ("fresing.ws_lamps_set", "Set it", "LIGHT"),                             # task 0748
    "mezz_draw": ("fresing.ws_mezzanine", "Draw mezzanine", "MOD_BUILD"),                 # task 0624c (until it is in)
    "stair_draw": ("fresing.ws_stair", "Add stair", "SORT_ASC"),
    "mark_draw": ("fresing.ws_marking", "Draw marking", "STROKE"),
}
LATER = {
    "fresing.ws_draw": "Draw walls: click the corners over the plan in the view beside this page",
    "fresing.ws_from_layer": "Walls from layer: the walls of the workshop from a layer of your DXF plan",
    "fresing.ws_doors_from_layer": "Doors from layer: openings from the door lines of a layer of your DXF plan",
    "fresing.ws_opening": "Add opening: click a wall in the view to put a door or window in it",
    "fresing.ws_column": "Add column: click on the floor in the view to put a column there",
    "fresing.ws_machine": "Place the machine: the machine follows the mouse in the view, a click puts it down",
    "fresing.ws_rebuild": "Rebuild all: makes the whole building again from its settings",
    "fresing.ws_remove": "Remove the workshop: takes the building and its settings out of the project",
    "fresing.ws_remove_item": "Remove: takes the picked wall, corner, opening or column out",
    "fresing.ws_crane_lead": "Lift and move: a lead motion that lifts a load at the room's largest door and sets it "
                             "down over the machine",
    "fresing.ws_lamps_set": "Set it: hangs the room's lamps high enough to clear the crane",
    "fresing.ws_mezzanine": "Draw mezzanine: click two corners of the deck on the floor in the view",
    "fresing.ws_stair": "Add stair: hover an edge of a mezzanine in the view and click to put a stair there",
    "fresing.ws_marking": "Draw marking: a walkway, line, zone or hatched area clicked on the floor in the view",
}

_S: dict = {"open": None, "pick": None}  # the step open at the last draw; the pick seen at the last draw
_HAVE: dict = {}                         # operator id -> registered (asked once per register; see ``forget``)


# ------------------------------------------------------------------------------------------------------- helpers

def forget() -> None:
    """Forget which operators are registered and which step was open (a register, a test)."""
    _HAVE.clear()
    _S.update(open=None, pick=None)


def have(idname: str) -> bool:
    """Whether the operator is registered (kept: registering happens once, ``register`` clears it)."""
    got = _HAVE.get(idname)
    if got is None:
        mod, _, op = idname.partition(".")
        try:
            getattr(getattr(bpy.ops, mod), op).get_rna_type()
            got = True
        except (AttributeError, KeyError):
            got = False
        if got:                          # a missing one is asked again: a later module may still register it
            _HAVE[idname] = True
    return got


def button(layout, key: str, text: str = "", style: str = "plain", icon: str = ""):
    """One of the page's buttons by its key in ``OPS``: ``style`` "primary" (blue), "big" (large, grey) or "plain".
    An operator that is not registered yet is drawn greyed, with a tooltip that says what it will do."""
    idname, words, ico = OPS[key]
    text = text or words
    icon = icon or ico
    row = layout.row(align=True)
    if style in ("primary", "big"):
        row.scale_y = ui.BIG if style == "primary" else ui.MEDIUM
    if not have(idname):
        row.enabled = False
        op = row.operator("fresing.ws_later", text=text, icon=icon)
        op.what = idname
        return None
    return row.operator(idname, text=text, icon=icon, depress=style == "primary")


def _len(v) -> str:
    return units.show(float(v), "distance")


def _title(col, text: str, state: str = "") -> None:
    row = col.row(align=True)
    row.label(text=text)
    if state:
        sub = row.row(align=True)
        sub.alignment = "RIGHT"
        sub.active = False
        sub.label(text=state)


def _sized(col, mk, prop: str, flags: str, flag: str, zero: str = "") -> None:
    """A setting that may follow the size table: its field, greyed while it follows, and the toggle beside it.
    ``zero``: the words shown instead of a 0 the table gives (a column "up to the roof")."""
    row = col.row(align=True)
    on = flag in getattr(mk, flags)
    field = row.row(align=True)
    field.active = not on
    if on and zero and not getattr(mk, prop):
        sp = field.split(factor=0.4, align=True)
        left = sp.row(align=True)
        left.alignment = "RIGHT"
        left.label(text=mk.bl_rna.properties[prop].name)
        sp.label(text=zero)
    else:
        field.prop(mk, prop)
    row.prop_enum(mk, flags, flag, text="", icon="LINKED" if on else "UNLINKED")


def room_words(r) -> str:
    return r.name or f"Room {r.id}"


def room_size(ws, r) -> str:
    """"26.00 m × 22.00 m" – the room's outline from corner to corner (its corners' box)."""
    pts = [ws.nodes[n] for n in r.nodes if n in ws.nodes]
    if len(pts) < 3:
        return ""
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return f"{_len(max(xs) - min(xs))} × {_len(max(ys) - min(ys))}"


def opening_words(o) -> str:
    k = W.OPENINGS.get(o.kind)
    return k.words if k else "Opening"


def _choice(col, mk, prop: str, kind: str) -> None:
    """A material choice field – only when 0621 offers choices for this surface kind (``LOOK_CHOICES``)."""
    if MW.LOOK_CHOICES.get(kind):
        col.prop(mk, prop)


def _looks():
    """0621's rows (``ui_maker_looks``), or None while it is not there."""
    try:
        from . import ui_maker_looks
        return ui_maker_looks
    except ImportError:
        return None


def _pick_row(col, what: str, text: str, state: str, picked: bool, icon: str) -> None:
    row = col.row(align=True)
    op = row.operator("fresing.ws_show", text=text, icon=icon, depress=picked)
    op.what = what
    sub = row.row(align=True)
    sub.alignment = "RIGHT"
    sub.active = False
    sub.label(text=state)


# ------------------------------------------------------------------------------------------- which step is open

def default_open(scene, key: str) -> bool:
    """The step open before the user opened or closed one: 1 Floor plan while there is no workshop, then 2 Walls."""
    return key == ("walls" if MW.has_workshop(scene) else "plan")


def open_steps(scene) -> dict:
    """{step key: open} as the folds stand (1 Floor plan is drawn by ``ui_maker.draw_plan``)."""
    return {key: ui.fold_is_open(FOLD + key, not default_open(scene, key)) for _n, key, _t in STEPS}


def one_open(scene) -> None:
    """ONE step open at a time: a step just opened closes the one that was open; a new pick opens its step."""
    mk = scene.fresing.maker
    kind = mk.pick.partition(" ")[0]
    if mk.pick != _S["pick"]:
        _S["pick"] = mk.pick
        if kind in PICK_STEP:
            ui.fold_set(FOLD + PICK_STEP[kind], True)
            _S["open"] = None                       # the newly opened step wins below
            for _n, key, _t in STEPS:
                if key != PICK_STEP[kind]:
                    ui.fold_set(FOLD + key, False)
    now = [k for k, on in open_steps(scene).items() if on]
    if len(now) > 1:
        keep = next((k for k in now if k != _S["open"]), now[0])
        for k in now:
            if k != keep:
                ui.fold_set(FOLD + k, False)
        now = [keep]
    _S["open"] = now[0] if now else None


# ------------------------------------------------------------------------------------------------------ the page

def problems_row(layout, scene) -> None:
    """The line that is always there: no workshop / no problems / the first problem (and how many more)."""
    row = layout.row(align=True)
    if not MW.has_workshop(scene):
        row.active = False
        row.label(text="No workshop yet", icon="HOME")
        return
    line = MW.problem_line(scene)
    bad = line != "No problems."
    stops = bool(MW.error(scene)) or any(p.stops for p in MW.checked(scene))
    row.alert = stops
    lamps = not stops and bad and lamp_first(scene)
    if lamps:                                        # task 0748: the whole sentence is at the crane, not cut here
        more = len(MW.problems(scene)) - 1
        where = "6 Cranes" if scene.fresing.maker.mode == "MORE" else "crane"
        line = f"Lamps in a {where}'s way" if where == "crane" else "Lamps too low: see 6 Cranes"
        line += f" (+{more})" if more else ""
    row.label(text=line, icon="ERROR" if stops else ("INFO" if bad else "CHECKMARK"))
    if lamps and scene.fresing.maker.mode != "MORE":
        for rid, _words in lamp_notes(scene)[:1]:
            button(row, "lamps_set").room = rid


def lamp_first(scene) -> bool:
    """Whether the first problem of the workshop (none stops it) is a crane's lamps."""
    found = sorted(MW.checked(scene), key=lambda p: not p.stops)
    return bool(found) and found[0].code == "crane_lamps"


def lamp_notes(scene) -> list:
    """(room id, sentence) once per room whose lamps hang in a crane's way (the lowest drop when two cranes ask)."""
    best: dict = {}
    for p in MW.checked(scene):
        if p.code == "crane_lamps" and (p.where[1] not in best or p.values["drop"][0] < best[p.where[1]].values["drop"][0]):
            best[p.where[1]] = p
    return [(rid, p.sentence(MW._show)) for rid, p in best.items()]


def lamps_block(col, context, scene) -> None:
    """Task 0748: each room's notice whole and wrapped with its button; at the bottom of the box."""
    for rid, words in lamp_notes(scene):
        ui.wrap(col, context, words, icon="INFO")
        button(col, "lamps_set").room = rid


def draw(layout, context) -> None:
    """The Workshop tab below step 1: the problems line, then Simple's page or More's steps 2–7 (``one_open`` ran
    before step 1 was drawn)."""
    scene = context.scene
    mk = scene.fresing.maker
    problems_row(layout, scene)
    if mk.mode != "MORE":
        draw_simple(layout, context)
        return
    ws = MW.get(scene)
    for number, key, title in STEPS[1:]:
        box = layout.box()
        body = ui.fold(box, FOLD + key, f"{number}  {title}", closed=not default_open(scene, key),
                       state=state_of(scene, ws, key))
        if body is not None:
            DRAW[key](body, context, scene, ws)


def draw_simple(layout, context) -> None:
    try:
        from . import maker_simple
    except ImportError:
        maker_simple = None
    if maker_simple is not None and hasattr(maker_simple, "draw"):
        maker_simple.draw(layout, context)
        return
    box = layout.box()
    col = box.column()
    col.active = False
    col.label(text="2  Make the workshop", icon="HOME")
    ui.hint(col, context, "A rectangle with its doors in one go comes with the next update. Today: More – draw the "
                          "walls over the plan, then each room's roof, doors and lamps.")


def state_of(scene, ws, key: str) -> str:
    """The short grey state on a step's title row."""
    from ..core.words import plural
    if key == "machine":
        n = len(MW.machine_roots(scene))
        return plural(n, "model") if n else "no model"
    if key == "building":
        return "" if ws is None else dict(SHELL="Shell", FULL="Full")[scene.fresing.maker.detail]
    if ws is None:
        return ""
    if key == "walls":
        return plural(len(ws.walls), "wall")
    if key == "rooms":
        return plural(len(ws.rooms), "room")
    if key == "openings":
        return plural(len(ws.openings), "opening")
    if key == "columns":
        return plural(len(ws.columns), "column")
    if key in ("mezz", "marks"):
        from . import ui_maker_mezz
        return ui_maker_mezz.state_of(scene, ws, key)
    if key == "cranes":
        from . import ops_maker_cranes as K
        n = len(K.crane_ids(scene))
        return plural(n, "crane") if n else "no crane"
    return ""


def _picked(scene, *kinds):
    kind, ident, item = MW.picked(scene)
    return (kind, ident, item) if kind in kinds and item is not None else (kind, ident, None)


def draw_walls(col, context, scene, ws) -> None:
    from . import maker_plan
    mk = scene.fresing.maker
    if ws is None:
        ui.hint(col, context, "Click the corners of the walls over the plan in the view. A click on the first corner "
                              "closes the room; Enter ends a wall that stops.")
    button(col, "draw", style="primary")
    if ws is None:                                          # task 0625b: or start from a ready-made / saved one
        from . import ops_maker_presets
        ops_maker_presets.draw_more(col, context, scene)
    if maker_plan.has_plan(scene) and mk.plan.kind == "DXF":
        button(col, "from_layer")
    s = ui.split_props(col)
    s.prop(mk, "thickness")
    s.prop(mk, "side")
    kind, ident, item = _picked(scene, "wall", "corner")
    ui.gap(col)
    if item is None:
        if ws is not None:
            ui.hint(col, context, "Click a wall or a corner in the view to change it.")
        return
    if kind == "corner":
        _title(col, f"Corner {ident}", "picked")
        s = ui.split_props(col)
        s.prop(mk, "corner_x")
        s.prop(mk, "corner_y")
        button(col, "remove_item", text="Remove the corner and its walls")
        return
    _title(col, f"Wall from {item.a} to {item.b}", "picked")
    s = ui.split_props(col)
    s.prop(mk, "wall_thickness")
    _sized(s, mk, "wall_height", "wall_by_size", "HEIGHT")
    _sized(s, mk, "wall_plinth", "wall_by_size", "PLINTH")
    s.prop(mk, "wall_bulge")
    looks = _looks()
    if looks is not None and hasattr(looks, "draw_wall"):
        looks.draw_wall(col, ws, item)
    else:
        _choice(s, mk, "wall_material", "wall_out")
        _choice(s, mk, "wall_lining", "wall_in")
    button(col, "remove_item", text="Remove the wall")


def draw_rooms(col, context, scene, ws) -> None:
    mk = scene.fresing.maker
    if ws is None or not ws.rooms:
        ui.hint(col, context, "A room appears when walls close round it. Then its roof, floor, columns and lamps are "
                              "set here.")
        return
    kind, ident, item = _picked(scene, "room")
    rows = ws.rooms[:LIST_ROWS]
    if item is not None and item not in rows:
        rows = rows[:-1] + [item]
    lst = col.column(align=True)
    for r in rows:
        _pick_row(lst, f"room {r.id}", room_words(r), room_size(ws, r), r is item, "HOME")
    if len(ws.rooms) > len(rows):
        ui.hint(col, context, f"and {len(ws.rooms) - len(rows)} more – click a room in the view to pick it")
    ui.gap(col)
    if item is None:
        ui.hint(col, context, "Pick a room above, or click one in the view, to set its roof and lamps.")
        return
    s = ui.split_props(col)
    s.prop(mk, "room_name")
    s.prop(mk, "room_eaves")
    ui.gap(col, size=0.5)
    s = ui.split_props(col)
    s.prop(mk, "room_roof")
    sloped = item.roof in ("pitched", "mono", "sawtooth")
    sub = s.column(align=True)
    sub.active = sloped
    sub.prop(mk, "room_pitch")
    sub.prop(mk, "room_ridge")
    ang = sub.column(align=True)
    ang.active = sloped and not isinstance(item.ridge, str)
    ang.prop(mk, "room_ridge_angle")
    roofed = item.roof in ("flat", "pitched", "mono")          # a saw-tooth's glazing is its light (0624)
    sub = s.column(align=True)
    sub.active = roofed
    sub.prop(mk, "room_roof_lights")
    _sized(sub, mk, "room_light_width", "room_by_size", "LIGHT_WIDTH", zero="by the room's width")
    flat = s.column(align=True)
    flat.active = item.roof == "flat"
    _sized(flat, mk, "room_parapet", "room_by_size", "PARAPET")
    over = s.column(align=True)
    over.active = sloped
    _sized(over, mk, "room_overhang", "room_by_size", "OVERHANG")
    from . import ui_maker_mezz
    ui_maker_mezz.draw_room_rows(s, mk, item)                 # task 0624b: the saw-tooth's rows, the roof steel
    looks = _looks()
    if looks is not None and hasattr(looks, "draw_room"):
        looks.draw_room(col, ws, item)
    else:
        _choice(s, mk, "room_roof_material", "roof_out")
        _choice(s, mk, "room_floor", "floor")
    ui.gap(col, size=0.5)
    s = ui.split_props(col)
    s.prop(mk, "room_columns")
    sub = s.column(align=True)
    sub.active = item.columns != "none"
    _sized(sub, mk, "room_column_bay", "room_by_size", "COLUMN_BAY")
    across = sub.column(align=True)
    across.active = item.columns == "grid"
    _sized(across, mk, "room_column_across", "room_by_size", "COLUMN_ACROSS")
    sub.prop(mk, "room_column_section")
    ui.gap(col, size=0.5)
    s = ui.split_props(col)
    s.prop(mk, "room_lamps")
    sub = s.column(align=True)
    sub.active = item.lamps != "none"
    _sized(sub, mk, "room_lamp_spacing", "room_by_size", "LAMP_SPACING")
    _sized(sub, mk, "room_lamp_drop", "room_by_size", "LAMP_DROP")


def draw_openings(col, context, scene, ws) -> None:
    from . import maker_plan
    mk = scene.fresing.maker
    s = ui.split_props(col)
    s.prop(mk, "opening_kind")
    button(col, "opening", text="Add a " + W.OPENINGS[mk.opening_kind.lower()].words.lower(), style="big")
    if maker_plan.has_plan(scene) and mk.plan.kind == "DXF":
        button(col, "doors_from_layer")
    if ws is None:
        return
    kind, ident, item = _picked(scene, "opening")
    if ws.openings:
        ui.gap(col)
        rows = ws.openings[:LIST_ROWS]
        if item is not None and item not in rows:
            rows = rows[:-1] + [item]
        lst = col.column(align=True)
        for o in rows:
            _pick_row(lst, f"opening {o.id}", f"{opening_words(o)} {o.id}",
                      f"{_len(o.width)} × {_len(o.height)}", o is item,
                      "WINDOW" if o.kind == "window" else "HOME")
        if len(ws.openings) > len(rows):
            ui.hint(col, context, f"and {len(ws.openings) - len(rows)} more – click one in the view to pick it")
    ui.gap(col)
    button(col, "open_doors")                    # task 0622d: always drawn (greyed with no doors that open)
    if item is None:
        ui.hint(col, context, "Pick a door or window above, or click one in the view, to change it.")
        return
    _title(col, f"{opening_words(item)} in the wall from {_wall_ends(ws, item.wall)}", "picked")
    s = ui.split_props(col)
    s.prop(mk, "opening_type")
    s.prop(mk, "opening_at")
    s.prop(mk, "opening_width")
    s.prop(mk, "opening_height")
    s.prop(mk, "opening_sill")
    s.prop(mk, "opening_open", slider=True)
    s.prop(mk, "opening_flip")
    _door_rows(s, mk, item)
    looks = _looks()
    if looks is not None and hasattr(looks, "draw_opening"):
        looks.draw_opening(col, ws, item)
    else:
        _choice(s, mk, "opening_material", "glass" if item.kind == "window" else "leaf")
    from . import ops_own_opening
    ops_own_opening.draw(col, context, workshop=True)
    button(col, "remove_item", text="Remove the " + opening_words(item).lower())


def door_rows(item) -> dict:
    """Which of a door's own rows are in use for the picked opening (task 0622b). All four are always drawn – greyed
    when not used – so the page stays still when the kind changes (CLAUDE.md 6)."""
    from ..core import workshop_doors as D
    k = item.kind if D.opens(item) else ""
    d = D.door_of(item) if k else None
    return {"door_hand": k == "door" or (k == "gate" and d.style == "sliding"),
            "door_hood": k == "roller",
            "door_style": k == "gate",
            "door_swing": k in ("door", "double") or (k == "gate" and d.style == "swing")}


def _door_rows(s, mk, item) -> None:
    for name, used in door_rows(item).items():
        row = s.row(align=True)
        row.enabled = used
        row.prop(mk, name, expand=name != "door_swing")


def _wall_ends(ws, wid: str) -> str:
    try:
        w = ws.wall(wid)
    except W.WorkshopError:
        return wid
    return f"{w.a} to {w.b}"


def draw_columns(col, context, scene, ws) -> None:
    mk = scene.fresing.maker
    ui.hint(col, context, "A room's own rows of columns are set in 3 Rooms. Here: single columns anywhere.")
    button(col, "column", style="big")
    kind, ident, item = _picked(scene, "column")
    ui.gap(col)
    if item is None:
        if ws is not None and ws.columns:
            ui.hint(col, context, "Click a column in the view to change it.")
        return
    _title(col, f"Column {ident}", "picked")
    s = ui.split_props(col)
    s.prop(mk, "column_x")
    s.prop(mk, "column_y")
    s.prop(mk, "column_section")
    _sized(s, mk, "column_height", "column_by_size", "HEIGHT", zero="up to the roof")
    s.prop(mk, "column_turn")
    button(col, "remove_item", text="Remove the column")


def draw_machine(col, context, scene, ws) -> None:
    n = len(MW.machine_roots(scene))
    if not n:
        ui.hint(col, context, "No model in the project yet: import one first (1 Import).")
        return
    ui.hint(col, context, "The machine follows the mouse in the view; a click puts it down, R turns it 15°. "
                          + ("Every model moves together." if n > 1 else "Its parts keep their places on it."))
    ui.hint(col, context, MW.place_targets(scene, quick=True)[1] + ".")       # task 0700: what moves (a selection: only that)
    button(col, "machine", style="big")


def draw_building(col, context, scene, ws) -> None:
    from . import ops_maker_presets
    mk = scene.fresing.maker
    ops_maker_presets.draw_more(col, context, scene)        # task 0625b: Save as my workshop…, Use a saved workshop
    ui.gap(col, size=0.5)
    if not MW.has_workshop(scene):
        ui.hint(col, context, "Nothing to build yet: draw the walls in 2 Walls first.")
        return
    row = col.row(align=True)
    row.prop(mk, "detail", expand=True)
    looks = _looks()
    if looks is not None and hasattr(looks, "draw_workshop") and ws is not None:
        looks.draw_workshop(col, ws)
    row = col.row(align=True)
    sub = row.row(align=True)
    button(sub, "rebuild")
    sub = row.row(align=True)
    button(sub, "remove")
    said = MW.problems(scene)
    if said:
        ui.gap(col)
        _title(col, "Problems", str(len(said)))
        for line in said:
            ui.wrap(col, context, line, icon="DOT")


def _overhead_rows(col, s, mk, ws, got):
    """The rows only an overhead crane has: its girders, room and runway. Returns the layout the next rows go in."""
    s.row(align=True).prop(mk, "crane_girders", expand=True)
    s.prop(mk, "crane_hook_low")
    ui.gap(col, size=0.3)
    s = ui.split_props(col)
    s.prop(mk, "crane_room")
    _rail_row(s, mk)
    row = s.row(align=True)
    row.prop(mk, "crane_on")
    rm = next((r for r in ws.rooms if r.id == got[1].get("room")), None)
    sub = row.row(align=True)
    sub.active = rm is not None and rm.columns == "grid"
    sub.use_property_split = False
    sub.ui_units_x = 5
    sub.prop(mk, "crane_bay", text="Bay")
    s.row(align=True).prop(mk, "crane_along", expand=True)
    return s


def _stand_rows(col, s, mk, kind: str, got):
    """Task 0626b: the rows of a jib or gantry crane – its shape, then where it stands."""
    jib = kind in ("JIB_PILLAR", "JIB_WALL")
    if jib:
        s.prop(mk, "crane_reach")
        s.prop(mk, "crane_height")
        row = s.row(align=True)
        row.prop(mk, "crane_slew_from")
        sub = row.row(align=True)
        sub.use_property_split = False
        sub.prop(mk, "crane_slew_to", text="to")
    else:
        s.row(align=True).prop(mk, "crane_girders", expand=True)
        s.prop(mk, "crane_span")
        if kind == "GANTRY":
            s.prop(mk, "crane_track")
            s.prop(mk, "crane_height")
            row = s.row(align=True)
            row.prop(mk, "crane_cant_low")
            sub = row.row(align=True)
            sub.use_property_split = False
            sub.prop(mk, "crane_cant_high", text="and")
            s.row(align=True).prop(mk, "crane_travel", expand=True)
        else:
            _rail_row(s, mk)
    s.prop(mk, "crane_hook_low")
    ui.gap(col, size=0.3)
    s = ui.split_props(col)
    if kind == "JIB_WALL" and got[1].get("wall"):
        s.prop(mk, "crane_at")
    elif kind == "SEMI_GANTRY":
        r = s.row()
        r.active = False
        r.label(text="Drag its floor rail in the view to change the span", icon="BLANK1")
    else:
        row = s.row(align=True)
        row.active = kind != "JIB_WALL"             # (one on a column: drag it to another)
        row.prop(mk, "crane_x")
        sub = row.row(align=True)
        sub.use_property_split = False
        sub.prop(mk, "crane_y", text="Y")
        s.prop(mk, "crane_turn")
    return s


def _small_rows(col, s, K, mk, kind: str, scene):
    """Task 0831b: the rows of a light crane, a single track or a gantry on castors – its shape, then where it is."""
    hung = K.hung(scene)
    if kind != "GANTRY_CASTORS":
        s.row(align=True).prop(mk, "crane_supports", expand=True)
    s.row(align=True).prop(mk, "crane_chain", expand=True)
    if kind == "LIGHT":
        s.row(align=True).prop(mk, "crane_girders", expand=True)
    if hung:
        s.prop(mk, "crane_fills")

    def size(prop, key, **kw):                      # (grey: as the room lets it)
        r = s.row(align=True)
        r.active = not hung or K.typed(scene, key)
        r.prop(mk, prop, **kw)
    if kind != "MONORAIL":
        size("crane_small_span", "span")
    size("crane_small_track", "length", **({"text": "Rolls along"} if kind == "GANTRY_CASTORS" else {}))
    if kind == "GANTRY_CASTORS":
        s.prop(mk, "crane_aside")
    size("crane_small_height", "height", **({"text": "Beam height"} if kind == "GANTRY_CASTORS" else {}))
    s.prop(mk, "crane_hook_low")
    ui.gap(col, size=0.3)
    s = ui.split_props(col)
    if hung:
        s.prop(mk, "crane_room")
        s.row(align=True).prop(mk, "crane_along", expand=True)
        return s
    row = s.row(align=True)
    row.prop(mk, "crane_x")
    sub = row.row(align=True)
    sub.use_property_split = False
    sub.prop(mk, "crane_y", text="Y")
    s.prop(mk, "crane_turn")
    return s


def _rail_row(s, mk) -> None:
    row = s.row(align=True)                         # the rail: as high as fits (greyed number), or typed
    field = row.row(align=True)
    field.active = not mk.crane_rail_auto
    field.prop(mk, "crane_rail_z")
    row.prop(mk, "crane_rail_auto", text="", icon="LINKED" if mk.crane_rail_auto else "UNLINKED")


def draw_cranes(col, context, scene, ws) -> None:
    """Step 6 Cranes (task 0623b, DESIGN tasks/0623_prep §5): Add crane in a room, a row per crane, the picked crane's
    choices, its buttons and its line (always drawn: "Fits." or why it cannot stand)."""
    from . import ops_maker_cranes as K
    mk = scene.fresing.maker
    if ws is None or not ws.rooms:
        ui.hint(col, context, "A crane runs in a room: draw the walls first (2 Walls). Then Add crane here.")
        return
    from . import ops_maker_crane_place as P
    kind = P.add_kind()
    row = col.row(align=True)
    sp = row.split(factor=0.5, align=True)
    if kind in P.BY_ROOM:
        op = button(sp, "crane_add", style="primary")
        if op is not None and kind != "BRIDGE":     # task 0831b: a light crane or single track in the room
            op.kind = kind
    else:                                           # task 0626b: put down with clicks in the view
        op = button(sp, "crane_place", style="primary")
        if op is not None:
            op.kind = kind
    sub = sp.row(align=True)
    sub.scale_y = ui.BIG
    sub.prop(mk, "crane_add_kind", text="")
    row = ui.split_props(col).row(align=True)       # the room: for a crane that fits itself in it (the others: where you click)
    row.active = kind in P.BY_ROOM
    row.prop(mk, "crane_add_room")
    got = K.picked(scene)
    cid = got[0] if got else ""
    ids = K.crane_ids(scene)
    if ids:
        ui.gap(col, size=0.5)
        lst = col.column(align=True)
        for k in ids:
            runway, index = K.ids(k)
            e = next((x for x in K.entries(scene) if x["id"] == runway), None)
            raw = e["cranes"][index] if e is not None and isinstance(e["cranes"][index], dict) else {}
            _pick_row(lst, f"crane {k}", K.name_of(raw), K.row_state(scene, k), k == cid, "OBJECT_DATA")
    ui.gap(col)
    if got is None:
        if K.SAID["line"] and not K.SAID["cid"]:
            r = col.row()
            r.alert = True
            r.label(text=K.SAID["line"], icon="ERROR")
        else:
            ui.hint(col, context, "Pick a crane above to change it." if ids else
                    "Pick a kind, then Add crane: an overhead or light crane fits itself in the room, the others you "
                    "put down with clicks in the view.")
        lamps_block(col, context, scene)
        return
    s = ui.split_props(col)
    s.prop(mk, "crane_name")
    s.prop(mk, "crane_capacity")
    kind = K.kind_of(scene)
    small = kind in K.SM.KINDS
    if kind == "BRIDGE":
        s = _overhead_rows(col, s, mk, ws, got)
    elif small:
        s = _small_rows(col, s, K, mk, kind, scene)
    else:
        s = _stand_rows(col, s, mk, kind, got)
    if not small:                                   # (a small crane's chain hoist has its pendant or hand chain)
        row = s.row(align=True)
        row.active = not K.chain_hoist(kind, got[2])    # (0831a's chain hoist on a small jib always has a pendant)
        row.prop(mk, "crane_control", expand=True)
        sub = row.row(align=True)
        sub.active = mk.crane_control == "RADIO"
        sub.prop(mk, "crane_remote", text="Remote")
    if kind not in ("JIB_PILLAR", "JIB_WALL") and not small:
        s.row(align=True).prop(mk, "crane_walkway", expand=True)
    row = s.row(align=True)                         # task 0803c
    row.active = K.hoist(scene) is not None
    row.prop(mk, "crane_swing", expand=True)
    ui.gap(col, size=0.3)
    for key, prop in (("colour", "crane_paint_bridge"), ("colour_trolley", "crane_paint_trolley"),
                      ("colour_hook", "crane_paint_hook"), ("colour_runway", "crane_paint_runway")):
        r = col.row(align=True)
        sp = r.split(factor=0.3, align=True)
        sp.label(text=SECTION_WORDS_OF.get(kind, {}).get(key, C_SECTION_WORDS[key]))
        rest = sp.row(align=True)
        sw = rest.row(align=True)
        sw.ui_units_x = 2
        sw.prop(mk, prop, text="")
        rest.label(text=K.colour_words(scene, key))
        op = rest.operator("fresing.ws_crane_ral", text="", icon="VIEWZOOM")
        op.section = key
    ui.gap(col, size=0.3)
    row = col.row(align=True)
    button(row, "crane_second", text="Second crane")
    from . import maker_cranes as MC
    _index, lm = MC.motion_of(scene, cid)
    old = lm is not None and MC.stale(scene, lm)    # task 0834b: one the user changed, for the hall as it was
    button(row, "crane_lead", text="Make again" if old else "")
    button(row, "crane_remove")
    play_row(col, scene, cid)
    r = col.row()                                   # the crane's line: always there (the panel stays still)
    stops = K.problem_stops(scene, cid)
    line = K.problem_line(scene, cid)
    r.alert = stops
    r.label(text=line, icon="ERROR" if stops else ("CHECKMARK" if line == "Fits." else "INFO"))
    if K.hung(scene):                               # task 0831b: always said under a crane that hangs from the roof
        ui.wrap(col, context, K.SM.HANGS, icon="INFO")
    crash = MC.crash_line(scene, cid)               # (these come and go: at the bottom of the box)
    if old:
        ui.wrap(col, context, MC.stale_words(scene, lm), icon="INFO")
    elif MC.says(lm):
        ui.wrap(col, context, "Lift and move: " + MC.says(lm), icon="INFO")
    if crash:
        ui.wrap(col, context, crash, icon="ERROR", alert=True)
    lamps_block(col, context, scene)


def play_row(col, scene, cid: str) -> None:
    """Task 0748: Play and the slider of the crane's *Lift and move*, in this window; always a row."""
    from . import maker_cranes as MC
    index, lm = MC.motion_of(scene, cid)
    row = col.row(align=True)
    if lm is None:
        row.active = False
        row.label(text="Lift and move makes a motion to play here.", icon="BLANK1")
        return
    row.prop(lm, "position", text="", slider=True)
    back = lm.position >= 99.95
    op = row.operator("fresing.lead_play", text="Back" if back else "Play", icon="PLAY_REVERSE" if back else "PLAY")
    op.index = index


C_SECTION_WORDS = {"colour": "Bridge", "colour_trolley": "Trolley", "colour_hook": "Hook block",
                   "colour_runway": "Runway"}
SECTION_WORDS_OF = {"JIB_PILLAR": {"colour": "Arm", "colour_runway": "Pillar"},                    # task 0626b
                    "JIB_WALL": {"colour": "Arm", "colour_runway": "Brackets"},
                    "GANTRY": {"colour": "Gantry", "colour_runway": "Rails"},
                    "SEMI_GANTRY": {"colour": "Gantry", "colour_runway": "Beam"},
                    "LIGHT": {"colour_trolley": "Hoist", "colour_hook": "Hook", "colour_runway": "Tracks"},      # 0831b
                    "MONORAIL": {"colour": "Track", "colour_trolley": "Hoist", "colour_hook": "Hook",
                                 "colour_runway": "Supports"},
                    "GANTRY_CASTORS": {"colour": "Gantry", "colour_trolley": "Hoist", "colour_hook": "Hook",
                                       "colour_runway": "Castors"}}

def draw_mezz(col, context, scene, ws) -> None:
    from . import ui_maker_mezz
    ui_maker_mezz.draw_mezzanines(col, context, scene, ws)


def draw_marks(col, context, scene, ws) -> None:
    from . import ui_maker_mezz
    ui_maker_mezz.draw_markings(col, context, scene, ws)


DRAW = {"walls": draw_walls, "rooms": draw_rooms, "openings": draw_openings, "columns": draw_columns,
        "cranes": draw_cranes, "mezz": draw_mezz, "marks": draw_marks, "machine": draw_machine,
        "building": draw_building}


# ---------------------------------------------------------------------------------------------------- operators

class FRESING_OT_ws_show(bpy.types.Operator):
    """Shows this room's, opening's, crane's, mezzanine's or marking's settings on the page, and marks it in the view"""

    bl_idname = "fresing.ws_show"
    bl_label = "Pick"
    bl_options = {"INTERNAL"}

    what: bpy.props.StringProperty(
        options={"SKIP_SAVE"}, description="What to pick: \"room r1\", \"opening o2\", \"wall w3\", \"crane k1\" …")

    def execute(self, context):
        mk = context.scene.fresing.maker
        kind = self.what.partition(" ")[0]
        if kind not in MW.PICK_KINDS and kind not in ("crane", "mezzanine", "marking"):
            return {"CANCELLED"}
        mk.pick = "" if mk.pick == self.what else self.what
        try:
            from . import maker_window
            maker_window.redraw()
        except Exception:  # noqa: BLE001 – a pick never fails over a redraw
            pass
        return {"FINISHED"}


class FRESING_OT_ws_later(bpy.types.Operator):
    """Comes with the next update of the Workshop tab"""

    bl_idname = "fresing.ws_later"
    bl_label = "Comes later"
    bl_options = {"INTERNAL"}

    what: bpy.props.StringProperty(options={"SKIP_SAVE"}, description="The button's own operator")

    @classmethod
    def description(cls, context, props):
        return LATER.get(props.what, "This button") + ". It comes with the next update of the Workshop tab."

    @classmethod
    def poll(cls, context):
        return False

    def execute(self, context):
        return {"CANCELLED"}


CLASSES = (FRESING_OT_ws_show, FRESING_OT_ws_later)
