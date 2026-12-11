"""Sales in one click (task 0517): Brochure picture, + New scheme from RAL numbers…, Queue a picture in each weather…,
and the job cards of What's next. The work is in ``blender/sales.py``; numbers and words in ``core/sales.py``."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, EnumProperty, StringProperty

from ..core import sales as core
from ..core import weather as wcore
from ..core.words import plural
from . import sales
from .ui import wrap

RAL_FIELDS = 16                          # paint groups a scheme from RAL numbers takes (more: the rest keep theirs)
SEP = "\n"


def _has_model(context) -> bool:
    return context.scene is not None and context.scene.fresing.model_count > 0


# ---------------------------------------------------------------------------------------------------------------
# S4: Brochure picture
# ---------------------------------------------------------------------------------------------------------------

class FRESING_OT_brochure(bpy.types.Operator):
    """Sets the weather and light and a camera fitted to the whole model at a three-quarter view, in one click.
    Then Make > Picture (or F12) renders it. The camera is called "Brochure camera"; change anything afterwards"""

    bl_idname = "fresing.brochure"
    bl_label = "Brochure picture"
    bl_options = {"REGISTER", "UNDO"}

    preset: EnumProperty(items=core.brochure_items(), default="MORNING_MIST", options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        b = core.BROCHURES.get(properties.preset)
        if b is None:
            return cls.__doc__
        return f"{b.tip}. One click sets the weather and a camera fitted to the whole model; then Make > Picture"

    @classmethod
    def poll(cls, context):
        if not _has_model(context):
            cls.poll_message_set("Import a model first")
            return False
        return True

    def execute(self, context):
        try:
            sales.apply_brochure(context.scene, self.preset)
        except RuntimeError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, context.scene.fresing.last_message)
        sales.redraw()
        return {"FINISHED"}


# ---------------------------------------------------------------------------------------------------------------
# S5: + New scheme from RAL numbers…
# ---------------------------------------------------------------------------------------------------------------

def _ral_annotations():
    return {f"ral_{i:02d}": StringProperty(name="RAL", default="", options={"SKIP_SAVE"},
                                           description="Type a RAL Classic number, e.g. 5015; its name shows beside "
                                                       "it. Empty: the group keeps its colour")
            for i in range(RAL_FIELDS)}


class FRESING_OT_scheme_from_ral(bpy.types.Operator):
    """Makes a paint scheme from RAL numbers: type one number per paint group (5015 shows "Sky blue"), then Save.
    Your colours stay as they are – Use scheme in the list switches to it, and Every paint scheme renders in it"""

    bl_idname = "fresing.scheme_from_ral"
    fr_form = "window"
    bl_label = "New scheme from RAL numbers…"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(name="Name", default="RAL scheme", options={"SKIP_SAVE"},
                         description="The scheme's name in Paint schemes and in Every paint scheme")
    groups: StringProperty(default="", options={"SKIP_SAVE", "HIDDEN"})
    __annotations__.update(_ral_annotations())        # noqa: F821 - the class body's own annotations

    @classmethod
    def poll(cls, context):
        if not len(context.scene.fresing.groups):
            cls.poll_message_set("Sort the parts into groups first (3 Looks)")
            return False
        return True

    def invoke(self, context, event):
        names = [g.name for g in sales.paint_groups(context.scene)][:RAL_FIELDS]
        if not names:
            self.report({"WARNING"}, "No painted group yet: give a group a paint material in 3 Looks first")
            return {"CANCELLED"}
        self.groups = SEP.join(names)
        s = context.scene.fresing
        self.name = _free_name(s, "RAL scheme")
        from . import form_window
        return form_window.open(self, context, width=420, height=min(620, 190 + 26 * len(names)),
                                title="New scheme from RAL numbers", confirm="Save", icon="COLOR")

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "name")
        wrap(layout, context, "A RAL number for each painted group (empty: it keeps its colour):")
        col = layout.column(align=True)
        for i, group in enumerate(n for n in self.groups.split(SEP) if n):
            key = f"ral_{i:02d}"
            row = col.row(align=True)
            split = row.split(factor=0.42, align=True)
            split.label(text=group)
            sub = split.split(factor=0.34, align=True)
            sub.prop(self, key, text="")
            words = core.ral_words(getattr(self, key))
            sub.label(text=words.replace("RAL ", "", 1).split(" ", 1)[-1] if words.startswith("RAL") else words,
                      icon="ERROR" if words.startswith("not") else "NONE")

    def codes(self) -> dict:
        names = [n for n in self.groups.split(SEP) if n]
        return {n: getattr(self, f"ral_{i:02d}") for i, n in enumerate(names[:RAL_FIELDS])}

    def execute(self, context):
        try:
            sch = sales.scheme_from_ral(context.scene, self.name, self.codes())
        except RuntimeError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        n = sum(1 for v in self.codes().values() if v.strip())
        msg = (f"Paint scheme '{sch.name}' saved with {plural(n, 'RAL colour')}. Your colours did not change: "
               f"Use scheme switches to it")
        context.scene.fresing.last_message = msg
        self.report({"INFO"}, msg)
        return {"FINISHED"}


def _free_name(s, base: str) -> str:
    if s.schemes.get(base) is None:
        return base
    k = 2
    while s.schemes.get(f"{base} {k}") is not None:
        k += 1
    return f"{base} {k}"


# ---------------------------------------------------------------------------------------------------------------
# V6: Queue a picture in each weather…
# ---------------------------------------------------------------------------------------------------------------

def _tick(name: str, on: bool = False):
    label, tip, _v = wcore.PRESETS[name]
    return BoolProperty(name=label, default=on, options={"SKIP_SAVE"}, description=f"{tip}. Ticked: one picture "
                        "in this weather goes into the queue")


class FRESING_OT_queue_weathers(bpy.types.Operator):
    """Puts one picture per ticked weather into 7 Render queue: the active camera, the model as it is now, only the
    weather differs (on a studio or hall background the plain sky is used). Your project keeps its own weather.
    Then Start queue, or Start later for the night"""

    bl_idname = "fresing.queue_weathers"
    fr_form = "window"
    bl_label = "Queue a picture in each weather…"
    bl_options = {"REGISTER", "UNDO"}

    w_CLEAR_DAY: _tick("CLEAR_DAY", True)
    w_SUNRISE: _tick("SUNRISE", True)
    w_SUNSET: _tick("SUNSET")
    w_GREY_NORTH_SEA: _tick("GREY_NORTH_SEA", True)
    w_SEA_MIST: _tick("SEA_MIST")
    w_STORM: _tick("STORM")
    w_THUNDERSTORM: _tick("THUNDERSTORM")
    w_HAIL: _tick("HAIL")
    w_SNOW_QUAY: _tick("SNOW_QUAY")
    w_HOT_CALM: _tick("HOT_CALM")
    w_NIGHT_SHIFT: _tick("NIGHT_SHIFT", True)

    @classmethod
    def poll(cls, context):
        if not _has_model(context):
            cls.poll_message_set("Import a model first")
            return False
        if context.scene.camera is None:
            cls.poll_message_set("Add a camera first (5 Scene & Render > Cameras)")
            return False
        return True

    def ticked(self) -> list:
        return [k for k in wcore.PRESET_ORDER if getattr(self, f"w_{k}")]

    def invoke(self, context, event):
        from . import form_window
        return form_window.open(self, context, width=380, height=440, title="A picture in each weather",
                                confirm="Queue", icon="OUTLINER_DATA_LIGHTPROBE")

    def draw(self, context):
        layout = self.layout
        wrap(layout, context, "Tick the weathers: one picture each goes into the queue, from the active camera "
                              f"({context.scene.camera.name if context.scene.camera else 'none'}).")
        flow = layout.grid_flow(columns=2, even_columns=True, align=True)
        for k in wcore.PRESET_ORDER:
            flow.prop(self, f"w_{k}")
        n = len(self.ticked())
        wrap(layout, context, f"{plural(n, 'picture')} into the queue. Your project keeps its own weather.",
             icon="INFO")

    def execute(self, context):
        names = self.ticked()
        if not names:
            self.report({"WARNING"}, "Tick at least one weather")
            return {"CANCELLED"}
        try:
            jobs = sales.queue_weathers(context.scene, names)
        except RuntimeError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        from . import queue
        queue.redraw()
        msg = (f"{plural(len(jobs), 'picture')} in {plural(len(jobs), 'weather')} added to 7 Render queue. "
               "Start queue (or Start later) renders them")
        context.scene.fresing.rendered_once = True
        context.scene.fresing.last_message = msg
        self.report({"INFO"}, msg)
        return {"FINISHED"}


# ---------------------------------------------------------------------------------------------------------------
# S7: job cards
# ---------------------------------------------------------------------------------------------------------------

JOBS = {
    # id: (button text, icon, window title, tooltip)
    "PICTURE": ("A picture in morning light", "IMAGE_DATA", "A picture in morning light",
                "Two questions – which light, and now or tonight – then the app sets the weather, fits a camera to "
                "the whole model and renders the picture in the background"),
    "CLIP": ("A short turntable video", "FILE_REFRESH", "A short turntable video",
             "One question – which light – then the model turns once round in 5 seconds, small enough to send by "
             "e-mail, rendered in the background"),
    "MOVE": ("Make a part move", "CON_ROTLIKE", "Make a part move",
             "Click the part that should move in the view first. One question – does it turn or slide – then click "
             "a hole, shaft or face on the model to say about what"),
}
JOB_ORDER = ("PICTURE", "CLIP", "MOVE")
_KEEP = [("KEEP", "As it is now", "The light and weather the project has now", 0)]


class FRESING_OT_job_card(bpy.types.Operator):
    """A job in one or two questions"""

    bl_idname = "fresing.job_card"
    fr_form = "window"
    bl_label = "Job"
    bl_options = {"REGISTER", "UNDO"}

    job: EnumProperty(items=[(k, JOBS[k][0], JOBS[k][3]) for k in JOB_ORDER], default="PICTURE",
                      options={"SKIP_SAVE", "HIDDEN"})
    light: EnumProperty(name="Light", items=core.brochure_items(), default="MORNING_MIST", options={"SKIP_SAVE"},
                        description="The weather and light of the picture")
    clip_light: EnumProperty(name="Light", items=_KEEP + core.brochure_items(), default="KEEP",
                             options={"SKIP_SAVE"}, description="The weather and light of the video")
    when: EnumProperty(name="When", items=[("NOW", "Now", "It renders in the background at once; keep working", 0),
                                           ("LATER", "With the queue", "It waits in 7 Render queue: Start queue, "
                                                                       "or Start later for the night", 1)],
                       default="NOW", options={"SKIP_SAVE"})
    how: EnumProperty(name="It", items=[("ROTATE", "Turns", "It turns about a hole, a shaft or a round face", 0),
                                        ("SLIDE", "Slides", "It slides along a face or an edge", 1)],
                      default="ROTATE", options={"SKIP_SAVE"})
    axis: StringProperty(default="PICK", options={"SKIP_SAVE", "HIDDEN"})      # tests: "X" / "Y" / "Z"

    @classmethod
    def description(cls, context, properties):
        return JOBS.get(properties.job, ("", "", "", cls.__doc__))[3]

    @classmethod
    def poll(cls, context):
        if not _has_model(context):
            cls.poll_message_set("Import a model first")
            return False
        return True

    def invoke(self, context, event):
        from . import form_window
        return form_window.open(self, context, width=380, height=260 if self.job == "MOVE" else 230,
                                title=JOBS[self.job][2], confirm="Make", icon=JOBS[self.job][1])

    def draw(self, context):
        layout = self.layout
        if self.job == "PICTURE":
            layout.label(text="1  Which light?")
            layout.prop(self, "light", text="")
            layout.label(text="2  Now, or with the queue?")
            layout.row().prop(self, "when", expand=True)
        elif self.job == "CLIP":
            layout.label(text="Which light?")
            layout.prop(self, "clip_light", text="")
            wrap(layout, context, "5 seconds, the whole model turning once round, about 4 MB.", icon="INFO")
        else:
            from .ops_motion import selected_movers
            movers = selected_movers(context)
            if movers:
                wrap(layout, context, f"The part: {movers[0].name}" +
                     (f" and {plural(len(movers) - 1, 'more')}" if len(movers) > 1 else ""), icon="OBJECT_DATA")
            else:
                wrap(layout, context, "First click the part that should move in the view.", icon="ERROR")
            layout.label(text="Does it turn or slide?")
            layout.row().prop(self, "how", expand=True)
            wrap(layout, context, "Then click a hole, a shaft or a face on the model: it moves about that.",
                 icon="INFO")

    def execute(self, context):
        return getattr(self, "_" + self.job.lower())(context)

    def _picture(self, context):
        try:
            sales.apply_brochure(context.scene, self.light)
        except RuntimeError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        start = self.when == "NOW" and not bpy.app.background
        res = bpy.ops.fresing.queue_add("EXEC_DEFAULT", kind="STILL", start=start,
                                        when="LATER" if self.when == "LATER" else "ASK")
        return {"FINISHED"} if "FINISHED" in res else {"CANCELLED"}

    def _clip(self, context):
        if self.clip_light != "KEEP":
            try:
                sales.apply_brochure(context.scene, self.clip_light, camera=False)
            except RuntimeError as exc:
                self.report({"WARNING"}, str(exc))
                return {"CANCELLED"}
        res = bpy.ops.fresing.email_clip("EXEC_DEFAULT", mode="TURN")
        return {"FINISHED"} if "FINISHED" in res else {"CANCELLED"}

    def _move(self, context):
        from .ops_motion import selected_movers
        if not selected_movers(context):
            self.report({"WARNING"}, "First click the part that should move in the view, then Make")
            return {"CANCELLED"}
        if self.axis != "PICK":
            return bpy.ops.fresing.joint_add("EXEC_DEFAULT", kind=self.how, axis=self.axis)
        bpy.ops.fresing.joint_add("INVOKE_DEFAULT", kind=self.how, axis="PICK")   # the click picker takes over
        context.scene.fresing.last_message = ("Now click a hole, a shaft or a face on the model. Then drag its slider "
                                              "in 4 Motion to see it move")
        return {"FINISHED"}


CLASSES = (FRESING_OT_brochure, FRESING_OT_scheme_from_ral, FRESING_OT_queue_weathers, FRESING_OT_job_card)
