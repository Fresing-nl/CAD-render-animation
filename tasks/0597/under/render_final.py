"""Task 0597 piece U – every final picture and the clip of the camera under water, from scratch, on the app's own sea.

    ~/venv/bin/python tasks/0597/under/render_final.py [--small] [--only name,name] [--samples N] [--threads N]

One fresh scene per picture (``setup.build``: the test vessel test_thrusters.step floating on today's sea, Low
quality, North Sea or Tropical), then – except for the "today" twins – the prototype of ``underwater.py``: the water
body on the sea's own sheet, the far wall, the lens dome as a portal (split shots), the caustic net, specks, and
(``under_hull`` only) the light shafts. Writes ``img/<name>.jpg`` (2560 x 1440), ``img/<name>_crop.png`` (1280 x 720
at 100 %) for two of them, ``img/under.mp4`` (640 x 360, 12 fps, 96 frames) and ``results/renders.json`` (per render:
seconds, samples, size, threads, what was on). ``--small``: 320 x 180, 4 samples, a 6-frame clip – a dry run.
"""

import json
import math
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from setup import build  # noqa: E402
import underwater as U  # noqa: E402
import bpy  # noqa: E402

IMG = os.path.join(HERE, "img")
RES = os.path.join(HERE, "results")
WORK = os.environ.get("UW_WORK", "/tmp/uw_work")

# views: eye, point looked at, lens (mm). The test vessel: hull x 0 … 40, y -6 … 6, keel -2.5, thrusters -5.2 at x 2-4.
VIEWS = {
    "hull": ((-3.0, -7.5, -4.4), (4.5, -1.5, -0.6), 15.0),      # hull and the two stern thrusters from below
    "split": ((-3.0, -10.0, None), (5.0, -1.0, -0.3), 14.0),    # lens at the water's surface (None = on the surface)
}

# name: (sea, clarity, view, prototype?, effects)
STILLS = {
    "under_today":       ("NORTH_SEA", 12.0, "hull", False, ()),
    "under_hull":        ("NORTH_SEA", 12.0, "hull", True, ("caustics", "specks", "shafts")),
    "under_clarity_4":   ("NORTH_SEA", 4.0, "hull", True, ("caustics", "specks")),
    "under_clarity_12":  ("NORTH_SEA", 12.0, "hull", True, ("caustics", "specks")),
    "under_clarity_30":  ("NORTH_SEA", 30.0, "hull", True, ("caustics", "specks")),
    "split_day_today":   ("NORTH_SEA", 20.0, "split", False, ()),
    "split_day":         ("NORTH_SEA", 20.0, "split", True, ("dome", "caustics", "specks")),
    "tropical_today":    ("TROPICAL", 30.0, "hull", False, ()),
    "tropical":          ("TROPICAL", 30.0, "hull", True, ("caustics", "specks")),
}
CROPS = ("under_hull", "split_day")
FRAME = 36


def scene_for(sea, clarity, w, h, samples, threads):
    sc = build(WORK, sea=sea, clarity=clarity, depth=10.0, w=w, h=h, samples=samples, threads=threads)
    sc.render.threads_mode = "FIXED" if threads else "AUTO"
    if threads:
        sc.render.threads = threads
    sc.cycles.volume_bounces = 0
    return sc


def prototype(sc, clarity, effects):
    from fresing_render.blender import surroundings
    U.water_body(sc, clarity, light=surroundings._light_now(sc.fresing))
    U.far_wall(sc)
    if "dome" in effects:
        U.lens_dome(sc, 0.35)
    if "caustics" in effects:
        U.caustics(sc)
    if "specks" in effects:
        U.specks(sc)


def place(sc, view, frame=FRAME, dz=-0.02):
    eye, at, lens = VIEWS[view]
    if eye[2] is not None:
        U.camera(sc, eye, at, lens)
        sc.frame_set(frame)
        return
    z = 0.0
    for _ in range(2):                   # the rings follow the camera: measure the surface once it stands there
        U.camera(sc, (eye[0], eye[1], z), (at[0], at[1], z + at[2]), lens)
        sc.frame_set(frame)
        z = U.surface_z(sc, eye[0], eye[1]) + dz
    U.camera(sc, (eye[0], eye[1], z), (at[0], at[1], z + at[2]), lens)
    sc.frame_set(frame)


