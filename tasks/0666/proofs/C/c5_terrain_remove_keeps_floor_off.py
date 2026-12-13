"""C5 (0627b): Make terrain switches the background's floor off and turns a studio background into the sky
(take_the_floor). Remove takes the terrain away but leaves the floor off and the sky on: the machine then stands on
nothing (no floor, no shadow) – only Ctrl+Z gives the floor back.
Run: ~/venv/bin/python tasks/0666/proofs/C/c5_terrain_remove_keeps_floor_off.py"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../..")))
import bpy, addon_utils
import fresing_render
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import maker_terrain

sc = bpy.context.scene
s = sc.fresing
s.background = "COLOR"
items = [i.identifier for i in s.bl_rna.properties["floor"].enum_items]
s.floor = [i for i in items if i != "NONE"][0]
print("before:", s.background, s.floor)
maker_terrain.make(sc, 64.0, 64.0, 1.0)
print("Make terrain says:", maker_terrain.take_the_floor(sc) or "(nothing)")
print("with terrain:", s.background, s.floor)
maker_terrain.remove(sc)
print("after Remove:", s.background, s.floor, "| terrain:", maker_terrain.current(sc))
