"""Task 0597 piece U, phase 2: the reduced final set on ONE core (1 thread), most important first.

    taskset -c 0 ~/venv/bin/python tasks/0597/under/render_phase2.py [--clip] [--only a,b]

Uses render_final.py's scene, prototype and views. Writes img/<name>.jpg (quality 88) and results/renders_final.json.
"""

import json
import math
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import render_final as RF  # noqa: E402
import underwater as U  # noqa: E402
import bpy  # noqa: E402

IMG = os.path.join(HERE, "img")
OUT = os.path.join(HERE, "results", "renders_final.json")
RF.VIEWS.update({
    "bed": ((-6.0, -12.0, -5.0), (0.0, -5.0, -9.5), 16.0),      # down onto the seabed (10 m) beside the hull
    "sun": ((-4.0, -22.0, -4.0), (2.0, -4.0, 1.5), 16.0),       # towards the sun (azimuth +y, 45 deg up), up a little
})
# name: (sea, clarity, view, prototype?, effects, width, height, samples)
JOBS = [
    ("today_hull", ("NORTH_SEA", 12.0, "hull", False, ()), 1920, 1080, 16),
    ("under_hull", ("NORTH_SEA", 12.0, "hull", True, ("caustics", "specks")), 1920, 1080, 16),
    ("split_day", ("NORTH_SEA", 20.0, "split", True, ("dome", "caustics", "specks")), 1920, 1080, 16),
    ("split_today_640", ("NORTH_SEA", 20.0, "split", False, ()), 640, 360, 16),
    ("under_bed", ("NORTH_SEA", 12.0, "bed", True, ("caustics", "specks")), 1920, 1080, 16),
    ("under_shafts", ("NORTH_SEA", 12.0, "sun", True, ("caustics", "specks", "shafts")), 1280, 720, 16),
    ("clarity_4", ("NORTH_SEA", 4.0, "hull", True, ("caustics", "specks")), 640, 360, 16),
    ("clarity_12", ("NORTH_SEA", 12.0, "hull", True, ("caustics", "specks")), 640, 360, 16),
    ("clarity_30", ("NORTH_SEA", 30.0, "hull", True, ("caustics", "specks")), 640, 360, 16),
    ("tropical", ("TROPICAL", 30.0, "hull", True, ("caustics", "specks")), 1280, 720, 16),
]


def still(name, spec, w, h, samples, log):
    sea, clarity, view, proto, effects = spec
    t_all = time.perf_counter()
    sc = RF.scene_for(sea, clarity, w, h, samples, 1)
    if proto:
        RF.prototype(sc, clarity, effects)
    RF.place(sc, view)
    if "shafts" in effects:
        U.shafts(sc, tuple(sc.camera.matrix_world.translation), strength=2.0, cell=2.5)
        sc.frame_set(RF.FRAME)
    sc.render.image_settings.quality = 88
    sc.render.filepath = os.path.join(IMG, name + ".jpg")
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    dt = time.perf_counter() - t0
    log[name] = {"render_s": round(dt, 1), "with_build_s": round(time.perf_counter() - t_all, 1), "size": [w, h],
                 "samples": samples, "threads": 1, "core": 0, "sea": sea, "clarity_m": clarity, "view": view,
                 "camera_z_m": round(sc.camera.matrix_world.translation.z, 2), "prototype": proto,
                 "effects": list(effects), "kb": round(os.path.getsize(sc.render.filepath) / 1024)}
    print(name, log[name], flush=True)


def clip(log, frames=48, w=480, h=270, samples=12):
    """Under water near the stern, rising through the surface into the split view (dome on all the way)."""
    t_all = time.perf_counter()
    sc = RF.scene_for("NORTH_SEA", 12.0, w, h, samples, 1)
    RF.prototype(sc, 12.0, ("dome", "caustics", "specks"))
    sc.render.fps = 12
    sc.frame_start, sc.frame_end = 1, frames
    cam = sc.camera
    for f in range(1, frames + 1):
        k = (f - 1) / (frames - 1)
        rise = min(max((k - 0.3) / 0.5, 0.0), 1.0)
        below = -3.0 + (3.0 - 0.02) * (0.5 - 0.5 * math.cos(math.pi * rise))
        x, y = -3.0 + 1.2 * k, -10.0 + 0.6 * k
        z = below
        for _ in range(2):
            U.camera(sc, (x, y, z), (5.0, -1.0, z - 0.3 + 1.2 * (1 - rise)), 15.0)
            sc.frame_set(f)
            z = U.surface_z(sc, x, y) + below
        U.camera(sc, (x, y, z), (5.0, -1.0, z - 0.3 + 1.2 * (1 - rise)), 15.0)
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion" if cam.rotation_mode == "QUATERNION" else "rotation_euler", frame=f)
    sc.render.image_settings.file_format = "PNG"
    fdir = os.path.join(RF.WORK, "clip2")
    os.makedirs(fdir, exist_ok=True)
    sc.render.filepath = os.path.join(fdir, "f_")
    t0 = time.perf_counter()
    bpy.ops.render.render(animation=True)
    dt = time.perf_counter() - t0
    mp4 = os.path.join(IMG, "under.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "12", "-i", os.path.join(fdir, "f_%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", "-movflags", "+faststart", mp4], check=True)
    subprocess.run(["convert", os.path.join(fdir, "f_%04d.png" % frames), "-quality", "88",
                    os.path.join(IMG, "under_poster.jpg")], check=True)
    log["under.mp4"] = {"render_s": round(dt, 1), "per_frame_s": round(dt / frames, 1), "with_build_s":
                        round(time.perf_counter() - t_all, 1), "frames": frames, "fps": 12, "size": [w, h],
                        "samples": samples, "threads": 1, "core": 0, "sea": "NORTH_SEA", "clarity_m": 12.0,
                        "effects": ["dome", "caustics", "specks"], "kb": round(os.path.getsize(mp4) / 1024)}
    print("under.mp4", log["under.mp4"], flush=True)


def main():
    argv = sys.argv[1:]
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
    log = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for name, spec, w, h, s in JOBS:
        if only is None or name in only:
            still(name, spec, w, h, s, log)
            json.dump(log, open(OUT, "w"), indent=1)
    if "--clip" in argv:
        clip(log)
        json.dump(log, open(OUT, "w"), indent=1)


if __name__ == "__main__":
    main()