def render_still(name, spec, w, h, samples, threads, log):
    sea, clarity, view, proto, effects = spec
    sc = scene_for(sea, clarity, w, h, samples, threads)
    if proto:
        prototype(sc, clarity, effects)
    place(sc, view)
    if "shafts" in effects:
        U.shafts(sc, tuple(sc.camera.matrix_world.translation), strength=2.0, cell=2.5)
        sc.frame_set(FRAME)
    path = os.path.join(IMG, name + ".jpg")
    sc.render.filepath = path
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    dt = time.perf_counter() - t0
    log[name] = {"seconds": round(dt, 1), "samples": samples, "size": [w, h], "threads": threads or "auto",
                 "sea": sea, "clarity_m": clarity, "view": view, "prototype": proto, "effects": list(effects)}
    print(name, log[name], flush=True)
    if name in CROPS and w >= 2560:
        subprocess.run(["convert", path, "-gravity", "center", "-crop", "1280x720+0+0", "+repage",
                        os.path.join(IMG, name + "_crop.png")], check=True)


def render_clip(w, h, samples, threads, frames, log):
    """~8 s at 12 fps: under water near the stern (light moving, specks drifting), then the camera rises through the
    surface into a split view and holds it. The lens dome portal is on all the way."""
    sc = scene_for("NORTH_SEA", 12.0, w, h, samples, threads)
    prototype(sc, 12.0, ("dome", "caustics", "specks"))
    sc.render.fps = 12
    sc.frame_start, sc.frame_end = 1, frames
    cam = sc.camera
    x0, y0 = -3.0, -10.0
    lens = 15.0
    for f in range(1, frames + 1):
        k = (f - 1) / max(frames - 1, 1)
        # depth under the local surface: 3.0 m for the first 40 %, rising to the surface by 85 %, then held at -0.02
        rise = min(max((k - 0.4) / 0.45, 0.0), 1.0)
        below = -3.0 + (3.0 - 0.02) * (0.5 - 0.5 * math.cos(math.pi * rise))
        x, y = x0 + 1.2 * k, y0 + 0.6 * k
        z = below
        for _ in range(2):
            U.camera(sc, (x, y, z), (5.0, -1.0, z - 0.3 + 1.2 * (1 - rise)), lens)
            sc.frame_set(f)
            z = U.surface_z(sc, x, y) + below
        U.camera(sc, (x, y, z), (5.0, -1.0, z - 0.3 + 1.2 * (1 - rise)), lens)
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion" if cam.rotation_mode == "QUATERNION" else "rotation_euler", frame=f)
    st = sc.render.image_settings
    st.file_format = "PNG"
    frames_dir = os.path.join(WORK, "clip")
    os.makedirs(frames_dir, exist_ok=True)
    sc.render.filepath = os.path.join(frames_dir, "f_")
    t0 = time.perf_counter()
    bpy.ops.render.render(animation=True)
    dt = time.perf_counter() - t0
    out = os.path.join(IMG, "under.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "12", "-i", os.path.join(frames_dir, "f_%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", out], check=True)
    log["under.mp4"] = {"seconds": round(dt, 1), "per_frame_s": round(dt / frames, 1), "frames": frames, "fps": 12,
                        "samples": samples, "size": [w, h], "threads": threads or "auto",
                        "effects": ["dome", "caustics", "specks"], "clarity_m": 12.0}
    print("under.mp4", log["under.mp4"], flush=True)


def main():
    argv = sys.argv[1:]
    small = "--small" in argv
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
    samples = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else (4 if small else 24)
    threads = int(argv[argv.index("--threads") + 1]) if "--threads" in argv else 0
    w, h = (320, 180) if small else (2560, 1440)
    global IMG
    if small:                                  # the dry run's pictures stay out of the repository
        IMG = os.path.join(WORK, "small")
    os.makedirs(IMG, exist_ok=True)
    os.makedirs(RES, exist_ok=True)
    out = os.path.join(RES, "renders_small.json" if small else "renders.json")
    log = json.load(open(out)) if os.path.exists(out) else {}
    for name, spec in STILLS.items():
        if only is None or name in only:
            render_still(name, spec, w, h, samples, threads, log)
            json.dump(log, open(out, "w"), indent=1)
    if only is None or "under.mp4" in only:
        cw, ch = (320, 180) if small else (640, 360)
        render_clip(cw, ch, 4 if small else 16, threads, 6 if small else 96, log)
        json.dump(log, open(out, "w"), indent=1)


if __name__ == "__main__":
    main()
