"""Shared set-up of this folder's scripts (0865a): a fresh scene with a public test model, bpy as a module."""
import os, sys, tempfile, time, json, math
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path[:0] = [R, R + "/tests"]
import numpy as np, bpy, addon_utils
from mathutils import Matrix, Vector
import fresing_render
D = R + "/tests/data/"
bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable("cycles", default_set=True); fresing_render.register()
from fresing_render.blender import build, copy, joints, logic, reimport, remove, states, animation, vehicle_rig as VR, workspaces, vessel_motion as VM, surroundings as SU, place
from fresing_render.core import vehicle_rig as V
def up(): bpy.context.view_layer.update()
def fresh(name="test_car.step"):
    bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable("cycles", default_set=True)
    bpy.ops.fresing.import_step(filepath=D + name, quality="draft"); sc = bpy.context.scene
    workspaces.switch(sc, "All functions"); return sc
def part(sc, name, root=None):
    return next(o for o in build.iter_parts(sc) if o.get(build.PROP_NAME) == name and (root is None or build.model_root_of(o) == root))
def car(sc, name="Body", root=None):
    rig = VR.pick_body(sc, [part(sc, name, root)]); return VR.set_up(sc, rig.top, rig=rig)
def places(sc, rig):
    up(); return {VR._uid(o): np.array(o.matrix_world, float) for o in VR.parts_below(rig.top)}
def local(sc, rig):
    """every part's place seen from the vehicle's top"""
    up(); T = np.linalg.inv(np.array(rig.top.matrix_world, float)); return {k: T @ v for k, v in places(sc, rig).items()}
def off(a, b): return max(float(np.abs(a[k] - b[k]).max()) for k in a if k in b)
