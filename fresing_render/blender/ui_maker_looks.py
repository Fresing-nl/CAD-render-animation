"""The look rows of the Workshop tab (task 0621f; designed in prep P0621, ``tasks/0621_prep/DESIGN.md`` §3.6).

0620c's page (``ui_maker_workshop``) calls, for the picked thing:

- ``draw_wall(layout, ws, wall)``: **Outside** ``[Sandwich panels ▾] [RAL 9002 ▾]``, **Inside** ``[Panel liner ▾]`` and
  **Same for every wall**;
- ``draw_room(layout, ws, room)``: **Roof** ``[Trapezoid sheet ▾] [RAL 7016 ▾]``, **Floor** ``[Concrete ▾]``;
- ``draw_opening(layout, ws, opening)``: **Door** / **Glass** ``[…▾] [colour ▾]``;
- ``draw_workshop(layout, ws)`` (step 7 Building): **Weather** ``New · Used · Old``.

A row shows the look the face really gets (``core/workshop_looks.Context`` – a shed's standard differs from a hall's) and
writes the choice string of §3.1 (``"<look id> <colour>"``) into the workshop's one stored text. A choice that does not
read shows the standard and its note as a grey hint under the row – never an error.

**A look change rebuilds no mesh** (DESIGN §3.6): the settings are stored and the parts the change touches only get
their faces re-pointed (``maker_workshop.AFTER``: ``maker_looks.after`` + the floors' wear map). Only where a look
changes the building itself – a wall from sheet to brick loses its corner flashings – or a door's own model must follow
does 0620's rebuild in place run (``maker_workshop.set_wall`` / ``set_opening``).

The colours are the app's RAL list (``core/ral.py``, as the Looks groups: a search list), brick its five tones.
"""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty, StringProperty

from ..core import ral
from ..core import workshop as W
from ..core import workshop_looks as WL
from . import maker_workshop as MW

# a row: (what the workshop item is, its attribute, the choice field of workshop_looks, the face kind it shows,
#         the part whose faces it shows ("{id}" = the item's id), its label)
ROWS = {
    "wall": ("wall", "material", "wall", "wall_out", "wall {id}", "Outside"),
    "lining": ("wall", "lining", "lining", "wall_in", "wall {id}", "Inside"),
    "roof": ("room", "roof_material", "roof", "roof_out", "roof {id}", "Roof"),
    "floor": ("room", "floor", "floor", "floor", "floor {id}", "Floor"),
    "leaf": ("opening", "material", "leaf", "leaf", "opening {id} leaf", "Door"),
    "glass": ("opening", "material", "glass", "glass", "opening {id} frame", "Glass"),
}
NO_COLOUR = ("concrete_panel", "concrete", "bitumen", "fibre_cement", "glass_clear", "glass_opal",
             # task 0820b
             "cast_concrete", "roof_green", "roof_solar", "concrete_worn", "concrete_stained", "concrete_patched",
             "wood_blocks")
#: looks of a material with a colour of its own (task 0820b): picking one drops the paint colour of the look before it
OWN_FIRST = ("larch", "roof_tiles", "floor_tiles", "door_timber")
#: looks that are more than a surface: the part they bring (rails, solar panels) is made or taken away with them
SHAPED = ("steel_rails", "roof_solar")
STANDARD = "STANDARD"
TONES = tuple(WL.BRICK_TONES)
WEATHER_WORDS = {"new": ("New", "Clean, as built: hardly any dirt, no streaks"),
                 "used": ("Used", "A few years in use: dirt at the foot of the walls, faint streaks, worn floor lanes "
                                  "(the standard)"),
                 "old": ("Old", "Many years: dirt and rain streaks, faded paint, rust at the edges, moss on the roof")}


def row_of_opening(opening) -> str:
    """A window's row is its glass, every other opening's its leaf."""
    return "glass" if getattr(opening, "kind", "") == "window" else "leaf"


def takes(look) -> str:
    """What colour a look takes: "ral" (any RAL colour, owner's answer Q3), "tone" (brick) or "" (its own)."""
    if look.id in NO_COLOUR:
        return ""
    if look.recipe == "brick":
        return "tone"
    return "ral"


