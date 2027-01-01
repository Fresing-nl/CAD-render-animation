"""Buttons of the vehicle presets, the steering modes and Ready for the road (task 0847b). The work: vehicle_presets.py; the rows
in the side panel: ui_vehicle_rig.py, ui_lifting.py."""

from __future__ import annotations

import os

import bpy
from bpy.props import EnumProperty, FloatProperty, StringProperty

from ..core.words import plural
from . import locations, vehicle_presets as VP, vehicle_rig as VR
from .ops_vehicle_rig import _OnRig, _Op, _redraw, clicked

ROWS = 12                       # questions in the window; a preset with more of them does not fit
NOT_THERE = "NONE"
_ASKED: dict = {"look": None}   # the preset held against the model while its window is open
_ITEMS: dict = {}               # row -> its choices (Blender needs them kept alive)


def _choices(k: int):
    def items(self, context):
        lk = _ASKED["look"]
        asks = lk.match.asks if lk is not None else []
        rows = []
        if k < len(asks):
            rows = [(i, lk.names.get(i, i), "This part of your model", n) for n, i in enumerate(asks[k].ids)]
        _ITEMS[k] = rows + [(NOT_THERE, "Not in this model", "The vehicle is set up without it", len(rows))]
        return _ITEMS[k]
    return items


class FRESING_OT_vehicle_preset_use(_Op, bpy.types.Operator):
    """Sets this vehicle up as the preset says: wheels, steering, suspension, springs and speeds. Click a part of the vehicle
    first when there is more than one. The app finds the parts by their names and sizes, and asks where it is not sure"""

    bl_idname = "fresing.vehicle_preset_use"
    fr_form = "window"
    bl_label = "Use on this model"

    path: StringProperty(name="Preset", subtype="FILE_PATH", options={"SKIP_SAVE"}, description="The preset file (.frvehicle) to use")

    @staticmethod
    def _look(context, path: str, names: str = ""):
        preset = VP.load(path)
        lk = VP.look(VP.target(context.scene, clicked(context, names)), preset)
        if len(lk.match.asks) > ROWS:
            raise RuntimeError(f"'{preset.name}' does not fit this model: {len(lk.match.asks)} of its {len(preset.parts)} parts are not sure. "
                               "Use Set up a vehicle…: it finds the wheels by itself")
        return lk

    def invoke(self, context, event):
        try:
            lk = self._look(context, self.path, self.names)
        except RuntimeError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        _ASKED["look"] = lk
        if lk.match.sure:
            return self.execute(context)
        for k, a in enumerate(lk.match.asks):
            setattr(self, f"q{k}", a.ids[0])
        from . import form_window
        return form_window.open(self, context, width=460, height=150 + 52 * len(lk.match.asks), title=f"Use '{lk.preset.name}'",
                                confirm="Use it", icon="AUTO")

    def draw(self, context):
        from .ui import hint, wrap
        lk = _ASKED["look"]
        layout = self.layout
        if lk is None:
            wrap(layout, context, "Pick the preset again", icon="INFO")
            return
        wrap(layout, context, f"{plural(len(lk.match.ids), 'part')} found in your model. Which ones are these?", icon="QUESTION")
        for k, a in enumerate(lk.match.asks):
            col = layout.column(align=True)
            col.label(text=a.words, translate=False)
            row = col.row(align=True)
            row.prop(self, f"q{k}", text="")
            got = getattr(self, f"q{k}")
            op = row.operator("fresing.vehicle_part_show", text="", icon="RESTRICT_SELECT_OFF")
            op.part = "" if got == NOT_THERE else got
        if lk.match.gone:
            hint(layout, context, f"{plural(len(lk.match.gone), 'part')} of the preset {'is' if len(lk.match.gone) == 1 else 'are'} not in this "
                                  "model: the vehicle is set up without")

    def work(self, context, scene, _rig):
        lk = _ASKED["look"]
        if lk is None or bpy.app.background or not self._still(lk):
            lk = self._look(context, self.path, self.names)
            if bpy.app.background:
                _ASKED["look"] = lk
        answers = {}
        for k, a in enumerate(lk.match.asks):
            got = getattr(self, f"q{k}") if self.properties.is_property_set(f"q{k}") else a.ids[0]
            answers[a.part] = "" if got == NOT_THERE else got
        twice = [v for v in answers.values() if v]
        if len(set(twice)) < len(twice):
            raise RuntimeError("One part is picked for two places: pick another for one of them")
        rig, notes = VP.use(scene, lk, answers)
        _ASKED["look"] = None
        return f"{rig.name} is set up as '{lk.preset.name}'" + (": " + "; ".join(notes) if notes else ": try it")

    @staticmethod
    def _still(lk) -> bool:
        """The model the question was about is still there."""
        try:
            return lk.top.name in bpy.context.scene.objects and len(VR.parts_below(lk.top)) == len(lk.parts)
        except ReferenceError:
            return False


