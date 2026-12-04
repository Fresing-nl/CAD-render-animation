"""Task 0505: the steps of "Make lifting gear…" timed on the three invented models – Blender 5.2.3 as a Python module
(the venv's bpy). Writes raw numbers to tasks/0505/numbers.json and the made items to /tmp/fr0505/lib (a "Mine"
Lifting equipment folder) and /tmp/fr0505/*.blend (projects that use an item once).

~/venv/bin/python tasks/0505/run_bpy.py
"""
import json
import os
import shutil
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
os.environ.setdefault("FRESING_NO_USAGE", "1")

import bpy  # noqa: E402

import fresing_render  # noqa: E402
import proto_gear as PG  # noqa: E402

OUT = "/tmp/fr0505"
LIB = os.path.join(OUT, "lib")
MODELS = os.path.join(HERE, "models")
KIND = {"hframe": ("frame", "HF-12 H-frame", 12.0), "yoke": ("yoke", "YK-3 yoke", 8.0),
        "beam": ("spreader", "LB-6 lifting beam", 10.0)}


def parts_of(roots):
    from fresing_render.blender import build
    out = []
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH" or build.PROP_NAME not in ob:
            continue
        me = ob.data
        flat = list(me.get("fr_axes", []))
        axes = [(flat[i:i + 3], flat[i + 3:i + 6], flat[i + 6]) for i in range(0, len(flat), 7)]
        M = np.array(ob.matrix_world)
        c = np.array([M @ np.r_[list(v), 1.0] for v in ob.bound_box])[:, :3]
        out.append((ob, PG.Part(str(ob.get(build.PROP_NAME, ob.name)), M, axes, c.min(0), c.max(0))))
    return out


def mass_cog(scene, obs):
    from fresing_render.blender import lifting as BL
    from fresing_render.core import lifting_load as LD
    items, notes = [], []
    for ob in obs:
        sol = BL._solid_of(ob)
        M = np.array(ob.matrix_world)
        det = abs(float(np.linalg.det(M[:3, :3])))
        g, mat = BL._group_material(scene, ob)
        rho = LD.density_of(mat)
        if not sol.closed:
            notes.append(ob.name)
        items.append((sol.volume * det * rho, (M @ np.r_[sol.centroid, 1.0])[:3]))
    m, c = LD.combine(items)
    return m, c, notes


def picture(scene, obs, path, px=512):
    """The item's own picture: a camera from the front-right-above, framed on its box, Workbench (no GPU needed)."""
    from mathutils import Vector
    pts = np.array([np.array(ob.matrix_world) @ np.r_[list(v), 1.0] for ob in obs for v in ob.bound_box])[:, :3]
    lo, hi = pts.min(0), pts.max(0)
    c, size = (lo + hi) / 2, float(np.linalg.norm(hi - lo))
    cam = bpy.data.cameras.new("FR gear picture")
    cam.lens = 50
    co = bpy.data.objects.new("FR gear picture", cam)
    scene.collection.objects.link(co)
    d = Vector((1.0, -1.4, 0.9)).normalized()
    co.location = Vector(c) + d * size * 1.55
    co.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    old = (scene.camera, scene.render.engine, scene.render.resolution_x, scene.render.resolution_y,
           scene.render.filepath, scene.render.film_transparent)
    scene.camera = co
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.render.resolution_x = scene.render.resolution_y = px
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.filepath = path
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    dt = time.perf_counter() - t
    (scene.camera, scene.render.engine, scene.render.resolution_x, scene.render.resolution_y,
     scene.render.filepath, scene.render.film_transparent) = old
    bpy.data.objects.remove(co)
    bpy.data.cameras.remove(cam)
    return dt


