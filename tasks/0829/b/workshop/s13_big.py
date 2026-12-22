"""25,000 other objects: what each tool costs"""
from _c import *
import time, sys
sc=app()
from fresing_render.core import workshop as W, workshop_presets as P
from fresing_render.blender import maker_workshop as MW, maker_presets as MS
me=bpy.data.meshes.new("b"); me.from_pydata([(0,0,0),(1,0,0),(0,1,0)],[],[(0,1,2)]); c=bpy.data.collections.new("many")
for i in range(int(sys.argv[1])): o=bpy.data.objects.new(f"p{i}",me); o.location=(i%200,200+i//200,0); c.objects.link(o)
sc.collection.children.link(c); bpy.context.view_layer.update(); d=tempfile.mkdtemp()
def t(n,f):
    a=time.perf_counter(); f(); bpy.context.view_layer.update(); print(f"{n}: {time.perf_counter()-a:.2f} s",flush=True)
t("nothing (an update)",lambda:None)
t("assembly hall",lambda:MS.use(sc,P.builtin("ASSEMBLY",size=(40,24,9))))
t("again",lambda:MS.use(sc,P.builtin("ASSEMBLY",size=(40,24,9))))
t("mezzanine",lambda:MW.add_mezzanine(sc)); t("its deck",lambda:MW.set_mezzanine(sc,"m1",deck=3.0))
t("walkway",lambda:MW.add_marking(sc,"walkway",[[-10,0],[5,0]])); t("saw-tooth + steel",lambda:MW.set_room(sc,"r1",roof="sawtooth",pitch=20.0,steel="rafters"))
t("save",lambda:MS.save(sc,"x",d)); t("add beside",lambda:MS.use(sc,P.builtin("CNC",size=(20,24,7)),how="add",where="beside"))
def env(): 
    _c,m=MS.environment_copy(sc,"e"); MS._remove(m)
t("environment copy",env)
