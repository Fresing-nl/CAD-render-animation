"""PREP 0606 PROTOTYPE – the Make lifting gear window's buttons and its typed fields (never merged)."""
from __future__ import annotations

import bpy
from bpy.props import (CollectionProperty, EnumProperty, FloatProperty, IntProperty, StringProperty)

from ..core import lifting_own as LO
from . import own_gear as OG

def _kinds(self, context):
    out = []
    for i, (k, v) in enumerate(LO.KINDS.items()):
        out.append((k, str(v[2])[:1].upper() + str(v[2])[1:], WHAT.get(k, ""), i))
    return out


WHAT = {"SPREADER": "A beam: one or two top points, load points along one line (positions allowed)",
        "FRAME": "A frame: load points spread in plan – three, four or more",
        "YOKE": "A plate with several top holes: the one over the centre of gravity is used, the others are spares",
        "TOOL": "Anything else: one top point, load points where you click them"}


def _pos_changed(self, context):
    it = OG.S["item"]
    if it is None:
        return
    for i, p in enumerate(context.window_manager.fr_own_gear.positions):
        if i < len(it.positions):
            it.positions[i].wll = p.wll if p.wll > 0 else None
    if all(p.wll > 0 for p in context.window_manager.fr_own_gear.positions):
        OG.advance()


def _typed(self, context):
    if OG.S.get("filling"):
        return
    if OG.S["item"] is not None and OG.step_done(OG.S["open"]):
        OG.advance()


class FROwnGearPosition(bpy.types.PropertyGroup):
    wll: FloatProperty(name="WLL", default=0.0, min=0.0, soft_max=500.0, precision=2, update=_pos_changed,
                       description="This position's working load limit from the item's plate, t – never guessed")


class FROwnGearFields(bpy.types.PropertyGroup):
    """What is typed in the Make lifting gear window: kept for the window only (never in the project)."""
    door: EnumProperty(name="The model", items=[
        ("FILE", "A STEP file", "Read the item from its STEP file: nothing enters your project until Use once"),
        ("PROJECT", "Parts in this project", "The item's parts you selected in the 3D view (or its sub-assembly)")],
        default="FILE")
    kind: EnumProperty(name="What it is", items=_kinds,
                       description="Proposed from its points; pick another when the app guessed wrong")
    wll: FloatProperty(name="WLL", default=0.0, min=0.0, soft_max=500.0, precision=2, update=_typed,
                       description="The item's working load limit from its plate or certificate, t. Required: the "
                                   "app never guesses it")
    mass_plate: FloatProperty(name="Mass on the plate", default=0.0, min=0.0, soft_max=200.0, precision=3,
                              description="Its own mass as the plate states it, t. Typed, it wins over the model's "
                                          "(a hollow section drawn solid weighs too much in the model)")
    angle: FloatProperty(name="Top sling angle limit", default=0.0, min=0.0, max=90.0, precision=0,
                         description="The largest angle of a top sling the plate allows, degrees. 0 = the plate "
                                     "states none")
    angle_from: EnumProperty(name="Measured from", items=[
        ("PLUMB", "from the plumb", "The plate's number is the angle to the vertical"),
        ("LEVEL", "from the level", "The plate's number is the angle to the horizontal")], default="PLUMB")
    name: StringProperty(name="Name", default="", update=_typed, description="The item's name as it shows on its card and node")
    click_as: EnumProperty(name="A click in a hole adds", items=[
        ("AUTO", "by height", "Above the middle: a top point; below: a bottom point"),
        ("TOP", "a top point", "Where the item hangs"), ("BOTTOM", "a bottom point", "Where a load hangs")],
        default="AUTO", update=lambda self, c: OG.S.update(click_as=self.click_as))
    positions: CollectionProperty(type=FROwnGearPosition)
    position: IntProperty(default=0)


class FRESING_OT_own_gear_open(bpy.types.Operator):
    """Make your own spreader beam, lifting frame, yoke or special tool from its STEP file or from parts of this
    project: the app proposes where it hangs and where loads hang from it, you type the WLL"""
    bl_idname = "fresing.own_gear_open"
    bl_label = "Make lifting gear…"

    def execute(self, context):
        err = OG.open_window(context)
        if err:
            self.report({"WARNING"}, err)
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_own_gear_close(bpy.types.Operator):
    """Close the Make lifting gear window (nothing is kept unless you pressed Use once or Save)"""
    bl_idname = "fresing.own_gear_close"
    bl_label = "Close"

    def execute(self, context):
        OG.close()
        return {"FINISHED"}


class FRESING_OT_own_gear_file(bpy.types.Operator):
    """Pick the item's STEP file: it is read in the background (a few seconds) and shown on the right"""
    bl_idname = "fresing.own_gear_file"
    bl_label = "Pick a STEP file…"
    filepath: StringProperty(subtype="FILE_PATH")
    filter_glob: StringProperty(default="*.step;*.stp;*.STEP;*.STP", options={"HIDDEN"})

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        err = OG.start_file(bpy.path.abspath(self.filepath))
        if err:
            OG.say(err, True)
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_own_gear_selected(bpy.types.Operator):
    """Use the parts you selected in the 3D view (or the sub-assembly) as the item"""
    bl_idname = "fresing.own_gear_selected"
    bl_label = "Use the selected parts"

    def execute(self, context):
        objs = list(context.selected_objects)
        err = OG.take_objects(context, objs)
        if err:
            OG.say(err, True)
            return {"CANCELLED"}
        _fill_positions(context)
        return {"FINISHED"}