def item_of(ws, row: str, ident: str):
    what = ROWS[row][0]
    try:
        return getattr(ws, what)(ident)
    except W.WorkshopError:
        return None


def shown(ws, row: str, ident: str) -> WL.Resolved:
    """The look the row's faces get now (the standard of their place when the choice is empty or does not read)."""
    what, attr, _fld, kind, part, _label = ROWS[row]
    item = item_of(ws, row, ident)
    choice = getattr(item, attr, "") if item is not None else ""
    return WL.Context(ws).face(part.format(id=ident), kind, choice if isinstance(choice, str) else "")


def colour_words(res: WL.Resolved, choice: str) -> str:
    """The colour button's words: the RAL code / tone written in the choice, else the look's own."""
    lid, text = WL.parse(choice)
    if lid == res.look.id and text and not res.note:
        return text.title() if text in TONES else text
    near = lambda c: all(abs(x - y) < 0.01 for x, y in zip(c, res.colour))     # noqa: E731
    for tone, c in (WL.BRICK_TONES.items() if takes(res.look) == "tone" else WL.NAMED.items()):
        if near(c):
            return tone.title()
    code, _name, _hex = ral.nearest(res.colour)
    return f"RAL {code}"


def with_look(choice: str, look_id: str) -> str:
    """The choice after picking another look: a colour the new look can wear is kept (a RAL code on sheet → sheet,
    a tone on brick → brick), anything else falls back to the look's own colour."""
    _lid, text = WL.parse(choice)
    lk = WL.LOOK[look_id]
    kind = takes(lk)
    keep = text and look_id not in OWN_FIRST and ((kind == "tone" and text in TONES) or (kind == "ral" and text not in TONES))
    return f"{look_id} {text}" if keep else look_id


def with_colour(choice: str, res: WL.Resolved, colour: str) -> str:
    """The choice after picking a colour ("" = the look's own) for the look the row shows."""
    return f"{res.look.id} {colour}" if colour else res.look.id


def _sheet(choice: str) -> bool:
    head = (choice or "").split()
    return not head or head[0] in W.SHEET_LOOKS          # core/workshop._sheet: a sheet wall has corner flashings


def _shaped(choice: str) -> str:
    """The look of ``SHAPED`` a choice names ("" = only a surface)."""
    head = (choice or "").split()
    return head[0] if head and head[0] in SHAPED else ""


def set_choice(scene, row: str, ident: str, value: str) -> str:
    """Write one row's choice and give the faces their new look. Returns "slots" (only faces re-pointed) or "rebuilt"
    (0620's rebuild in place ran: the building changed – flashings – or a door's model follows)."""
    what, attr = ROWS[row][:2]
    ws = MW.copy(scene)
    item = item_of(ws, row, ident)
    if item is None:
        raise MW.WorkshopError(f"There is no {what} {ident} in this workshop.")
    old = getattr(item, attr)
    if old == value:
        return ""
    if what == "opening":
        MW.set_opening(scene, ident, **{attr: value})
        return "rebuilt"
    if what == "wall" and attr == "material" and _sheet(old) != _sheet(value):
        MW.set_wall(scene, ident, **{attr: value})
        return "rebuilt"
    if _shaped(old) != _shaped(value):                   # task 0820b: rails or solar panels come or go
        (MW.set_wall if what == "wall" else MW.set_room)(scene, ident, **{attr: value})
        return "rebuilt"
    setattr(item, attr, value)
    restyle(scene, ws, W.changes(ws, detail=MW.detail(scene), **{what: ident}))
    return "slots"


def restyle(scene, ws, names) -> None:
    """Store the settings and re-point the faces of ``names`` (no mesh is made again)."""
    from . import maker_far
    MW.put(scene, ws)
    maker_far.restyled(scene, ws, names)                 # task 0820c: buildings that are one object
    names = set(names) & set(MW.objects(scene))
    for fn in MW.AFTER:
        fn(scene, ws, names)