for _k in range(ROWS):
    FRESING_OT_vehicle_preset_use.__annotations__[f"q{_k}"] = EnumProperty(
        name="Part", items=_choices(_k), options={"SKIP_SAVE"}, description="Which part of your model this is")


class FRESING_OT_vehicle_part_show(bpy.types.Operator):
    """Selects this part in the main window, so you see which one it is"""

    bl_idname = "fresing.vehicle_part_show"
    bl_label = "Show in the view"
    bl_options = {"REGISTER"}

    part: StringProperty(default="", options={"SKIP_SAVE"}, description="The part's id")

    def execute(self, context):
        from .ops_flex import _select
        lk = _ASKED["look"]
        obs = [o for o in VR.parts_below(lk.top) if VR._uid(o) == self.part] if lk is not None and self.part else []
        if not _select(context, obs):
            self.report({"WARNING"}, "There is no part to show")
            return {"CANCELLED"}
        _redraw()
        return {"FINISHED"}


class FRESING_OT_vehicle_preset_save(bpy.types.Operator):
    """Saves this vehicle's set-up as a preset for other projects: its wheels, steering, suspension, springs and speeds – not the
    model. Saved in your Vehicles folder (Fresing Settings > Locations), or a company or department folder you may write to"""

    bl_idname = "fresing.vehicle_preset_save"
    fr_form = "window"
    bl_label = "Save as my vehicle preset"
    bl_options = {"REGISTER"}

    name: StringProperty(name="Name", description="The preset's name, e.g. 'Our service truck'")
    where: EnumProperty(name="Save in", items=locations.where_items(VP.KIND),
                        description="The folder the preset goes into: your own folders first, then the company's or department's "
                                    "folders you may write to (Fresing Settings > Locations)")

    @classmethod
    def poll(cls, context):
        rig = VR.active(context.scene) if context.scene is not None and hasattr(context.scene, "fresing") else None
        if rig is None or not VR.is_made(rig) or VR.is_stale(rig):
            cls.poll_message_set("Set the vehicle up first")
            return False
        return True

    def invoke(self, context, event):
        names = {n for n, _p, _w in VP.presets()}
        base = name = VR.active(context.scene).name
        i = 2
        while name in names:
            name, i = f"{base} {i}", i + 1
        self.name = name
        from . import form_window
        return form_window.open(self, context, width=420, height=200, title="Save as my vehicle preset", confirm="Save", icon="FILE_TICK")

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "name")
        if len(locations.save_choices(VP.KIND)) > 1:
            layout.prop(self, "where")
        else:
            folder = locations.save_folder(VP.KIND, make=False)
            layout.label(text=f"Saved in {folder}" if folder else locations.no_folder_text(VP.KIND))

    def execute(self, context):
        try:
            path = VP.save(VR.active(context.scene), self.name, where=locations.where_value(self.where))
        except RuntimeError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, f"Vehicle preset saved: {os.path.basename(path)[:-len(VP.P.EXT)]}")
        _redraw()
        return {"FINISHED"}


class FRESING_OT_vehicle_steering(_OnRig, bpy.types.Operator):
    """How this vehicle steers. Its joints are made again; a built animation is taken off"""

    bl_idname = "fresing.vehicle_steering"
    bl_label = "Steering"

    mode: EnumProperty(name="Steering", items=[(k, v, "") for k, v in VP.MODES.items()], options={"SKIP_SAVE"},
                       description="On the road or on site")

    @classmethod
    def description(cls, context, properties):
        return ("Only the front axles steer, up to 85 km/h. The joints are made again; a built animation is taken off"
                if properties.mode == VP.ROAD else
                "Every axle steers, for the tightest bend, and the crane can crab: all wheels the same way, slantwise. The joints are "
                "made again; a built animation is taken off")

    def work(self, context, scene, rig):
        VP.set_mode(scene, rig, self.mode)
        return ""


