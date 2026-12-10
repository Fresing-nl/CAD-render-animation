"""Task 0589 step A + B on the gantry test model, with the app's own functions (bpy module, branch only).

* the joints X, Y, Z, Carousel with limits (as the user would set them);
* four lead motions (one per machine function) and four named positions;
* "a movement catalogue": one animation per function – out (0 → 100 %) and back – with captions on, all put in the
  render queue in one go (``queue.add_job`` per animation) – the jobs are rendered here by the queue's own
  ``render_animation`` (as its background Blender does);
* live values in the picture: a label on the spindle whose text holds {x} {y} {z} {c} – this prototype adds those four
  fields to the label code at run time (the app's labels know only the sea cable's and the lift's fields today);
* the export of step B (``../export_plc.py``) from the joints and lead motions.

usage: ~/venv/bin/python catalogue_bpy.py --out <dir> [--scale 0.25] [--clips 1] [--full-frames 3]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
from plc_client_bpy import REPO, set_up_model  # noqa: E402

sys.path.insert(0, REPO)

LIMITS = {"X": (-0.85, 0.80), "Y": (-0.85, 0.40), "Z": (-0.20, 0.0), "Carousel": (0.0, math.radians(360))}
FUNCTIONS = [  # name, joint, v0, v1, seconds, description
    ("Gantry to the back", "Y", 0.0, -0.80, 4.0, "Y: the gantry runs 800 mm along the bed"),
    ("Carriage to the right", "X", 0.0, 0.75, 4.0, "X: the carriage runs 750 mm along the beam"),
    ("Head down", "Z", 0.0, -0.18, 2.0, "Z: the spindle goes down 180 mm"),
    ("Carousel one pocket", "Carousel", 0.0, math.radians(90), 2.0, "The tool carousel turns one pocket (90°)"),
]
POSITIONS = {"Home": {}, "Over stock": {"Z": -0.10},
             "Back left": {"X": -0.80, "Y": -0.80}, "Front right": {"X": 0.75, "Y": 0.35}}
MACHINE_ZERO = {"X": -0.85, "Y": -0.85, "Z": 0.0, "Carousel": 0.0}   # the reference point at the axes' low ends


def joint_fields():
    """The prototype's live fields: {x} {y} {z} mm and {c} ° of the gantry's joints at the frame shown."""
    from fresing_render.blender import callouts, joints
    from fresing_render.core import callouts as C
    for k in ("x", "y", "z"):
        C.FIELDS[k] = (k, "{:.1f}")
    C.FIELDS["c"] = ("c", "{:.1f}")
    plain = callouts.live_values

    def live(scene, part):
        out = dict(plain(scene, part))
        for k, n in (("x", "X"), ("y", "Y"), ("z", "Z")):
            out[k] = joints.get_value(joints.find(scene, n)) * 1000.0
        out["c"] = math.degrees(joints.get_value(joints.find(scene, "Carousel")))
        return out
    callouts.live_values = live


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--scale", type=float, default=0.25, help="the clips' size: this x Full HD")
    p.add_argument("--clips", type=int, default=1, help="render this many clips whole (the rest: frame time only)")
    p.add_argument("--full-frames", type=int, default=3, help="frames of one clip at the real Draft size, timed")
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    import bpy

    from fresing_render.blender import animation, callouts, cameras, joints, lead_motions, queue, states
    from fresing_render.core import lead_motions as core
    t0 = time.perf_counter()
    sc, ob = set_up_model(bpy)
    for j in sc.fresing.joints:
        lo, hi = LIMITS[j.name]
        j.use_limits = True
        if j.kind == "SLIDE":
            j.slide_min, j.slide_max = lo, hi
        else:
            j.rot_min, j.rot_max = lo, hi
    bpy.ops.fresing.light_look(look="PRODUCT")
    cam = cameras.add_camera(sc, "ISO", 50.0, "Catalogue view")
    sc.camera = cam
    shot = states.save_shot(sc, "Catalogue start")
    for name, jn, v0, v1, secs, desc in FUNCTIONS:
        lead_motions.add(sc, name, [core.Row(jn, v0, v1)], seconds=secs, description=desc)
    joint_fields()
    spindle = ob("SPINDLE")
    bpy.context.view_layer.update()
    tip = spindle.matrix_world.translation
    lab = callouts.add(sc, spindle, (tip.x, tip.y - 0.06, tip.z + 0.05),
                       text="X {x} mm  Y {y} mm\nZ {z} mm  C {c}°")
    anims = []
    for lm in sc.fresing.lead_motions:
        an = sc.fresing.animations.add()
        an.name, an.tail, an.fps, an.start_shot = lm.name, 0.5, "25", shot.name
        an.quality, an.out_resolution, an.out_format, an.fin_captions = "draft", "preview", "presentation", True
        lead_motions.add_step(sc, an, lm, 0.0, 100.0, label=lm.description or lm.name)
        lead_motions.add_step(sc, an, lm, 100.0, 0.0)
        anims.append(an.name)
    for name in anims:                                   # the queue, in one go
        queue.add_job(sc, "ANIMATION", animation=name, quality="draft")
    setup_s = time.perf_counter() - t0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, "gantry_catalogue.blend"))
    res = {"setup_s": round(setup_s, 1), "queue_jobs": len(sc.fresing.queue), "clips": []}

    def progress(pct, msg):
        pass
    for i, name in enumerate(anims):
        an = sc.fresing.animations[name]
        info = animation.bake(sc, an)
        frames = info["frames"]
        row = {"function": name, "frames": frames, "seconds": round(frames / 25.0, 2)}
        if i < a.clips:
            t = time.perf_counter()
            mp4 = queue.render_animation(sc, {"animation": name, "out_dir": a.out, "id": f"c{i}", "quality": "draft",
                                              "scale": a.scale}, progress, lambda: False)
            row["small_clip_s"] = round(time.perf_counter() - t, 1)
            row["small_clip"] = os.path.basename(mp4)
            row["small_size"] = f"{sc.render.resolution_x}x{sc.render.resolution_y}"
            shutil.copy(mp4, os.path.join(a.out, f"clip_{i}.mp4"))
        if i == 0 and a.full_frames:
            t = time.perf_counter()
            queue.render_animation(sc, {"animation": name, "out_dir": a.out, "id": "full", "quality": "draft",
                                        "piece": [frames // 2, frames // 2 + a.full_frames - 1]},
                                   progress, lambda: False)
            row["draft_full_size"] = f"{sc.render.resolution_x}x{sc.render.resolution_y}"
            row["draft_full_s_per_frame"] = round((time.perf_counter() - t) / a.full_frames, 2)
        res["clips"].append(row)
    # step B: the export, from what the project holds
    import importlib
    export = importlib.import_module("export_plc")
    axes = {}
    for j in sc.fresing.joints:
        lo, hi = joints.limits(j)
        axes[j.name] = {"kind": j.kind, "min": lo, "max": hi, "machine_zero": MACHINE_ZERO[j.name]}
    funcs = [{"name": lm.name, "seconds": lm.seconds, "description": lm.description,
              "rows": [{"joint": r.joint, "v0": r.v0, "v1": r.v1, "start": r.start, "end": r.end, "easing": r.easing}
                       for r in lm.rows]} for lm in sc.fresing.lead_motions]
    res["export"] = [os.path.basename(x) for x in export.write(os.path.join(a.out, "export"), "Test gantry", axes, funcs,
                                                                POSITIONS)]
    with open(os.path.join(a.out, "catalogue.json"), "w") as fh:
        json.dump(res, fh, indent=1)
    print(json.dumps(res, indent=1))
    os._exit(0)


if __name__ == "__main__":
    main()
