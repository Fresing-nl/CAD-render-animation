"""Blender 5.2.3 background undo and redo of the same Life operator used in the tour."""
from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import fresing_render
from fresing_render.blender.tour_sets.farm import meadow


def frame():
    bpy.context.scene.frame_set(21)
    return sorted((i.object.name, tuple(i.matrix_world.translation)) for i in
                  bpy.context.evaluated_depsgraph_get().object_instances
                  if i.is_instance and i.object.name.startswith("Life "))


bpy.ops.wm.read_factory_settings(use_empty=True)
fresing_render.register()
meadow(bpy.context.scene)
bpy.ops.ed.undo_push(message="Fenced meadow")
assert bpy.ops.fresing.life() == {"FINISHED"}
before = frame()
assert before
bpy.ops.ed.undo_push(message="Add life")
bpy.ops.ed.undo()
assert not frame() and not bpy.context.scene.fresing.life_on
bpy.ops.ed.redo()
assert frame() == before and bpy.context.scene.fresing.life_on
print("Undo and redo passed for", len(before), "animals")
