"""The "Lay line" window's buttons (task 0532e): the window (**Lay line…** in 4 Motion > Cables and paths), Find stations,
Pick in the view, From the list…, Into the sea, the picked row's up / down / remove / other side / show, and **Make the
cable** / **Update the cable**.

Only Make / Update changes the project: one undo step. All others change the window's own list (``lay_window.Plan``: plain
values, never saved – nothing for an undo step to keep) or only select and zoom. The window's fields are the operator's
own properties with ``get`` / ``set`` on that list, so nothing is stored twice; lengths show in the user's units.
"""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty, FloatProperty, IntProperty, StringProperty

from ..core import lay_list as L
from ..core.words import plural
from . import build, drawn, flex, lay_window as W, paths, units_fields as UF
from .ops_drawn import _Picker, _refuse

NEW = "NEW"                             # the choice "New cable"
WIDTH, HEIGHT = 620, 760


def _redraw() -> None:
    from . import panels
    panels.redraw()


def _say(context, op, text: str, level: str = "INFO") -> None:
    context.scene.fresing.last_message = text
    op.report({level}, text)


# ---------------------------------------------------------------------------------------------------------------------
# the window's fields: get / set on the list's numbers
# ---------------------------------------------------------------------------------------------------------------------

_CHOICES: list = []                     # (kept: Blender holds no reference to an enum's own strings)


def _cable_items(self, context):
    scene = (context or bpy.context).scene
    items = [(NEW, "New cable", "Make a new cable from the list", "ADD", 0)]
    for i, it in enumerate(scene.fresing.cables):
        items.append((it.name, it.name, f"Show the stations of the cable '{it.name}'", "NONE", i + 1))
    _CHOICES[:] = items
    return _CHOICES


def _get_cable(self) -> int:
    scene = bpy.context.scene
    name = W.shown(scene)
    return next((i + 1 for i, it in enumerate(scene.fresing.cables) if it.name == name), 0) if name else 0


def _set_cable(self, value) -> None:
    scene = bpy.context.scene
    cables = scene.fresing.cables
    name = cables[value - 1].name if 0 < value <= len(cables) else ""
    if name != W.shown(scene) or not name:
        W.show(scene, name)
        _redraw()


def _plan() -> W.Plan:
    return W.plan(bpy.context.scene)


def _get_name(self) -> str:
    return _plan().name


def _set_name(self, value) -> None:
    p = _plan()
    if value.strip() and value != p.name:
        p.name = value.strip()
        if p.cable:
            W.touched(p)


def _number(key: str, kind: str) -> tuple:
    """(get, set) of a number of the list, in the user's unit of ``kind``."""
    def get(self):
        return float(getattr(_plan(), key)) * UF.shown_unit(kind)[0]

    def set_(self, value):
        p = _plan()
        value = max(float(value) / UF.shown_unit(kind)[0], 0.0)
        if abs(value - float(getattr(p, key))) > 1e-7 * max(1.0, abs(value)):
            setattr(p, key, value)
            W.touched(p)
            _redraw()
    return get, set_


_DIA, _DEPTH, _BACK = _number("diameter", "size"), _number("depth", "distance"), _number("layback", "distance")
KINDS = {"diameter": "size", "depth": "distance", "layback": "distance"}


