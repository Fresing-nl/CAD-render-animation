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
    m.street([(-150, 0), (-51, 0)], 'secondary', name='Old Road')
    m.street([(-51, 0), (51, 0)], 'secondary', name='Old Road', bridge='yes', layer=1, bridge__structure='truss')
    m.street([(51, 0), (150, 0)], 'secondary', name='Old Road')
    m.way([(0, 170), (0, 60), (0, 0), (0, -170)], waterway='river', width=48)
    z += 3*np.clip((np.abs(x)-26)/19, 0, 1)
    m.houses([(-140, 0), (-59, 0)], every=18)
    m.houses([(58, 0), (135, 0)], every=17)
    m.area(m.box(84, 55, 60, 53), natural='wood')
    m.area(m.box(-81, -59, 60, 62), natural='wood')
    m.way([(-40, -110), (-35, -60), (-34, -22)], highway='cycleway', surface='asphalt')
    return real_place.make(mapdata.read(json.dumps(m.data()).encode()), sample.LAT, sample.LON,
                           side, ground=z, step=1, grass=True)


def run(name, out, side):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    s = bpy.context.scene
    start = time.perf_counter()
    got = make_place.make_now(s, lambda: square(name, side), place_store.Square.of(sample.LAT, sample.LON, side))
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
    s.render.engine = "CYCLES"
    s.cycles.samples = 4
    s.cycles.use_denoising = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 640, 360, 100
    s.render.use_persistent_data = True
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.quality = 89
    z = float(t.height(-61., 0.))
    views = [((-63,-2.8,z+1.65), (0,0,z+1)), ((-52,-62,30),(0,0,1)),
             ((-96,-103,145),(0,0,0)), ((-33,-25,float(t.height(-33., -25.))+1.65), (-4,0,z-1))]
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
