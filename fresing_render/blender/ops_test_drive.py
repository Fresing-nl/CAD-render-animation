"""The buttons of a test drive (task 0916a): the window with the vehicles and the grounds, the start, another vehicle, back to the start,
and the two keys more there are at the wheel. The work is ``test_drive.py``'s, the drive itself ``ops_drive_live.py``'s."""

from __future__ import annotations

import math

import bpy
from bpy.props import EnumProperty, StringProperty

from ..core.settings_pages import Section
from . import devices as DV
from . import drive as DR
from . import drive_live as L
from . import test_drive as TD
from .ui import gap, hint

KEYS = {"V": ("V", "another vehicle"), "H": ("H", "to the start")}
_ITEMS: dict = {}
_WAIT: dict = {}


def _vehicle_items(_self, _context):
    if "v" not in _ITEMS:                                          # (Blender needs the texts to stay)
        _ITEMS["v"] = [(v.key, v.title, v.about, i) for i, v in enumerate(TD.vehicles())]
    return _ITEMS["v"]


# ------------------------------------------------------------------------------------------------------ the start

def _say(text: str) -> None:
    print("Fresing Render (test drive):", text)
    scene = getattr(bpy.context, "scene", None)
    if scene is not None and hasattr(scene, "fresing"):
        scene.fresing.last_message = text


def start_later(what: str) -> set:
    """``what`` = "<vehicle>|<ground>": a moment after the button (its window closes first) the new project, then the drive."""
    key, _bar, ground = what.partition("|")
    if bpy.app.background:
        TD.new(key, ground)
        return {"FINISHED"}

    def go():
        win = next(iter(bpy.context.window_manager.windows), None)
        try:
            if win is not None:
                win.cursor_set("WAIT")
            TD.new(key, ground)
        except Exception as exc:  # noqa: BLE001 - said in the status line, the app goes on
            _say(f"The test drive could not start: {exc}")
            return None
        finally:
            win = next(iter(bpy.context.window_manager.windows), None)
            if win is not None:
                win.cursor_set("DEFAULT")
        _WAIT.update(n=0)
        bpy.app.timers.register(_when_settled, first_interval=0.1)
        return None
    bpy.app.timers.register(go, first_interval=0.2)
    return {"FINISHED"}


def _when_settled():
    """A 3D view's settings wait until Blender's own columns are closed after a new project (see lesson.py)."""
    from . import editors, panels
    if editors.busy() and _WAIT["n"] < 200:
        _WAIT["n"] += 1
        return 0.05
    try:
        scene = bpy.context.scene
        if TD.driven(scene) is None:
            return None
        got = _view()
        if got is not None:
            from .ops_panels import undo_step
            _look(got[1], TD.driven(scene))
            with bpy.context.temp_override(window=got[0], screen=got[0].screen, area=got[1], region=got[2]):
                undo_step("Test drive")                            # (Ctrl+Z after a kept drive comes back to here)
            panels.open_to("FRESING_PT_drive")
            sit(scene)
    except Exception as exc:  # noqa: BLE001 - the project is there: Drive it yourself… starts it
        _say(f"The drive did not start by itself ({exc}): press Drive it yourself…")
    return None


def _view():
    from .ops_setup import main_view
    win, area, region = main_view(bpy.context)
    return (win, area, region) if area is not None and region is not None else None


def _look(area, ob) -> None:
    """What the view shows before and after a drive: the vehicle from behind and the side, the ground ahead of it."""
    from mathutils import Euler, Vector

    from . import ground_drag as GD
    lo, hi = [1e9] * 3, [-1e9] * 3
    for o in GD.members(bpy.context.scene, [ob]).values():
        if o.type == "MESH" and not o.hide_get():
            for c in o.bound_box:
                p = o.matrix_world @ Vector(c)
                lo, hi = [min(a, b) for a, b in zip(lo, p)], [max(a, b) for a, b in zip(hi, p)]
    size = max(math.dist(lo, hi), 1.0) if lo[0] <= hi[0] else 5.0
    r = area.spaces.active.region_3d
    r.view_perspective = "PERSP"
    r.view_rotation = Euler((math.radians(72.0), 0.0, math.radians(-62.0))).to_quaternion()
    r.view_location = Vector(TD.G.START[:2] + (1.0,))
    r.view_distance = 2.0 * size + 3.0