def main():
    fresing_render.register()
    from fresing_render.blender import workspaces
    from fresing_render.core import lifting_gear as LG
    from fresing_render.core import lifting_library as LL
    from fresing_render.core import lifting_set as LS
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(LIB)
    truth = json.load(open(os.path.join(MODELS, "truth.json")))
    res = {}
    for key, (kind, name, wll) in KIND.items():
        r = res[key] = {}
        bpy.ops.wm.read_homefile(use_empty=True)
        sc = bpy.context.scene
        workspaces.use_all(sc)
        sc.fresing.out_folder = OUT
        step = os.path.join(MODELS, key + ".step")
        t = time.perf_counter()
        assert bpy.ops.fresing.import_step(filepath=step, quality="draft") == {"FINISHED"}
        r["read_step_s"] = round(time.perf_counter() - t, 2)
        bpy.context.view_layer.update()
        t = time.perf_counter()
        pp = parts_of(None)
        prop = PG.propose([p for _ob, p in pp])
        r["find_points_s"] = round(time.perf_counter() - t, 4)
        t = time.perf_counter()
        m, cog, open_parts = mass_cog(sc, [ob for ob, _p in pp])
        r["mass_cog_s"] = round(time.perf_counter() - t, 4)
        PG.pick_top(prop.top, cog)
        r["mass_kg"], r["mass_true_kg_steel"] = round(m, 1), round(truth[key]["mass_kg_steel"], 1)
        r["cog"] = [round(float(x), 4) for x in cog]
        r["open_parts"] = open_parts
        r["top"] = [(t_.part, [round(x, 4) for x in t_.p], t_.sure, t_.why) for t_ in prop.top]
        r["bottom"] = [(b.part, [round(x, 4) for x in b.p], b.sure, b.why) for b in prop.bottom]
        r["left_out"] = prop.left_out
        tz = [np.array(p) / 1000.0 for p in truth[key]["top"]]
        bz = [np.array(p) / 1000.0 for p in truth[key]["bottom"]]

        def err(found, want):
            return [round(1000 * min(float(np.linalg.norm(np.array(f.p) - w)) for f in found), 1) if found else None
                    for w in want]
        r["top_error_mm"], r["bottom_error_mm"] = err(prop.top, tz), err(prop.bottom, bz)
        r["checks"] = PG.checks(prop.top, prop.bottom, wll, m / 1000.0, cog)
        r["checks_no_wll"] = PG.checks(prop.top, prop.bottom, None, m / 1000.0, cog)
        r["tilt_each_top"] = [round(PG.hang([PG.Point(t_.p, "top", t_.part, "")], cog)[0], 1) for t_ in prop.top]
        # the item's own frame: origin under the ticked top point at the item's top, z up (as core/lifting_gear)
        top = [t_ for t_ in prop.top if t_.sure]
        bot = [b for b in prop.bottom if b.sure]
        allz = np.array([p.hi[2] for _o, p in pp] + [p.lo[2] for _o, p in pp])
        o = np.array([np.mean([t_.p[0] for t_ in top]), np.mean([t_.p[1] for t_ in top]), (allz.max() + allz.min()) / 2])
        loc = lambda p: list(np.array(p) - o)  # noqa: E731
        pic = os.path.join(OUT, key + ".png")
        r["picture_s"] = round(picture(sc, [ob for ob, _p in pp], pic), 2)
        d = PG.item_data(kind, name, wll, m / 1000.0, loc(cog), [loc(t_.p) for t_ in top], [loc(b.p) for b in bot],
                         float(allz.max() - allz.min()), source="made with Make lifting gear… (task 0505 prototype)",
                         made_from=os.path.basename(step))
        item = LL.from_data(d)
        r["validate_problems"], r["validate_notes"] = item.problems, item.notes
        g = LG.gear_of(item)
        r["gear_problems"] = g.problems
        # Save to my library: today's write_item + the model and picture beside it
        t = time.perf_counter()
        w = LL.write_item(d, LIB, builtin_folder=None)
        folder = os.path.dirname(w.path)
        shutil.copy2(step, os.path.join(folder, LL.folder_name(name) + ".step"))
        shutil.copy2(pic, os.path.join(folder, LL.folder_name(name) + ".png"))
        r["save_s"] = round(time.perf_counter() - t, 4)
        back = LL.read_item(folder, builtin=False)
        r["read_back"] = {"ok": back.ok, "kind": back.kind, "model": os.path.basename(back.model or ""),
                          "picture": os.path.basename(back.picture or ""), "notes": back.notes,
                          "folder_kb": round(sum(os.path.getsize(os.path.join(folder, f)) for f in os.listdir(folder))
                                             / 1024, 1)}
        # G1's graph: a spreader node referring to the saved item – default_lookup knows only the built-ins
        node = {"id": "n2", "kind": "spreader", "ref": folder}
        r["set_default_lookup"] = LS.numbers(node).problems
        lk = lambda ref: back.data if ref == folder else LS.default_lookup(ref)  # noqa: E731
        nn = LS.numbers(node, lookup=lk)
        r["set_own_lookup"] = {"wll_kg": nn.wll, "mass_kg": round(nn.mass, 1), "problems": nn.problems,
                               "bottom": len(LS.spreader_bottom(node, lookup=lk))}
        # Use once: the project keeps the item's numbers as JSON + its mesh (already in the project: the imported
        # parts) – size of the project with the model vs. an empty one
        sc["fr_own_gear_" + LL.folder_name(name)] = json.dumps(d)
        own = os.path.join(OUT, key + "_item_only.blend")
        bpy.data.libraries.write(own, {ob for ob, _p in pp} | {ob.data for ob, _p in pp}, compress=False)
        r["item_meshes_kb"] = round(os.path.getsize(own) / 1024, 1)
        bpy.data.libraries.write(own, {ob for ob, _p in pp} | {ob.data for ob, _p in pp}, compress=True)
        r["item_meshes_kb_compressed"] = round(os.path.getsize(own) / 1024, 1)
        p1 = os.path.join(OUT, key + "_once.blend")
        bpy.ops.wm.save_as_mainfile(filepath=p1, compress=False)
        r["once_blend_kb"] = round(os.path.getsize(p1) / 1024, 1)
        r["json_bytes"] = len(json.dumps(d))
        r["triangles"] = sum(len(ob.data.polygons) for ob, _p in pp)
        print(key, json.dumps(r, indent=1, default=str))
    bpy.ops.wm.read_homefile(use_empty=True)
    p0 = os.path.join(OUT, "empty.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p0, compress=False)
    res["empty_blend_kb"] = round(os.path.getsize(p0) / 1024, 1)
    with open(os.path.join(HERE, "numbers.json"), "w") as fh:
        json.dump(res, fh, indent=1, default=str)


main()
