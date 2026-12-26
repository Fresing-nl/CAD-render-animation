"""Task 0892b: triangles per level -> b/numbers.json (keeps the text of the independent look that is in it)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", ".."))
import bpy  # noqa: F401
from fresing_render.core import boats as C
from fresing_render.core.boats import bake
f = os.path.join(HERE, "b", "numbers.json")
n = json.load(open(f)) if os.path.exists(f) else {"review": ""}
sp = C.new("ctv", design="ctv_long_foredeck_2")
full = C.change(sp, length=28.0, load="work_container", cranes=[["work_crane", {"stand": q}] for q in ("port", "starboard")])
n["triangles"] = {t: [bake.triangles(bake.model(sp, lv)), bake.triangles(bake.model(full, lv)), most]
                  for t, lv, most in (("Close-up", "close", 200000), ("Normal", "near", 80000), ("Light", "light", 8000), ("Far", "far", 400))}
sp = C.new("small", design="work_boat_2")
full = C.change(sp, length=20.0, load="work_container", cranes=[["work_crane", {"stand": q}] for q in ("port", "starboard")])
n["work"] = {t: [bake.triangles(bake.model(sp, lv)), bake.triangles(bake.model(full, lv)), most]
             for t, lv, most in (("Close-up", "close", 200000), ("Normal", "near", 80000), ("Light", "light", 8000), ("Far", "far", 400))}
json.dump(n, open(f, "w"), indent=0)
print(n["triangles"], n["work"])
