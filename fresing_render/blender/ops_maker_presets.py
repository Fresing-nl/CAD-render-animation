"""Saved workshops and ready-made halls on the Surroundings maker's Workshop tab (task 0625b; the file and the work:
``maker_presets`` / ``core/workshop_presets``, 0625a).

* **Simple page**, Start from ▾ **A preset** (``draw_simple``): the list of the four ready-made halls and every saved
  workshop of the Surroundings folders (a menu, each with its picture from above, name and badge), the picked one's
  line, its size – a ready-made hall's follows the machine until the user types one (the owner's Q4), a saved one's is
  greyed – and the crane tick. **Make the workshop** (``maker_simple``) calls ``make``.
* **More page** (``draw_more``): **Save as my workshop…** (a window: Name, Save in ▾, Keep the floor plan in it),
  **Save as environment…** (task 0625d: the hall as an asset of the Environments library, for people and PCs without
  the maker) and **Use a saved workshop ▾**; when a workshop stands, **Replace it | Add to it** says what the menu does. Added = to the
  right of the one there (``core.workshop_presets.beside``).

What a page draws often is kept: the list 3 s (``rows``), a file's line and size as long (``about``) – the folders may
be a company share. Nothing here is saved with a project; ``fresing.ws_preset_use`` and Make are one undo step each.
"""

from __future__ import annotations

import os
import tempfile
import time

import bpy
from bpy.props import BoolProperty, EnumProperty, StringProperty

from ..core import workshop as W
from ..core import workshop_presets as P
from . import locations
from . import maker_presets as MS
from . import maker_workshop as MW

KEEP_S = 3.0
_ROWS: dict = {"t": -1.0, "list": []}
_ABOUT: dict = {}                    # a saved workshop's path -> (time, {"line", "size", "error"})
_HALL: dict = {}                     # the last ready-made hall described: {"key", "about"}
HOW = [("REPLACE", "Replace it", "The picked workshop takes the place of the one in this project"),
       ("ADD", "Add to it", "The picked workshop is put to the right of the one in this project; both stay")]


# --------------------------------------------------------------------------------------------------- what is there

def forget() -> None:
    """The folders are read again at the next draw (after a save, in tests)."""
    _ROWS.update(t=-1.0, list=[])
    _ABOUT.clear()
    _HALL.clear()


def rows() -> list:
    """``maker_presets.presets()``, read at most every 3 s."""
    now = time.monotonic()
    if _ROWS["t"] < 0 or now - _ROWS["t"] > KEEP_S:
        _ROWS.update(t=now, list=MS.presets())
    return _ROWS["list"]


def entry_of(key: str):
    return next((e for e in rows() if e.key == key), None)


def words(e) -> str:
    return f"{e.name}  ·  {e.badge}" if e.badge else e.name


def about(e) -> dict:
    """{"line", "size": (width, depth, eaves), "error"} of a saved workshop's file, read at most every 3 s."""
    now = time.monotonic()
    got = _ABOUT.get(e.path)
    if got is not None and now - got[0] <= KEEP_S:
        return got[1]
    try:
        st = os.stat(e.path)
        stamp = (st.st_mtime, st.st_size)
        if got is not None and got[1].get("stamp") == stamp:
            out = got[1]
        else:
            ws = P.read(e.path, with_plan=False).workshop
            sm = P.summary(ws)
            out = {"sm": sm, "crane": bool(ws.cranes), "size": (sm["width"], sm["depth"], sm["eaves"]), "error": "", "stamp": stamp}
    except OSError:
        out = {"sm": None, "size": (0.0, 0.0, 0.0), "error": f"'{e.name}' is not there any more: pick another one."}
    except (P.PresetError, W.WorkshopError, ValueError) as exc:
        out = {"sm": None, "size": (0.0, 0.0, 0.0), "error": " ".join(str(exc).split())}
    _ABOUT[e.path] = (now, out)
    return out


def hall_about(e, size: tuple) -> dict:
    """The same for a ready-made hall of ``size`` (kept until the size changes)."""
    key = (e.builtin, tuple(round(v, 4) for v in size))
    if _HALL.get("key") != key:
        _HALL.update(key=key, about={"sm": P.summary(P.builtin(e.builtin, size=size)), "size": size, "error": ""})
    return _HALL["about"]


