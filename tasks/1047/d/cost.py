"""Use the public stress.blend made by tasks/0806/cost.py make WORK. Run with the venv Python, cost.py WORK."""
from pathlib import Path
import statistics
import sys
import time

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import fresing_render
from fresing_render.blender import build, life

work = Path(sys.argv[1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
fresing_render.register()
bpy.ops.wm.open_mainfile(filepath=str(work/"stress.blend"))
sc = bpy.context.scene
print("parts", len(list(build.iter_parts(sc))))
sc.frame_end, sc.render.fps = 240, 24
sc.fresing.env_detail = "SIMPLE"
sc.fresing.background = "SKY"
from mathutils import Vector
from fresing_render.core import area_pieces, terrain
from fresing_render.blender import maker_terrain
t = terrain.Terrain.new(128, 128, 1.)
t.add_stamp(area_pieces.Fence(points=((23.,-25.),(58.,-25.),(58.,22.),(23.,22.)),closed=True))
maker_terrain.make(sc, made=t)
camera = bpy.data.objects.new("Field camera", bpy.data.cameras.new("Study"))
sc.collection.objects.link(camera)
camera.location = (34,-70,24)
camera.rotation_euler = (Vector((15,0,4))-camera.location).to_track_quat("-Z","Y").to_euler()
camera.data.lens = 31
sc.camera = camera
sc.fresing.life_omit = "crow gull pigeon geese cormorant"
sc.fresing.life_amount = 45
ob = next(iter(build.iter_parts(sc)))
for frame, x in [(1, 0), (240, 2)]:
    ob.location.x += x
    ob.keyframe_insert("location", frame=frame)
sc.render.engine = "CYCLES"
sc.cycles.samples = 1
sc.cycles.use_denoising = False
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 480, 270, 100
sc.render.use_persistent_data = False
sc.render.threads_mode, sc.render.threads = "FIXED", 4


def measure(label):
    sc.frame_set(1)
    bpy.context.view_layer.update()
    path = work/(label+".blend")
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, copy=True)
    wall, cpu = [], []
    for _ in range(3):
        sc.frame_set(1)
        w, c = time.perf_counter(), time.thread_time()
        for f in range(2, 18):
            sc.frame_set(f)
        wall.append((time.perf_counter()-w)*1000/16)
        cpu.append((time.thread_time()-c)*1000/16)
    print(label, "MB", path.stat().st_size/1e6, "ms/frame wall, thread", min(wall), min(cpu), flush=True)
    times = []
    for f in (2, 36, 84, 150):
        sc.frame_set(f)
        w = time.perf_counter()
        bpy.ops.render.render()
        times.append(time.perf_counter()-w)
    print(label, "renders", times, "median after warmup", statistics.median(times[1:]), flush=True)


measure("without")
sc.fresing.life_on = True
start = time.perf_counter()
count = life.rebuild(sc)
print("animals", count, sc.fresing.life_kinds, "build", time.perf_counter()-start)
assert count > 0
measure("with")
