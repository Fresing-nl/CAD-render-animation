"""Make lifting gear – the window's buttons and its typed fields (task 0606).

The fields hang on the window manager (``WindowManager.own_gear_fields``, set in ``own_gear_view.register``): never
saved in the project and never on its undo stack. The project changes only in ``fresing.own_gear_keep`` (Use once),
in one undo step.
"""
from __future__ import annotations

import os

import bpy
from bpy.props import CollectionProperty, EnumProperty, FloatProperty, IntProperty, StringProperty

from ..core import lifting_own as LO
from . import own_gear as OG

WHAT = {"SPREADER": "A beam: one or two top points, load points along one line (positions allowed)",
        "FRAME": "A frame: load points spread in plan – three, four or more",
        "YOKE": "A plate with several top holes: the one over the centre of gravity is used, the others are spares",
        "TOOL": "Anything else: one top point, load points where you click them"}


_KINDS: list = []          # kept alive: Blender reads a dynamic enum's strings after the callback returned


def _kinds(self, context):
    if not _KINDS:
        _KINDS.extend((k, str(v[2])[:1].upper() + str(v[2])[1:], WHAT.get(k, ""), i)
                      for i, (k, v) in enumerate(LO.KINDS.items()))
    return _KINDS


def _view():
    from . import own_gear_view
    return own_gear_view


def _typed(self, context):
    """A field was typed: the item follows, and the next step not done opens."""
    if OG.S.get("filling") or OG.S["item"] is None:
        return
    OG.sync_fields()
    if OG.step_done(OG.S["open"]):
        OG.advance()
    else:
        OG.redraw()


def _kind_changed(self, context):
    if OG.S.get("filling") or OG.S["item"] is None:
        return
    OG.snapshot(sync=False)                    # the field holds the new kind already: keep the item as it was
    OG.sync_fields()
    OG.redraw()


class FROwnGearPosition(bpy.types.PropertyGroup):
    """A position of an adjustable spreader (the load points used together), named by its width (owner's answer Q3)."""
    name: StringProperty(name="Position", default="", update=_typed,
                         description="The position's name as its card and node show it – proposed from its width "
                                     "(4 m, 3 m …); type the plate's own name when it has one")
    wll: FloatProperty(name="WLL", default=0.0, min=0.0, soft_max=500.0, precision=2, update=_typed,
                       description="This position's working load limit from the item's plate, t. Required: the app "
                                   "never guesses it")


class FROwnGearFields(bpy.types.PropertyGroup):
    """What is typed in the Make lifting gear window: kept for the window only (never in the project)."""
    door: EnumProperty(name="The model", items=[
        ("FILE", "A STEP file", "Read the item from its STEP file: nothing enters your project until Use once"),
        ("PROJECT", "Parts in this project", "The item's parts you selected in the main 3D view (or its "
                                             "sub-assembly)")],
        default="FILE", description="Where the item's model comes from")
    kind: EnumProperty(name="What it is", items=_kinds, update=_kind_changed,
                       description="Proposed from its points; pick another when the app guessed wrong")
    wll: FloatProperty(name="WLL", default=0.0, min=0.0, soft_max=500.0, precision=2, update=_typed,
                       description="The item's working load limit from its plate or certificate, t. Required: the "
                                   "app never guesses it")
    mass_plate: FloatProperty(name="Mass on the plate", default=0.0, min=0.0, soft_max=200.0, precision=3,
                              update=_typed,
                              description="Its own mass as the plate states it, t. Typed, it wins over the model's "
                                          "(a hollow section drawn solid weighs too much in the model). 0 = not typed")
    angle: FloatProperty(name="Top sling angle limit", default=0.0, min=0.0, max=90.0, precision=0, update=_typed,
                         description="The largest angle of a top sling the plate allows, degrees – type it as the "
                                     "plate words it and pick beside it how it is measured. 0 = the plate states none")
    angle_from: EnumProperty(name="Measured from", items=[
        ("PLUMB", "from the plumb", "The plate's number is the angle to the vertical (60° from the level = 30° "
                                    "from the plumb)"),
        ("LEVEL", "from the level", "The plate's number is the angle to the horizontal")], default="PLUMB",
        update=_typed, description="How the plate measures its sling angle: from the plumb (the vertical) or from "
                                   "the level (the horizontal)")
    name: StringProperty(name="Name", default="", update=_typed,
                         description="The item's name as its card and node show it; Use once and Save keep it "
                                     "under this name")
    click_as: EnumProperty(name="A click in a hole adds", items=[
        ("AUTO", "by height", "Above the middle: a top point; below: a bottom point"),
        ("TOP", "a top point", "Where the item hangs"), ("BOTTOM", "a bottom point", "Where a load hangs")],
        default="AUTO", description="What a click in a round hole on the right adds")
    positions: CollectionProperty(type=FROwnGearPosition)
    position: IntProperty(default=0, min=0, description="The position in use")


