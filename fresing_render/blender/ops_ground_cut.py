"""Buttons of the look into the ground (task 0869b): which part digs, what the opening goes along with, what the depth line
goes down to, the list of layers, the ready-made grounds and styles, and the user's own styles. The work is in ``ground_cut.py``
and ``ground_cut_styles.py``."""

from __future__ import annotations

import os

import bpy

from ..core import ground_marks as GM
from . import ground_cut as C, ground_cut_styles, locations, soil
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
    setattr(s, ROLES[role][0], ob)             # (never ``s[…] =``: once the empty field was read, Blender refuses it)
    if role == "MARK" and ob is not None and not s.mark_text:
        s["mark_text"] = "Cable" if "CABLE" in soil.shown_name(ob).upper() else ""
    if role == "MARK":
        C.move_marks(scene)
    else:
        C.changed(scene)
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
                "MARK": "Measures from the old ground down to the top of the cable you clicked. Without one: to the "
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


class FRESING_OT_ground_ready(bpy.types.Operator):
    """Puts a ready-made ground in"""
    bl_idname = "fresing.ground_ready"
    bl_label = "Ready-made ground"
    bl_options = {"REGISTER", "UNDO"}

    ground: bpy.props.EnumProperty(name="Ground", items=[(g.id, g.name, g.about) for g in C.G.GROUNDS], options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, p):
        return C.G.GROUND_BY_ID[p.ground].about + ". It takes the place of the layers you have now; you can change every layer afterwards"

    def execute(self, context):
        ground_cut_styles.use_ground(context.scene, self.ground)
        return {"FINISHED"}


class FRESING_OT_ground_style(bpy.types.Operator):
    """Draws the marks in a ready-made style"""
    bl_idname = "fresing.ground_style"
    bl_label = "Style of the marks"
    bl_options = {"REGISTER", "UNDO"}

    style: bpy.props.EnumProperty(name="Style", items=[(k, n, about) for k, (n, about, _v) in GM.STYLES.items()], options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, p):
        return GM.STYLES[p.style][1] + ". Which marks are shown stays as you chose; everything can be changed under Change the marks"

    def execute(self, context):
        ground_cut_styles.use_style(context.scene, self.style)
        return {"FINISHED"}


class FRESING_OT_ground_style_use(bpy.types.Operator):
    """Draws the marks in a style you saved: its colours, sizes and which marks are shown. Styles of your company show here too
    (Fresing Settings > Locations > Styles of marks)"""
    bl_idname = "fresing.ground_style_use"
    bl_label = "Use a saved style"
    bl_options = {"REGISTER", "UNDO"}

    path: bpy.props.StringProperty(name="Style", subtype="FILE_PATH", options={"SKIP_SAVE"}, description="The style's file (.frmarks)")

    def execute(self, context):
        try:
            notes = ground_cut_styles.load(context.scene, self.path)
        except (UnicodeDecodeError, GM.StyleError) as exc:
            self.report({"ERROR"}, str(exc) if isinstance(exc, GM.StyleError) else "This is no style of marks")
            return {"CANCELLED"}
        except OSError:
            self.report({"ERROR"}, "That style is not there any more")
            return {"CANCELLED"}
        name = os.path.splitext(os.path.basename(self.path))[0]
        self.report({"WARNING"} if notes else {"INFO"}, f"Style '{name}' used" + (": " + "; ".join(notes) if notes else ""))
        return {"FINISHED"}


class FRESING_OT_ground_style_save(bpy.types.Operator):
    """Saves how the marks look now – colours, sizes, plates and which marks are shown – as your own style. You find it under Saved
    styles in every project"""
    bl_idname = "fresing.ground_style_save"
    fr_form = "window"
    bl_label = "Save my style"
    bl_options = {"REGISTER"}

    name: bpy.props.StringProperty(name="Name", description="The style's name, for example Tender films")
    where: bpy.props.EnumProperty(name="Save in", items=locations.where_items(ground_cut_styles.KIND),
                                  description="The folder the style goes into: your own first, then the company's or department's "
                                              "folders you may write to (Fresing Settings > Locations)")

    def invoke(self, context, event):
        names = {n for _k, n, _p, _l in ground_cut_styles.saved()}
        name, i = "My style", 2
        while name in names:
            name, i = f"My style {i}", i + 1
        self.name = name
        from . import form_window
        return form_window.open(self, context, width=420, height=200, title="Save my style of marks", confirm="Save", icon="FILE_TICK")

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "name")
        if len(locations.save_choices(ground_cut_styles.KIND)) > 1:
            layout.prop(self, "where")
        else:
            folder = locations.save_folder(ground_cut_styles.KIND, make=False)
            layout.label(text=f"Saved in {folder}" if folder else locations.no_folder_text(ground_cut_styles.KIND))

    def execute(self, context):
        try:
            path = ground_cut_styles.save(context.scene, self.name, where=locations.where_value(self.where))
        except (OSError, ValueError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, f"Style '{os.path.splitext(os.path.basename(path))[0]}' saved in {os.path.dirname(path)}")
        return {"FINISHED"}


CLASSES = (FRESING_OT_ground_cut_pick, FRESING_OT_ground_cut_clear, FRESING_OT_ground_cut_layer, FRESING_OT_ground_ready,
           FRESING_OT_ground_style, FRESING_OT_ground_style_use, FRESING_OT_ground_style_save)
