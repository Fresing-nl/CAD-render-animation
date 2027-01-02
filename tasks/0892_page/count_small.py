"""Task 0892f: triangles per level and the three sizes of every type -> f/numbers.json.   ~/venv/bin/python tasks/0892_page/count_small.py [design …]"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", ".."), os.path.join(HERE, "..", "..", "tests")]
import bpy  # noqa: F401
from fresing_render.core import boats as C
from fresing_render.core.boats import bake, ship_frame as F
from test_boat_small_craft import BOATS
f = os.path.join(HERE, "f", "numbers.json")
part = f"{f}.{os.getpid()}"
out = {}
for i in sys.argv[1:] or BOATS:
    a, c, _s, _m, (heavy, _e) = BOATS[i]
    sp = C.new("small", design=i)
    full = C.change(sp, length=float(c), **heavy)
    whole = F.FRAME.layout(sp).type.whole if hasattr(F.FRAME.layout(sp), "type") else None
    most = dict(zip(("close", "near", "light"), whole or (200000, 80000, 8000)), far=400)
    tri = {t: [bake.triangles(bake.model(sp, lv)), bake.triangles(bake.model(full, lv)), most[lv]] for t, lv in (("Close-up", "close"), ("Normal", "near"), ("Light", "light"), ("Far", "far"))}
    sizes = []
    for q in (sp, C.change(sp, length=float(a)), C.change(sp, length=float(c))):
        g = F.FRAME.layout(q).figures()
        sizes.append([round(g["length"], 2), round(g["beam"], 2), round(g["draught"], 2), round(g["weight"], 2)])
    out[i] = {"triangles": tri, "sizes": [sizes[1], sizes[0], sizes[2]]}
json.dump(out, open(part, "w"))
