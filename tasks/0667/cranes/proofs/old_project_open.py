"""0667 cranes: open the 0.2.455 project (old_project_make.py) with today's app: load handlers, the ground button, the
live rows, a multi-crane lift added, proposed, checked, its sheets written. Prints each step; a traceback = a finding.
  ~/venv/bin/python tasks/0667/cranes/proofs/old_project_open.py <old.blend> <out dir>"""
import os
import sys
import traceback

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
import bpy  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import lifting, lifting_multi as ML, lifting_path as LP, lifting_plan as PL  # noqa: E402
from fresing_render.blender import lifting_zones as LZ, ui_lifting_multi as UI, lead_motions as LMA  # noqa: E402
from fresing_render.core import lifting_multi as MM  # noqa: E402

bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
sc = bpy.context.scene
sc.fresing.out_folder = sys.argv[2]
os.makedirs(sys.argv[2], exist_ok=True)
L = lifting.plan(sc)
steps = []


def step(name, f):
    try:
        r = f()
        steps.append((name, "ok", r))
    except Exception as e:  # noqa: BLE001
        steps.append((name, "TRACEBACK", f"{type(e).__name__}: {e}"))
        traceback.print_exc()


step("show_ground after open", lambda: L.show_ground)
step("multi_lifts after open", lambda: len(L.multi_lifts))
step("ground button", lambda: bpy.ops.fresing.lifting_ground())
step("live rows", lambda: bool(LP.bar_numbers(sc)))
step("drawing", lambda: LZ.drawing(sc) is not None)
ld = L.loads[0]
c1, c2 = list(L.cranes)


def make():
    it = ML.add(sc, ld, [c1, c2], "Beam in tandem")
    ML.hold(it, ld.points[0].name, c1.name)
    ML.hold(it, ld.points[1].name, c2.name)
    lift = ML.core_lift(sc, it, with_motions=False)
    pr = ML.propose(sc, it, MM.tandem_poses(lift, lift_by=1.5, travel=(0.0, 3.0), set_down=0.5))
    return pr.problems


step("add + propose", make)
step("check", lambda: [e.name for e in ML.check(sc, L.multi_lifts[0]).events])
step("share bars", lambda: UI.rows(sc, L.multi_lifts[0], 50.0))
step("sheets", lambda: (setattr(L, "load_index", 0), PL.write_pdf(sc, os.path.join(sys.argv[2], "p.pdf"))["per_file"])[1])
for s in steps:
    print(" | ".join(str(x) for x in s))
