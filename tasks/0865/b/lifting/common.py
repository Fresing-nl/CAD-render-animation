"""Shared set-up of this folder's scripts (0865b): the lifting tests' own helpers, bpy as a module."""
import os, sys; R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),*[".."]*4)); sys.path[:0]=[R,R+"/tests"]
import bpy, addon_utils, numpy as np, time, math, json
addon_utils.enable("cycles", default_set=True)
import fresing_render; fresing_render.register()
import test_lifting_rigging as T, test_lifting_zones_app as ZA
BL,RG,LP,LZ=ZA._mods()
from fresing_render.blender import lifting_plan as PL, lifting_hook_choice as HC, joints
def up(): bpy.context.view_layer.update()
def crane(sc,cls,at=(0,0,0),yaw=0.0):
    c=BL.place(bpy.context, os.path.join(T.DATA,"lifting",cls),at,yaw); BL.apply_pose(sc,c,"Set up"); up(); return c
def rows(sc): return {r["id"]:(r["status"], None if r.get("use") is None else round(r["use"],3), r["value"]) for r in LP.result(sc)["rows"]}
def box(sc,mass,at,size=(1.6,1.2,1.0),leg=2.0,name="Box",eyes=True):
    ld=BL.new_box(sc,size,mass,location=at,name=name); ld.leg_length=leg
    if eyes:
        for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1)): RG.add_point(sc,ld,ld.box,(at[0]+sx*(size[0]/2-.15),at[1]+sy*(size[1]/2-.15),at[2]+size[2]))
    up(); return ld
def lift(sc,c,ld,up_m=0.0):
    p=BL.above_load(sc,ld,rigging=True,crane=c); p[2]+=up_m
    a=BL.hook_to(sc,c,p,ld); assert a.ok,a.reason
    RG.hang(sc,c,ld); up()
