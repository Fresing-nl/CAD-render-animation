"""A film is built with Camera 1. Which buttons, that are not 'pick a camera', change the film's camera since 0852b?"""
from common import *
from fresing_render.blender import cameras, shot_proposals as SP, lead_motions as LM
from fresing_render.blender.tour_sets import film_shots as F
sc=fresh("test_mill_cabinet.step"); F.set_up(sc); s=sc.fresing; a=s.animations[0]
bpy.ops.fresing.camera_add(); one=sc.camera; print("camera 1:",one.name)
animation.bake(sc,a)
def state(what):
    print(f"{what}: active {sc.camera.name if sc.camera else None}; the film: {animation.film_camera(sc,a)[0].name} {animation.film_camera(sc,a)[1]!r}; '{animation.camera_words(sc,a)}'",flush=True)
state("built")
def go(what,fn):
    animation.clear_keys(sc); sc.camera=one; s.animations_index=0; animation.bake(sc,s.animations[0])
    try: r=fn()
    except Exception as e: r=repr(e)[:150]
    up(); state(f"{what} -> {r}")
go("Propose three shots",lambda: bpy.ops.fresing.propose_shots())
go("Shots in the film",lambda: bpy.ops.fresing.shots_to_film("EXEC_DEFAULT"))
for i in range(len(a.blocks)-1,-1,-1):
    if a.blocks[i].kind=="CAMERA": a.blocks.remove(i)
import re
ops=[o for o in dir(bpy.ops.fresing) if re.search("turntable|product|camera|brochure|exploded|sharp|spot|shot|light|view",o)]; print(ops)
for o in ("turntable_make","make_turntable","turntable","product_video","make_product_video","sharp_spot","fit_camera","anim_fit_camera"):
    if o in ops: go(o,lambda: getattr(bpy.ops.fresing,o)("EXEC_DEFAULT")); a=s.animations[0]
