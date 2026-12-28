"""Buttons of the ready-made screens (task 0579e): 5 Scene & Render > Screens > "Ready-made ▸" (a monitor in one of
five styles, a control desk, a video wall – put with a click), and the ready-made screen's own settings in the
screen's box (size, shape, how it stands, turn, put somewhere else, remove). The screen itself:
``screen_models.py``."""

from __future__ import annotations

import bpy
from bpy.props import FloatProperty, StringProperty
from mathutils import Vector

from ..core import screen_models as core
from ..core import screens as S
from . import hover, keep_open as K, screen_models
from .ops_panels import _region_under_mouse


def _redraw(context):
    for area in context.window.screen.areas if context.window else ():
        if area.type in ("VIEW_3D", "PROPERTIES"):
            area.tag_redraw()


def _status(context, text):
    try:
        context.workspace.status_text_set(text)
    except Exception:  # noqa: BLE001 - the status bar is a nicety
        pass


def spot(context, event):
    """(location, normal, view direction) of a click in the 3D view: whatever surface is under the mouse (a part, the
    floor, a wall of the surroundings or the workshop), else the floor's plane; None outside the view."""
    ray = hover._region_ray(context, event)
    if ray is None:
        return None
    _region, origin, direction = ray
    hit, loc, normal, _i, _ob, _m = hover.ray(context.scene, context.evaluated_depsgraph_get(), origin, direction)
    if hit:
        n = Vector(normal)
        if n.dot(Vector(direction)) > 0:              # the back of a face: the side we look at
            n = -n
        return tuple(loc), tuple(n), tuple(direction)
    from . import surroundings
    z = surroundings.floor_height(context.scene)
    d = Vector(direction)
    if abs(d.z) < 1e-6:
        return None
    t = (z - origin.z) / d.z
    if t <= 0:
        return None
    p = Vector(origin) + d * t
    return tuple(p), (0.0, 0.0, 1.0), tuple(direction)


_WORDS = {"MONITOR": "a monitor", "DESK": "a control desk", "WALL": "a video wall"}


class FRESING_OT_screen_ready_add(bpy.types.Operator):
    """Puts a ready-made screen in the scene: after pressing, click where it goes – on a floor or desk it stands on
    its stand, on any other face (a cabinet door, a wall) its back lies on the face. Then size it in the box below.
    Esc or right-click cancels"""

    bl_idname = "fresing.screen_ready_add"
    bl_label = "Add ready-made screen"
    bl_options = {"REGISTER", "UNDO"}             # it changes the project only at its end – one undo step

    what: StringProperty(default="MONITOR", options={"SKIP_SAVE"},
                         description="What to add: MONITOR, DESK or WALL")
    style: StringProperty(default=S.DESKTOP, options={"SKIP_SAVE"},
                          description="The monitor's style: HMI, DESKTOP, TV, PENDANT or STATUS")
    name: StringProperty(default="", options={"SKIP_SAVE", "HIDDEN"},
                         description="A ready-made screen to put somewhere else (its name)")

    @classmethod
    def description(cls, context, props):
        if props.name:
            return "Puts this ready-made screen somewhere else: click where it goes. Esc or right-click cancels"
        if props.what == "DESK":
            return ("Adds a control desk: a sloped console face with a 15.6″ HMI and 2 monitors on stands (3 in its "
                    "settings). Click the floor where it stands. Esc or right-click cancels")
        if props.what == "WALL":
            return ("Adds a video wall of 3 × 3 wall TVs with thin seams, one video over the whole wall. Click a wall "
                    "(or the floor: it stands on two feet). Esc or right-click cancels")
        title = S.KIND_TITLES.get(props.style, "monitor")
        return (f"Adds a {title.lower()} ({S.size_text(S.default_size(props.style))}; type another size in its box). "
                "Click a floor or desk to stand it on its stand, or a face to put its back on it. Esc or right-click "
                "cancels")

    def invoke(self, context, event):
        if self.what not in core.WHATS or (self.what == "MONITOR" and self.style not in S.KINDS):
            return {"CANCELLED"}
        add = context.scene.fresing_screen_model_add
        add.placing = self.what
        if not self.name:                            # task 0927: Keep open – the next one follows
            K.begin(self, context, what=self.what, style=self.style)
            hover.watch(self)
        context.window_manager.modal_handler_add(self)
        context.window.cursor_modal_set("CROSSHAIR")
        what = "the ready-made screen" if self.name else _WORDS[self.what]
        _status(context, K.words(f"Click where {what} goes") if K.on() and not self.name else
                f"Click where {what} goes  ·  Esc / right-click: cancel")
        _redraw(context)
        return {"RUNNING_MODAL"}

    def cancel(self, context):
        K.ended(self, context)

    def _end(self, context, result):
        K.ended(self, context)
        context.scene.fresing_screen_model_add.placing = ""
        _status(context, None)
        context.window.cursor_modal_restore()
        _redraw(context)
        return result

    def modal(self, context, event):
        if hasattr(self, "_keep"):
            if K.over(self):
                return self._end(context, {"CANCELLED"})
            asked = hover.undo_asked(self, event) if K.on() else ""
            if asked:
                K.undone(self, context, event, asked)
                self._end(context, None)
                return hover.passed(asked)
        if not context.scene.fresing_screen_model_add.placing:
            return self._end(context, {"CANCELLED"})
        if event.value == "PRESS" and event.type in {"ESC", "RIGHTMOUSE"}:
            region, _rv3d = _region_under_mouse(context, event)
            if event.type == "ESC" or region is not None:
                return self._end(context, {"CANCELLED"})
        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            region, _rv3d = _region_under_mouse(context, event)
            if region is None:
                return {"PASS_THROUGH"}
            at = spot(context, event)
            if at is None:
                self.report({"WARNING"}, "Click in the 3D view where it goes")
                return {"RUNNING_MODAL"}
            self.report({"INFO"}, click(context, at, self.what, self.style, self.name))
            if hasattr(self, "_keep"):
                K.put(self, context)
            return self._end(context, {"FINISHED"})
        return {"PASS_THROUGH"}