class FRESING_OT_crane_road(bpy.types.Operator):
    """Puts the all-terrain crane on the road: legs in, boom down on its rest, hook tied to its bumper. Its wheels roll and steer from then
    on: drive it in 4 Motion > Vehicles on their wheels, or along a path"""

    bl_idname = "fresing.crane_road"
    bl_label = "Ready for the road"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        crane = VP.crane_now(context.scene) if context.scene is not None and hasattr(context.scene, "fresing") else None
        if crane is None:
            return False
        why = VP.why_not_ready(context.scene, crane)
        if why:
            cls.poll_message_set(why)
        return not why

    def execute(self, context):
        try:
            rig = VP.ready(context.scene, VP.crane_now(context.scene))
        except RuntimeError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, f"{rig.name} is ready for the road: {VR.look_like(rig)}")
        _redraw()
        return {"FINISHED"}


_ENDS: list = []                # the choices of "Stands at the end" (Blender needs them kept alive)


def _ends(self, context):
    from . import crane_arrival as CA
    crane = VP.crane_now(context.scene) if context is not None and context.scene is not None else None
    rows = CA.ends(context.scene, crane) if crane is not None and crane.root is not None else []
    _ENDS[:] = [(i, w, "How the crane stands when the animation ends", n) for n, (i, w) in enumerate(rows)] or [("", "–", "", 0)]
    return _ENDS


def _sides(self, context):
    from . import crane_arrival as CA
    crane = VP.crane_now(context.scene) if context is not None and context.scene is not None else None
    own = crane is not None and crane.root is not None and CA.own_path(context.scene, crane) is not None
    return SIDES if own else SIDES[:4]


SIDES = [("AUTO", "The side that is free", "The app looks at what stands round the crane: from the left, else from the right, else from behind", 0),
         ("LEFT", "The left", "It comes across from its left and turns into its place", 1),
         ("RIGHT", "The right", "It comes across from its right and turns into its place", 2),
         ("BEHIND", "Behind", "It comes straight on", 3),
         ("OWN", "Along the path it has", "The path you drew, drove or changed for this crane stays as it is", 4)]


class FRESING_OT_crane_arrive(bpy.types.Operator):
    """Makes an animation in which the crane drives to where it stands now, puts its legs out and its boom up. It is made of
    ordinary steps: change them in 6 Animation, and its path by dragging the dots. Pressed again it makes its own steps anew"""

    bl_idname = "fresing.crane_arrive"
    fr_form = "window"
    bl_label = "Drives in and sets up…"
    bl_options = {"REGISTER", "UNDO"}

    side: EnumProperty(name="Comes from", items=_sides, description="Which way the crane comes to where it stands now")
    far: FloatProperty(name="Straight before the bend", default=25.0, min=5.0, max=500.0, soft_max=100.0, unit="LENGTH", precision=0, step=100,
                       description="How far it drives straight on before it turns to its place")
    speed: FloatProperty(name="Speed (km/h)", default=10.0, min=1.0, max=60.0, soft_max=25.0, precision=0, step=100,
                         description="How fast it drives in. Dots on its path can make it slower or faster later")
    how: EnumProperty(name="Stands at the end", items=_ends, description="How the crane stands when the animation ends")

    @classmethod
    def poll(cls, context):
        from . import crane_arrival as CA
        crane = VP.crane_now(context.scene) if context.scene is not None and hasattr(context.scene, "fresing") else None
        if crane is None:
            return False
        why = CA.why_not(context.scene, crane)
        if why:
            cls.poll_message_set(why)
        return not why

    def invoke(self, context, event):
        from . import crane_arrival as CA
        crane = VP.crane_now(context.scene)
        self.side = "OWN" if CA.own_path(context.scene, crane) is not None else "AUTO"
        from . import form_window
        return form_window.open(self, context, width=440, height=230, title=f"{crane.name} drives in and sets up", confirm="Make the animation",
                                icon="AUTO")

    def draw(self, context):
        from .ui import hint
        col = self.layout.column()
        col.use_property_split = True
        col.use_property_decorate = False
        col.prop(self, "side")
        if self.side != "OWN":
            if self.side != "BEHIND":
                col.prop(self, "far")
            else:
                col.prop(self, "far", text="Drives in over")
            col.prop(self, "speed")
        col.prop(self, "how")
        hint(self.layout, context, "It ends where the crane stands now. A built animation is taken off.")

    def execute(self, context):
        from . import crane_arrival as CA
        try:
            got = CA.make(context.scene, VP.crane_now(context.scene), self.side, self.far, self.speed / 3.6, self.how)
        except RuntimeError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        self.report({"WARNING" if got["notes"] else "INFO"}, CA.words(context.scene, got))
        _redraw()
        return {"FINISHED"}


CLASSES = (FRESING_OT_vehicle_preset_use, FRESING_OT_vehicle_part_show, FRESING_OT_vehicle_preset_save, FRESING_OT_vehicle_steering,
           FRESING_OT_crane_road, FRESING_OT_crane_arrive)