def sit(scene) -> bool:
    """At the wheel: the vehicle at its start, the drive and its keys running. False = it did not start (said why)."""
    ob = TD.driven(scene)
    if ob is None:
        raise RuntimeError("The vehicle of this test drive is no longer in the project")
    got = _view()
    if got is None:
        raise RuntimeError("Open a 3D view first")
    for o in list(bpy.context.view_layer.objects.selected):
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    v = TD.vehicle(TD.now(scene)[0])
    with bpy.context.temp_override(window=got[0], screen=got[0].screen, area=got[1], region=got[2]):
        bpy.ops.fresing.drive_live("INVOKE_DEFAULT", kind=v.kind, preset=v.preset)
        if L.RUN["live"] is None:
            return False
        bpy.ops.fresing.test_drive_keys("INVOKE_DEFAULT")
    return True


# ------------------------------------------------------------------------------------------------------ the buttons

class FRESING_OT_test_drive(bpy.types.Operator):
    """Drive a vehicle over a ground made for it, with the arrow keys or a game controller. Pick both, press Start driving: a new project
    opens and you sit at the wheel. Your open project is asked about first"""

    bl_idname = "fresing.test_drive"
    fr_form = "window"
    bl_label = "Test drive…"
    bl_options = {"INTERNAL"}

    vehicle: EnumProperty(name="Vehicle", items=_vehicle_items, description="What you drive")
    ground: EnumProperty(name="Ground", items=[(k, g[0], g[1]) for k, g in TD.GROUNDS.items()], default="drive",
                         description="What you drive on")

    @classmethod
    def poll(cls, context):
        return _free(cls, context)

    def invoke(self, context, event):
        from . import form_window
        from .ops_sling_tables import _main_view
        size = {"width": 760, "height": 620, "title": "Test drive", "confirm": "Start driving", "icon": "AUTO"}
        main = _main_view(context)                                 # (pressed in Fresing Settings: not cut from its small area)
        if main is None:
            return form_window.open(self, context, **size)
        with context.temp_override(**main):
            return form_window.open(self, context, **size)

    def execute(self, context):
        _ask_or_start(f"{self.vehicle}|{self.ground}", bpy.data.is_dirty)
        return {"FINISHED"}

    def draw(self, context):
        layout = self.layout
        columns = _columns(context)
        layout.label(text="Vehicle")
        _cards(layout, self, "vehicle", [(v.key, v.title) for v in TD.vehicles()], columns)
        hint(layout, context, TD.vehicle(self.vehicle).about + ".")
        gap(layout)
        layout.label(text="Ground")
        _cards(layout, self, "ground", [(k, g[0]) for k, g in TD.GROUNDS.items()], columns)
        hint(layout, context, TD.GROUNDS[self.ground][1] + ".")
        gap(layout)
        there = DV.DEVICES.look()
        hint(layout, context, f"{there[0][0].name} is ready, and the arrow keys work too." if there else
             "No game controller is plugged in: the arrow keys drive.")


def _columns(context) -> int:
    """How many cards stand beside each other: five in the window as it opens, fewer when it was made narrow."""
    from .ui_left import _scale
    width = context.region.width / _scale() if getattr(context, "region", None) is not None else 760.0
    return max(1, min(5, int(width / 130.0)))


def _cards(layout, op, prop: str, items: list, columns: int) -> None:
    grid = layout.grid_flow(row_major=True, columns=columns, even_columns=True, even_rows=False, align=False)
    for key, title in items:
        col = grid.box().column(align=True)
        icon = TD.picture(key)
        if icon:
            col.template_icon(icon_value=icon, scale=5.5)
        row = col.row(align=True)
        row.scale_y = 1.2
        row.prop_enum(op, prop, key, text=title)


def _free(cls, context) -> bool:
    from . import lock
    if getattr(context.scene, "fresing", None) is None:
        return False
    if lock.ON[0]:
        cls.poll_message_set(lock.MESSAGE)
        return False
    return True


def _ask_or_start(what: str, ask: bool) -> None:
    if not ask or bpy.app.background:
        start_later(what)
        return

    def question():
        got = _view()
        if got is not None:
            with bpy.context.temp_override(window=got[0], screen=got[0].screen, area=got[1], region=got[2]):
                bpy.ops.fresing.close_ask("INVOKE_DEFAULT", action="DRIVE", filepath=what)
        return None
    bpy.app.timers.register(question, first_interval=0.3)          # (after the window it was pressed in has closed)


class _OnDrive:
    @classmethod
    def poll(cls, context):
        if not _free(cls, context):
            return False
        if TD.driven(context.scene) is None:
            cls.poll_message_set("Start a test drive first")
            return False
        return True


