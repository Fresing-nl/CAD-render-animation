"""The left panel's line "Started without the Fresing Render layout" (task 0563; the rule and the button:
``app_layout.py``)."""

from __future__ import annotations

import bpy

from . import app_layout
from .app_layout import BUTTON, LINE, TITLE, FRESING_OT_open_app_layout


DRAWN = {"line": 0}                  # how often the line was drawn (the real-app test, the PC check)


class FRESING_PT_app_layout(bpy.types.Panel):
    bl_space_type = "VIEW_3D"
    bl_region_type = "TOOLS"              # the left panel (ui_left.py), above the update notice
    _fr_left = True
    bl_label = ""                         # the header says it (draw_header)
    bl_order = 0

    @classmethod
    def poll(cls, context):
        try:
            return app_layout.started_without()
        except Exception:  # noqa: BLE001
            return False

    def draw_header(self, context):
        DRAWN["line"] += 1
        self.layout.label(text=TITLE, icon="ERROR")

    def draw(self, context):
        from .ui import primary, wrap
        layout = self.layout
        wrap(layout, context, LINE + " – after Blender's own Restart button, or started from its program directly.")
        primary(layout, FRESING_OT_open_app_layout.bl_idname, BUTTON, "FILE_REFRESH")


CLASSES = (FRESING_PT_app_layout,)
