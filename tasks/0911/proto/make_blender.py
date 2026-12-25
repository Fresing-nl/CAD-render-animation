"""What only Blender's side of the app can hand over, through the app's own web 3D export (looks baked into pictures).
  ~/venv/bin/python make_blender.py hall|crane|hoses <out>
hall  = the workshop generator's hall "machine, M, number 217" + its doors' joints; crane = the test crane's film (5 s, clips);
hoses = the test hoses with a motion. Writes <what>.glb and <what>.joints.json."""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [REPO, os.path.join(REPO, "tests")]
import bpy
import addon_utils

what, out = sys.argv[1], os.path.abspath(sys.argv[2])
os.makedirs(out, exist_ok=True)
import fresing_render
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import web3d
from fresing_render.core import web3d as core
sc = bpy.context.scene
sc.fresing.out_folder = out
t0 = time.time()
kw = {"animation": False}
if what == "hall":
    from fresing_render.blender import maker_workshop as MW, maker_doors_motion
    from fresing_render.core import workshop_gen as G
    MW.new_from(sc, G.make("machine", "M", 217).ws)
    maker_doors_motion.open_doors(sc)
elif what == "crane":
    from fresing_render.blender import web3d_film
    bpy.ops.fresing.import_step(filepath=os.path.join(REPO, "tests/data/test_crane_a.step"), quality="normal")
    web3d_film.set_up_test(sc, extras=False)
    kw["animation"] = True
else:
    from fresing_render.blender import flex
    bpy.ops.fresing.import_step(filepath=os.path.join(REPO, "tests/data/test_flex_hoses_a.step"), quality="normal")
    flex.set_up_test_hoses(sc)
bpy.context.view_layer.update()
made = time.time() - t0
t0 = time.time()
r = {}
for name, small in ((what, False), (what + "_packed", True)):
    if small and what == "hall":
        continue
    job = web3d.Job(sc, os.path.join(out, name + ".glb"), size=1024, light="LIVE", hide_names=False, compress=small, faces=False, **kw)
    res = job.run()
    r[name] = {k: res.get(k) for k in ("path", "triangles", "parts", "bent", "seconds")}
    r[name]["bytes"] = os.path.getsize(res["path"])
    doc, _b = core.read_glb(open(res["path"], "rb").read())
    r[name].update(ext=doc.get("extensionsUsed"), required=doc.get("extensionsRequired"), clips=[a.get("name") for a in doc.get("animations", [])], materials=len(doc["materials"]),
                   images=[i.get("mimeType") for i in doc.get("images", [])], meshes=len(doc["meshes"]), nodes=len(doc["nodes"]))
js = []
for j in sc.fresing.joints:
    w = j.frame.matrix_world
    js.append({"id": j.name, "kind": "slide" if j.kind == "SLIDE" else "turn", "origin": list(w.translation), "axis": list(w.to_3x3().col[2].normalized()),
               "limits": [j.slide_min, j.slide_max] if j.kind == "SLIDE" else [j.rot_min, j.rot_max], "moves": [o.name for o in j.motion.children_recursive if o.type == "MESH"]})
if what == "crane":
    places = {}
    for f in (1, 40, 75, 100, 125):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        places[f] = {o.name: [round(x, 6) for row in o.evaluated_get(dg).matrix_world for x in row] for o in sc.objects if o.type == "MESH" and "fr_uid" in o}
    r["places"] = places
    r["fps"], r["frames"] = sc.render.fps, [sc.frame_start, sc.frame_end]
json.dump({"joints": js, "made_s": round(made, 1), "export_s": round(time.time() - t0, 1), **r}, open(os.path.join(out, what + ".joints.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in r.items() if k != "places"}, indent=0)[:3000])