class FRESING_OT_test_drive_change(_OnDrive, bpy.types.Operator):
    """Another vehicle on the same ground, in a new project: pick it and you sit at the wheel again. When you kept a drive here, you are
    asked first whether to save it"""

    bl_idname = "fresing.test_drive_change"
    bl_label = "Another vehicle"
    bl_options = {"INTERNAL"}

    vehicle: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Which vehicle")

    def invoke(self, context, event):
        def draw(menu, _ctx):
            menu.layout.operator_context = "EXEC_DEFAULT"
            for v in TD.vehicles():
                menu.layout.operator("fresing.test_drive_change", text=v.title).vehicle = v.key
        context.window_manager.popup_menu(draw, title="Drive on with", icon="AUTO")
        return {"CANCELLED"}

    def execute(self, context):
        scene = context.scene
        try:
            TD.vehicle(self.vehicle)
        except RuntimeError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        if L.RUN["live"] is not None:
            L.RUN["live"].close()
        _ask_or_start(f"{self.vehicle}|{TD.now(scene)[1]}", bool(len(DR.items(scene))) and bpy.data.is_dirty)
        return {"FINISHED"}


class FRESING_OT_test_drive_start(_OnDrive, bpy.types.Operator):
    """The vehicle stands at the start again and you sit at the wheel. Drives you kept stay in the list"""

    bl_idname = "fresing.test_drive_start"
    bl_label = "Back to the start"
    bl_options = {"INTERNAL"}                    # (it pushes its own undo step, and only when the vehicle had moved)

    def execute(self, context):
        from .ops_panels import undo_step
        if L.RUN["live"] is not None:
            L.RUN["live"].back(1e9)
            return {"FINISHED"}
        scene = context.scene
        try:
            if DR.still(scene):
                undo_step("Stop animation")
            if TD.to_start(scene):
                undo_step("Back to the start")
            if not bpy.app.background:
                sit(scene)
        except RuntimeError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_test_drive_keys(bpy.types.Operator):
    """The keys a test drive has more than Drive it yourself: V another vehicle, H back to the start"""

    bl_idname = "fresing.test_drive_keys"
    bl_label = "Test drive keys"
    bl_options = {"INTERNAL"}

    def invoke(self, context, event):
        self.live = L.RUN["live"]
        if self.live is None:
            return {"CANCELLED"}
        _help(True)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def cancel(self, context):
        _help(False)

    def modal(self, context, event):
        from . import ops_drive_live as OPS
        live = self.live
        if live.ended or L.RUN["live"] is not live:
            _help(False)
            return {"FINISHED", "PASS_THROUGH"}
        if event.type not in KEYS or event.value != "PRESS" or event.ctrl or event.alt or event.oskey:
            return {"PASS_THROUGH"}
        if event.is_repeat:
            return {"RUNNING_MODAL"}
        OPS.HUD["held"].clear()                                    # (a key let go over the menu is not heard)
        if event.type == "H":
            live.back(1e9)
            OPS.HUD["view"].tick(live, 0.0)
        else:
            bpy.ops.fresing.test_drive_change("INVOKE_DEFAULT")
        return {"RUNNING_MODAL"}


def _help(on: bool) -> None:
    """The two keys stand with the others at the bottom of the view."""
    from . import ops_drive_live as OPS
    for row in KEYS.values():
        while row in OPS.HELP:
            OPS.HELP.remove(row)
    if on:
        OPS.HELP.extend(KEYS.values())


# ------------------------------------------------------------------------------------------------ panel and Settings

def draw_rows(layout, scene) -> None:
    """In 4 Motion > Drive along a path."""
    layout.operator("fresing.test_drive", icon="AUTO")
    if TD.now(scene)[0]:
        row = layout.row(align=True)
        row.operator_context = "INVOKE_DEFAULT"
        row.operator("fresing.test_drive_change", text="Another vehicle…", icon="FILE_REFRESH")
        row.operator("fresing.test_drive_start", icon="LOOP_BACK")


def draw_settings(layout, context, _prefs) -> None:
    hint(layout, context, "Try it: a vehicle on a drive ground, in a new project.")
    layout.operator("fresing.test_drive", icon="AUTO")


SETTINGS_SECTIONS = (Section(DV.PAGE, "test_drive", 20, draw_settings),)
CLASSES = (FRESING_OT_test_drive, FRESING_OT_test_drive_change, FRESING_OT_test_drive_start, FRESING_OT_test_drive_keys)
