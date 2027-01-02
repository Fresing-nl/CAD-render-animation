"""Use the public stress.blend made by tasks/0806/cost.py make WORK. Run with the venv Python, cost.py WORK."""
from pathlib import Path
import statistics
import sys
import time

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import fresing_render
from fresing_render.blender import build, life, surroundings

work = Path(sys.argv[1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
fresing_render.register()
if "replay" in sys.argv:
    # Repeat after other work stops, using both saved files exactly as written.
    for saved in ("without", "with"):
        path = work/(saved+".blend")
        bpy.ops.wm.open_mainfile(filepath=str(path))
        scene = bpy.context.scene
        assert len(list(build.iter_parts(scene))) == 11228
        print(saved, scene.fresing.life_kinds, path.stat().st_size/1e6, "MB", flush=True)
        durations = []
        for run in range(3):
            scene.frame_set(1)
            start = time.perf_counter()
            for f in range(2, 26):
                scene.frame_set(f)
            durations.append((time.perf_counter()-start)*1000/24)
        print(saved, "ms/frame", durations, flush=True)
        scene.render.resolution_percentage = 50
        scene.cycles.samples = 1
        for f in (2, 36):
            scene.frame_set(f)
            start = time.perf_counter()
            bpy.ops.render.render()
            print(saved, "320 x 180, 1 sample", f, time.perf_counter()-start, flush=True)
    sys.exit(0)

bpy.ops.wm.open_mainfile(filepath=str(work/"stress.blend"))
sc = bpy.context.scene
print("parts", len(list(build.iter_parts(sc))))
sc.frame_end, sc.render.fps = 240, 24
sc.fresing.env_detail = "SIMPLE"
sc.fresing.sea_depth = 8.
sc.fresing.background = "SEA"
surroundings.ensure(sc, sc.fresing)
sc.fresing.life_omit = "crow pigeon gull geese cormorant"
# Keep the entire public model in the file. Move the lens below the sea for both measurements.
level = surroundings.waterline(sc)
bpy.ops.object.camera_add(location=(0, -6, level-3.5))
sc.camera = bpy.context.object
sc.camera.rotation_euler = (Vector((0, 0, level-4.))-sc.camera.location).to_track_quat("-Z", "Y").to_euler()
sc.camera.data.lens = 32
sc.fresing.life_amount = 45
ob = next(iter(build.iter_parts(sc)))
for frame, x in [(1, 0), (240, 2)]:
    ob.location.x += x
    ob.keyframe_insert("location", frame=frame)
sc.render.engine = "CYCLES"
sc.cycles.samples = 2
sc.cycles.use_denoising = False
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 640, 360, 100
sc.render.use_persistent_data = False
sc.render.threads_mode, sc.render.threads = "FIXED", 4


def measure(label):
    sc.frame_set(1)
    bpy.context.view_layer.update()
    path = work/(label+".blend")
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, copy=True)
    wall, cpu = [], []
    for _ in range(5):
        sc.frame_set(1)
        w, c = time.perf_counter(), time.thread_time()
        for f in range(2, 50):
            sc.frame_set(f)
        wall.append((time.perf_counter()-w)*1000/48)
        cpu.append((time.thread_time()-c)*1000/48)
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
print("tracks", life.rebuild(sc), sc.fresing.life_kinds, "build", time.perf_counter()-start)
measure("with")
