"""Task 0737: page size and export time of the crane, the example workshop round the mill and the 25k ship.

    FR_SRC=<repository to measure> ~/venv/bin/python tasks/0737/measure.py <out folder> [crane|mill|ship ...] [--size 1024]

One JSON line per set; writes <out>/<set>.html / .glb / .json. The ship is made once in <out>/../ship25.step."""
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.environ.get("FR_SRC") or os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tasks", "0736"))
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import fresing_render  # noqa: E402
import measure as M36  # noqa: E402


def scene(which: str, out: str):
    if which == "mill":
        M36.OUT = out
        return M36.scene("mill")
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    sc.fresing.out_folder = out
    path = os.path.join(ROOT, "fresing_render", "data", "test_crane_a.step")
    if which == "ship":
        path = os.path.join(os.path.dirname(out), "ship25.step")
        if not os.path.exists(path):
            subprocess.run([sys.executable, os.path.join(ROOT, "fresing_render", "pccheck", "stress_ship.py"), path,
                            "--size", "25k"], check=True)
    bpy.ops.fresing.import_step(filepath=path, quality="draft" if which == "ship" else "normal")
    bpy.context.view_layer.update()
    return sc


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1])
    size = int(sys.argv[sys.argv.index("--size") + 1]) if "--size" in sys.argv else 1024
    names = [a for a in sys.argv[2:] if a in ("crane", "mill", "ship")] or ["crane", "mill", "ship"]
    os.makedirs(OUT, exist_ok=True)
    fresing_render.register()
    from fresing_render.blender import web3d
    for name in names:
        sc = scene(name, OUT)
        t = time.perf_counter()
        r = web3d.Job(sc, os.path.join(OUT, name + ".glb"), size=size, light="LIVE", hide_names=False).run()
        row = {"set": name, "size": size, "page_KB": r["page_bytes"] // 1000, "glb_KB": r["size"] // 1000,
               "parts": r["parts"], "pictures": r["textures"], "s": round(time.perf_counter() - t, 1),
               "sizes": r.get("looks_sized")}
        print(json.dumps(row), flush=True)
        json.dump(row, open(os.path.join(OUT, name + ".json"), "w"))
