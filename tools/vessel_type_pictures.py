"""Task 0403: the demo vessel on the ocean types and its wake in a current, for the owner's check (tasks/img/0403-*).

    ~/venv/bin/python tools/vessel_type_pictures.py <made demo folder> <out folder> [--width 1600]
        [--only stills,clip,harbour,wake] [--limit <seconds per picture>] [--clip-width 640]

Opens the made demo project ("Vessel in a wind park", tests/demo_made.py) – the public ship with her own deck crane,
nothing of the private cable-lay equipment – and switches its vessel motion on:

* ``stills``: frame 1 on North Sea (waves from the bow quarter), Atlantic (from the beam), Severe North Sea storm (from
  the beam);
* ``clip``: 12 s of North Sea from the bow quarter (Draft, 12 frames a second); ``clips``: Atlantic and Severe North Sea
  storm from the beam the same way;
* ``harbour``: 12 s in the Harbour, the ship as she is (124 m) and with the vessel size set to 10 x 3.5 m in the panel
  – the motion a small boat gets (Vessel motion > Size);
* ``wake``: the ship laying at 0.3 kn in North Sea's 0.6 m/s current, seen from above: the current from the bow, and
  across.
* ``cable`` (needs no demo: give any folder as the first argument): the sea cable test model (test_sea.step) on North
  Sea with the current across the lay at 0, 0.6 and 1.0 m/s, seen through the cut-away.

Clips are written as numbered PNGs and put together with ffmpeg when it is there (else left as frames).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
import addon_utils  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

import fresing_render  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("made")
    ap.add_argument("out")
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--clip-width", type=int, default=640)
    ap.add_argument("--only", default="stills,clip,harbour,wake")
    ap.add_argument("--limit", type=float, default=0.0)
    ap.add_argument("--seconds", type=float, default=12.0)
    a = ap.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    if a.only == "cable":
        cable(a)
        return
    info = json.load(open(os.path.join(a.made, "made.json"), encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=info["out"]["path"])
    from fresing_render.blender import render, world
    sc = bpy.context.scene
    s = sc.fresing
    sc.frame_set(sc.frame_start)
    s.background = "SEA"
    s.env_detail = "DETAILED"
    s.sea_cutaway = False
    s.sea_foam = True
    render.apply_quality(sc, "draft", use_gpu=False)
    if a.limit:
        sc.cycles.time_limit = a.limit
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    os.makedirs(a.out, exist_ok=True)
    jobs = a.only.split(",")
    vm = s.vessel
    vm.enabled = True
    vm.strength = 1.0
    world.apply(sc, s)
    if "stills" in jobs:
        for i, (tid, waves) in enumerate((("NORTH_SEA", "BOW"), ("ATLANTIC", "BEAM"), ("SEVERE_STORM", "BEAM"))):
            sea(sc, tid, waves)
            still(sc, a.width, os.path.join(a.out, f"0403-0{i + 1}-{tid.lower().replace('_', '-')}-{waves.lower()}.png"))
    if "clip" in jobs:
        sea(sc, "NORTH_SEA", "BOW")
        clip(sc, a.clip_width, a.seconds, os.path.join(a.out, "0403-04-north-sea-bow-clip"))
    if "clips" in jobs:                                  # the other two of the stills
        for tid, waves, n in (("ATLANTIC", "BEAM", "04b"), ("SEVERE_STORM", "BEAM", "04c")):
            sea(sc, tid, waves)
            clip(sc, a.clip_width, a.seconds,
                 os.path.join(a.out, f"0403-{n}-{tid.lower().replace('_', '-')}-{waves.lower()}-clip"))
    if "harbour" in jobs:
        sea(sc, "HARBOUR", "BEAM")
        clip(sc, a.clip_width, a.seconds, os.path.join(a.out, "0403-05-harbour-124m-clip"))
        vm.auto_size = False
        vm.length, vm.beam = 10.0, 3.5
        world.apply(sc, s)
        clip(sc, a.clip_width, a.seconds, os.path.join(a.out, "0403-06-harbour-size-10m-clip"))
        vm.auto_size = True
        world.apply(sc, s)
    if "wake" in jobs:
        vm.enabled = False
        sea(sc, "NORTH_SEA", "BOW")
        s.vessel_work.mode = "AHEAD"
        s.weather.vessel_speed = 0.3
        cam = top_camera(sc)
        for i, (name, frm) in enumerate((("from-the-bow", 0.0), ("across", 90.0))):
            from fresing_render.blender import sea_settings, vessel_work
            vals = dict(sea_settings.values(sc))
            vals["current_from"] = frm
            sea_settings.set_values(sc, vals)
            world.apply(sc, s)
            bpy.context.view_layer.update()
            print("WAKE", name, vessel_work.words(sc), flush=True)
            still(sc, a.width, os.path.join(a.out, f"0403-0{7 + i}-wake-current-{name}.png"), camera=cam)


def cable(a) -> None:
    """The sea cable test model in the North Sea's current across the lay: 0, 0.6 and 1.0 m/s."""
    import tempfile

    from fresing_render.blender import animation, cameras, paths, paths_sea, render, sea_settings
    sc = bpy.context.scene
    s = sc.fresing
    s.out_folder = tempfile.mkdtemp()
    model = os.path.join(ROOT, "tests", "data", "test_sea.step")
    assert bpy.ops.fresing.import_step(filepath=model, quality="draft") == {"FINISHED"}
    s.background, s.env_detail, s.sea_state, s.water_level = "SEA", "SIMPLE", "CALM", 2.0
    s.sea_depth = 15.0
    made = paths_sea.set_up_test_model(sc)
    sea_settings.apply_type(sc, "NORTH_SEA")
    item = paths.find(sc, made["cable"])
    vals = dict(sea_settings.values(sc))
    best = None
    for frm in range(0, 360, 15):                       # the side the current is most across the lay from
        vals["current_from"] = float(frm)
        sea_settings.set_values(sc, vals)
        animation.bake(sc, s.animations[made["animation"]])
        got = paths_sea._STATE["sea"][paths._k(sc, item)]
        lean = float(got["lean"].max())
        if best is None or lean > best[0]:
            best = (lean, frm)
    vals["current_from"] = float(best[1])
    s.sea_cutaway = True
    sc.camera = cameras.add_camera(sc, "ISO", 30.0, "Sea view")
    sc.camera.matrix_world = paths_sea.view_matrix(sc, item)
    render.apply_quality(sc, "draft", use_gpu=False)
    if a.limit:
        sc.cycles.time_limit = a.limit
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    for i, speed in enumerate((0.0, 0.6, 1.0)):
        vals["current"] = speed
        sea_settings.set_values(sc, vals)
        animation.bake(sc, s.animations[made["animation"]])
        item = paths.find(sc, made["cable"])
        print("CABLE", speed, paths_sea.numbers(sc, item).get("current", ""), item.problem, flush=True)
        still(sc, a.width, os.path.join(a.out, f"0403-{9 + i:02d}-cable-current-{str(speed).replace('.', '')}.png"))