def same_for_every_wall(scene, wid: str) -> int:
    """Every wall gets the outside and inside look of wall ``wid``. Returns how many walls changed."""
    ws = MW.copy(scene)
    src = ws.wall(wid)
    det = MW.detail(scene)
    was = W.topology(ws)
    was_names = set(W.part_names(ws, detail=det))
    changed, building = [], False
    for w in ws.walls:
        if (w.material, w.lining) == (src.material, src.lining):
            continue
        building |= _sheet(w.material) != _sheet(src.material) or _shaped(w.lining) != _shaped(src.lining)
        w.material, w.lining = src.material, src.lining
        changed.append(w.id)
    if not changed:
        return 0
    names = set()
    for w in changed:
        names |= W.changes(ws, detail=det, was=was, wall=w)
    if building:
        MW.rebuild(scene, ws, names, was_names)
    else:
        restyle(scene, ws, names)
    return len(changed)


def set_weather(scene, weather: str) -> None:
    """The workshop's weather; every part's faces follow (the floors' wear map too)."""
    if weather not in W.WEATHERS:
        raise MW.WorkshopError(f"The weather is one of {', '.join(W.WEATHERS)}, not \"{weather}\".")
    ws = MW.copy(scene)
    if not WL.forget_ages(ws) and ws.weather == weather:       # task 0820b: a building with an age of its own follows
        return
    ws.weather = weather
    restyle(scene, ws, set(W.part_names(ws, detail=MW.detail(scene))))


# ------------------------------------------------------------------------------------------------------------- drawing

def _row(layout, ws, row: str, ident: str, choice: str) -> None:
    res = shown(ws, row, ident)
    sp = layout.split(factor=0.4, align=True)
    left = sp.row(align=True)
    left.alignment = "RIGHT"
    left.label(text=ROWS[row][5])
    right = sp.row(align=True)
    right.menu(MENUS[row].bl_idname, text=res.look.words)
    kind = takes(res.look)
    if kind == "ral":
        op = right.operator(FRESING_OT_ws_look_colour.bl_idname, text=colour_words(res, choice))
        op.row = row
    elif kind == "tone":
        right.menu(TONE_MENUS[row].bl_idname, text=colour_words(res, choice))
    if res.note:
        col = layout.column(align=True)
        col.active = False
        col.label(text=res.note, icon="INFO")


def draw_wall(layout, ws, wall) -> None:
    col = layout.column(align=True)
    _row(col, ws, "wall", wall.id, wall.material)
    _row(col, ws, "lining", wall.id, wall.lining)
    if len(ws.walls) > 1:
        sp = layout.split(factor=0.4, align=True)
        sp.label(text="")
        sp.operator(FRESING_OT_ws_look_all_walls.bl_idname, icon="DUPLICATE")


def draw_room(layout, ws, room) -> None:
    col = layout.column(align=True)
    if room.roof != "open":
        _row(col, ws, "roof", room.id, room.roof_material)
    _row(col, ws, "floor", room.id, room.floor)


def draw_opening(layout, ws, opening) -> None:
    _row(layout.column(align=True), ws, row_of_opening(opening), opening.id, opening.material)


def draw_workshop(layout, ws) -> None:
    sp = layout.split(factor=0.4, align=True)
    left = sp.row(align=True)
    left.alignment = "RIGHT"
    left.label(text="Weather")
    right = sp.row(align=True)
    mixed = WL.own_ages(ws)                              # task 0820b: buildings of different ages: none is pressed
    for w in W.WEATHERS:
        op = right.operator(FRESING_OT_ws_weather.bl_idname, text=WEATHER_WORDS[w][0], depress=ws.weather == w and not mixed)
        op.weather = w


# ----------------------------------------------------------------------------------------------------------- operators

def _picked(context, row: str):
    """(id, item) of the picked wall / room / opening the row belongs to, or (None, None)."""
    kind, ident, item = MW.picked(context.scene)
    if item is None or kind != ROWS[row][0]:
        return None, None
    return ident, item


def _done(context) -> None:
    try:
        from . import maker_window
        maker_window.redraw()
    except Exception:  # noqa: BLE001 – a redraw never stops a change
        pass


