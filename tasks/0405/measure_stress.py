"""Task 0405, step 5: the sea that follows the camera on the stress model – 0404's measure_stress.py, plus a camera
that flies (20 m a frame: the rings move with it at every frame).

    FRESING_ROOT=<checkout> ~/venv/bin/python tasks/0405/measure_stress.py <work folder>

FRESING_ROOT: the app to measure (this branch, or a checkout of main for "before"). Makes the stress model (as the PC
check does), imports it at Draft, puts it on a North Sea (Detailed, moving waves, foam), and measures at Quality Low
and Medium (fine sea made): the time per frame change (frame_set over 48 frames) with a still camera and with a flying
one, and a Cycles still (processor, 960 x 540, 16 samples). Writes <work>/stress.json.
"""

import json
import os
import sys
import time

ROOT = os.environ.get("FRESING_ROOT") or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                                     "..", ".."))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402,I001
import addon_utils  # noqa: E402  (after bpy)

import fresing_render  # noqa: E402


def main(work):
    os.makedirs(work, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    from fresing_render.blender import cameras, ops_import, sea_detail, sea_settings, world
    from fresing_render.blender import build
    from fresing_render.pccheck import stress
    ops_import._ROOT_OVERRIDE[:] = [os.path.join(work, "cache")]
    step = os.path.join(work, "stress_topside.step")
    out = {}
    if not os.path.isfile(step):
        t0 = time.time()
        info = stress.make_model(step)
        out["make_s"] = round(time.time() - t0, 1)
        out["placed"] = info["placed"]
    t0 = time.time()
    bpy.ops.wm.read_homefile(use_empty=True)
    assert bpy.ops.fresing.import_step(filepath=step, quality="draft") == {"FINISHED"}
    out["import_s"] = round(time.time() - t0, 1)
    scene = bpy.context.scene
    out["parts"] = len(list(build.iter_parts(scene)))
    s = scene.fresing
    s.env_detail, s.background = "DETAILED", "SEA"
    s.sea_moving = s.sea_foam = True
    sea_settings.apply_type(scene, "NORTH_SEA")
    s.sea.quality = "LOW"
    world.apply(scene, s)
    cam = cameras.add_camera(scene, "ISO", 35.0, "Measure")
    scene.camera = cam
    s.use_gpu = False
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 16
    scene.render.resolution_x, scene.render.resolution_y = 960, 540
    scene.render.resolution_percentage = 100

    def frames(runs=5):
        """ms per frame change: the median of ``runs`` passes over 48 frames (one pass swung by +-15 % here)."""
        got = []
        for _ in range(runs):
            scene.frame_set(1)
            t0 = time.perf_counter()
            for f in range(2, 50):
                scene.frame_set(f)
            got.append((time.perf_counter() - t0) / 48 * 1000)
        return round(sorted(got)[len(got) // 2], 1)

    def flight():
        cam.animation_data_clear()
        home = cam.location.copy()
        for f in (1, 49):
            cam.location.x = home.x + 20.0 * (f - 1)
            cam.keyframe_insert("location", frame=f)
        ms = frames()
        cam.animation_data_clear()
        cam.location = home
        return ms

    def still(name):
        scene.frame_set(12)
        scene.render.filepath = os.path.join(work, name + ".png")
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        return round(time.perf_counter() - t0, 1)

    frames(1)                                               # (warm up)
    out["low_ms_frame"] = frames()
    out["low_ms_frame_flying"] = flight()
    out["low_cycles_s"] = still("stress_low")
    s.sea.quality = "MEDIUM"
    world.apply(scene, s)
    t0 = time.perf_counter()
    info = sea_detail.bake_now(scene)
    out["bake_s"] = round(time.perf_counter() - t0, 1)
    out["bake_mb"] = round(info["bytes"] / 1e6)
    assert sea_detail.check(scene)
    frames(1)
    out["medium_ms_frame"] = frames()
    out["medium_ms_frame_flying"] = flight()
    out["medium_cycles_s"] = still("stress_medium")
    out["cycles_ratio"] = round(out["medium_cycles_s"] / out["low_cycles_s"], 2)
    print(json.dumps(out, indent=1))
    with open(os.path.join(work, "stress.json"), "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main(sys.argv[-1])