def sea(sc, tid, waves) -> None:
    from fresing_render.blender import sea_settings, vessel_motion, world
    sea_settings.apply_type(sc, tid)
    vessel_motion.set_waves_from(sc, waves)
    world.apply(sc, sc.fresing)
    bpy.context.view_layer.update()
    st = vessel_motion.summary(sc) if hasattr(vessel_motion, "summary") else ""
    print("SEA", sea_settings.title(sc), waves, st, flush=True)


def still(sc, width, path, camera=None) -> None:
    if camera is not None:
        sc.camera = camera
    sc.render.resolution_x, sc.render.resolution_y = width, width * 9 // 16
    sc.render.filepath = path
    sc.frame_set(sc.frame_start)
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    print(f"PICTURE {path} {time.perf_counter() - t0:.0f} s", flush=True)


def clip(sc, width, seconds, stem) -> None:
    fps_was = sc.render.fps, sc.render.fps_base, sc.frame_start, sc.frame_end
    sc.render.fps, sc.render.fps_base = 12, 1.0
    sc.frame_start, sc.frame_end = 1, int(round(12 * seconds))
    sc.render.resolution_x, sc.render.resolution_y = width, width * 9 // 16
    os.makedirs(stem, exist_ok=True)
    t0 = time.perf_counter()
    for f in range(sc.frame_start, sc.frame_end + 1):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(stem, f"{f:04d}.png")
        bpy.ops.render.render(write_still=True)
    print(f"CLIP {stem} {sc.frame_end} frames {time.perf_counter() - t0:.0f} s", flush=True)
    ff = shutil.which("ffmpeg")
    if ff:
        subprocess.run([ff, "-y", "-loglevel", "error", "-framerate", "12", "-i", os.path.join(stem, "%04d.png"),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "26", stem + ".mp4"], check=True)
        shutil.rmtree(stem)
    sc.render.fps, sc.render.fps_base, sc.frame_start, sc.frame_end = fps_was


def top_camera(sc):
    """A camera looking straight down on the water behind the stern (the trail's first ~150 m)."""
    from fresing_render.blender import surroundings, vessel_work
    root = surroundings.root_object()
    mn, mx = Vector(root.get("fr_min")), Vector(root.get("fr_max"))
    sign = vessel_work._bow_sign(sc)
    stern = mn.x if sign > 0 else mx.x
    mid_y = (mn.y + mx.y) / 2
    cam_data = bpy.data.cameras.new("FR 0403 top")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 260.0
    cam_data.clip_end = 2000.0
    cam = bpy.data.objects.new("FR 0403 top", cam_data)
    sc.collection.objects.link(cam)
    cam.location = (stern - sign * 70.0, mid_y, 300.0)
    cam.rotation_euler = Euler((0.0, 0.0, 0.0 if sign > 0 else math.pi))
    return cam


if __name__ == "__main__":
    main()
