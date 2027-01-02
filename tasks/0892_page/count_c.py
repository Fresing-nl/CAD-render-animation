"""Task 0892c: triangles of every boat on the page at the four levels -> c/triangles.json.    ~/venv/bin/python tasks/0892_page/count_c.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import bpy  # noqa: E402,F401

from fresing_render.core import boats as C  # noqa: E402
from fresing_render.core.boats import bake  # noqa: E402

if __name__ == "__main__":
    out = []
    for b in json.load(open(os.path.join(HERE, "c", "boats.json"))):
        d = C.design(b["id"])
        sp = C.new(d.kind, design=b["id"])
        out.append((f"{b['label']}, {d.size(sp).length:.1f} m", *(f"{bake.triangles(bake.model(sp, k)):,}" for k in ("close", "near", "light", "far"))))
        print(out[-1], flush=True)
    json.dump(out, open(os.path.join(HERE, "c", "triangles.json"), "w"), indent=1)