class FRESING_OT_own_gear_open(bpy.types.Operator):
    """Make your own spreader beam, lifting frame, yoke or special tool from its STEP file or from parts of this
    project: the app proposes where it hangs and where loads hang from it, you type the WLL from its plate"""
    bl_idname = "fresing.own_gear_open"
    bl_label = "Make lifting gear…"

    def execute(self, context):
        err = _view().open_window(context)
        if err:
            self.report({"WARNING"}, err)
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_own_gear_close(bpy.types.Operator):
    """Close the Make lifting gear window. What you made stays in the window until you open another model; it is
    only kept in the project or the library by Use once or Save to my library"""
    bl_idname = "fresing.own_gear_close"
    bl_label = "Close"

    def execute(self, context):
        _view().close()
        return {"FINISHED"}


class FRESING_OT_own_gear_file(bpy.types.Operator):
    """Pick the item's STEP file: it is read in the background (a few seconds) and shown on the right. Nothing
    enters your project until Use once"""
    bl_idname = "fresing.own_gear_file"
    bl_label = "Pick a STEP file…"
    filepath: StringProperty(subtype="FILE_PATH", options={"HIDDEN", "SKIP_SAVE"})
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


class FRESING_OT_own_gear_cancel(bpy.types.Operator):
    """Stop reading the STEP file"""
    bl_idname = "fresing.own_gear_cancel"
    bl_label = "Cancel"

    def execute(self, context):
        OG.cancel_file()
        return {"FINISHED"}


class FRESING_OT_own_gear_selected(bpy.types.Operator):
    """Use the parts you selected in the main 3D view (and every part under a selected sub-assembly) as the item.
    The parts stay where they are; the item is a copy of their shape"""
    bl_idname = "fresing.own_gear_selected"
    bl_label = "Use the selected parts"

    def execute(self, context):
        objs = list(context.selected_objects)
        if not objs:                                    # the window's own context: the main window's selection
            vl = context.view_layer
            objs = [o for o in context.scene.objects if o.select_get(view_layer=vl)]
        err = OG.take_objects(context, objs)
        if err:
            OG.say(err, True)
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_own_gear_step(bpy.types.Operator):
    """Open this step (the others fold to one line, so the window fits a 1080p screen)"""
    bl_idname = "fresing.own_gear_step"
    bl_label = "Open step"
    step: StringProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        OG.S["open"] = "" if OG.S["open"] == self.step else self.step
        OG.redraw()
        return {"FINISHED"}


class FRESING_OT_own_gear_tick(bpy.types.Operator):
    """Tick or untick this point (a click on its marker on the right does the same); + adds a grey row"""
    bl_idname = "fresing.own_gear_tick"
    bl_label = "Tick"
    where: StringProperty(options={"SKIP_SAVE"})
    index: IntProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        words = OG.toggle(self.where, self.index)
        OG.say(words, words.startswith("Not"))
        return {"FINISHED"}


class FRESING_OT_own_gear_position(bpy.types.Operator):
    """Show this position: its load points in blue on the right, the other positions' dim"""
    bl_idname = "fresing.own_gear_position"
    bl_label = "Position"
    index: IntProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        OG.set_position(self.index)
        OG.redraw()
        return {"FINISHED"}


def default_keep() -> str:
    """Which Keep button is first and blue: Fresing Settings > General > Own lifting gear (``ONCE`` / ``SAVE``)."""
    from . import prefs
    try:
        return prefs.get().own_gear_keep
    except Exception:  # noqa: BLE001
        return "ONCE"


def _replacing(context, how: str) -> str:
    """The sentence of the question when Keep would replace something of the same name ('' = nothing)."""
    it = OG.S["item"]
    if it is None:
        return ""
    OG.sync_fields()
    if how == "ONCE":
        scene = OG.project_scene() or context.scene
        edit = OG.S.get("edit") or {}
        if OG.in_project(scene) is not None and not (edit.get("from") == "project" and edit.get("name") == it.name):
            return f"'{it.name}' is already kept in this project. Replace it?"
        return ""
    from . import locations
    target = OG.library_target(locations.save_folder("lifting", make=False))
    if target and os.path.isfile(target):
        return f"'{it.name}' is already in your library. Replace it?"
    return ""


