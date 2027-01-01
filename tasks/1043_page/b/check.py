"""Run from either checkout with the same project venv. 1 km², CPU Cycles."""
import json
import math
import resource
import sys
import time
from pathlib import Path

import bpy
import numpy as np

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / 'tasks/1035/z')]
import views as example
import fresing_render
from fresing_render.blender import make_place, world
from fresing_render.core import place_store, real_place, mapdata, terrain


def square():
    m = example.sample._new(35)
    t = terrain.Terrain.new(1000, 1000, 1)
    x, y = t.grid(t.whole())
    z = 10 + .02*x + .25*np.maximum(y, 0) + .21*np.sin(x/12)
    m.street([(-400, 205), (-100, 206), (220, 207), (400, 200)], 'tertiary', name='Pass')
    for i, surface in enumerate(('ground', 'gravel', 'sand', 'grass')):
        m.way([(j, -60-80*i + 8*math.sin(j/44)) for j in range(-400, 401, 40)],
              highway='path', surface=surface)
    return real_place.make(mapdata.read(json.dumps(m.data()).encode()),
                           example.sample.LAT, example.sample.LON, 1000, ground=z, step=1, grass=True)


bpy.ops.wm.read_factory_settings(use_empty=True)
fresing_render.register()
s = bpy.context.scene
s.fresing.background = 'SKY'
world.apply(s, s.fresing)
start = time.perf_counter()
make_place.make_now(s, square, place_store.Square.of(example.sample.LAT, example.sample.LON, 1000))
print('BUILD', time.perf_counter()-start, 'RSS', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
      make_place.TIMES, flush=True)
cam = s.camera = bpy.data.objects.new('Eye', bpy.data.cameras.new('Eye'))
s.collection.objects.link(cam)
cam.location = (0, 0, 1200)
cam.data.clip_end = 3000
cam.data.lens = 24
s.render.engine = 'CYCLES'
s.cycles.samples = 3
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 640, 360, 100
s.render.filepath = sys.argv[1]
s.render.image_settings.file_format = 'JPEG'
for _ in range(3):
    start = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    print('PICTURE', time.perf_counter()-start, 'RSS', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, flush=True)
fresing_render.unregister()
