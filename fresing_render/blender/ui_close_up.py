"""Where the user meets the Close-up forms (task 0918): the fold *From near* in Image size & render, a thing's own choice, and the
button that shows the forms in the 3D view."""

from __future__ import annotations

import bpy

from . import close_up


def has_choice(ob) -> bool:
    """Is it a thing whose detail can be chosen: one with a Close-up form, or one with a Light version?"""
    if ob is None or ob.type != "MESH" or ob.data is None:
        return False
    from . import condition, props_scale
    from . import surroundings as sur
    return (condition.is_workshop(ob) or close_up.MARK in ob.data or sur.PROP_TAG in ob
            or ob.modifiers.get(props_scale.MODIFIER) is not None)


def _of_load(ob, scene):
    """The load whose gear ``ob`` is, or None."""
    from . import lifting, lifting_rig
    name = ob.get(lifting_rig.TAG) if ob is not None else None
    return next((x for x in lifting.plan(scene).loads if x.name == name), None) if name else None


def draw_thing(layout, context) -> None:
    """The selected thing's own level. The row is always there: the panel stays still."""
    ob = context.active_object
    if ob is not None and not ob.select_get():
        ob = None
    split = layout.row(align=True).split(factor=0.45, align=True)
    ld = _of_load(ob, context.scene)
    if ld is not None:
        split.label(text=ld.name, icon="LINKED")
        split.prop(ld, "gear_detail", text="")
    elif has_choice(ob):
        split.label(text=ob.name, icon="OBJECT_DATA")
        split.prop(ob, close_up.DETAIL, text="")
    else:
        split.label(text="Selected thing", icon="OBJECT_DATA")
        split.label(text="click one in the view")


def draw(layout, context) -> None:
    """The fold *From near* of Image size & render."""
    from . import ui
    s = context.scene.fresing
    body = ui.fold(layout, "fr_close_up", "From near", "VIEWZOOM", state="Normal" if s.close_best == "NORMAL" else "automatic")
    if body is None:
        return
    col = ui.split_props(body)
    col.prop(s, "close_best", text="Up to")
    sub = col.column(align=True)
    sub.active = s.close_best != "NORMAL"
    sub.prop(s, "close_plants", text="Plants")
    draw_thing(body, context)
    on = close_up.in_view()
    row = body.row(align=True)
    row.enabled = context.scene.camera is not None and s.close_best != "NORMAL"
    row.operator("fresing.close_up_view", text="Back to Normal in the view" if on else "Show in the view", icon="HIDE_ON" if on else "HIDE_OFF",
                 depress=on)
    ui.hint(body, context, "Shackles, a workshop's things and trees near the camera get their fine shape while a picture or film "
                           "renders. The 3D view shows them simpler, so it stays quick.")


class FRESING_OT_close_up_view(bpy.types.Operator):
    """Shows in the 3D view what the next picture shows from near: the fine shapes of the things close to the camera. Look at
    them through the camera, in Material preview or Rendered. Press again to go back; saving and Undo go back too"""
    bl_idname = "fresing.close_up_view"
    bl_label = "Show Close-up in the view"
    bl_options = {"INTERNAL"}
    fr_client_view = "previews the temporary render shapes without editing the model"

    @classmethod
    def poll(cls, context):
        return context.scene is not None and context.scene.camera is not None and not bpy.app.is_job_running("RENDER")

    def execute(self, context):
        from ..core.words import plural
        if close_up.in_view():
            close_up.drop()
            self.report({"INFO"}, "The 3D view shows the things as before")
            return {"FINISHED"}
        n = close_up.still(context.scene, in_view=True)
        self.report({"INFO"}, f"{plural(n, 'thing')} from near in the view" if n else
                    "Nothing with a fine shape is close enough to the camera")
        return {"FINISHED"}


CLASSES = (FRESING_OT_close_up_view,)
