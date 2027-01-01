"""Buttons of "Swashplate" in the Set-up window and of 4 Motion > Swashplates (task 0857g). The work: swashplate.py; the
pages: ui_swashplate.py. Every button also runs without a mouse (``"EXEC_DEFAULT"`` with ``names`` = object names in place
of what is clicked)."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, EnumProperty, IntProperty, StringProperty

from ..core.words import plural
from . import swashplate as SW
from .ops_platforms import _Op as _Base, in_one, the_part

SEP = ";"
KIND = "SWASHPLATE"


class _Op(_Base):
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        try:
            text = self.work(context, context.scene, SW.active(context.scene))
        except RuntimeError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        if text:
            self.report({"INFO"}, text)
        from .ops_setup import redraw_all
        redraw_all()
        return {"FINISHED"}


class _OnOne(_Op):
    @classmethod
    def poll(cls, context):
        if not super().poll(context):
            return False
        if not SW.picked(SW.active(context.scene)):
            cls.poll_message_set("Click the five parts first: step 1 of Swashplate")
            return False
        return True


def found_words(item) -> str:
    rows = SW.draft(item)["rows"]
    n = {k: sum(1 for r in rows if r["use"] and r["k"] == k) for k in ("LINK", "LEG")}
    open_ = sum(1 for r in rows if not r["use"] and not r["bad"])
    return f"{plural(n['LINK'], 'blade')} and {plural(n['LEG'], 'cylinder')} found" + (f", {open_} not certain" if open_ else "")


class FRESING_OT_swash_setup(bpy.types.Operator):
    """Opens the Set-up window on Swashplate: click five parts of a helicopter's rotor – its links, cylinders and other blades
    are found, and it gets four sliders"""

    bl_idname = "fresing.swash_setup"
    bl_label = "Swashplate"
    bl_options = set()

    new: BoolProperty(default=False, options={"SKIP_SAVE"}, description="Another swashplate, from step 1")

    @classmethod
    def poll(cls, context):
        return _Op.poll.__func__(cls, context)

    def execute(self, context):
        from . import ops_setup
        s = context.scene.fresing
        if self.new and SW.active(context.scene) is not None:
            s.swashplates_index = -1
        ops_setup.set_kind(context.scene, KIND)
        if self.new:
            ops_setup.go(context.scene, 0)
        if bpy.app.background:
            return {"FINISHED"}
        return bpy.ops.fresing.setup_window(kind=KIND)


class FRESING_OT_swash_pick(_Op, bpy.types.Operator):
    """The part under your last click in the main window is the one this line names. Once all five are known the links,
    cylinders and other blades are looked for"""

    bl_idname = "fresing.swash_pick"
    bl_label = "Use clicked"

    what: EnumProperty(items=[("house", "The housing", "The part that stands still under the rings"),
                              ("mast", "The mast", "The shaft that turns the rotor"),
                              ("tilt", "The tilting ring", "The lower ring: it does not turn"),
                              ("turn", "The turning ring", "The upper ring: it turns with the rotor"),
                              ("blade", "One blade", "Any blade, or its grip")], default="house",
                       options={"SKIP_SAVE"}, description="Which of the five was clicked")

    def work(self, context, scene, item):
        item = SW.pick(scene, item, self.what, the_part(context, self.names))
        return f"{item.name}: {found_words(item)}" if SW.picked(item) else ""


class FRESING_OT_swash_find(_OnOne, bpy.types.Operator):
    """Looks for the links, cylinders and blades again. Ticks you changed stay"""

    bl_idname = "fresing.swash_find"
    bl_label = "Find them again"

    def work(self, context, scene, item):
        SW.find(scene, item)
        return f"{item.name}: {found_words(item)}"


class FRESING_OT_swash_add(_OnOne, bpy.types.Operator):
    """Click a pitch link, a scissor link, a cylinder or the ball inside the rings in the main window, then press this: it joins the
    list, with what hangs on it"""

    bl_idname = "fresing.swash_add"
    bl_label = "Add clicked"

    def work(self, context, scene, item):
        return f"'{SW.add_clicked(scene, item, the_part(context, self.names))}' is in the list"


class FRESING_OT_swash_use(_OnOne, bpy.types.Operator):
    """Whether this belongs to the swashplate. Without a tick it is left alone"""

    bl_idname = "fresing.swash_use"
    bl_label = "Belongs to it"

    index: IntProperty(default=0, options={"SKIP_SAVE"}, description="Which line")
    on: BoolProperty(default=True, options={"SKIP_SAVE"}, description="Belongs to it, or not")

    def work(self, context, scene, item):
        SW.use(item, self.index, self.on)
        return ""


class FRESING_OT_swash_also(_OnOne, bpy.types.Operator):
    """The parts clicked in the main window move with this too. For a blade: click them at the blade of step 1, the same parts
    are found at the others"""

    bl_idname = "fresing.swash_also"
    bl_label = "Clicked moves along"

    body: EnumProperty(items=[("mast", "The mast", "They turn with the rotor"), ("tilt", "The tilting ring", "They tilt with the lower ring"),
                              ("turn", "The turning ring", "They turn with the upper ring"),
                              ("blade", "The blade", "They turn with the blade of step 1")], default="mast",
                       options={"SKIP_SAVE"}, description="What they move with")

    def work(self, context, scene, item):
        SW.also(scene, item, self.body, in_one(context, self.names))
        return ""


class FRESING_OT_swash_not_also(_OnOne, bpy.types.Operator):
    """This part does not move with it"""

    bl_idname = "fresing.swash_not_also"
    bl_label = "Take off"

    uid: StringProperty(default="", options={"SKIP_SAVE"}, description="The part's id")

    def work(self, context, scene, item):
        SW.not_also(scene, item, self.uid)
        return ""


class FRESING_OT_swash_show(_Op, bpy.types.Operator):
    """Selects this in the main window: the whole swashplate, or the parts of this line"""

    bl_idname = "fresing.swash_show"
    bl_label = "Show in the model"

    parts: StringProperty(default="", options={"SKIP_SAVE"}, description="The parts' ids, separated by ;")

    @classmethod
    def poll(cls, context):
        return super().poll(context) and SW.active(context.scene) is not None

    def work(self, context, scene, item):
        from . import ball_pick
        from .ops_flex import _select
        want = self.parts.split(SEP) if self.parts else SW._part_ids(item) - {SW._uid(item.house) if item.house else ""}
        if not _select(context, ball_pick.parts_of(SW._objs(scene, want))):
            raise RuntimeError("These parts are hidden or no longer in the model")
        return ""


class FRESING_OT_swash_make(_OnOne, bpy.types.Operator):
    """Gives the rings, the rotor, every blade and link their joints and four sliders to move them. Made before: they are made again, with
    their names. A built animation is taken off: press Build & play again"""

    bl_idname = "fresing.swash_make"
    bl_label = "Set it up"

    def work(self, context, scene, item):
        had = SW.is_made(item)
        item = SW.set_up(scene, item)
        return (f"{item.name} is set up {'again ' if had else ''}with {plural(len(SW.used(SW.made(item), 'LINK')), 'blade')}. "
                "Move its sliders")


class FRESING_OT_swash_remove(_Op, bpy.types.Operator):
    """Takes this swashplate's set-up off: its sliders, rods and closed ring go, its parts stand as the model has them"""

    bl_idname = "fresing.swash_remove"
    bl_label = "Remove set-up"

    @classmethod
    def poll(cls, context):
        return super().poll(context) and SW.active(context.scene) is not None

    def work(self, context, scene, item):
        name = item.name
        SW.take_off(scene, item)
        return f"The set-up of '{name}' was taken off"


class FRESING_OT_swash_start(_OnOne, bpy.types.Operator):
    """Puts the swashplate back where the model has it: every slider to 0"""

    bl_idname = "fresing.swash_start"
    bl_label = "Back to start"

    def work(self, context, scene, item):
        SW.back_to_start(scene, item)
        return ""


CLASSES = (FRESING_OT_swash_setup, FRESING_OT_swash_pick, FRESING_OT_swash_find, FRESING_OT_swash_add, FRESING_OT_swash_use,
           FRESING_OT_swash_also, FRESING_OT_swash_not_also, FRESING_OT_swash_show, FRESING_OT_swash_make, FRESING_OT_swash_remove,
           FRESING_OT_swash_start)
