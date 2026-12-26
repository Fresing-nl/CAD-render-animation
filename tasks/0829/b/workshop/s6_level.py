"""A workshop saved from an outdoor project (its hall raised on the hills), used in another project round the machine"""
from _c import *
sc=app()
import importlib; tm=importlib.import_module("tests.test_maker_site")
from fresing_render.core import workshop as W, workshop_presets as P, workshop_site as S
from fresing_render.blender import maker_workshop as MW, maker_presets as MP, maker_site as MS, maker_terrain as MT
sc,t,_=tm._site()
b=MS.buildings(sc)[0]; MS.set_level(sc,b.id,2.5)
d=tempfile.mkdtemp(); f=MP.save(sc,"Hill hall",d)
for terrain in (False,True):
    sc=tm._scene(); root=tm._machine(sc)
    if terrain:
        t=MT.make(sc,160.,160.,.5); t.hills(amp=4.,scale=45.,seed=4,keep_flat=18.,centre=(0,0)); MT.update(sc)
    bpy.context.view_layer.update()
    print("terrain" if terrain else "no terrain", "|", MP.use(sc,P.read(f)), "| notes", MP.LAST["notes"])
    b=MS.buildings(sc)[0]
    print("  machine in the hall:",bool(MS.machines_in(sc,b)),"its foot z",min((root.children[0].matrix_world@__import__("mathutils").Vector(c)).z for c in root.children[0].bound_box),"| hall's floor level",b.level,"drawn floor top",round(tm._z(MW.objects(sc)["floor r1"])[1],3), "problems", [p.sentence() for p in MW.problems(sc)])
    if terrain: print("  ground drawn at the machine:", round(tm._drawn(sc,0,0),3))
    try: MS.set_level(sc,b.id,0.0)
    except Exception as e: print("  Floor level 0 typed on the page then says:",e)
