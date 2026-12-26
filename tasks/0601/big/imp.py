"""imp.py <step> <out.blend>: a new project, the STEP imported at Draft with the app's importer, saved.
Writes <out>.import.json (times, counts, the sub-assemblies with their part counts)."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app
import bpy
STEP, OUT = sys.argv[1], sys.argv[2]
app.start()
from fresing_render.blender import build, logic, workspaces, prefs as fr_prefs
bpy.ops.wm.read_homefile(use_empty=True)
scene = bpy.context.scene
workspaces.use_all(scene)
p = fr_prefs.get()
if p:
    p.default_template = ""
t0 = time.time()
res = bpy.ops.fresing.import_step(filepath=STEP, quality="draft")
t_import = time.time() - t0
if res != {"FINISHED"}:
    raise SystemExit(f"the import returned {res}: {scene.fresing.last_message}")
scene = bpy.context.scene
print("import", round(t_import, 1), "s  rss", app.rss_gb(), "GB", flush=True)
root = build.model_roots(scene)[0]
tree = logic.Tree(scene)
kids = {}
parts = sum(1 for _ in build.iter_parts(scene))
subs = []


def count(ob, depth):
    n = 0
    for c in tree.children(ob):
        k = c.get(build.PROP_KIND)
        if k == "part":
            n += 1
        elif k == "assembly":
            n += count(c, depth + 1)
    if ob.get(build.PROP_KIND) == "assembly":
        par = build.logical_parent(ob)
        subs.append({"name": ob.name, "parts": n, "depth": depth, "parent": par.name if par else ""})
    return n


import sys as _s
_s.setrecursionlimit(10000)
total = count(root, 0)
t0 = time.time()
bpy.ops.wm.save_as_mainfile(filepath=OUT, check_existing=False)
t_save = time.time() - t0
tris = sum(len(o.data.loop_triangles) if False else len(o.data.polygons) for o in build.iter_parts(scene))
info = {"step": STEP, "blend": OUT, "import_s": round(t_import, 1), "save_s": round(t_save, 1),
        "objects": len(bpy.data.objects), "parts": parts, "meshes": len(bpy.data.meshes),
        "subassemblies": sum(1 for s in subs if s["name"] != root.name), "root": root.name,
        "faces_placed": tris, "rss_gb_after_save": app.rss_gb(), "file_mb": round(os.path.getsize(OUT) / 1e6, 1),
        "step_mb": round(os.path.getsize(STEP) / 1e6, 1), "subs": sorted(subs, key=lambda s: -s["parts"])}
with open(os.path.splitext(OUT)[0] + ".import.json", "w") as fh:
    json.dump(info, fh, indent=1)
print({k: v for k, v in info.items() if k != "subs"}, flush=True)