class FRESING_OT_lay_window(bpy.types.Operator):
    """Opens the Lay line window: list what the cable runs over, from the carousel to the seabed – found by the app, picked
    from a list or clicked on the model –, see at once what is wrong between which two, then make the cable. An
    existing cable shows its own stations there"""

    bl_idname = "fresing.lay_window"
    bl_label = "Lay line…"
    fr_form = "window"
    fr_page = "a window one works in: Return does not close it, clicks go to the model beside it"

    cable: EnumProperty(name="Cable", items=_cable_items, get=_get_cable, set=_set_cable,
                        description="Which cable the list is for: a new one, or one that is there – its stations then fill "
                                    "the list")
    cable_name: StringProperty(name="Name", get=_get_name, set=_set_name,
                               description="The cable's name, as it shows in 4 Motion > Cables and paths")
    diameter: FloatProperty(name="Cable Ø", get=_DIA[0], set=_DIA[1], min=0.0, precision=1,
                            description="The cable's outside diameter, from its data sheet. Every station is checked for it")
    depth: FloatProperty(name="Water depth", get=_DEPTH[0], set=_DEPTH[1], min=0.0, precision=1,
                         description="From the water's surface down to the seabed. Used when the last station is the sea")
    layback: FloatProperty(name="Layback", get=_BACK[0], set=_BACK[1], min=0.0, precision=1,
                           description="How far behind the last station the cable touches the seabed, measured level. Used "
                                       "when the last station is the sea")

    @classmethod
    def poll(cls, context):
        scene = context.scene
        if scene is None or not hasattr(scene, "fresing") or not scene.fresing.model_count:
            cls.poll_message_set("Import a model first")
            return False
        return True

    def invoke(self, context, event):
        from . import form_window
        scene = context.scene
        if not form_window.is_open(self.bl_idname):
            open_on(scene)
        return form_window.open(self, context, width=WIDTH, height=HEIGHT, min_width=520, title="Lay line", confirm=None,
                                icon="FORCE_VORTEX")

    def execute(self, context):
        return {"FINISHED"}

    def draw(self, context):
        from . import ui_lay_window
        ui_lay_window.draw(self.layout, context, self)


def open_on(scene) -> W.Plan:
    """What the window opens on: the list left unfinished, else the cable picked in 4 Motion > Cables and paths, else a
    new line."""
    new = W._STATE["plans"].get("")
    busy = new is not None and new.rows and not new.made
    item = paths.active(scene)
    if item is not None and not busy:
        return W.show(scene, item.name)
    return W.show(scene, "")


# ---------------------------------------------------------------------------------------------------------------------
# the list
# ---------------------------------------------------------------------------------------------------------------------

class _ListButton:
    """A button that changes the window's own list (not the project: no undo step)."""

    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        scene = context.scene
        if scene is None or not hasattr(scene, "fresing") or not scene.fresing.model_count:
            return False
        if not W.plan(scene).drawn:
            cls.poll_message_set("This cable was read from the CAD file: its path is the CAD cable's")
            return False
        return True


class _RowButton(_ListButton):
    """… on the picked row."""

    @classmethod
    def poll(cls, context):
        if not super().poll(context):
            return False
        p = W.plan(context.scene)
        if not 0 <= p.picked < len(p.rows):
            cls.poll_message_set("Click a station in the list first")
            return False
        return True


class FRESING_OT_lay_find(_ListButton, bpy.types.Operator):
    """Fills the list with the stations the app is sure of: the carousel's coil, the tensioners, and the sheaves,
    rollers and chutes on their line. What it is not sure of it names below the list. Look at each row after it"""

    bl_idname = "fresing.lay_find"
    bl_label = "Find stations"
    fr_form = "popup"                       # (asks once, only when a list is there: it takes that list's place)

    def invoke(self, context, event):
        p = W.plan(context.scene)
        if len(p.rows) > 1 and not bpy.app.background:
            return context.window_manager.invoke_confirm(
                self, event, title="Find the stations again?", confirm_text="Find stations", icon="QUESTION",
                message=f"The {plural(len(p.rows), 'station')} in the list now give way to what the app finds.")
        return self.execute(context)

    def execute(self, context):
        scene = context.scene
        p = W.plan(scene)
        found = W.find(scene, p.diameter)
        p.note = found.note
        if found.rows:
            p.rows, p.picked = found.rows, -1
            W.touched(p)
        _redraw()
        _say(context, self, f"{plural(len(found.rows), 'station')} found" + (f". {found.note}" if found.note else ""))
        return {"FINISHED"}


class FRESING_OT_lay_row(bpy.types.Operator):
    """Picks this station: the buttons under the list then act on it, and the next station you add comes after it"""

    bl_idname = "fresing.lay_row"
    bl_label = "Pick this station"
    bl_options = {"INTERNAL"}

    index: IntProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        p = W.plan(context.scene)
        p.picked = self.index if p.picked != self.index else -1
        _redraw()
        return {"FINISHED"}


