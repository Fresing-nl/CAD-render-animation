"""Task 0404: EEVEE (and Cycles) still time, Low vs Medium, in the real Blender (the web machine's software GL).

    ~/venv/bin/python tasks/0404/measure_eevee.py make <work>       # bpy module: the crane on a North Sea, Low + Medium
    blender -b --factory-startup --python tasks/0404/measure_eevee.py -- time <work>   # real Blender: EEVEE times

The projects are opened in the real Blender without the app (the sea's nodes, drivers and the fine sea's images are
plain data); EEVEE renders each at 960 x 540 three times, the median is kept.
"""

import json
import os
import statistics
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def make(work):
    sys.path.insert(0, ROOT)
    import bpy
    import addon_utils
    import fresing_render
    from mathutils import Vector
    os.makedirs(work, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    from fresing_render.blender import cameras, ops_import, sea_detail, sea_settings, surroundings, world
    ops_import._ROOT_OVERRIDE[:] = [os.path.join(work, "cache")]
    bpy.ops.wm.read_homefile(use_empty=True)
    step = os.path.join(ROOT, "fresing_render", "data", "test_crane_a.step")
    assert bpy.ops.fresing.import_step(filepath=step, quality="normal") == {"FINISHED"}
    scene = bpy.context.scene
    s = scene.fresing
    s.env_detail, s.background = "DETAILED", "SEA"
    s.sea_moving = s.sea_foam = True
    sea_settings.apply_type(scene, "NORTH_SEA")
    scene.render.resolution_x, scene.render.resolution_y = 960, 540
    scene.render.resolution_percentage = 100
    cam = cameras.add_camera(scene, "ISO", 35.0, "Measure")
    scene.camera = cam
    for q in ("LOW", "MEDIUM"):
        s.sea.quality = q
        world.apply(scene, s)
        if q == "MEDIUM":
            sea_detail.bake_now(scene)
            assert sea_detail.check(scene)
        level = surroundings.waterline(scene)
        eye, at = Vector((-21.0, -21.0, level + 8.0)), Vector((0.0, 0.0, level))
        cam.matrix_world = (at - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        cam.matrix_world.translation = eye
        scene.frame_set(36)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(work, f"{q.lower()}.blend"))


def timing(work):
    import bpy
    out = {}
    for q in ("low", "medium"):
        for engine in ("BLENDER_EEVEE", "CYCLES"):
            bpy.ops.wm.open_mainfile(filepath=os.path.join(work, f"{q}.blend"))
            sc = bpy.context.scene
            sc.render.engine = engine
            sc.cycles.samples = 16
            sc.cycles.device = "CPU"
            sc.render.filepath = os.path.join(work, f"{q}_{engine.lower()}.png")
            times = []
            for _ in range(3 if engine == "BLENDER_EEVEE" else 1):
                t0 = time.perf_counter()
                bpy.ops.render.render(write_still=True)
                times.append(time.perf_counter() - t0)
            out[f"{q}_{engine.lower()}_s"] = round(statistics.median(times), 2)
    out["eevee_ratio"] = round(out["medium_blender_eevee_s"] / out["low_blender_eevee_s"], 2)
    out["cycles_ratio"] = round(out["medium_cycles_s"] / out["low_cycles_s"], 2)
    print(json.dumps(out, indent=1))
    with open(os.path.join(work, "eevee.json"), "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    (make if args[0] == "make" else timing)(args[1])
