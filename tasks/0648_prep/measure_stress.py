"""Prep P0648: what soft parts cost on the Stress model (11,228 placed / 1,995 unique parts).

Run with the venv's bpy on the prep branch (blender/soft_parts.py, core/soft_parts.py, tools/make_test_soft.py):
    ~/venv/bin/python tasks/0648_prep/measure_stress.py <stress.blend> <out.json>
The stress project: tools/make_test_stress.py, imported at Draft (88 s on the 4-core web machine).

Springs are added as the import would bring them: one mesh shared by every copy, each copy its own object between two
seats; seat B is keyed to squeeze and release the spring over 48 frames (every copy at once, each with its own phase).
Measured: the time of frame_set per frame (the scene's own floor first), the reading of one spring, the candidate
search by name over every part, and the touching search for both ends of every candidate.
"""
import json
import os
import sys
import time

import bpy
import addon_utils
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import fresing_render  # noqa: E402

BLEND, OUT = sys.argv[-2], sys.argv[-1]
FRAMES = 48


def frame_cost(scene, frames=FRAMES, rounds=2):
    scene.frame_set(1)
    best = []
    for _ in range(rounds):
        t = time.perf_counter()
        for fr in range(1, frames + 1):
            scene.frame_set(fr)
        best.append((time.perf_counter() - t) / frames * 1000)
    return round(min(best), 2)


def main():
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, FRAMES
    res = {"model": "Stress topside, Draft import", "objects": len(scene.objects), "frames": FRAMES}
    from fresing_render.blender import build, soft_parts as B
    from fresing_render.core import part_types, soft_parts as S
    import make_test_soft as maker

    parts = list(build.iter_parts(scene))
    res["parts"] = len(parts)
    # 1. candidates by name over every part (the Find springs and rubber button)
    t = time.perf_counter()
    found = {}
    for ob in parts:
        k = part_types.type_of(ob.get("fr_name", ob.name), ob.get("fr_path", ""))
        if k in ("spring", "rubber", "gas_spring"):
            found[k] = found.get(k, 0) + 1
    res["find_by_name_s"] = round(time.perf_counter() - t, 2)
    res["found_by_name"] = found
    # 2. the touching search the set-up does for both ends (flex's _Near: walks all parts once, then per end)
    from fresing_render.blender import flex
    t = time.perf_counter()
    near = flex._Near(scene)
    res["near_index_s"] = round(time.perf_counter() - t, 2)
    pts = np.array([np.asarray(ob.matrix_world.translation) for ob in parts[:: max(1, len(parts) // 50)]][:50])
    t = time.perf_counter()
    for p in pts:
        near.touching(p[None, :], 0.002)
    res["touching_per_end_ms"] = round((time.perf_counter() - t) / len(pts) * 1000, 1)

    # 3. reading one spring
    v, f, n, facts, M = maker.placed("closed")
    t = time.perf_counter()
    spec = S.spring(v, f)
    res["read_one_spring_s"] = round(time.perf_counter() - t, 2)
    res["spring_points"] = len(v)

    # 4. frames
    res["frame_ms"] = {"0 (no keys: nothing to do)": frame_cost(scene)}
    coll = bpy.data.collections.new("FR prep springs")
    scene.collection.children.link(coll)
    me = None
    made = 0
    rng = np.random.default_rng(7)
    lo = np.min([np.asarray(ob.matrix_world.translation) for ob in parts], axis=0)
    hi = np.max([np.asarray(ob.matrix_world.translation) for ob in parts], axis=0)
    for target in (50, 200):
        t_add = time.perf_counter()
        while made < target:
            at = Vector(rng.uniform(lo, hi))
            if me is None:
                ob = B.mesh_object("PREP SPRING", v, f, coll, normals=n)
                me = ob.data
            else:
                ob = bpy.data.objects.new(f"PREP SPRING.{made:03d}", me)
                coll.objects.link(ob)
            ob.matrix_world = Matrix.Translation(at)
            a = bpy.data.objects.new(f"seat A {made}", None)
            b = bpy.data.objects.new(f"seat B {made}", None)
            coll.objects.link(a)
            coll.objects.link(b)
            org = at + Vector(spec["origin"])
            u = Vector(spec["axis"])
            # matrix_world set directly: answered before any update, so ONE update per batch (an update per copy
            # costs ~0.7 s on this model: the depsgraph's relations are rebuilt for 11,500 objects)
            a.matrix_world = Matrix.Translation(org)
            b.matrix_world = Matrix.Translation(org + u * spec["free"])
            B.add(ob, a, b, spec)
            ph = int(rng.integers(0, FRAMES))
            for fr, dl in ((1 + ph % FRAMES, 0.0), (1 + (ph + FRAMES // 2) % FRAMES, -0.025)):
                b.location = org + u * (spec["free"] + dl)
                b.keyframe_insert("location", frame=fr)
            made += 1
        bpy.context.view_layer.update()
        res.setdefault("add_s", {})[str(target)] = round(time.perf_counter() - t_add, 2)
        res["frame_ms"][str(target)] = frame_cost(scene)
        mods = [o.modifiers[B.MOD] for o in coll.objects if o.type == "MESH"]
        for m in mods:
            m.show_viewport = False
        res["frame_ms"][f"{target}_modifier_off"] = frame_cost(scene)
        for m in mods:
            m.show_viewport = True
        # one seat dragged (live posing): the update of one moved empty
        seat = coll.objects[f"seat B {made - 1}"]
        t = time.perf_counter()
        for k in range(20):
            seat.location.z += 0.0005 * (1 if k % 2 else -1)
            bpy.context.view_layer.update()
        res.setdefault("drag_one_seat_ms", {})[str(target)] = round((time.perf_counter() - t) / 20 * 1000, 1)
    # the result is right after the batch: the last copy at a frame where its seat B is at free length
    fm = res["frame_ms"]
    res["per_spring_ms"] = {k: round((fm[k] - fm[k + "_modifier_off"]) / int(k), 3) for k in ("50", "200")}
    res["cpu"] = os.cpu_count()
    print(json.dumps(res, indent=1))
    json.dump(res, open(OUT, "w"), indent=1)


main()