def line_of(info: dict) -> str:
    return info["error"] or P.line(info["sm"], MW._show)


def picture(e) -> int:
    """The icon id of the row's picture from above (0 in a background run)."""
    from . import ops_from_project as F
    if not e.builtin:
        return F.saved_picture(e.path)
    if bpy.app.background:
        return 0
    try:
        from ..core import lifting_pictures as LP
        if F._PREVIEWS["coll"] is None:
            F._PREVIEWS["coll"] = bpy.utils.previews.new()
        coll = F._PREVIEWS["coll"]
        key = "frsurr:builtin:" + e.builtin
        pv = coll.get(key)
        if pv is None:
            folder = tempfile.mkdtemp(prefix="fresing_ws_")      # (Blender reads it when it draws it: the file stays)
            png = os.path.join(folder, e.builtin.lower() + ".png")
            with open(png, "wb") as fh:
                fh.write(LP.png_bytes(P.top_picture(P.builtin(e.builtin))))
            pv = coll.load(key, png, "IMAGE")
        return pv.icon_id
    except Exception:  # noqa: BLE001 - a picture is never needed
        return 0


# ------------------------------------------------------------------------------------------- the Simple page's form

def _form():
    return bpy.context.window_manager.fresing_maker_simple


def size_of(f) -> tuple:
    """(width, depth, eaves) the page shows: a saved workshop's own, a ready-made hall's round the machine or typed."""
    e = entry_of(f.preset)
    if e is None:
        return (0.0, 0.0, 0.0)
    if not e.builtin:
        return about(e)["size"]
    if f.hall_auto:
        return P.builtin_size(e.builtin, MS.model_size(bpy.context.scene))
    return tuple(f.hall_own)


def set_size(f, i: int, value: float) -> None:
    """The user typed a number: the hall keeps the numbers shown, with this one changed."""
    e = entry_of(f.preset)
    if e is None or not e.builtin:
        return
    own = list(size_of(f))
    own[i] = min(max(float(value), P.SMALLEST[i]), P.LARGEST[i])
    f.hall_own = own
    f.hall_auto = False


def make(scene, f) -> tuple:
    """Make the workshop from the picked preset: it replaces the one there, round the machine. (The page's short line –
    its size stands above the button –, the whole message.)"""
    e = entry_of(f.preset)
    if e is None:
        raise MW.WorkshopError("Pick a ready-made or saved workshop first.")
    from . import maker_simple, ui_maker_mezz
    if e.builtin:
        ws = P.builtin(e.builtin, size=size_of(f))
        stops = [p for p in W.check(ws) if p.stops]
        if stops:
            raise MW.WorkshopError(stops[0].sentence(MW._show))
        ui_maker_mezz.new_steel(ws)                         # as every new workshop (0624b, the owner's Q2)
        saved = P.Saved("workshop", e.name, ws, source={"level": "builtin", "name": e.name})
    else:
        saved = MS.load(e, scene)
    line = MS.use(scene, saved, how="replace", where="model")
    MW.state(scene).pick = ""
    short = f"{e.name} made." if not MS.LAST.get("notes") else f"{e.name} made, without its floor plan."
    if e.builtin and f.hall_crane:
        said = maker_simple._crane(scene)
        line += ". " + said
        short = f"{e.name} made." if said.startswith("With") else f"{e.name} made – no crane fits in it."
    if maker_simple.hall_background_off(scene):
        line += ". The one-click hall background is off now – the workshop is the surroundings."
    return short, line.replace("..", ".")


