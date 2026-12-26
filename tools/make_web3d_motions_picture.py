"""Task 0730: the guide picture docs/img/web3d_motions.png – the crane's web page with the Motions panel open.

    ~/venv/bin/python tools/make_web3d_motions_picture.py [out.png]      (default: docs/img/web3d_motions.png)

The test crane with its Film built and the tour's three lead motions ("Boom up and out", "Boom up", "Trolley out"),
saved as a web 3D page (light Live: no bake) and shown in headless Chromium at 800 x 512 (Linux, software GL), the Motions
button clicked. Needs the venv's bpy and node + Playwright (tools/web_player_probe.js). Test models only."""
import json
import math
import os
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import fresing_render  # noqa: E402
from fresing_render.blender import lead_motions, tour, web3d, web3d_film  # noqa: E402
from fresing_render.core import lead_motions as lm  # noqa: E402

out_png = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "docs", "img", "web3d_motions.png"))
tmp = tempfile.mkdtemp()
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc = bpy.context.scene
sc.fresing.out_folder = tmp
assert bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests", "data", "test_crane_a.step"), quality="draft") == {"FINISHED"}
web3d_film.set_up_test(sc, extras=False)
D = math.radians
lead_motions.add(sc, "Boom up and out", [lm.Row("Boom", 0.0, D(30), 0, 60), lm.Row("Trolley", 0.0, tour.TROLLEY_RUN, 40, 100, "LINEAR")],
                 description="The boom goes up, then the trolley runs out")
lead_motions.add(sc, "Boom up", [lm.Row("Boom", 0.0, D(35))], seconds=3.0)
lead_motions.add(sc, "Trolley out", [lm.Row("Trolley", 0.0, tour.TROLLEY_RUN, easing="LINEAR")], seconds=3.0)
for x in sc.fresing.lead_motions:
    x["position"] = 0.0
sc.frame_set(sc.frame_start + 30)
res = web3d.export(sc, os.path.join(tmp, "crane.glb"), size=256, animation=True, light="LIVE")
steps = [{"wait": 4000}, {"click": "#fr-motions .fr-mbtn"}, {"wait": 2500}, {"shot": out_png}]
r = subprocess.run(["node", os.path.join(ROOT, "tools", "web_player_probe.js"), res["html"], json.dumps(steps),
                    "--size=" + os.environ.get("SIZE", "1000x640"), "--query=soft=0"], capture_output=True, text=True, timeout=300)
print(r.stdout.strip().splitlines()[-1][:300] if r.stdout.strip() else r.stderr[-500:])