class FRESING_OT_own_gear_keep(bpy.types.Operator):
    """Use once: the item is kept in this project only (it opens on any PC). Save to my library: in your Lifting
    equipment folder, for every project. Which one is first: Fresing Settings > General > Own lifting gear"""
    bl_idname = "fresing.own_gear_keep"
    bl_label = "Keep it"
    bl_options = {"REGISTER", "UNDO"}
    how: EnumProperty(name="How", items=[("ONCE", "Use once", "Keep it in this project"),
                                         ("SAVE", "Save to my library", "Save it in your Lifting equipment folder")],
                      options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, props):
        if props.how == "SAVE":
            return ("Save the item in your Lifting equipment folder (Fresing Settings > Locations), with its model "
                    "and picture, for every project")
        return "Keep the item in this project only: it opens on any PC, also without your library"

    def invoke(self, context, event):
        q = _replacing(context, self.how)
        if q:
            return context.window_manager.invoke_confirm(self, event, title=q, confirm_text="Replace")
        return self.execute(context)

    def execute(self, context):
        try:
            if self.how == "ONCE":
                scene = OG.project_scene() or context.scene
                OG.say(OG.use_once(scene))
            else:
                from . import locations
                folder = locations.save_folder("lifting")
                OG.say(OG.save_library(folder))
        except (LO.OwnError, ValueError, OSError) as exc:
            OG.say(str(exc), True)
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_own_gear_edit(bpy.types.Operator):
    """Open this gear again in the Make lifting gear window with its points and WLLs: change them, then Use once or
    Save to my library again"""
    bl_idname = "fresing.own_gear_edit"
    bl_label = "Edit…"
    name: StringProperty(options={"SKIP_SAVE"})
    path: StringProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        err = OG.edit_library(self.path) if self.path else OG.edit_project(context.scene, self.name)
        if err:
            self.report({"WARNING"}, err)
            return {"CANCELLED"}
        if not bpy.app.background:
            err = _view().open_window(context)
            if err:
                self.report({"WARNING"}, err)
        return {"FINISHED"}


class FRESING_OT_own_gear_remove(bpy.types.Operator):
    """Remove this gear from the project (a load that uses it then has no spreader of its own)"""
    bl_idname = "fresing.own_gear_remove"
    bl_label = "Remove"
    bl_options = {"REGISTER", "UNDO"}
    name: StringProperty(options={"SKIP_SAVE"})

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event, title=f"Remove '{self.name}' from this project?",
                                                     confirm_text="Remove")

    def execute(self, context):
        L = context.scene.fresing.lifting
        i = next((k for k, g in enumerate(L.own_gear) if g.name == self.name), -1)
        if i < 0:
            return {"CANCELLED"}
        me = L.own_gear[i].mesh
        L.own_gear.remove(i)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
        return {"FINISHED"}


class FRESING_OT_own_gear_use_newer(bpy.types.Operator):
    """Replaces this project's copy of the gear with the newer one in your library (its numbers and its model). The
    loads that use it are then out of date: hang them on the hook again. Ctrl+Z puts the old copy back"""
    bl_idname = "fresing.own_gear_use_newer"
    bl_label = "Use the new one"
    bl_options = {"REGISTER", "UNDO"}
    name: StringProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        from . import lifting_rig as RG
        try:
            msg = RG.use_newer(context.scene, self.name)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, msg)
        return {"FINISHED"}


class FROWNGEAR_OT_hover(bpy.types.Operator):
    bl_idname = "frowngear.hover"
    bl_label = "Make lifting gear: hover"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return _view().window_of(context) is not None

    def invoke(self, context, event):
        try:
            _view().hover_event(context, event)
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: Make lifting gear's hover failed:", exc)
        return {"PASS_THROUGH"}


class FROWNGEAR_OT_pick(bpy.types.Operator):
    bl_idname = "frowngear.pick"
    bl_label = "Make lifting gear: click a point"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return _view().is_view(context) and OG.S["item"] is not None

    def invoke(self, context, event):
        try:
            done = _view().click(context, event)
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
        return _view().window_of(context) is not None

    def execute(self, context):
        OG.undo()
        OG.redraw()
        return {"FINISHED"}


CLASSES = (FROwnGearPosition, FROwnGearFields, FRESING_OT_own_gear_open, FRESING_OT_own_gear_close,
           FRESING_OT_own_gear_file, FRESING_OT_own_gear_cancel, FRESING_OT_own_gear_selected, FRESING_OT_own_gear_step,
           FRESING_OT_own_gear_tick, FRESING_OT_own_gear_position, FRESING_OT_own_gear_keep, FRESING_OT_own_gear_edit,
           FRESING_OT_own_gear_remove, FRESING_OT_own_gear_use_newer, FROWNGEAR_OT_hover, FROWNGEAR_OT_pick, FROWNGEAR_OT_undo)