def draw_simple(col, context, f) -> None:
    """The Simple page's rows of A preset. Every row is always there (the panel stays still)."""
    from . import units_fields as UF
    from .ui import hint
    e = entry_of(f.preset)
    row = col.row(align=True)
    pic = picture(e) if e is not None else 0
    kw = {"icon_value": pic} if pic else {"icon": "HOME"}
    row.menu("FRESING_MT_ws_start", text=words(e) if e is not None else "Pick a workshop", **kw)
    hall = e is not None and bool(e.builtin)
    if e is None:
        text, bad = "That saved workshop is not there any more: pick another one.", True
    else:
        info = hall_about(e, size_of(f)) if hall else about(e)
        text, bad = line_of(info), bool(info["error"])
    row = col.row()
    row.alert = bad
    row.label(text=text, icon="ERROR" if bad else "NONE")
    c = col.column(align=True)
    c.enabled = hall
    for key in ("hall_width", "hall_depth", "hall_eaves"):
        UF.prop(c, f, key)
    row = col.row(align=True)
    row.enabled = hall
    row.prop(f, "hall_auto")
    row.prop(f, "hall_crane")
    hint(col, context, "Everything else can be changed on the More page afterwards." if hall or e is None
         else "A saved workshop comes as it is: change it on the More page afterwards.")
    row = col.row()
    row.scale_y = 1.4
    row.enabled = not bad
    row.operator("fresing.ws_make", icon="HOME", depress=True)


def draw_more(col, context, scene) -> None:
    """The More page's rows (steps 2 Walls while there is no workshop, and 10 Building)."""
    f = _form()
    there = MW.has_workshop(scene)
    row = col.row(align=True)
    sub = row.row(align=True)
    sub.enabled = there
    sub.operator("fresing.ws_preset_save", text="Save as my workshop…", icon="FILE_TICK")
    row.menu("FRESING_MT_ws_presets", text="Use a saved workshop", icon="FILE_FOLDER")
    row = col.row(align=True)
    row.enabled = there
    row.operator("fresing.ws_environment_save", icon="WORLD")
    row = col.row(align=True)
    row.enabled = there
    row.label(text="The workshop here")
    row.prop(f, "how", expand=True)


# ------------------------------------------------------------------------------------------------------- the menus

def _menu(layout, idname: str) -> None:
    layout.operator_context = "EXEC_DEFAULT"
    was_hall = None
    for e in rows():
        if was_hall and not e.builtin:
            layout.separator()
        was_hall = bool(e.builtin)
        pic = picture(e)
        kw = {"icon_value": pic} if pic else {"icon": "HOME"}
        layout.operator(idname, text=words(e), **kw).key = e.key
    if not any(not e.builtin for e in rows()):
        layout.separator()
        layout.label(text="Your own: More, Save as my workshop…")


class FRESING_MT_ws_start(bpy.types.Menu):
    """The ready-made halls and the saved workshops – yours, your department's and your company's"""

    bl_idname = "FRESING_MT_ws_start"
    bl_label = "Start from a workshop"

    def draw(self, context):
        _menu(self.layout, FRESING_OT_ws_preset_pick.bl_idname)


class FRESING_MT_ws_presets(bpy.types.Menu):
    """The ready-made halls and the saved workshops – yours, your department's and your company's. A click brings one
    into this project, round the machine"""

    bl_idname = "FRESING_MT_ws_presets"
    bl_label = "Use a saved workshop"

    def draw(self, context):
        _menu(self.layout, FRESING_OT_ws_preset_use.bl_idname)


# --------------------------------------------------------------------------------------------------- the operators

def _tip(key: str) -> str:
    e = entry_of(key)
    if e is None:
        return ""
    if e.builtin:
        return e.note + ". "
    return line_of(about(e)).rstrip(".") + ". "


class FRESING_OT_ws_preset_pick(bpy.types.Operator):
    """Picks this workshop for the Simple page. Nothing is made yet: Make the workshop below does that"""

    bl_idname = "fresing.ws_preset_pick"
    bl_label = "Pick this workshop"
    bl_options = {"INTERNAL"}

    key: StringProperty(options={"SKIP_SAVE"}, description="The ready-made hall or the saved workshop's file")

    @classmethod
    def description(cls, context, props):
        return _tip(props.key) + "Picks it for this page. Nothing is made yet: Make the workshop below does that"

    def execute(self, context):
        e = entry_of(self.key)
        if e is None:
            return {"CANCELLED"}
        f = _form()
        f.preset = e.key
        f.hall_auto = True
        f.hall_crane = P.BY_ID[e.builtin].crane if e.builtin else about(e).get("crane", False)
        _redraw()
        return {"FINISHED"}