def _added(context, op, p: W.Plan, row: L.Row) -> int:
    i = L.put(p.rows, p.picked, row)
    p.picked, p.note = i, ""
    W.touched(p)
    _redraw()
    return i


_PARTS: list = []


def _part_items(self, context):
    scene = (context or bpy.context).scene
    got = [(name, text, "") for name, text in W.choices(scene, W.plan(scene))]
    _PARTS[:] = got or [("", "No part a cable can run over", "")]
    return _PARTS


class FRESING_OT_lay_add(_ListButton, bpy.types.Operator):
    """Adds a station from a list of the parts a cable can run over, the nearest first: type a part of its name, then pick
    it. It comes after the picked row; a carousel goes to the top. The app works out on which side the cable passes"""

    bl_idname = "fresing.lay_add"
    bl_label = "From the list…"
    bl_property = "part"
    fr_form = "popup"                       # (a search list: one click)

    part: EnumProperty(name="Part", items=_part_items, options={"SKIP_SAVE"}, description="The part the cable runs over next")
    name_: StringProperty(options={"SKIP_SAVE", "HIDDEN"})     # (from a script: the part's name in the project)

    def invoke(self, context, event):
        context.window_manager.invoke_search_popup(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        scene = context.scene
        name = self.name_ or str(self.part)
        if not name:
            return {"CANCELLED"}
        p = W.plan(scene)
        try:
            row = W.station(scene, scene.objects.get(name), 0.5 * p.diameter, start=not p.rows)
        except (paths.PathError, drawn.DrawError) as exc:
            _say(context, self, str(exc), "WARNING")
            return {"CANCELLED"}
        i = _added(context, self, p, row)
        _say(context, self, f"Row {i + 1}: {row.word.lower()} '{row.name}'")
        return {"FINISHED"}


class FRESING_OT_lay_sea(_ListButton, bpy.types.Operator):
    """Ends the line in the sea: the cable hangs from the last station down to the seabed and lies there. Set the water
    depth and the layback at the bottom of the window"""

    bl_idname = "fresing.lay_sea"
    bl_label = "Into the sea"

    def execute(self, context):
        p = W.plan(context.scene)
        if p.rows and p.rows[-1].kind == L.SEA:
            _say(context, self, "The line ends in the sea already")
            return {"CANCELLED"}
        _added(context, self, p, W.sea_row())
        return {"FINISHED"}


class FRESING_OT_lay_fix(_ListButton, bpy.types.Operator):
    """Adds the missing station at the place where the cable now runs into it"""

    bl_idname = "fresing.lay_fix"
    bl_label = "Add it there"

    def execute(self, context):
        scene = context.scene
        p = W.plan(scene)
        fault = W.check(scene, p).fault
        if fault is None or fault.add is None:
            return {"CANCELLED"}
        name, _word, at = fault.add
        try:
            row = W.station(scene, scene.objects.get(name), 0.5 * p.diameter)
        except (paths.PathError, drawn.DrawError) as exc:
            _say(context, self, str(exc), "WARNING")
            return {"CANCELLED"}
        p.picked = at - 1
        _added(context, self, p, row)
        return {"FINISHED"}


class FRESING_OT_lay_move(_RowButton, bpy.types.Operator):
    """Moves the picked station one place towards the carousel or towards the sea"""

    bl_idname = "fresing.lay_move"
    bl_label = "Move the station"

    step: IntProperty(default=1, options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        return ("Moves the picked station one place up, towards the carousel" if properties.step < 0 else
                "Moves the picked station one place down, towards the sea")

    def execute(self, context):
        p = W.plan(context.scene)
        i = L.move(p.rows, p.picked, self.step)
        if i == p.picked:
            _say(context, self, "The start stays first and the end last: only the stations between them change places")
            return {"CANCELLED"}
        p.picked = i
        W.touched(p)
        _redraw()
        return {"FINISHED"}


class FRESING_OT_lay_remove(_RowButton, bpy.types.Operator):
    """Takes the picked station out of the list. The part stays in the model; the cable changes when you press Make or
    Update"""

    bl_idname = "fresing.lay_remove"
    bl_label = "Remove the station"

    def execute(self, context):
        p = W.plan(context.scene)
        del p.rows[p.picked]
        p.picked = min(p.picked, len(p.rows) - 1)
        W.touched(p)
        _redraw()
        return {"FINISHED"}


class FRESING_OT_lay_side(_RowButton, bpy.types.Operator):
    """The cable passes the picked station on its other side: under a sheave instead of over it. Press it again for the
    first side"""

    bl_idname = "fresing.lay_side"
    bl_label = "Other side"

    @classmethod
    def poll(cls, context):
        if not super().poll(context):
            return False
        p = W.plan(context.scene)
        if p.rows[p.picked].kind not in (L.SHEAVE, L.ROLLER, L.CHUTE):
            cls.poll_message_set("Only a sheave, a roller or a chute has another side")
            return False
        return True

    def execute(self, context):
        p = W.plan(context.scene)
        p.rows[p.picked].flip = not p.rows[p.picked].flip
        W.touched(p)
        _redraw()
        return {"FINISHED"}


class FRESING_OT_lay_show(bpy.types.Operator):
    """Selects the picked station's part and zooms the 3D view to it"""

    bl_idname = "fresing.lay_show"
    bl_label = "Show in the view"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        scene = context.scene
        if scene is None or not hasattr(scene, "fresing"):
            return False
        p = W.plan(scene)
        return 0 <= p.picked < len(p.rows) and bool(p.rows[p.picked].part)

    def execute(self, context):
        from . import ops_setup
        from .ops_spool import _select
        scene = context.scene
        p = W.plan(scene)
        ob = W.part_of(scene, p.rows[p.picked])
        if ob is None:
            _say(context, self, f"'{p.rows[p.picked].name}' is not in the model any more", "WARNING")
            return {"CANCELLED"}
        _select(context, W._meshes_below(ob) if ob.type != "MESH" else [ob])
        win, area, region = ops_setup.main_view(context)
        if area is not None and not bpy.app.background:
            with context.temp_override(window=win, screen=win.screen, area=area, region=region):
                bpy.ops.view3d.view_selected(use_all_regions=False)
        return {"FINISHED"}


# ---------------------------------------------------------------------------------------------------------------------
# clicking stations on the model
# ---------------------------------------------------------------------------------------------------------------------

class FRESING_OT_lay_pick(_Picker, bpy.types.Operator):
    """Click the stations on the model, in the order the cable runs over them, on the side it passes: each click adds a row
    after the picked one. A click on a tensioner takes the whole tensioner; the first click of an empty list is where the
    cable starts. Enter or Esc stops; Backspace takes the last click back"""

    bl_idname = "fresing.lay_pick"
    bl_label = "Pick in the view"
    bl_options = {"INTERNAL"}               # (only the window's list changes: no undo step)

    @classmethod
    def poll(cls, context):
        return _ListButton.poll.__func__(cls, context)

    def invoke(self, context, event):
        from . import form_window, ops_setup
        if form_window.key_of(context.window):          # pressed in the window: the clicks go to the main 3D view
            win, area, region = ops_setup.main_view(context)
            if area is None:
                self.report({"WARNING"}, "Pick in the view needs a 3D view in the main window")
                return {"CANCELLED"}
            with context.temp_override(window=win, screen=win.screen, area=area, region=region):
                return bpy.ops.fresing.lay_pick("INVOKE_DEFAULT")
        self._count = []                                # the rows added, newest last (to take back)
        return self._begin(context, self._next_prompt(context))

    def _next_prompt(self, context) -> str:
        p = W.plan(context.scene)
        if not (p.rows and p.rows[0].kind in L.STARTS):
            return "Click where the cable starts: the top of the carousel's coil, a drum, or a point on a part"
        i = p.picked if 0 <= p.picked < len(p.rows) else len(p.rows) - 1
        i = L.place(p.rows, i, L.ROLLER) - 1
        return (f"Click the station after {i + 1} '{p.rows[i].name}': a tensioner, sheave, roller or chute, on the side the "
                "cable passes. Enter when done")

    def modal(self, context, event):
        from . import hover
        if hover.active() and event.value == "PRESS" and event.type in {"ESC", "RIGHTMOUSE"}:
            return self._enter(context)                 # (the rows are in the list already: Esc only stops)
        return super().modal(context, event)

    def _click(self, context, ob, index, loc, normal):
        scene = context.scene
        p = W.plan(scene)
        try:
            row = W.click(scene, p, ob, index, loc, normal)
        except (paths.PathError, drawn.DrawError, flex.FlexError) as exc:
            self._status(context, str(exc), alert=True)
            return {"RUNNING_MODAL"}
        before = [r.copy() for r in p.rows], p.picked
        i = _added(context, self, p, row)
        self._count.append(before)
        self._status(context, f"Row {i + 1}: {row.word.lower()} '{row.name}'. " + self._next_prompt(context))
        return {"RUNNING_MODAL"}

    def _take_back(self) -> None:
        if self._count:
            p = W.plan(bpy.context.scene)
            p.rows, p.picked = self._count.pop()
            W.touched(p)
            _redraw()

    def _enter(self, context):
        self._end(context)
        n = len(self._count)
        _say(context, self, f"{plural(n, 'station')} added to the lay line" if n else "No station added")
        _redraw()
        return {"FINISHED"}


# ---------------------------------------------------------------------------------------------------------------------
# make / update
# ---------------------------------------------------------------------------------------------------------------------

class FRESING_OT_lay_make(_ListButton, bpy.types.Operator):
    """Makes the cable of the list: drawn over its stations, its wheels turn with it, wound on its carousel and, when the
    line ends there, hung into the sea. On a cable that is there already: lays it again over the changed list"""

    bl_idname = "fresing.lay_make"
    bl_label = "Make the cable"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    @classmethod
    def description(cls, context, properties):
        if W.shown(context.scene):
            return ("Lays this cable again over the list as it is now: its speed joint, its look and its animation steps stay. "
                    "One Ctrl+Z puts it back")
        return " ".join(cls.__doc__.split())

    @classmethod
    def poll(cls, context):
        if not super().poll(context):
            return False
        scene = context.scene
        p = W.plan(scene)
        if p.cable and not p.edited:
            cls.poll_message_set("The cable is as the list says: change a station or a number first")
            return False
        if W.check(scene, p).fault is not None:
            cls.poll_message_set("The line is not right yet: see the sentence under the list")
            return False
        return True

    def execute(self, context):
        scene = context.scene
        p = W.plan(scene)
        new = not p.cable
        if not bpy.app.background and context.window is not None:
            context.window.cursor_set("WAIT")
        try:
            name, notes = W.make(scene, p)
        except W.LayFault as exc:
            p.check, p.check_key = W.Check(fault=exc.fault), W._key(scene, p)
            _redraw()
            _say(context, self, str(exc), "WARNING")
            return {"CANCELLED"}
        except (paths.PathError, drawn.DrawError, flex.FlexError) as exc:
            _say(context, self, str(exc), "WARNING")
            return {"CANCELLED"}
        finally:
            if not bpy.app.background and context.window is not None:
                context.window.cursor_set("DEFAULT")
        for n in notes:
            print("Fresing Render:", n)
        from ..core import units_text as ut
        item = paths.find(scene, name)
        _say(context, self, f"Cable '{name}' {'made' if new else 'laid again'}: {ut.m(item.length, 1)} over "
             f"{plural(len(W.plan(scene).rows), 'station')}")
        _redraw()
        return {"FINISHED"}


CLASSES = (FRESING_OT_lay_window, FRESING_OT_lay_find, FRESING_OT_lay_row, FRESING_OT_lay_add, FRESING_OT_lay_sea,
           FRESING_OT_lay_fix, FRESING_OT_lay_move, FRESING_OT_lay_remove, FRESING_OT_lay_side, FRESING_OT_lay_show,
           FRESING_OT_lay_pick, FRESING_OT_lay_make)
