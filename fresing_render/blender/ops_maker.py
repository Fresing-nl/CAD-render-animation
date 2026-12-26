"""The Surroundings maker window's own buttons (task 0619): open it from the Fresing menu, look at the plan from above.

The plan's buttons (Load plan…, Set the scale, Move, Turn, Remove …) are in ``ops_maker_plan.py``; the window itself
in ``maker_window.py``, its page in ``ui_maker.py``.
"""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty

from . import maker_window


class FRESING_OT_maker(bpy.types.Operator):
    """Opens the Surroundings maker: a window with the tabs Outdoor and Workshop. On the Workshop tab you load the
    floor plan of your real workshop (a picture, a PDF page or a DXF), set its scale with two clicks and see it lying
    on the floor, ready to draw the walls over it. The window stays open while you work"""

    bl_idname = "fresing.maker"
    bl_label = "Surroundings maker"
    bl_options = set()

    tab: EnumProperty(name="Tab", items=[("KEEP", "As it was", "The tab the window showed last"),
                                         ("OUTDOOR", "Outdoor", "The Outdoor tab"),
                                         ("WORKSHOP", "Workshop", "The Workshop tab")],
                      default="KEEP", options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        if self.tab != "KEEP":
            mk = context.scene.fresing.maker
            if mk.tab != self.tab:
                mk.tab = self.tab
        why = maker_window.open_window(context)
        if why:
            self.report({"INFO"}, why)
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_maker_frame(bpy.types.Operator):
    """Looks straight down on the plan (or on the model when there is no plan yet), the whole of it in the view"""

    bl_idname = "fresing.maker_frame"
    bl_label = "Look at the plan"
    bl_options = set()

    def execute(self, context):
        if maker_window.window() is None:
            return {"CANCELLED"}
        maker_window.frame()
        return {"FINISHED"}


CLASSES = (FRESING_OT_maker, FRESING_OT_maker_frame)
