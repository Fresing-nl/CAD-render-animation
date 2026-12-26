"""Task 0811: Hide, Show all, Exclude, Bring back (and Remove model / Update model) on a big project, timed.
    blender --background --app-template fresing_render <project.blend> --python measure.py -- <out.json> <block name> [what ...]
what: four (default) · remove · update (the same file again) · hidden (the block hidden first) · profile"""
import cProfile
import importlib
import io
import json
import pstats
import sys
import time

import addon_utils
import bpy

a = sys.argv[sys.argv.index("--") + 1:]
out, block, what = a[0], a[1], a[2:] or ["four"]
P = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
L = importlib.import_module(P + ".blender.logic")
B = importlib.import_module(P + ".blender.build")
sc = bpy.context.scene
vl = bpy.context.view_layer
vl.update()
root = sc.objects.get(block) or max((o for o in sc.objects if o.get(B.PROP_NAME) == block), key=lambda o: len(o.children_recursive))
parts = [root] + list(root.children_recursive)
rows = {"objects": len(sc.objects), "block": len(parts)}
print("MEASURE", rows, flush=True)


def pick():
    for o in list(bpy.context.selected_objects):
        o.select_set(False)
    root.select_set(True)
    vl.objects.active = root
    vl.update()


def timed(name, fn):
    prof = cProfile.Profile() if "profile" in what else None
    t = time.perf_counter()
    if prof:
        prof.enable()
    r = fn()
    if prof:
        prof.disable()
    b = time.perf_counter()
    vl.update()
    rows[name] = round(b - t, 2)
    rows[name + ", the update after"] = round(time.perf_counter() - b, 2)
    print("MEASURE", name, rows[name], rows[name + ", the update after"], r, flush=True)
    if prof:
        s = io.StringIO()
        pstats.Stats(prof, stream=s).sort_stats("cumulative").print_stats(28)
        print(s.getvalue()[:6000], flush=True)


for w in what:
    if w == "four":
        # the first of these takes a built animation off (its own time, not this task's): done before the clock starts
        importlib.import_module(P + ".blender.animation").clear_keys(sc)
        vl.update()
        for name, op in (("Hide", "hide_selected"), ("Show all", "show_all"), ("Exclude", "exclude_selected"),
                         ("Bring back", "restore_excluded")):
            pick()
            timed(name, getattr(bpy.ops.fresing, op))
            rows[name + ", hidden"] = sum(o.hide_viewport and o.hide_render and o.hide_get() for o in parts)
    elif w == "remove":
        pick()
        timed("Remove", lambda: bpy.ops.fresing.remove(names=root.name))
    elif w == "update":                         # as 0724: the same file again
        R = importlib.import_module(P + ".blender.reimport")
        r = B.model_roots(sc)[0]
        timed("Update", lambda: str(R.update_model(bpy.context, r, str(r["fr_cache"])).get("kept")))
    elif w == "hidden":                         # the block hidden first (an update then hides it again)
        L.set_hidden(root, True) if not hasattr(L, "set_hidden_many") else L.set_hidden_many([root], True)
        vl.update()
json.dump(rows, open(out, "w", encoding="utf-8"), indent=1)
print("MEASURE DONE", flush=True)
