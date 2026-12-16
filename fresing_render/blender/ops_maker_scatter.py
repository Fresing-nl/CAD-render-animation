"""Plant layers' buttons (task 0628b): Add plant layer and Remove plant layer – the calls the Outdoor tab's plants
step (task 0628c) draws. The work is ``maker_scatter.add_layer`` / ``remove_layer``; each button is one undo step."""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty, StringProperty

from ..core import scatter as S
from . import maker_scatter


KIND_ITEMS = [(k.id, k.words, f"A layer of {k.words.lower()}") for k in S.KINDS.values()]


class FRESING_OT_plants_add(bpy.types.Operator):
    """Adds a layer of plants or rocks to the ground. Paint where they grow: nothing stands until you paint"""
    bl_idname = "fresing.plants_add"
    bl_label = "Add plant layer"
    bl_options = {"REGISTER", "UNDO"}

    kind: EnumProperty(name="Kind", items=KIND_ITEMS,
                       description="What grows on the layer: trees, bushes, rocks or grass. Each has its own spacing "
                                   "and the ground kinds it grows on")

    @classmethod
    def poll(cls, context):
        from . import maker_terrain
        return context.scene is not None and maker_terrain.current(context.scene) is not None

    def execute(self, context):
        try:
            ly = maker_scatter.add_layer(context.scene, self.kind)
        except S.ScatterError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, f"Added the layer {ly.name}: paint where it grows")
        return {"FINISHED"}


class FRESING_OT_plants_remove(bpy.types.Operator):
    """Removes a plant layer: its plants, its painted places and its object go. Undo brings it back"""
    bl_idname = "fresing.plants_remove"
    bl_label = "Remove plant layer"
    bl_options = {"REGISTER", "UNDO"}

    layer: StringProperty(name="Layer", description="The layer's id (as the plants list shows it)")

    def execute(self, context):
        if not maker_scatter.remove_layer(context.scene, self.layer):
            self.report({"WARNING"}, "There is no such plant layer")
            return {"CANCELLED"}
        return {"FINISHED"}


CLASSES = (FRESING_OT_plants_add, FRESING_OT_plants_remove)
