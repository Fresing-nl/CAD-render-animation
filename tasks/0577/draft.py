"""Task 0577: one draft picture of a proposed scene, made with the real app (Blender as a Python module).

    ~/venv/bin/python tasks/0577/draft.py <app folder (a checkout of v0.2.403)> <scene id> <out folder>

The scene is built the way a kit change would build it (report, "The kit change"): the app's own test-tour project of
the set (``tour.build_all(only=)``), the stop's Go (``tour.apply``: its saved scene / animation at its moment), then
the kit's own steps – light look, surroundings, weather preset – and a camera, rendered with Cycles on the processor
at draft quality: 2560 x 1440 at 50 % = 1280 x 720, 48 samples (the framing of a 2560 px pitch copy).
"""
import json
import os
import sys
import time

APP, SCENE_ID, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, APP)
HERE = os.path.dirname(os.path.abspath(__file__))
SCENES = json.load(open(os.path.join(HERE, "scenes.json"), encoding="utf-8"))
spec = SCENES[SCENE_ID]

import bpy  # noqa: E402
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import animation, cameras, tour, weather  # noqa: E402

log = {"scene": SCENE_ID, "app": fresing_render.bl_info.get("version") if hasattr(fresing_render, "bl_info") else ""}
t0 = time.time()
folder = os.path.join(OUT, "build", SCENE_ID)
out = tour.build_all(folder, "0.2.403", only=(spec["set"],))
if out["errors"]:
    raise SystemExit(f"build failed: {out['errors']}")
tour.open_set(folder, "0.2.403", spec["set"])
log["build_s"] = round(time.time() - t0, 1)
sc = bpy.context.scene
s = sc.fresing
warn = []
if spec.get("stop"):
    st = tour.find(spec["stop"])
    warn += tour.apply(st, sc)
if spec.get("animation"):
    a = s.animations.get(spec["animation"])
    s.animations_index = list(s.animations).index(a)
    animation.bake(sc, a)
if spec.get("at") is not None:
    f0, f1 = sc.frame_start, sc.frame_end
    sc.frame_set(int(round(f0 + (f1 - f0) * float(spec["at"]))))
if spec.get("frame") is not None:
    sc.frame_set(int(spec["frame"]))
for name in spec.get("hide", []):
    for ob in sc.objects:
        if ob.name.startswith(name):
            ob.hide_render = True
if spec.get("look"):
    bpy.ops.fresing.light_look(look=spec["look"])
if spec.get("surroundings"):
    s.env_detail = "DETAILED"
    s.background = spec["surroundings"]
if spec.get("weather"):
    s.weather.enabled = True
    weather.use_preset(sc, spec["weather"])
if spec.get("ocean"):
    try:
        s.sea.type = spec["ocean"]
    except Exception as exc:  # noqa: BLE001
        warn.append(f"ocean: {exc}")
try:
    from fresing_render.blender import marine_looks
    marine_looks.sync(sc)
except Exception:  # noqa: BLE001
    pass
cam = spec.get("camera", "stop")
if cam != "stop":
    if cam.startswith("shot:"):
        from fresing_render.blender import states
        warn += states.apply_shot(sc, cam[5:]) or []
    else:
        c = cameras.add_camera(sc, cam, lens=float(spec.get("lens", 50)), name=f"Draft {cam}",
                               margin=cameras.SPACE.get(spec.get("space", "NORMAL"), 1.06))
        sc.camera = c
if spec.get("at") is not None or spec.get("frame") is not None:      # the moment again (a shot may move it)
    if spec.get("frame") is not None:
        sc.frame_set(int(spec["frame"]))
    else:
        sc.frame_set(int(round(sc.frame_start + (sc.frame_end - sc.frame_start) * float(spec["at"]))))
if spec.get("prepare"):                    # milling + coolant liquid worked out as the render queue does
    from fresing_render.blender import liquid, machining
    machining.prepare(sc)
    if liquid.asked(sc):
        log["liquid"] = str(liquid.bake_now(sc))[:200]
        liquid.show(sc)
s.out_format = "custom"
s.out_custom_w, s.out_custom_h = 2560, 1440
s.use_gpu = False
bpy.context.view_layer.update()
t1 = time.time()
from fresing_render.blender import render  # noqa: E402
png = os.path.join(OUT, f"{SCENE_ID}.png")
info = render.render_still(sc, s, "draft", filepath=png)
log.update(render_s=round(time.time() - t1, 1), size=info["size"], frame=sc.frame_current,
           frames=[sc.frame_start, sc.frame_end], camera=sc.camera.name if sc.camera else "",
           parts=sum(1 for o in sc.objects if o.type == "MESH"), warnings=[str(w) for w in warn][:6],
           animations=[a.name for a in s.animations])
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "build", f"{SCENE_ID}.blend"), copy=True)
json.dump(log, open(os.path.join(OUT, f"{SCENE_ID}.json"), "w"), indent=1)
print("DRAFT", json.dumps(log))
