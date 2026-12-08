"""Task 0577: the public demo "Vessel in a wind park" (the ship with her own deck crane, the park, the sea – public
since task 0247) made with the app of v0.2.403, then drafts of its saved scenes.

    ~/venv/bin/python tasks/0577/demo_draft.py <app folder> <out folder> make
    ~/venv/bin/python tasks/0577/demo_draft.py <app folder> <out folder> render <shot name> <id> [frame] [weather] [ocean]
"""
import json
import os
import sys
import time

APP, OUT, WHAT = sys.argv[1:4]
sys.path.insert(0, APP)
import bpy  # noqa: E402
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import demo, render, states, weather  # noqa: E402

info = os.path.join(OUT, "demo.json")
if WHAT == "make":
    t0 = time.time()
    folder = os.path.join(OUT, "Demo")
    out = demo.build_project(folder, "0.2.403", small=False)
    out = {k: (v if isinstance(v, (str, int, float, list, dict)) else str(v)) for k, v in dict(out).items()}
    out["total_s"] = round(time.time() - t0)
    json.dump(out, open(info, "w"), indent=1, default=str)
    print("MADE", json.dumps(out, default=str)[:1500])
    sys.exit(0)
made = json.load(open(info))
path = made.get("project") or made.get("path") or made.get("file")
bpy.ops.wm.open_mainfile(filepath=path)
sc = bpy.context.scene
s = sc.fresing
print("SHOTS", [x.name for x in s.shots], "ANIMS", [a.name for a in s.animations], "SCENES", [x.name for x in bpy.data.scenes])
if WHAT == "list":
    sys.exit(0)
shot, sid = sys.argv[4], sys.argv[5]
frame = int(sys.argv[6]) if len(sys.argv) > 6 and sys.argv[6] != "-" else None
wx = sys.argv[7] if len(sys.argv) > 7 and sys.argv[7] != "-" else ""
ocean = sys.argv[8] if len(sys.argv) > 8 and sys.argv[8] != "-" else ""
print("shot", states.apply_shot(sc, shot))
if wx:
    s.weather.enabled = True
    weather.use_preset(sc, wx)
if ocean:
    s.sea.type = ocean
if frame is not None:
    sc.frame_set(frame)
s.out_format = "custom"
s.out_custom_w, s.out_custom_h = 2560, 1440
s.use_gpu = False
t1 = time.time()
r = render.render_still(sc, s, "draft", filepath=os.path.join(OUT, f"{sid}.png"))
print("DRAFT", sid, round(time.time() - t1), r["size"])