class FRESING_OT_ws_preset_use(bpy.types.Operator):
    """Brings this workshop into the project. It replaces the workshop you have, or is put to the right of it when
    Add to it is chosen beside the menu"""

    bl_idname = "fresing.ws_preset_use"
    bl_label = "Use this workshop"
    bl_options = {"REGISTER", "UNDO"}

    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"},
                        description="The ready-made hall or the saved workshop's file")

    @classmethod
    def description(cls, context, props):
        add = _form().how == "ADD" and MW.has_workshop(context.scene)
        return _tip(props.key) + ("Puts it to the right of the workshop you have; both stay" if add else
                                  "Brings it into this project, round the machine; it replaces the workshop you have")

    def execute(self, context):
        scene = context.scene
        e = entry_of(self.key)
        if e is None:
            self.report({"ERROR"}, "That saved workshop is not there any more")
            return {"CANCELLED"}
        from . import maker_simple, ui_maker_mezz
        add = _form().how == "ADD" and MW.has_workshop(scene)
        try:
            saved = MS.load(e, scene)
            if e.builtin:
                ui_maker_mezz.new_steel(saved.workshop)
            from . import machine_floor
            with machine_floor.film(scene) as film:
                line = MS.use(scene, saved, how="add" if add else "replace", where="beside" if add else "model")
            line = film.add(line)
        except (P.PresetError, W.WorkshopError, OSError) as exc:
            self.report({"ERROR"}, " ".join(str(exc).split()))
            return {"CANCELLED"}
        MW.state(scene).pick = ""
        if maker_simple.hall_background_off(scene):
            line += ". The one-click hall background is off now"
        self.report({"WARNING"} if MS.LAST.get("notes") else {"INFO"}, line)
        from . import maker_window
        if maker_window.window() is not None:
            maker_window.frame()
        _redraw()
        return {"FINISHED"}


class FRESING_OT_ws_preset_save(bpy.types.Operator):
    """Saves this workshop – its walls, rooms, doors, cranes and their settings – so you can use it in any project.
    Saved in your Surroundings folder (Fresing Settings > Locations), or a company or department folder you may write
    to"""

    bl_idname = "fresing.ws_preset_save"
    fr_form = "window"
    bl_label = "Save as my workshop"
    bl_options = {"REGISTER"}

    name: StringProperty(name="Name", description="The workshop's name, e.g. 'Hall 3'")
    where: EnumProperty(name="Save in", items=locations.where_items(MS.KIND),
                        description="The folder the workshop goes into: your own folders first, then the company's or "
                                    "department's folders you may write to (Fresing Settings > Locations)")
    keep_plan: BoolProperty(name="Keep the floor plan in it", default=True,
                            description="The floor plan is saved inside the file and comes back when the workshop is "
                                        "used. Untick it when others may not have your plan")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and MW.has_workshop(context.scene)

    def invoke(self, context, event):
        forget()
        taken = {e.name.casefold() for e in rows()}
        ws = MW.get(context.scene)
        first = (ws.name if ws is not None else "").strip()
        if not first or first == "Workshop":
            first = "My workshop"
        name, i = first, 2
        while name.casefold() in taken:
            name, i = f"{first} {i}", i + 1
        self.name = name
        from . import form_window
        return form_window.open(self, context, width=440, height=260, title="Save as my workshop", confirm="Save",
                                icon="FILE_TICK")

    def draw(self, context):
        from . import maker_plan
        from .ui import hint
        layout = self.layout
        layout.prop(self, "name")
        choices = locations.save_choices(MS.KIND)
        folder = locations.where_value(self.where) or (choices[0][0] if choices else "")
        if len(choices) > 1:
            layout.prop(self, "where")
        else:
            layout.label(text=f"Saved in {folder}" if folder else locations.no_folder_text(MS.KIND))
        name = self.name.strip().casefold()
        there = any(e.path and os.path.normcase(os.path.dirname(e.path)) == os.path.normcase(folder)
                    and os.path.splitext(os.path.basename(e.path))[0].casefold() == name for e in rows())
        row = layout.row()                          # always there: the window stays still
        row.active = there
        row.label(text="A workshop of this name is there: Save replaces it." if there else "A new file.",
                  icon="ERROR" if there else "NONE")
        has = context.scene is not None and maker_plan.has_plan(context.scene)
        row = layout.row()
        row.enabled = has
        row.prop(self, "keep_plan")
        hint(layout, context, "Your plan goes with the file to whoever gets it." if has else
             "This project has no floor plan.")

    def execute(self, context):
        folder = locations.where_value(self.where) or locations.save_folder(MS.KIND)
        if not folder:
            self.report({"ERROR"}, locations.no_folder_text(MS.KIND))
            return {"CANCELLED"}
        if not self.name.strip():
            self.report({"ERROR"}, "Give the workshop a name")
            return {"CANCELLED"}
        try:
            path = MS.save(context.scene, self.name, folder, keep_plan=self.keep_plan)
        except (OSError, ValueError) as exc:
            self.report({"ERROR"}, " ".join(str(exc).split()) or exc.__class__.__name__)
            return {"CANCELLED"}
        locations.made(folder)
        forget()
        self.report({"INFO"}, f"Workshop saved: {path}")
        _redraw()
        return {"FINISHED"}


