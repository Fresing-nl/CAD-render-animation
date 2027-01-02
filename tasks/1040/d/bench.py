"""Run from the root with PYTHONPATH=.:tests in the bpy test environment. Uses disposable public practice models."""
import math
from pathlib import Path
import random
import tempfile
import time

import bpy
import addon_utils
from mathutils import Matrix, Vector

import fresing_render
from fresing_render.blender import animation, build, review_remarks
from test_review_things import _make


def film(scene, title, start, duration, target):
    animation.clear_keys(scene)
    s = scene.fresing
    a = s.animations.add()
    s.animations_index = len(s.animations) - 1
    a.name, a.fps, a.quality, a.tail = title, "25", "final", 1
    b = a.blocks.add()
    b.name, b.kind, b.joint = "Up", "JOINT", "Boom"
    b.start_rule, b.length_rule = "AT", "OWN"
    b.start, b.duration, b.to_angle = start, duration, math.radians(target)
    return a, b


def aim(cam, centre):
    cam.matrix_world = Matrix.Translation(cam.location) @ (centre - cam.location).to_track_quat("-Z", "Y").to_matrix().to_4x4()


def camera(scene, distance):
    cam = scene.camera
    cam.parent = None
    cam.data.shift_x = cam.data.shift_y = 0
    cam.data.clip_end = 2000.
    centre = Vector((4.5, 1.5, 3.3))
    cam.location = centre + Vector((.5, -.8, .4)).normalized() * distance
    aim(cam, centre)
    cam.data.lens = 45
    bpy.context.view_layer.update()


def planted(scene):
    rng = random.Random(1040)
    faults = ["tilt", "small", "pause", "short", "end", "draft", "ground", "limit", "jerk", "client"]
    rng.shuffle(faults)
    for i, fault in enumerate(faults):
        a, b = film(scene, f"Sample {i}", rng.uniform(.2, 1), rng.uniform(2, 5), rng.uniform(5, 15))
        camera(scene, rng.uniform(24, 30))
        if fault == "tilt":
            scene.camera.matrix_world = scene.camera.matrix_world @ Matrix.Rotation(math.radians(rng.uniform(15, 30)), 4, "Z")
        elif fault == "small":
            camera(scene, 240)
        elif fault == "pause":
            b.start = rng.uniform(5, 8)
        elif fault == "short":
            a.fin_captions = True
            b.name = "There is far too much text to read before the next picture. " * 2
        elif fault == "end":
            a.tail = 0
        elif fault == "draft":
            a.quality = "draft"
        elif fault == "ground":
            scene.camera.location.z = -3
            aim(scene.camera, Vector((4.5, 1.5, 3.3)))
        elif fault == "limit":
            b.to_angle = math.radians(160)
        elif fault == "jerk":
            b.duration, b.easing, b.to_angle = .4, "LINEAR", math.radians(20)
        elif fault == "client":
            a.fin_title_on, a.fin_title = True, "Invented example"
        animation.bake(scene, a)
        list(review_remarks.scan(scene, clients="Invented example"))
        print("PLANT", fault, animation.length_seconds(a), [n["source"] for n in review_remarks._existing(scene, a)], flush=True)


def stress(scene, count):
    a, _ = film(scene, f"One minute {count}", 0, 59, 20)
    camera(scene, 28)
    bpy.ops.mesh.primitive_cube_add(size=.025)
    seed = bpy.context.object
    seed[build.PROP_KIND] = "part"
    seed[build.PROP_UID] = str(count)
    parent = scene.fresing.joints["Boom"].motion
    for i in range(count - len(list(build.iter_parts(scene)))):
        ob = seed.copy()
        ob[build.PROP_UID] = f"example-{count}-{i}"
        ob.location = (i % 50 * .03, (i // 50) % 25 * .03, i // 1250 * .03)
        if i % 2:
            ob.parent = parent
        scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    animation.bake(scene, a)
    print("BUILT", len(list(build.iter_parts(scene))), flush=True)
    start = now = time.perf_counter()
    times = []
    reader = review_remarks.scan(scene)
    while True:
        try:
            line = next(reader)
        except StopIteration as done:
            tick = time.perf_counter()
            times.append((tick - now, done.value))
            break
        tick = time.perf_counter()
        times.append((tick - now, line))
        now = tick
    print("TIME", count, tick - start, "slowest slice", max(times), "last", times[-1], flush=True)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    with tempfile.TemporaryDirectory() as folder:
        sc = _make("crane", Path(folder))
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(folder) / "bench.blend"))
        planted(sc)
        for n in (2000, 25000):
            stress(sc, n)
    fresing_render.unregister()
