"""Scene & Render > Life."""
import bpy

from ..core.life import kinds
from .ui import _Panel, _has_model, big, gap, header_status, hint, steps


class FRESING_PT_life(_Panel, bpy.types.Panel):
    bl_label = "Life"
    bl_parent_id = "FRESING_PT_scene"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return _has_model(context)

    def draw_header(self, context):
        self.layout.label(icon="OUTLINER_OB_FORCE_FIELD")

    def draw_header_preset(self, context):
        s = context.scene.fresing
        header_status(self.layout, ("On" if s.life_kinds else "No room") if s.life_on else "Off")

    def draw(self, context):
        s, layout = context.scene.fresing, self.layout
        steps(layout, context, ["Pick an outdoor background and a camera",
                                "Untick any kinds to leave out",
                                "Click Add life. Build checks the film again"],
              key="fr_how_life", used=s.life_on)
        layout.prop(s, "life_amount", slider=True)
        layout.prop(s, "life_seed")
        gap(layout)
        col = layout.column(align=True)
        for key, kind in kinds().items():
            icon = "CHECKBOX_DEHLT" if key in s.life_omit.split() else "CHECKBOX_HLT"
            col.operator("fresing.life", text=kind.label, icon=icon, emboss=False).kind = key
        big(layout, "fresing.life", "Add life", "ADD")
        row = layout.row()
        row.enabled = s.life_on
        row.operator("fresing.life", text="Remove life", icon="X").remove = True
        hint(layout, context, "Left out of the 3D web page")


PANELS = (FRESING_PT_life,)
