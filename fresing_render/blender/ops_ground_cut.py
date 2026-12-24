"""Buttons of the look into the ground (task 0869b): which part digs, what the opening goes along with, what the depth line
goes down to, and the list of layers. The work is in ``ground_cut.py``."""

from __future__ import annotations

import bpy

from . import ground_cut as C, soil
from .ops_soil import picked

ROLES = {"DIGGER": ("digger", "digs the slot"), "PART": ("part", "takes the opening along"),
         "MARK": ("mark_part", "is what the depth line goes down to")}


def give(scene, role: str, ob) -> bool:
    """This part has the role (None: as it was before any was picked)."""
    s = C.settings(scene)
    if ob is not None and role == "MARK" and ob.type != "MESH":
        ob = next((o for o in soil._meshes(scene, ob)), None)
        if ob is None:
            return False
    s[ROLES[role][0]] = ob
    if role == "MARK" and ob is not None and not s.mark_text:
        s["mark_text"] = "Cable" if "CABLE" in soil.shown_name(ob).upper() else ""
    C.changed(scene, solve_again=role != "MARK")
    return True


class FRESING_OT_ground_cut_pick(bpy.types.Operator):
    """Takes the part you clicked in the view"""
    bl_idname = "fresing.ground_cut_pick"
    bl_label = "Use the clicked part"
    bl_options = {"UNDO", "INTERNAL"}

    role: bpy.props.EnumProperty(name="Role", items=[(k, k.title(), "") for k in ROLES], options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, p):
        return {"DIGGER": "The part you clicked in the view digs the slot: a chain, a share, a wheel. How deep it goes in the film "
                          "is how deep the slot is drawn",
                "PART": "The opening goes along with the part you clicked in the view. Without one: with the digging part's machine",
                "MARK": "The depth line goes down to the part you clicked in the view, for example a cable. Without one: to the "
                        "slot's bottom"}[p.role]

    @classmethod
    def poll(cls, context):
        if len(picked(context)) == 1:
            return True
        cls.poll_message_set("Click one part in the view first")
        return False

    def execute(self, context):
        ob = picked(context)[0]
        if not give(context.scene, self.role, ob):
            self.report({"WARNING"}, f"{soil.shown_name(ob)} has no shape that is shown")
            return {"CANCELLED"}
        self.report({"INFO"}, f"{soil.shown_name(ob)} {ROLES[self.role][1]}")
        return {"FINISHED"}


class FRESING_OT_ground_cut_clear(bpy.types.Operator):
    """Lets go of this part: the app picks by itself again"""
    bl_idname = "fresing.ground_cut_clear"
    bl_label = "Let go"
    bl_options = {"UNDO", "INTERNAL"}

    role: bpy.props.EnumProperty(name="Role", items=[(k, k.title(), "") for k in ROLES], options={"SKIP_SAVE"})

    def execute(self, context):
        give(context.scene, self.role, None)
        return {"FINISHED"}


def add_layer(scene, kind: str, thick: float):
    s = C.settings(scene)
    it = s.layers.add()
    it["kind"] = next(n for n, k in enumerate(C.G.KINDS) if k.id == kind)
    it["thick"] = float(thick)
    it["colour"] = C.G.BY_ID[kind].colour
    s["layers_index"] = len(s.layers) - 1
    return it


def usual_layers(scene) -> None:
    """The list filled with what is drawn before any layer is chosen."""
    s = C.settings(scene)
    s.layers.clear()
    for kind, thick in C.first_layers(scene):
        add_layer(scene, kind, thick)
    s["layers_index"] = 0


class FRESING_OT_ground_cut_layer(bpy.types.Operator):
    """Changes the list of layers"""
    bl_idname = "fresing.ground_cut_layer"
    bl_label = "Layer"
    bl_options = {"UNDO", "INTERNAL"}

    do: bpy.props.EnumProperty(name="Do", items=[(k, k.title(), "") for k in ("ADD", "REMOVE", "UP", "DOWN", "USUAL")],
                               options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, p):
        return {"ADD": "Adds a layer under the picked one (five at most)", "REMOVE": "Takes the picked layer out",
                "UP": "Puts the picked layer one higher", "DOWN": "Puts the picked layer one lower",
                "USUAL": "Fills the list with the usual layers of this ground, so that you can change them"}[p.do]

    def execute(self, context):
        scene = context.scene
        s = C.settings(scene)
        n, i = len(s.layers), int(s.layers_index)
        if self.do == "USUAL" or not n:
            usual_layers(scene)
        elif self.do == "ADD":
            if n >= C.G.MOST_LAYERS:
                self.report({"INFO"}, f"{C.G.MOST_LAYERS} layers is the most")
                return {"CANCELLED"}
            used = {it.kind for it in s.layers}
            kind = next((k for k in ("SAND", "CLAY", "GRAVEL", "PEAT", "GREY", "SILT", "ROCK", "TOP") if k not in used), "SAND")
            add_layer(scene, kind, 1.0)
            s.layers.move(n, min(i + 1, n))
            s["layers_index"] = min(i + 1, n)
        elif self.do == "REMOVE":
            s.layers.remove(i)
            s["layers_index"] = max(0, min(i, n - 2))
        else:
            j = i + (-1 if self.do == "UP" else 1)
            if not 0 <= j < n:
                return {"CANCELLED"}
            s.layers.move(i, j)
            s["layers_index"] = j
        C.changed(scene, solve_again=False)
        return {"FINISHED"}


CLASSES = (FRESING_OT_ground_cut_pick, FRESING_OT_ground_cut_clear, FRESING_OT_ground_cut_layer)
