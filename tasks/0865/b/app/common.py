"""Shared set-up of this folder's scripts (0865b): a fresh scene with a public test model, bpy as a module."""
import os, sys, tempfile, time, json, math
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path[:0] = [R, R + "/tests"]
import numpy as np, bpy, addon_utils
from mathutils import Matrix, Vector
import fresing_render
D = R + "/tests/data/"
bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable("cycles", default_set=True); fresing_render.register()
from fresing_render.blender import build, copy, joints, logic, reimport, remove, states, animation, workspaces, vessel_motion as VM, surroundings as SU, place
def up(): bpy.context.view_layer.update()
def fresh(name="test_car.step"):
    bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable("cycles", default_set=True)
    bpy.ops.fresing.import_step(filepath=D + name, quality="draft"); sc = bpy.context.scene
    workspaces.switch(sc, "All functions"); return sc
def part(sc, name, root=None):
    return next(o for o in build.iter_parts(sc) if o.get(build.PROP_NAME) == name and (root is None or build.model_root_of(o) == root))
