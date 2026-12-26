"""0829a: the load's mass is changed (8 Lifting plan > Load) while the Lifting gear window shows its set.

    ~/venv/bin/python tasks/0829/a/ratings/mass_changed.py"""
import os, sys
sys.argv[1:] = ["none"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import window_vs_plan as W
import bpy
bpy.ops.wm.read_homefile(use_empty=True)
W.lift(1.0, 3.0)
ld = bpy.context.scene.fresing.lifting.loads[-1]
print("before      :", W.GN.STATE["summary"], W.GN.summary_look())
ld.mass_t = 12.0
bpy.context.view_layer.update()
print("mass 12 t   :", W.GN.STATE["summary"], W.GN.summary_look(), "| words:", W.GW.put_words(ld)[:1])
print("sheet's list:", W.PL.gear_of(ld).summary)
W.GW.set_load(ld)
print("set_load    :", W.GN.STATE["summary"], W.GN.summary_look())
W.GN.solve(W.GN.graph(ld), ld)
print("worked again:", W.GN.STATE["summary"], W.GN.summary_look())
