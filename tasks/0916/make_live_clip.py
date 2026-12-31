"""Task 0916b: the clip for the owner's OK – left what is seen while somebody drives, right the film that Build makes of it (made keys;
rendered on the processor).

    ~/venv/bin/python tasks/0916/make_live_clip.py car|crane live|film <out folder> [step]     (pictures as PNG, keys.json)
    ~/venv/bin/python tasks/0916/make_live_clip.py join <out folder> <clip.mp4>
"""
import json
import math
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
FPS = 25
KEYS = {"car": [(2.6, "UP"), (0.6, "UP", "LEFT"), (0.8, "UP", "RIGHT"), (0.4, "UP", "LEFT"), (1.6, "UP"), (1.4, "SPACE"), (1.0, "LEFT"), (1.2, "RIGHT")],
        "crane": [(2.0, "UP"), (2.0, "UP", "Q"), (2.0, "UP", "E"), (1.4, "UP", "LEFT"), (1.6, "SPACE")]}


def make(what, which, out, step):
    import numpy as np
    import test_vehicle_live_app as T
    from fresing_render.blender.tour_sets.vehicle_ride import side_camera
    bpy = T.bpy
    T.fresing_render.register()
    scene, ob, rig = T.fresh("car" if what == "car" else "crab")
    bpy.ops.fresing.light_look(look="PRODUCT")
    if what == "car":
        T.TR.ground(scene)
        floor = T.mesh("yard", [(x, y, 0.0) for x in (-60, 120) for y in (-60, 60)], [(0, 2, 3, 1)])
        m = bpy.data.materials.new("yard")
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.16, 0.165, 0.17, 1.0)
        floor.data.materials.append(m)
    else:
        road = T.mesh("road", [(x, y, 0.0) for x in (-40, 90) for y in (-25, 25)], [(0, 2, 3, 1)])
        lines = [(x, y, 0.004) for k in range(33) for x in (-40.0 + 4 * k, -38.0 + 4 * k) for y in (-6.0, -5.8)]
        dash = T.mesh("lines", lines, [(i, i + 2, i + 3, i + 1) for i in range(0, len(lines), 4)])
        for o, c in ((road, (0.10, 0.105, 0.11)), (dash, (0.8, 0.8, 0.78))):
            m = bpy.data.materials.new(o.name)
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*c, 1.0)
            o.data.materials.append(m)
    bpy.context.view_layer.update()
    eye, to, lens = ((4.6, -6.2, 1.7), (0.6, 0.0, 0.55), 30.0) if what == "car" else ((13.0, -14.0, 4.2), (0.5, 0.0, 1.3), 28.0)

    class B:
        pass
    b = B()
    b.scene = scene
    cam = side_camera(b, "Clip", eye, to, lens)
    r = scene.render
    r.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = 5, True, "CPU"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 480, 300, 100
    r.image_settings.file_format, r.use_persistent_data = "PNG", True
    keys = {}

    def shoot(f):
        P = np.array(rig.top.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world, float)[:3, 3]
        cam.location = P[0] + eye[0], P[1] + eye[1], eye[2]
        scene.camera = cam
        r.filepath = os.path.join(out, f"{what}_{which}_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
    live = T.L.Live(scene, ob, real=True)
    for seconds, *held in KEYS[what]:
        for i in range(int(round(seconds * 50))):
            live.tick(held, held if i == 0 else (), 0.02)
            f = live.seconds * FPS
            if abs(f - round(f)) < 1e-4 and round(f) % step == 0:
                keys[int(round(f))] = [held, round(live.speed * 3.6, 1)]
                if which == "live":
                    bpy.context.view_layer.update()
                    shoot(int(round(f)))
    json.dump(keys, open(os.path.join(out, f"{what}_keys.json"), "w"))
    if which == "film":
        item, _said = live.keep()
        T.film(scene, item)
        for f in keys:
            if 1 + f <= scene.frame_end:
                scene.frame_set(1 + f)
                shoot(f)


def join(out, clip):
    names = {"UP": "Up", "DOWN": "Down", "LEFT": "Left", "RIGHT": "Right", "SPACE": "Space", "Q": "Q", "E": "E"}
    n = 0
    os.makedirs(os.path.join(out, "both"), exist_ok=True)
    step = 1
    for what in ("car", "crane"):
        keys = json.load(open(os.path.join(out, f"{what}_keys.json")))
        fs = sorted(int(f) for f in keys)
        step = fs[1] - fs[0]
        last = None
        for f in fs:
            a, c = (os.path.join(out, f"{what}_{w}_{f:04d}.png") for w in ("live", "film"))
            if not os.path.exists(a):
                continue
            c = c if os.path.exists(c) else last
            last = c
            held, kmh = keys[str(f)]
            cmd = ["convert", "(", a, c, "+append", ")", "-gravity", "NorthWest", "-fill", "white", "-pointsize", "17",
                   "-annotate", "+12+8", "While you drive", "-annotate", "+492+8", "The film after Build && play".replace("&&", "&"),
                   "-pointsize", "14", "-annotate", "+12+30", f"{kmh:.0f} km/h"]
            shown = ("UP", "LEFT", "RIGHT", "SPACE") + (("Q", "E") if what == "crane" else ())
            for i, k in enumerate(shown):
                x = 12 + 62 * i
                cmd += ["-fill", "#7fd069" if k in held else "#333333", "-draw", f"roundrectangle {x},268 {x + 56},290 4,4",
                        "-fill", "black" if k in held else "white", "-annotate", f"+{x + 8}+271", names[k]]
            subprocess.run([*cmd, os.path.join(out, "both", f"{n:04d}.png")], check=True)
            n += 1
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS / step), "-i", os.path.join(out, "both", "%04d.png"), "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-crf", "25", "-movflags", "+faststart", clip], check=True)
    print(n, "pictures", math.ceil(os.path.getsize(clip) / 1024), "KB")


if sys.argv[1] == "join":
    join(sys.argv[2], sys.argv[3])
else:
    os.makedirs(sys.argv[3], exist_ok=True)
    make(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 1)
