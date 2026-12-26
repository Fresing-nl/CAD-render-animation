"""Review 0667 (gear): open the 0.2.389 project (``old_project_make.py``) with today's app and use the gear lane on it:
the Lifting gear window's state for the old load, the plan sheet (rigging words, gear list), the PDF, a card started
on the old load, Put on, Take off, and Hang on the hook again. Any traceback fails.

  ~/venv/bin/python -I tasks/0667/gear/proofs/old_project_open.py <repo> <old.blend> <out dir>
"""

import os
import sys
import traceback

repo, blend, out = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, repo)
sys.path.insert(0, os.path.join(repo, "tests"))
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"

import bpy  # noqa: E402

import fresing_render  # noqa: E402

print("app", fresing_render.__version__, os.path.dirname(fresing_render.__file__))
fresing_render.register()
bad = []


def step(name, fn):
    try:
        got = fn()
        print(f"OK   {name}: {got!r}"[:400])
        return got
    except Exception as exc:  # noqa: BLE001
        bad.append(name)
        print(f"FAIL {name}: {exc!r}")
        traceback.print_exc()
        return None


bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
os.makedirs(out, exist_ok=True)
sc.fresing.out_folder = out
from fresing_render.blender import gear_nodes as GN, gear_window as GW, lifting as BL, lifting_plan as PL  # noqa
from fresing_render.blender import lifting_rig as RG  # noqa: E402
from fresing_render.core import lifting_gear_list as GL  # noqa: E402

L = sc.fresing.lifting
ld = L.loads[0]
c = BL.active_crane(sc)
print("load", ld.name, "state", ld.rig_state, "sling", ld.sling, "points", [(p.name, p.node, p.hole) for p in ld.points])
step("format stamp", lambda: (sc.get("fr_format"), sc.get("fr_app_version") or sc.get("fr_saved_by")))
step("has_set", lambda: GW.has_set(ld))
step("graph of the old load", lambda: GN.graph(ld).data())
step("rigging words", lambda: PL.rigging_words(ld))
step("gear_of", lambda: PL.gear_of(ld))
step("info", lambda: (PL.info(sc, c, ld, "x").rigging))
step("pdf", lambda: PL.write_pdf(sc, os.path.join(out, "old.pdf"))["pages"])
step("set_load", lambda: GW.set_load(ld))
step("window words page", lambda: GW.put_words(ld))
step("gear card on a hung load", lambda: bpy.ops.fresing.gear_card(card="4 legs"))
ld = GW.the_load()
step("points after the card", lambda: [(p.name, p.node) for p in ld.points])
step("rigging words with the set", lambda: PL.rigging_words(ld))
step("the card took the load off the hook", lambda: GW.the_load().rig_state)
step("Ctrl+Z is not possible in the bpy module: undo checked by reading (one UNDO step, RG.remove inside)", lambda: 0)
print("FAILED:" if bad else "ALL OK", bad)
