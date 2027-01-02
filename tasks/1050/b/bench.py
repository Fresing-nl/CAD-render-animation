"""PYTHONPATH=.:tests ~/venv/bin/python tasks/1050/b/bench.py OUT before|after|away COUNT
One fresh process per size. Reuses OUT/machine.blend. Based on 1040d's public example.
"""
import copy
import math
import resource
import statistics
import sys
import time
from pathlib import Path

import bpy
import addon_utils
from mathutils import Vector

import fresing_render
from fresing_render.blender import animation, build, buildings
from fresing_render.core import building_rows as rows
from test_review_things import _make


def machine(folder):
    file = folder / "machine.blend"
    if file.exists():
        bpy.ops.wm.open_mainfile(filepath=str(file))
        return bpy.context.scene
    scene = _make("crane", folder)
    animation.clear_keys(scene)
    s = scene.fresing
    a = s.animations.add()
    s.animations_index = len(s.animations) - 1
    a.name, a.fps, a.quality, a.tail = "Lift", "25", "final", 1
    b = a.blocks.add()
    b.name, b.kind, b.joint = "Up", "JOINT", "Boom"
    b.start_rule, b.length_rule = "AT", "OWN"
    b.start, b.duration, b.to_angle = 0, 4, math.radians(20)
    bpy.ops.mesh.primitive_cube_add(size=.025)
    seed = bpy.context.object
    seed[build.PROP_KIND] = "part"
    seed[build.PROP_UID] = "example"
    parent = s.joints["Boom"].motion
    for i in range(11000 - len(list(build.iter_parts(scene)))):
        ob = seed.copy()
        ob[build.PROP_UID] = f"example-{i}"
        ob.location = (i % 50 * .03, (i // 50) % 25 * .03, i // 1250 * .03)
        if i % 2:
            ob.parent = parent
        scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    assert len(list(build.iter_parts(scene))) == 11000
    animation.bake(scene, a)
    cam = scene.camera
    cam.parent = None
    cam.rotation_mode = "XYZ"
    cam.data.shift_x = cam.data.shift_y = 0
    cam.data.clip_end, cam.data.lens = 350, 36
    for frame, x in [(1, 15), (scene.frame_end, 1)]:
        cam.location = (x, -23, 8)
        cam.rotation_euler = (Vector((4, 1, 3))-cam.location).to_track_quat("-Z", "Y").to_euler()
        for key in ("location", "rotation_euler"):
            cam.keyframe_insert(key, frame=frame)
    scene.frame_set(1)
    r = scene.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 640, 360, 100
    r.threads_mode, r.threads = "FIXED", 4
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 88
    r.use_persistent_data = False
    scene.cycles.samples, scene.cycles.max_bounces = 3, 3
    scene.cycles.use_denoising = True
    bpy.ops.wm.save_as_mainfile(filepath=str(file))
    return scene


def houses(count):
    # Ten varied rows repeated in a grid. Each house has its own front garden.
    designs = [rows.row(1050+i, "row", "nl_thirties", 10, varied=True) for i in range(10)]
    for i in range(count // 10):
        for b in designs[i % 10]:
            h = copy.copy(b)
            h.at = [b.at[0] + (i % 10 - 5)*90 - 25, 16 + (i // 10)*26]
            h.plot = dict(b.plot, front=4.)
            yield h


def peak():
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)


def run(folder, side, count):
    name = folder / f"{side}{count}"
    scene = machine(folder)
    path = str(name.with_suffix(".blend"))
    start = time.perf_counter()
    if count:
        bs = list(houses(count))
        if side == "away":
            for b in bs:
                b.at[0] += 5000
        print("PLANS", len(bs), time.perf_counter()-start, peak(), flush=True)
        if side == "before":
            buildings.street(bs, "light")
        else:
            buildings.street(bs)
        del bs
    bpy.context.view_layer.update()
    make = time.perf_counter()-start
    print("MAKE", make, peak(), len(scene.objects), len(bpy.data.materials), flush=True)
    start = time.perf_counter()
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    save = time.perf_counter()-start
    print("SAVE", save, Path(path).stat().st_size/1e6, peak(), flush=True)
    start = time.perf_counter()
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    opened = time.perf_counter()-start
    times = []
    # For long runs sample 3 x 25 consecutive frames across the lift.
    spans = [(1, 100)]*5 if side == "before" and count < 10000 else [(1, 25), (38, 25), (76, 25)]
    for first, length in spans:
        start = time.perf_counter()
        for i in range(first, first+length):
            scene.frame_set(i)
        times.append(1000*(time.perf_counter()-start)/length)
        print("PASS", times[-1], flush=True)
    scene.frame_set(1)
    print("PLAY", opened, times, peak(), flush=True)
    scene.render.filepath = str(name.with_suffix(".jpg"))
    start = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    print("RESULT", name, make, save, opened, Path(path).stat().st_size/1e6,
          statistics.median(times), time.perf_counter()-start, peak(), flush=True)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    run(Path(sys.argv[1]).resolve(), sys.argv[2], int(sys.argv[3]))
    fresing_render.unregister()