_LEVELS: list = []                   # Blender needs the enum's items kept alive


def _levels(self, context):
    from . import ops_library_keep as LK
    try:
        found = LK.levels_for(("environments",))
    except Exception:  # noqa: BLE001 - the lists may not be read yet
        found = []
    _LEVELS[:] = found or [("mine", "Mine", "Your own folder of that kind (Fresing Settings > Locations)")]
    return _LEVELS


class FRESING_OT_ws_environment_save(bpy.types.Operator):
    """Saves this workshop as an environment in your asset library: a finished hall that others put round their
    machine from the Environments list, without the Surroundings maker. Its walls and doors can no longer be changed
    there; to keep it changeable use Save as my workshop"""

    bl_idname = "fresing.ws_environment_save"
    fr_form = "window"
    bl_label = "Save as environment…"
    bl_options = {"REGISTER"}

    name: StringProperty(name="Name", description="The environment's name in the list, e.g. 'Hall 3'")
    level: EnumProperty(name="Save in", items=_levels,
                        description="Your own Environments folder, or your department's or company's when you may "
                                    "write to it (Fresing Settings > Locations)")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and MW.has_workshop(context.scene)

    def invoke(self, context, event):
        ws = MW.get(context.scene)
        first = (ws.name if ws is not None else "").strip()
        self.name = "My workshop" if not first or first == "Workshop" else first
        from . import form_window
        return form_window.open(self, context, width=440, height=230, title="Save as environment", confirm="Save",
                                icon="WORLD")

    def draw(self, context):
        from .ui import hint
        layout = self.layout
        layout.prop(self, "name")
        layout.prop(self, "level")
        hint(layout, context, "It is saved as it stands now: doors, cranes and lamps.")
        hint(layout, context, "Nothing is overwritten: a name that is taken gets a number.")

    def execute(self, context):
        if not self.name.strip():
            self.report({"ERROR"}, "Give the environment a name")
            return {"CANCELLED"}
        try:
            path, note = MS.save_environment(context.scene, self.name, self.level)
        except (OSError, ValueError, RuntimeError) as exc:
            self.report({"ERROR"}, "Not saved: " + (" ".join(str(exc).split()) or exc.__class__.__name__))
            return {"CANCELLED"}
        self.report({"WARNING" if note else "INFO"},
                    f"Environment saved in {os.path.dirname(os.path.dirname(path))}" + (f". {note}" if note else ""))
        _redraw()
        return {"FINISHED"}


def _redraw() -> None:
    try:
        from . import maker_window
        maker_window.redraw()
    except Exception:  # noqa: BLE001 – never fails over a redraw
        pass


CLASSES = (FRESING_MT_ws_start, FRESING_MT_ws_presets, FRESING_OT_ws_preset_pick, FRESING_OT_ws_preset_use,
           FRESING_OT_ws_preset_save, FRESING_OT_ws_environment_save)
