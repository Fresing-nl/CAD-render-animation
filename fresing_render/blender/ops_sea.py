"""The sea's buttons (task 0402): back to the type's values, save the sea as a preset, use a preset."""

from __future__ import annotations

import os

import bpy
from bpy.props import EnumProperty, StringProperty

from . import locations, sea_settings


def _redraw(context) -> None:
    screen = getattr(context, "screen", None)
    for area in (screen.areas if screen else []):
        if area.type == "VIEW_3D":
            area.tag_redraw()


class FRESING_OT_sea_reset(bpy.types.Operator):
    """Puts the ocean type's own numbers back: every change you made to the waves, the swell, the current, the
    depth and the clarity is undone (Ctrl+Z brings them back)"""

    bl_idname = "fresing.sea_reset"
    bl_label = "Back to the type"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and context.scene.fresing.sea.type != "CUSTOM"

    def execute(self, context):
        sea_settings.reset(context.scene, context)
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_sea_preset_load(bpy.types.Operator):
    """Uses a sea you saved (a Sea preset): its ocean type and every number of it. Presets of your company or
    department show here too (Fresing Settings > Locations > Sea presets)"""

    bl_idname = "fresing.sea_preset_load"
    bl_label = "Use sea preset"
    bl_options = {"REGISTER", "UNDO"}

    path: StringProperty(name="Preset", subtype="FILE_PATH", options={"SKIP_SAVE"},
                         description="The sea preset file (.frsea) to use")

    def execute(self, context):
        if not self.path or not os.path.isfile(self.path):
            self.report({"ERROR"}, "That sea preset is not there any more")
            return {"CANCELLED"}
        from ..core import sea_types
        try:
            notes = sea_settings.load_preset(context.scene, self.path, context)
        except (OSError, sea_types.PresetError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        name = os.path.splitext(os.path.basename(self.path))[0]
        self.report({"WARNING"} if notes else {"INFO"},
                    f"Sea preset '{name}' used" + (": " + "; ".join(notes) if notes else ""))
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_sea_preset_save(bpy.types.Operator):
    """Saves this sea – its ocean type and every number – as a preset you can use in any project. Saved in your Sea
    presets folder (Fresing Settings > Locations), or a company or department folder you may write to"""

    bl_idname = "fresing.sea_preset_save"
    bl_label = "Save as my sea preset"
    bl_options = {"REGISTER"}

    name: StringProperty(name="Name", description="The preset's name, e.g. 'Our site in winter'")
    where: EnumProperty(name="Save in", items=locations.where_items(sea_settings.KIND),
                        description="The folder the preset goes into: your own folders first, then the company's or "
                                    "department's folders you may write to (Fresing Settings > Locations)")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and context.scene.fresing.sea.type != "CUSTOM"

    def invoke(self, context, event):
        names = {n for _k, n, _p, _l in sea_settings.presets()}
        base = sea_settings.title(context.scene).replace(" (changed)", "")
        name, i = f"My {base.lower()}" if base else "My sea", 2
        first = name
        while name in names:
            name = f"{first} {i}"
            i += 1
        self.name = name
        from . import form_window
        return form_window.open(self, context, width=420, height=200, title="Save as my sea preset", confirm="Save",
                                icon="FILE_TICK")

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "name")
        if len(locations.save_choices(sea_settings.KIND)) > 1:
            layout.prop(self, "where")
        else:
            folder = locations.save_folder(sea_settings.KIND, make=False)
            layout.label(text=f"Saved in {folder}" if folder else locations.no_folder_text(sea_settings.KIND))

    def execute(self, context):
        try:
            path = sea_settings.save_preset(context.scene, self.name, where=locations.where_value(self.where))
        except (OSError, ValueError) as exc:
            self.report({"ERROR"}, str(exc) or exc.__class__.__name__)
            return {"CANCELLED"}
        self.report({"INFO"}, f"Sea preset saved: {path}")
        _redraw(context)
        return {"FINISHED"}


CLASSES = (FRESING_OT_sea_reset, FRESING_OT_sea_preset_load, FRESING_OT_sea_preset_save)
