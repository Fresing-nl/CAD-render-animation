"""The gear canvas's operators (task 0545): our own Home, a click on the gear strip (the piece snaps in under the
selected node – one Ctrl+Z), the strip's hover. Ids ``frgear.*``: they belong to the canvas, which keeps the Client
view read-only itself (``gear_nodes.lock_on``) and counts nothing."""
from __future__ import annotations

import bpy

from . import gear_nodes as GN


def _area_at(context, x: int, y: int):
    win = context.window
    if win is None:
        return None
    for a in win.screen.areas:
        if a.type == "NODE_EDITOR" and a.x <= x < a.x + a.width and a.y <= y < a.y + a.height:
            if getattr(a.spaces.active, "tree_type", "") == GN.TREE:
                return a
    return None


class FRGEAR_OT_home(bpy.types.Operator):
    """Shows the whole set, centred, at 100 % when it fits (smaller when it does not)"""
    bl_idname = "frgear.home"
    bl_label = "Show the whole set"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return getattr(context.space_data, "tree_type", "") == GN.TREE

    def execute(self, context):
        GN.home(context.area)
        return {"FINISHED"}


class FRGEAR_OT_strip_click(bpy.types.Operator):
    """Hangs the clicked piece of gear under the selected node of the set (or says why it cannot go there)"""
    bl_idname = "frgear.strip_click"
    bl_label = "Add this piece"
    bl_options = {"INTERNAL", "UNDO"}

    @classmethod
    def poll(cls, context):
        return getattr(context.space_data, "tree_type", "") == GN.TREE

    def invoke(self, context, event):
        area = _area_at(context, event.mouse_x, event.mouse_y)
        hit = GN.strip_hit(area, event.mouse_x, event.mouse_y) if area is not None else None
        if hit is None or hit[1] is None:
            return {"PASS_THROUGH"}
        kind, _label, numbers = hit[2]
        r = GN.add(kind, numbers=dict(numbers) or None)
        area.tag_redraw()
        if not r.ok:
            return {"CANCELLED"}
        GN.STATE["pushes"] += 1                      # Blender pushes this operator's step: one Ctrl+Z
        return {"FINISHED"}


class FRGEAR_OT_strip_hover(bpy.types.Operator):
    """Shows the name and working load limit of the piece under the mouse"""
    bl_idname = "frgear.strip_hover"
    bl_label = "Gear strip hover"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return getattr(context.space_data, "tree_type", "") == GN.TREE

    def invoke(self, context, event):
        area = _area_at(context, event.mouse_x, event.mouse_y)
        hit = GN.strip_hit(area, event.mouse_x, event.mouse_y) if area is not None else None
        new = (hit[0].as_pointer(), hit[1]) if hit is not None and hit[1] is not None else None
        if new != GN.STATE.get("hover"):
            GN.STATE["hover"] = new
            if area is not None:
                for r in area.regions:
                    if r.type == "TOOLS":
                        r.tag_redraw()
        return {"PASS_THROUGH"}


CLASSES = (FRGEAR_OT_home, FRGEAR_OT_strip_click, FRGEAR_OT_strip_hover)
_KEYS: list = []


def add_keys():
    kc = bpy.context.window_manager.keyconfigs.addon
    if kc is None:
        return
    km = kc.keymaps.new(name="Node Generic", space_type="NODE_EDITOR")
    for idname, typ, val, kw in (("frgear.strip_click", "LEFTMOUSE", "PRESS", {}),
                                 ("frgear.strip_hover", "MOUSEMOVE", "ANY", {}),
                                 ("frgear.home", "HOME", "PRESS", {})):
        kmi = km.keymap_items.new(idname, typ, val, head=True, **kw)
        _KEYS.append((km, kmi))


def remove_keys():
    while _KEYS:
        km, kmi = _KEYS.pop()
        try:
            km.keymap_items.remove(kmi)
        except (ReferenceError, RuntimeError):
            pass
