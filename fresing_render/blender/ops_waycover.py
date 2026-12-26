"""Operators for way covers (4 Motion > Way covers, task 0034; several covers: task 0035)."""

from __future__ import annotations

import bpy
from bpy.props import IntProperty, StringProperty

from ..core.words import plural
from . import hover, waycover
from .ops_motion import selected_movers


_KEYS = "  Esc / right-click: cancel.  Middle mouse / scroll: move the view"
SEP = ";"


class _Op:
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and hasattr(context.scene, "fresing")


class FRESING_OT_waycover_add(_Op, bpy.types.Operator):
    """Makes the parts you click one section of the way cover. Press this, click all parts of the section in the 3D
    view (any number of parts or subassemblies), then press Enter; start at the fixed end and work towards the moving
    end. Parts the axis moves itself (the plate bolted to the carriage) may come last: they become the carriage
    section. Then press Make it"""

    bl_idname = "fresing.waycover_add"
    bl_label = "Add section"

    parts: StringProperty(name="Parts", options={"SKIP_SAVE", "HIDDEN"},
                          description="The section's object names, separated by ';' (scripts and tests). Empty: "
                                      "clicks in the 3D view, else the selected parts")

    # ---- the click picker (task 0453, B3 row 10: as Add track) ---------------------------------------------------
    def _prompt(self) -> str:
        n = len(self._picked)
        if n:
            return f"{plural(n, 'part')} of the section clicked: click the next one, or press Enter when all are clicked."
        return "Click the parts of one cover section, from the fixed end to the moving end."

    def _refuse(self, ob):
        from . import build
        if ob.get(build.PROP_KIND) not in build.MODEL_KINDS:
            return "is not a part of the model"
        if ob.name in self._picked:
            return "was clicked already"
        return ""

    def invoke(self, context, event):
        if self.parts:
            return self.execute(context)
        if context.area is None or context.area.type != "VIEW_3D":
            return self.execute(context)
        self._picked = []
        context.window.cursor_modal_set("EYEDROPPER")
        hover.start(context, self, self._prompt() + _KEYS, point=True,
                    note=lambda ob, name, *_a: f"Section part {len(self._picked) + 1}: {name}",
                    refuse=lambda ob, *_a: self._refuse(ob))
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _end(self, context):
        hover.end(self, context)
        context.window.cursor_modal_restore()
        context.workspace.status_text_set(None)

    def modal(self, context, event):
        from .ops_motion import over_panel
        hover.on_event(self, context, event)
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            self._end(context)
            return {"CANCELLED"}
        if event.type in {"RET", "NUMPAD_ENTER", "SPACE"} and event.value == "PRESS":
            if not self._picked:
                hover.prompt(context, "Nothing clicked yet. " + self._prompt() + _KEYS)
                return {"RUNNING_MODAL"}
            self._end(context)
            self.parts = SEP.join(self._picked)
            return self.execute(context)
        if event.type != "LEFTMOUSE" or event.value != "PRESS" or over_panel(context, event):
            return {"PASS_THROUGH"}
        res = hover.pick(context, event)
        if res is None:
            hover.prompt(context, "Missed the model. " + self._prompt() + _KEYS)
            return {"RUNNING_MODAL"}
        ob = res[0]
        why = self._refuse(ob)
        if why:
            hover.prompt(context, f"'{ob.name}' {why}. " + self._prompt() + _KEYS)
            return {"RUNNING_MODAL"}
        self._picked.append(ob.name)
        hover.prompt(context, self._prompt() + _KEYS)
        for a in context.screen.areas:
            a.tag_redraw()
        return {"RUNNING_MODAL"}

    def execute(self, context):
        names = [t.strip() for t in str(self.parts).split(SEP) if t.strip()]
        movers = [bpy.data.objects[n] for n in names if n in bpy.data.objects] if names else selected_movers(context)
        waycover.ensure_cover(context.scene)
        try:
            sec = waycover.add_section(context.scene, movers)
        except RuntimeError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, f"Section '{sec.name}' added: {len(movers)} part{'s' if len(movers) != 1 else ''}")
        return {"FINISHED"}


class FRESING_OT_waycover_remove(_Op, bpy.types.Operator):
    """Takes the chosen section out of the way cover. Its parts stay where they are; the other sections
    share the travel again"""

    bl_idname = "fresing.waycover_remove"
    bl_label = "Remove section"

    def execute(self, context):
        c = waycover.settings(context.scene)
        if not c.sections:
            return {"CANCELLED"}
        waycover.remove_section(context.scene, c.sections_index)
        return {"FINISHED"}


