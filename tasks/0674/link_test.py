"""Task 0674: which of Blender's per-object calls in build.make_objects grows with the number of objects.

    ~/venv/bin/python tasks/0674/link_test.py one,sub,late,props,mesh N [N ...]

For N objects (empties, as a model's tree has; meshes behave alike): objects.new, then ob.parent = <an empty>, then
collection.objects.link – each step timed over all N, in a fresh file. Variant "sub": the objects linked into 100
sub-collections of 1 % each instead of one collection; variant "late": the collection linked into the scene after
the objects are in it (build.py links it first).
"""
import sys
import time

import bpy


NAMES: list = []


def run(n: int, variant: str) -> dict:
    if variant in ("realnames", "ownnumbers", "hashnumbers", "sorted"):  # the 100k ship's own node names, in its order (many repeat)
        import json
        import os
        NAMES[:] = json.load(open(os.environ["FR0674_NAMES"]))
        if variant == "sorted":                # made in name order (Blender keeps its list of objects sorted)
            NAMES[:] = sorted(NAMES[:n])
        if variant in ("ownnumbers", "hashnumbers"):            # the app numbers the copies itself, as Blender would: "X", "X.001" …
            seen: dict = {}
            out = []
            for nm in NAMES[:n]:
                k = seen.get(nm, 0)
                seen[nm] = k + 1
                if variant == "hashnumbers":       # a copy number Blender does not read as ".NNN"
                    out.append(nm if k == 0 else f"{nm} #{k + 1}")
                else:
                    out.append(nm if k == 0 else f"{nm}.{k:03d}")
            NAMES[:] = out
    else:
        NAMES[:] = []
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    col = bpy.data.collections.new("M")
    if variant != "late":
        sc.collection.children.link(col)
    subs = [bpy.data.collections.new(f"S{k}") for k in range(100)] if variant == "sub" else None
    if subs:
        for s in subs:
            col.children.link(s)
    root = bpy.data.objects.new("root", None)
    col.objects.link(root)
    t = {"new": 0.0, "parent": 0.0, "link": 0.0, "props": 0.0, "matrix": 0.0}
    from mathutils import Matrix
    me = bpy.data.meshes.new("m") if variant == "mesh" else None
    if me is not None:
        me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    for i in range(n):
        a = time.perf_counter()
        ob = bpy.data.objects.new(NAMES[i % len(NAMES)] if NAMES else f"P{i}", me)
        b = time.perf_counter()
        ob.parent = root
        c = time.perf_counter()
        (subs[i % 100] if subs else col).objects.link(ob)
        d = time.perf_counter()
        if variant in ("props", "mesh"):
            ob["fr_uid"] = f"ROOT#1/ASSY#{i // 50}/PART#{i}"
            ob["fr_name"] = f"PART {i}"
            ob["fr_kind"] = "part"
            ob["fr_color"] = "#a0a0a0"
            ob["fr_cad_material"] = ""
            ob["fr_instance"] = f"PART:{i}"
            e = time.perf_counter()
            ob.matrix_basis = Matrix.Translation((i * 0.001, 0, 0))
            ob["fr_cad_basis"] = [v for r in ob.matrix_basis for v in r]
            ob["fr_rest_basis"] = [v for r in ob.matrix_basis for v in r]
            f = time.perf_counter()
            t["props"] += e - d
            t["matrix"] += f - e
        t["new"] += b - a
        t["parent"] += c - b
        t["link"] += d - c
    if variant == "late":
        a = time.perf_counter()
        sc.collection.children.link(col)
        t["scene link"] = time.perf_counter() - a
    a = time.perf_counter()
    bpy.context.view_layer.update()
    t["first update"] = time.perf_counter() - a
    return {k: round(v, 2) for k, v in t.items()}


for n in [int(x) for x in sys.argv[2:]] or [10000, 25000, 50000, 100000]:
    for v in (sys.argv[1].split(",") if "," in sys.argv[1] or not sys.argv[1].isdigit() else ("one",)):
        print(n, v, run(n, v), flush=True)