def _fill_positions(context):
    f = context.window_manager.fr_own_gear
    f.positions.clear()
    it = OG.S["item"]
    for p in (it.positions if it is not None else ()):
        r = f.positions.add()
        r.name = p.name
        r.wll = p.wll or 0.0


class FRESING_OT_own_gear_step(bpy.types.Operator):
    """Open this step (the others fold to one line, so the window fits a 1080p screen)"""
    bl_idname = "fresing.own_gear_step"
    bl_label = "Open step"
    step: StringProperty()

    def execute(self, context):
        OG.S["open"] = self.step
        OG.redraw()
        return {"FINISHED"}


class FRESING_OT_own_gear_tick(bpy.types.Operator):
    """Tick or untick this point (a click on its marker on the right does the same)"""
    bl_idname = "fresing.own_gear_tick"
    bl_label = "Tick"
    where: StringProperty()
    index: IntProperty()

    def execute(self, context):
        it = OG.S["item"]
        if it is None:
            return {"CANCELLED"}
        OG.snapshot()
        rows = {"top": it.top, "bottom": it.bottom, "": it.left_out}[self.where]
        q = rows[self.index]
        if self.where == "":
            it.left_out.remove(q)
            q.where = "top" if OG._is_top(q.p) else "bottom"
            q.sure = True
            (it.top if q.where == "top" else it.bottom).append(q)
        else:
            q.sure = not q.sure
        OG._renamed()
        _fill_positions(context)
        OG.redraw()
        return {"FINISHED"}


class FRESING_OT_own_gear_position(bpy.types.Operator):
    """Use this position (which load points are used together)"""
    bl_idname = "fresing.own_gear_position"
    bl_label = "Position"
    index: IntProperty()

    def execute(self, context):
        it = OG.S["item"]
        if it is not None:
            it.position = self.index
        OG.redraw()
        return {"FINISHED"}


def default_keep() -> str:
    from . import prefs
    try:
        return prefs.get().own_gear_keep
    except Exception:  # noqa: BLE001
        return "ONCE"


class FRESING_OT_own_gear_keep(bpy.types.Operator):
    """Use once: the item is kept in this project only (it opens on any PC). Save to my library: in your Lifting
    equipment folder, for every project"""
    bl_idname = "fresing.own_gear_keep"
    bl_label = "Keep it"
    bl_options = {"REGISTER", "UNDO"}
    how: EnumProperty(items=[("ONCE", "Use once", ""), ("SAVE", "Save to my library", "")])

    def execute(self, context):
        try:
            if self.how == "ONCE":
                scene = OG.project_scene() or context.scene
                OG.say(OG.use_once(scene))
            else:
                from . import locations
                folder = locations.save_folder("lifting")
                if not folder:
                    OG.say("No folder for lifting equipment you can save into: add one in Fresing Settings > "
                           "Locations", True)
                    return {"CANCELLED"}
                OG.say(OG.save_library(folder))
        except (LO.OwnError, ValueError, OSError) as exc:
            OG.say(str(exc), True)
            return {"CANCELLED"}
        return {"FINISHED"}


class FROWNGEAR_OT_hover(bpy.types.Operator):
    bl_idname = "frowngear.hover"
    bl_label = "Make lifting gear: hover"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return OG.window_of(context) is not None

    def invoke(self, context, event):
        try:
            OG.hover_event(context, event)
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: Make lifting gear's hover failed:", exc)
        return {"PASS_THROUGH"}


class FROWNGEAR_OT_pick(bpy.types.Operator):
    bl_idname = "frowngear.pick"
    bl_label = "Make lifting gear: click a point"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return OG.is_view(context) and OG.S["item"] is not None

    def invoke(self, context, event):
        try:
            done = OG.click(context, event)
            _fill_positions(context)
        except Exception as exc:  # noqa: BLE001
            OG.say(f"Not picked: {exc}", True)
            done = True
        return {"FINISHED"} if done else {"PASS_THROUGH"}


class FROWNGEAR_OT_undo(bpy.types.Operator):
    """Ctrl+Z over the Make lifting gear window: the window's own last change (the project is not touched)"""
    bl_idname = "frowngear.undo"
    bl_label = "Make lifting gear: undo"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return OG.window_of(context) is not None

    def execute(self, context):
        OG.undo()
        _fill_positions(context)
        OG.redraw()
        return {"FINISHED"}


CLASSES = (FROwnGearPosition, FROwnGearFields, FRESING_OT_own_gear_open, FRESING_OT_own_gear_close,
           FRESING_OT_own_gear_file, FRESING_OT_own_gear_selected, FRESING_OT_own_gear_step, FRESING_OT_own_gear_tick,
           FRESING_OT_own_gear_position, FRESING_OT_own_gear_keep, FROWNGEAR_OT_hover, FROWNGEAR_OT_pick,
           FROWNGEAR_OT_undo)
