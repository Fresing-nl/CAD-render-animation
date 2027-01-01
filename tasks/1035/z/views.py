"""Reproduce the invented squares. Run with the project venv from either checkout."""
import json
import resource
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "tools")]
import fresing_render
import make_test_places as sample
from fresing_render.blender import make_place, maker_terrain
from fresing_render.core import mapdata, place_store, real_place, terrain


def square(name, side):
    m = sample._new(35)
    grid = terrain.Terrain.new(side, side, 1)
    x, y = grid.grid(grid.whole())
    z = 10 + 0.003*y + 0.12*np.sin(x/17)*np.sin(y/13)
    if name in ("bridge", "first", "whole"):
        m.street([(-150, 0), (-51, 0)], 'secondary', name='Old Road')
        m.street([(-51, 0), (51, 0)], 'secondary', name='Old Road', bridge='yes', layer=1, bridge__structure='truss')
        m.street([(51, 0), (150, 0)], 'secondary', name='Old Road')
        m.way([(0, 175), (0, 60), (0, 0), (0, -175)], waterway='river', width=48)
        z += 3*np.clip((np.abs(x)-26)/19, 0, 1)
        m.houses([(-140, 0), (-59, 0)], every=18)
        m.houses([(58, 0), (135, 0)], every=17)
        m.area(m.box(84, 55, 60, 53), natural='wood')
        m.area(m.box(-81, -59, 60, 62), natural='wood')
        m.way([(-40, -110), (-35, -60), (-34, -22)], highway='cycleway', surface='asphalt')
    if name in ("chapel", "whole"):
        a = 285 if name == "whole" else 0
        m.street([(a-95,-20),(a+95,-20)], "residential", name="Tower Lane")
        m.area(m.box(a,12,22,32), building="church", religion="christian", height=12)
        m.area(m.box(a,12,22,32), building__part="nave", height=13, roof__shape="gabled")
        m.area(m.box(a,0,8,8), building__part="tower", height=34, roof__shape="pyramidal")
        m.houses([(a-94,-20),(a-24,-20)],every=21)
        m.houses([(a+25,-20),(a+95,-20)],every=20)
        m.area(m.box(a,61,132,49),natural="wood")
    if name in ("canal","whole"):
        a = -245 if name == "whole" else 0
        m.way([(a,150),(a,0),(a,-150)],waterway="canal",width=15,bank="brick")
        m.street([(a+24,-121),(a+24,121)],"residential",name="Tow Lane")
        m.houses([(a+24,-100),(a+24,100)],sides=(-1,),every=18)
        m.way([(a-19,-110),(a-19,110)],highway="cycleway",surface="paving_stones")
        m.area(m.box(a-58,0,60,158),landuse="forest")
    if name in ("pass","whole"):
        a = 300 if name == "whole" else 0
        z += np.clip((y-a+20)*.69,0,76)
        m.street([(-125,a-9),(-40,a-4),(36,a+4),(125,a+8)],"tertiary", name="Hill Road",barrier="guard_rail")
        m.way([(-84,a+55),(0,a+65),(90,a+70)], natural="ridge")
        m.area(m.box(0,a-55,180,48),natural="wood")
    if name in ("bore", "whole"):
        a = -302 if name == "whole" else 0
        z += 30*np.clip((46-abs(x))/20,0,1)*np.clip((140-abs(y-a))/35,0,1)
        m.street([(-135,a),(-40,a)],"secondary")
        m.street([(-40,a),(40,a)],"secondary",tunnel="yes",layer=-1)
        m.street([(40,a),(135,a)],"secondary")
        m.area(m.box(0,a+65,144,61),natural="wood")
    if name == "park":
        m.street([(-125,-40),(125,-40)],"residential")
        m.houses([(-116,-40),(116,-40)],sides=(-1,),back=17,every=23)
        m.area(m.box(0,39,200,119),leisure="park")
        m.way([(-110,-14),(-54,1),(0,10),(50,20),(108,59)],highway="cycleway",surface="asphalt")
        m.way([(-112,72),(-55,35),(0,10),(55,-15)],highway="footway",surface="gravel")
        m.area(sample.ring(3,65,21), natural="water",water="pond")
    return real_place.make(mapdata.read(json.dumps(m.data()).encode()), sample.LAT, sample.LON,
                           side, ground=z, step=1, grass=True)


def run(name, out, side):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    s = bpy.context.scene
    start = time.perf_counter()
    from fresing_render.core import place_far
    far = (place_far.Invented(), False) if name == "whole" else None
    got = make_place.make_now(s, lambda: square(name, side), place_store.Square.of(sample.LAT, sample.LON, side), far=far)
    print("MADE", time.perf_counter()-start, got, make_place.TIMES, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, flush=True)
    t = maker_terrain.current(s)
    sky = s.world = bpy.data.worlds.new("Sky")
    sky.use_nodes = True
    sky.node_tree.nodes.get("Background").inputs[0].default_value = (.58,.76,1,1)
    for kind in ("SUN","CAMERA"):
        data = (bpy.data.lights.new("Sun", kind) if kind == "SUN" else bpy.data.cameras.new("Eye"))
        ob = bpy.data.objects.new(kind, data)
        s.collection.objects.link(ob)
        if kind == "SUN":
            data.energy = 3.8
            ob.rotation_euler = (0.74, -0.5, 0.18)
    cam = s.camera = ob
    cam.data.lens = 35
    cam.data.clip_end = 20000
    s.render.engine = "CYCLES"
    s.cycles.samples = 3
    s.cycles.use_denoising = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 640, 360, 100
    s.render.use_persistent_data = True
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.quality = 89
    z = float(t.height(-61., 0.))
    views = [((-63,-2.8,z+1.65), (0,0,z+1)), ((-52,-62,30),(0,0,1)),
             ((-96,-103,145),(0,0,0)), ((-33,-25,float(t.height(-33., -25.))+1.65), (-4,0,z-1))]
    if name == "chapel":
        views = [((-35,-78,1.7),(0,3,17)), ((-65,-74,30),(0,6,16)), ((60,-90,144),(0,2,2))]
    if name == "canal":
        views = [((-17,-53,1.7),(1,8,1)), ((-50,-59,30),(1,0,1)), ((-105,-65,143),(0,0,0))]
    if name == "park":
        views = [((-48,2,1.7),(1,10,1)), ((14,53,30),(0,10,0)), ((25,-73,155),(0,0,0))]
    if name in ("pass","bore"):
        y = -6. if name == "pass" else 0.
        h = float(t.height(-73.,y))
        views = [((-73,y,h+1.7),(0,0,h+3)), ((-74,-45,h+30),(0,0,h+4)), ((-50,-114,h+150),(0,0,h+3))]
    if name == "whole":
        views = [((-590,-930,1220),(0,0,10))]
        target = out / "whole.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(target),copy=True)
        print("SIZE",target.stat().st_size,flush=True)
    if name != "first":
        views = views[:3]
    for i, (eye, target) in enumerate(views):
        cam.location = eye
        cam.rotation_euler = (Vector(target)-Vector(eye)).to_track_quat("-Z","Y").to_euler()
        s.render.filepath = str(out / f"{name}-{i}.jpg")
        start = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        print("VIEW", i, time.perf_counter()-start, flush=True)
    fresing_render.unregister()


if __name__ == "__main__":
    run(sys.argv[1], Path(sys.argv[2]).resolve(), int(sys.argv[3]))
