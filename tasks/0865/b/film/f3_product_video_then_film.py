"""Film 1 is built with Camera 1. A product video is made; then he goes back to film 1 and builds it: through which camera?"""
from common import *
from fresing_render.blender.tour_sets import film_shots as F
sc=fresh("test_mill_cabinet.step"); F.set_up(sc); s=sc.fresing; a=s.animations[0]; bpy.ops.fresing.camera_add(); one=sc.camera.name
animation.bake(sc,a); print("film 1 built with",one,"; active",sc.camera.name)
for build_it in (False,True):
    s.animations_index=0; animation.clear_keys(sc); sc.camera=sc.objects[one]; animation.bake(sc,s.animations[0])
    bpy.ops.fresing.product_video("EXEC_DEFAULT"); up(); p=s.animations[s.animations_index]; print("active film:",p.name,"built:",s.anim_baked,"camera",sc.camera.name)
    if build_it: animation.bake(sc,p); print("  product video built, camera",sc.camera.name)
    s.animations_index=0; a=s.animations[0]; print("  back to film 1, the row says:",animation.camera_words(sc,a)); animation.bake(sc,a)
    print("  film 1 built: camera",sc.camera.name,"| place at frame 1 and last",[tuple(round(x,2) for x in (sc.frame_set(f),sc.camera.matrix_world.translation)[1]) for f in (1,sc.frame_end)],flush=True)
