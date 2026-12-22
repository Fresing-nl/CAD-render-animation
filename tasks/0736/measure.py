"""Task 0736: the example workshop round the test mill ("mill") and a hall of 60 x 30 m ("hall") as 3D pages.

    ~/venv/bin/python tasks/0736/measure.py <out folder> [mill|hall|plain ...] [--light]     (plain: the mill alone)

Prints page KB, .glb KB, triangles, parts, pictures and export seconds; writes <out>/<set>.html / .glb / .json."""
import json
import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def scene(which: str):
    from fresing_render.blender import maker_doors, maker_doors_motion, maker_workshop as MW, workspaces
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MW.forget()
    sc.fresing.out_folder = OUT
    bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "fresing_render", "data", "test_mill.step"), quality="normal")
    if which == "mill":
        maker_doors.set_up_test(sc)
    elif which == "hall":
        ws = W.rectangle(60.0, 30.0, eaves=8.0, doors=False)
        ws.add_opening("wAB", 15.0, "roller", width=5.0, height=5.0)
        ws.add_opening("wAB", 45.0, "sectional", width=5.0, height=5.0)
        MW.new_from(sc, ws)
        MW.place_machine(sc, *MW.room_middle(sc))
        maker_doors_motion.open_doors(sc)
    bpy.context.view_layer.update()
    return sc


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1])
    names = [a for a in sys.argv[2:] if not a.startswith("--")] or ["plain", "mill", "hall"]
    os.makedirs(OUT, exist_ok=True)
    fresing_render.register()
    from fresing_render.blender import web3d
    for name in names:
        sc = scene(name)
        t = time.perf_counter()
        job = web3d.Job(sc, os.path.join(OUT, name + ".glb"), light="SOFT" if "--light" in sys.argv else "LIVE",
                        hide_names=False, light_quality="DRAFT")
        r = job.run()
        row = {"set": name, "page_KB": r["page_bytes"] // 1000, "glb_KB": r["size"] // 1000, "tris": r["triangles"],
               "parts": r["parts"], "pictures": r["textures"], "s": round(time.perf_counter() - t, 1), "text": r["text"]}
        print(json.dumps(row), flush=True)
        json.dump(row, open(os.path.join(OUT, name + ".json"), "w"))