def click(context, at, what: str, style: str, name: str = "") -> str:
    """What a click of "Add ready-made screen" does (the modal and the tests call it): the words for the status
    line."""
    from . import ops_screens
    loc, normal, view_dir = at
    if name:
        ob = bpy.data.objects.get(name)
        if not screen_models.is_model(ob):
            return "That ready-made screen is gone"
        m = ob.fresing_screen_model
        M, how = screen_models.placement(loc, (0, 0, 1) if m.what == "DESK" else normal, view_dir,
                                         "STAND" if m.what == "DESK" else None)
        screen_models.set_place(ob, M)
        if m.mount != how:
            m.mount = how
        return f"'{ob.name}' put there"
    ob = screen_models.put(context.scene, what, loc, normal, view_dir, style=style)
    if len(ob.fresing_screens):
        ops_screens.set_picked(ob.fresing_screens[0].key)
    return f"'{ob.name}' added: pick its video and size in the box below"


class _OnModel:
    bl_options = {"REGISTER", "UNDO"}
    name: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def model(self):
        ob = bpy.data.objects.get(self.name)
        return ob if screen_models.is_model(ob) else None


class FRESING_OT_screen_ready_size(_OnModel, bpy.types.Operator):
    """Makes the ready-made screen this size (its frame keeps its millimetres)"""

    bl_idname = "fresing.screen_ready_size"
    bl_label = "Size"
    inches: FloatProperty(default=24.0, options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        ob = self.model()
        if ob is None:
            return {"CANCELLED"}
        ob.fresing_screen_model.diagonal = self.inches
        return {"FINISHED"}


class FRESING_OT_screen_ready_turn(_OnModel, bpy.types.Operator):
    """Turns the ready-made screen a quarter turn: on its stand it faces another way; flat on a face it becomes a
    portrait screen (and back) – the video stays upright"""

    bl_idname = "fresing.screen_ready_turn"
    bl_label = "Turn 90°"

    def execute(self, context):
        ob = self.model()
        if ob is None:
            return {"CANCELLED"}
        screen_models.turn(ob)
        return {"FINISHED"}


class FRESING_OT_screen_ready_remove(_OnModel, bpy.types.Operator):
    """Removes this ready-made screen with its screens (and their videos when no other screen plays them). Ctrl+Z
    brings it back"""

    bl_idname = "fresing.screen_ready_remove"
    bl_label = "Remove ready-made screen"

    def execute(self, context):
        ob = self.model()
        if ob is None:
            return {"CANCELLED"}
        name = ob.name
        screen_models.remove(ob)
        self.report({"INFO"}, f"'{name}' removed")
        return {"FINISHED"}


class FRESING_MT_screen_ready_monitor(bpy.types.Menu):
    bl_label = "Monitor"
    bl_idname = "FRESING_MT_screen_ready_monitor"

    def draw(self, context):
        for key in S.KINDS:
            op = self.layout.operator(FRESING_OT_screen_ready_add.bl_idname,
                                      text=f"{S.KIND_TITLES[key]} ({S.size_text(S.default_size(key)).split(' ·')[0]})…",
                                      icon=_STYLE_ICONS[key])
            op.what, op.style = "MONITOR", key


_STYLE_ICONS = {S.HMI: "WINDOW", S.DESKTOP: "DESKTOP", S.TV: "IMAGE_PLANE", S.PENDANT: "MOD_TINT",
                S.STATUS: "INFO"}


class FRESING_MT_screen_ready(bpy.types.Menu):
    bl_label = "Ready-made screen"
    bl_idname = "FRESING_MT_screen_ready"

    def draw(self, context):
        layout = self.layout
        layout.menu(FRESING_MT_screen_ready_monitor.bl_idname, text="Monitor", icon="DESKTOP")
        layout.operator(FRESING_OT_screen_ready_add.bl_idname, text="Control desk…", icon="DESKTOP").what = "DESK"
        layout.operator(FRESING_OT_screen_ready_add.bl_idname, text="Video wall…", icon="MESH_GRID").what = "WALL"


def draw_model(layout, context, item) -> None:
    """The ready-made screen's own settings in a screen's box (nothing for a screen on a CAD face)."""
    from .ui import gap, split_props
    ob = screen_models.model_of_item(item)
    if ob is None:
        return
    m = ob.fresing_screen_model
    box = layout.box()
    box.label(text=screen_models.title(ob), icon="DESKTOP")
    col = split_props(box)
    if m.what == "MONITOR":
        col.prop(m, "style")
    col.prop(m, "size")
    sizes = S.SIZES.get(m.style if m.what == "MONITOR" else (S.TV if m.what == "WALL" else S.DESKTOP), ())
    if len(sizes) > 1:
        row = col.row(align=True)
        for d in sorted(sizes):
            inch = f"{d:.1f}".rstrip("0").rstrip(".")
            op = row.operator(FRESING_OT_screen_ready_size.bl_idname, text=f"{inch}″",
                              depress=abs(d - m.diagonal) < 0.05)
            op.name, op.inches = ob.name, d
    col.prop(m, "aspect")
    if m.what == "DESK":
        col.prop(m, "monitors")
    elif m.what == "WALL":
        row = col.row(align=True)
        row.prop(m, "cols")
        row.prop(m, "rows")
        col.prop(m, "one_picture")
        col.prop(m, "mount")
    else:
        col.prop(m, "mount")
    gap(box)
    row = box.row(align=True)
    row.operator(FRESING_OT_screen_ready_turn.bl_idname, text="Turn 90°", icon="FILE_REFRESH").name = ob.name
    op = row.operator(FRESING_OT_screen_ready_add.bl_idname, text="Put elsewhere…", icon="RESTRICT_SELECT_OFF")
    op.name, op.what = ob.name, m.what
    row.operator(FRESING_OT_screen_ready_remove.bl_idname, text="", icon="TRASH").name = ob.name


CLASSES = (FRESING_OT_screen_ready_add, FRESING_OT_screen_ready_size, FRESING_OT_screen_ready_turn,
           FRESING_OT_screen_ready_remove, FRESING_MT_screen_ready_monitor, FRESING_MT_screen_ready)