class FRESING_OT_waycover_move(_Op, bpy.types.Operator):
    """Moves the chosen section one place towards the fixed end or the moving end. The order decides how far
    each section slides. The carriage section always stays last"""

    bl_idname = "fresing.waycover_move"
    bl_label = "Move section"

    direction: IntProperty(default=1)

    def execute(self, context):
        c = waycover.settings(context.scene)
        reason = waycover.move_section(context.scene, c.sections_index, self.direction)
        if reason:
            self.report({"WARNING"}, reason)
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_waycover_select(_Op, bpy.types.Operator):
    """Selects the parts of the chosen section in the view, so you can see which ones it holds"""

    bl_idname = "fresing.waycover_select"
    bl_label = "Select the section's parts"
    bl_options = {"REGISTER"}

    def execute(self, context):
        scene = context.scene
        c = waycover.settings(scene)
        if not 0 <= c.sections_index < len(c.sections):
            return {"CANCELLED"}
        parts = waycover.parts_of(scene, c.sections[c.sections_index])
        for ob in context.selected_objects:
            ob.select_set(False)
        n = 0
        for ob in parts:
            try:
                ob.select_set(True)
                n += 1
            except RuntimeError:
                pass
        if parts:
            context.view_layer.objects.active = parts[0]
        return {"FINISHED"} if n else {"CANCELLED"}


class FRESING_OT_waycover_read_total(_Op, bpy.types.Operator):
    """Takes the total length of movement from the limits of the axis joint (its Min and Max)"""

    bl_idname = "fresing.waycover_read_total"
    bl_label = "Read from the axis"

    def execute(self, context):
        reason = waycover.read_total(context.scene)
        if reason:
            self.report({"WARNING"}, reason)
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_waycover_read_drawn(_Op, bpy.types.Operator):
    """Takes 'Drawn at' from the axis' current value: pose the axis where the CAD file shows it first, then press this"""

    bl_idname = "fresing.waycover_read_drawn"
    bl_label = "Read from the axis"

    def execute(self, context):
        reason = waycover.read_drawn(context.scene)
        if reason:
            self.report({"WARNING"}, reason)
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_waycover_make(_Op, bpy.types.Operator):
    """Makes the sections follow the axis: each one slides its share of the travel, so the covers move
    with the axis by hand, in poses, in animation steps and in the render queue. Press it again after
    adding sections; changing the travel needs no new press"""

    bl_idname = "fresing.waycover_make"
    bl_label = "Make it"

    def execute(self, context):
        try:
            built, problems = waycover.make(context.scene)
        except RuntimeError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        for p in problems:
            self.report({"WARNING"}, p)
        if built or not problems:
            self.report({"INFO"}, waycover.status(context.scene) or "Way cover made")
        return {"FINISHED"} if built or not problems else {"CANCELLED"}


class FRESING_OT_waycover_remove_all(_Op, bpy.types.Operator):
    """Removes the chosen way cover from the list: the section joints it made go and its parts return to their
    CAD place. The axis joint, the carriage and the other covers stay as they are"""

    bl_idname = "fresing.waycover_remove_all"
    bl_label = "Remove this cover"

    def execute(self, context):
        if not len(context.scene.fresing.waycovers):
            return {"CANCELLED"}
        name = waycover.settings(context.scene).name
        n = waycover.remove_cover(context.scene)
        self.report({"INFO"}, f"Way cover '{name}' removed ({n} section{'s' if n != 1 else ''})")
        return {"FINISHED"}


class FRESING_OT_waycover_cover_add(_Op, bpy.types.Operator):
    """Adds a new way cover to the list, for example the cover on the other side of the table or one on another
    axis. Then pick its axis and add its sections below"""

    bl_idname = "fresing.waycover_cover_add"
    bl_label = "Add way cover"

    def execute(self, context):
        c = waycover.add_cover(context.scene)
        self.report({"INFO"}, f"'{c.name}' added: pick its axis, then add its sections")
        return {"FINISHED"}


class FRESING_OT_waycover_axis_from_selection(_Op, bpy.types.Operator):
    """For a machine without a slide joint yet: click the carriage (the part that moves), then click a hole
    or face in the view to set the direction. The new slide joint becomes the axis"""

    bl_idname = "fresing.waycover_axis_from_selection"
    bl_label = "Make one from the selection"

    def execute(self, context):
        before = {j.name for j in context.scene.fresing.joints}
        if not selected_movers(context):
            self.report({"WARNING"}, "First click the carriage: the part that the axis moves")
            return {"CANCELLED"}
        waycover.ensure_cover(context.scene)
        bpy.ops.fresing.joint_add("INVOKE_DEFAULT", kind="SLIDE")
        _watch_new_joint(context.scene, before)
        return {"FINISHED"}


def _watch_new_joint(scene, before: set) -> None:
    """The pick tool makes the joint a moment later: make it the axis as soon as it exists."""
    name = scene.name

    def _check():
        sc = bpy.data.scenes.get(name)
        if sc is None:
            return None
        new = [j for j in sc.fresing.joints if j.name not in before and j.kind == "SLIDE"]
        if new:
            waycover.settings(sc).axis = new[-1].name
            return None
        _tries["n"] += 1
        return 0.5 if _tries["n"] < 240 else None

    _tries = {"n": 0}
    bpy.app.timers.register(_check, first_interval=0.5)


CLASSES = (FRESING_OT_waycover_add, FRESING_OT_waycover_remove, FRESING_OT_waycover_move,
           FRESING_OT_waycover_select, FRESING_OT_waycover_read_total, FRESING_OT_waycover_read_drawn,
           FRESING_OT_waycover_make,
           FRESING_OT_waycover_remove_all, FRESING_OT_waycover_cover_add, FRESING_OT_waycover_axis_from_selection)