class FRESING_OT_ws_look(bpy.types.Operator):
    """Gives the picked wall, roof, floor or door this look. Only the faces change: nothing is built again"""

    bl_idname = "fresing.ws_look"
    bl_label = "Look"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    row: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    look: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    @classmethod
    def description(cls, context, props):
        lk = WL.LOOK.get(props.look)
        return (lk.tip if lk else "") + " Only the faces change: nothing is built again"

    def execute(self, context):
        if self.row not in ROWS or self.look not in WL.LOOK:
            return {"CANCELLED"}
        ident, item = _picked(context, self.row)
        if item is None:
            self.report({"INFO"}, "Pick a wall, a room or an opening first")
            return {"CANCELLED"}
        attr = ROWS[self.row][1]
        try:
            set_choice(context.scene, self.row, ident, with_look(getattr(item, attr), self.look))
        except W.WorkshopError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        _done(context)
        return {"FINISHED"}


def _colour_items(_self, _context):
    return COLOUR_ITEMS


COLOUR_ITEMS = [(STANDARD, "Standard colour of the look", "The look's own colour")] + \
               [(c, f"RAL {c} {n}", h) for c, n, h in ral.RAL_CLASSIC]


class FRESING_OT_ws_look_colour(bpy.types.Operator):
    """Picks the colour of the look beside it from the RAL list (type to search: a number or a name, e.g. 7016 or
    anthracite). Only the faces change"""

    bl_idname = "fresing.ws_look_colour"
    bl_label = "Colour"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}
    bl_property = "code"

    row: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    code: EnumProperty(items=_colour_items, options={"SKIP_SAVE"})
    tone: StringProperty(options={"HIDDEN", "SKIP_SAVE"},
                         description="A brick tone (red, brown, yellow, grey, dark) instead of a RAL colour")

    def invoke(self, context, event):
        if self.tone:
            return self.execute(context)
        context.window_manager.invoke_search_popup(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        if self.row not in ROWS:
            return {"CANCELLED"}
        ident, item = _picked(context, self.row)
        if item is None:
            return {"CANCELLED"}
        ws = MW.get(context.scene)
        res = shown(ws, self.row, ident)
        if self.tone:
            colour = self.tone if self.tone in TONES else ""
        else:
            colour = "" if self.code == STANDARD else f"RAL {self.code}"
        try:
            set_choice(context.scene, self.row, ident, with_colour(getattr(item, ROWS[self.row][1]), res, colour))
        except W.WorkshopError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        _done(context)
        return {"FINISHED"}


class FRESING_OT_ws_look_all_walls(bpy.types.Operator):
    """Gives every wall of the workshop the outside and inside look (and colour) of the picked wall"""

    bl_idname = "fresing.ws_look_all_walls"
    bl_label = "Same for every wall"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    def execute(self, context):
        ident, item = _picked(context, "wall")
        if item is None:
            self.report({"INFO"}, "Pick a wall first")
            return {"CANCELLED"}
        try:
            n = same_for_every_wall(context.scene, ident)
        except W.WorkshopError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        from ..core import words
        self.report({"INFO"}, f"{words.plural(n, 'wall')} changed" if n else "Every wall has this look already")
        _done(context)
        return {"FINISHED"}


class FRESING_OT_ws_weather(bpy.types.Operator):
    """How weathered the whole workshop looks. Only the faces change: nothing is built again"""

    bl_idname = "fresing.ws_weather"
    bl_label = "Weather"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    weather: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    @classmethod
    def description(cls, context, props):
        return WEATHER_WORDS.get(props.weather, ("", cls.__doc__))[1] + ". Only the faces change"

    def execute(self, context):
        try:
            set_weather(context.scene, self.weather)
        except W.WorkshopError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        _done(context)
        return {"FINISHED"}


class _LookMenu:
    """The looks a row offers (``workshop_looks.choices``: the standard first)."""

    bl_label = "Look"
    row = ""

    def draw(self, context):
        lay = self.layout
        for lid, words, _tip in WL.choices(ROWS[self.row][2]):
            op = lay.operator(FRESING_OT_ws_look.bl_idname, text=words)
            op.row = self.row
            op.look = lid


def _menu(row: str):
    return type(f"FRESING_MT_ws_look_{row}", (_LookMenu, bpy.types.Menu),
                {"bl_idname": f"FRESING_MT_ws_look_{row}", "row": row, "__doc__": f"The looks of a {row}"})


MENUS = {row: _menu(row) for row in ROWS}


class _ToneMenu:
    """The brick's five tones."""

    bl_label = "Brick tone"
    row = ""

    def draw(self, context):
        for tone in TONES:
            op = self.layout.operator(FRESING_OT_ws_look_colour.bl_idname, text=tone.title())
            op.row = self.row
            op.tone = tone


TONE_MENUS = {row: type(f"FRESING_MT_ws_tone_{row}", (_ToneMenu, bpy.types.Menu),
                        {"bl_idname": f"FRESING_MT_ws_tone_{row}", "row": row, "__doc__": "The brick's tones"})
              for row in ("wall", "lining")}


CLASSES = (FRESING_OT_ws_look, FRESING_OT_ws_look_colour, FRESING_OT_ws_look_all_walls, FRESING_OT_ws_weather,
           *MENUS.values(), *TONE_MENUS.values())


# ------------------------------------------------------------------------------- the tour's / PC check's corner shot

def corner_camera(scene):
    """A camera at eye height a few metres off the workshop's front-left corner, looking along the front wall: the
    cladding, the corner flashing, the plinth and its drip, the roof's edge and gutter close up (tour stop
    ``maker_workshop_looks``, PC check ``maker.looks``). The scene's camera is left as it was."""
    from mathutils import Vector
    from . import cameras
    keep = scene.camera
    ws = MW.get(scene)
    xs = [p[0] for p in ws.nodes.values()]
    ys = [p[1] for p in ws.nodes.values()]
    x0, y0, x1 = min(xs), min(ys), max(xs)
    cam = cameras.add_camera(scene, "ISO", 24.0, "Workshop corner")
    eye = Vector((x0 - 4.5, y0 - 6.0, 1.6))
    aim = Vector((x0 + min(6.0, (x1 - x0) * 0.3), y0, 2.6))
    m = (aim - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = eye
    cam.rotation_mode = "XYZ"
    cam.matrix_world = m
    scene.camera = keep
    return cam


def check_test(scene) -> str:
    """Every face of the workshop wears a look of 0621 (none the plain stand-in), in the workshop's weather. Raises in
    words; returns a line for the tour / PC check."""
    import numpy as np
    ws = MW.get(scene)
    if ws is None:
        raise RuntimeError("there is no workshop")
    obs = MW.objects(scene)
    stand_in, keys = [], set()
    for name, ob in obs.items():
        me = ob.data
        mi = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get("material_index", mi)
        for i in set(mi.tolist()):
            m = me.materials[i] if i < len(me.materials) else None
            if m is None or "fr_ws_key" not in m:
                stand_in.append(name)
                break
            if m.get("fr_ws_age") != ws.weather:
                raise RuntimeError(f"{name} wears {m.name}, not the workshop's weather \"{ws.weather}\"")
            keys.add(m["fr_ws_key"])
    if stand_in:
        raise RuntimeError(f"{len(stand_in)} parts wear the plain stand-in, not a look (e.g. {stand_in[0]})")
    # task 0725 (0666 B 0621a-1 / -2): the doors – models of their own – wear the workshop's weather too
    from . import maker_looks
    pieces = maker_looks.door_pieces(scene)
    for ob in pieces:
        me = ob.data
        mi = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get("material_index", mi)
        for i in set(mi.tolist()):
            m = me.materials[i] if i < len(me.materials) else None
            if m is not None and "fr_ws_key" in m and m.get("fr_ws_age") != ws.weather:
                raise RuntimeError(f"{ob.name} (a door) wears {m.name}, not the workshop's weather \"{ws.weather}\"")
    doors = f", {len(pieces)} door pieces" if pieces else ""
    return f"{len(obs)} parts in {len(keys)} looks{doors}, weather {WEATHER_WORDS[ws.weather][0]}"
