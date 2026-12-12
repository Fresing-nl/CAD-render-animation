"""The Screens window's buttons (task 0579b2): the window, a click on a screen in its list, and View.

None of them changes the project: the window and the pick are window state (no undo step, nothing selected, the
scene's camera untouched – study 0580), View moves only the 3D view (a view change is never an undo step in Blender).
All three work in the Client view; the window's settings are greyed there (``ui_screens_window.locked``).
"""

from __future__ import annotations

import bpy
from bpy.props import StringProperty
from mathutils import Quaternion

from ..core import view_nav as VN
from . import item_window, screens, ui_screens_window as page_ui

PAGE = page_ui.PAGE


def _model(context) -> bool:
    scene = getattr(context, "scene", None)
    if scene is None or not hasattr(scene, "fresing"):
        return False
    from . import panel_cache
    return bool(panel_cache.model_roots(scene))


class FRESING_OT_screens_window(bpy.types.Operator):
    """Opens the Screens window beside the 3D view: every screen of the project by the part it is on. Click one to see
    what it shows at this frame and change what it plays, its glass, brightness and start; View puts the 3D view
    straight in front of it"""
    bl_idname = "fresing.screens_window"        # = screens.OP_WINDOW
    bl_label = "Screens…"
    fr_form = "window"
    fr_client_view = "opens the Screens window: there only View works, the settings are greyed (task 0579b2)"

    @classmethod
    def poll(cls, context):
        if not _model(context):
            cls.poll_message_set("Import a model first")
            return False
        return True

    def invoke(self, context, event):
        from . import form_window
        return form_window.open(self, context, **item_window.opening(PAGE))

    def execute(self, context):
        return {"FINISHED"}

    def draw(self, context):
        item_window.draw(self.layout, context, PAGE)


class FRESING_OT_screen_pick(bpy.types.Operator):
    """Shows this screen's picture and settings below the list (nothing in the project changes: no undo step)"""
    bl_idname = "fresing.screen_pick"           # = screens.OP_PICK
    bl_label = "Pick screen"
    bl_options = {"INTERNAL"}
    fr_client_view = "window state only: shows a screen's picture and settings, changes nothing (task 0579b2)"

    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        item_window.pick(PAGE, self.key)
        return {"FINISHED"}


def _view_region(context):
    """(area, space, region_3d) of the 3D view the user works in – never a function window's own view."""
    from . import ops_setup
    _win, area, region = ops_setup.main_view(context)
    if area is None or region is None:
        return None, None, None
    space = area.spaces.active
    return area, space, getattr(space, "region_3d", None)


class FRESING_OT_screen_view(bpy.types.Operator):
    """Puts the 3D view straight in front of this screen, so it fills most of the view (a camera view is left for
    the free view; nothing in the project changes)"""
    bl_idname = "fresing.screen_view"           # = screens.OP_VIEW
    bl_label = "View"
    fr_client_view = "moves the 3D view only, as the view's own buttons do (task 0579b2)"

    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        row = next((r for r in item_window.rows(context.scene, PAGE) if r.key == self.key), None) if self.key \
            else item_window.picked(PAGE, context.scene)
        part, it = page_ui.item_of(row) if row is not None else screens.find(self.key)
        if it is None:
            self.report({"WARNING"}, "That screen is gone")
            return {"CANCELLED"}
        if it.lost:
            self.report({"WARNING"}, f"{it.name} has no face since the model update: place it again first")
            return {"CANCELLED"}
        area, space, rv3d = _view_region(context)
        if rv3d is None:
            self.report({"WARNING"}, "There is no 3D view to turn")
            return {"CANCELLED"}
        if getattr(space, "lock_object", None) is not None or getattr(space, "lock_cursor", False):
            self.report({"WARNING"}, "The 3D view is locked to an object or the 3D cursor: unlock it in the view's "
                                     "View settings first")
            return {"CANCELLED"}
        if rv3d.view_perspective != "PERSP":
            rv3d.view_perspective = "PERSP"         # a camera view or a flat (orthographic) one: the free view
        rv3d.update()
        wm = rv3d.window_matrix
        tan_x, tan_y = 1.0 / max(1e-9, wm[0][0]), 1.0 / max(1e-9, wm[1][1])
        loc, rot, dist = page_ui.view_of(it, part, tan_x, tan_y)
        rv3d.view_location = loc
        rv3d.view_rotation = Quaternion(rot)
        rv3d.view_distance = dist
        space.clip_start = VN.clip_near(space.clip_start, dist)
        area.tag_redraw()
        return {"FINISHED"}


CLASSES = (FRESING_OT_screens_window, FRESING_OT_screen_pick, FRESING_OT_screen_view)
