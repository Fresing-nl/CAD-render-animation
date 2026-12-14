"""Task 0669: what the scene update after a workshop corner move, a terrain mouse point and a screens frame makes
Blender do – the ID types the update lists (a SCENE / COLLECTION update = Blender rebuilds its relations, CLAUDE.md
section 8, task 0488a), how many objects it lists and the update's own time – beside a bare drag step for the floor.
Background Blender on a project from prep.py (25k ship).

    BLENDER_USER_RESOURCES=~/fr_user blender -b <project.blend> --python tasks/0669/relations_probe.py -- <sheet> <out.txt>
"""
import collections, importlib, json, math, statistics, sys, time
import addon_utils, bpy

argv = sys.argv[sys.argv.index("--") + 1:]
mod_ = next(m for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
addon_utils.enable(mod_.__name__, default_set=True)
P = mod_.__name__
m = lambda n: importlib.import_module(P + "." + n)  # noqa: E731
SEEN = []
TYPES = ("SCENE", "COLLECTION", "OBJECT", "MESH", "IMAGE", "NODETREE", "MATERIAL", "TEXTURE")


def probe(scene, depsgraph):
    kinds = [t for t in TYPES if depsgraph.id_type_updated(t)]
    n = 0
    for u in depsgraph.updates:            # counted only (u.id read for its type only, as the probe in 0488a)
        n += 1
    SEEN.append((kinds, n))


def run(label, fn, out, reps=5):
    ts, ups, own = [], [], []
    for k in range(reps):
        SEEN.clear()
        t0 = time.perf_counter()
        fn(k)
        t1 = time.perf_counter()
        bpy.context.view_layer.update()
        t2 = time.perf_counter()
        ts.append(t2 - t0)
        own.append(t1 - t0)
        ups.append(t2 - t1)
    kinds = sorted({k for s in SEEN for k in s[0]})
    n = max((s[1] for s in SEEN), default=0)
    out.append(f"{label}: total {statistics.median(ts)*1000:.0f} ms (the change {statistics.median(own)*1000:.0f} ms, "
               f"the update after it {statistics.median(ups)*1000:.0f} ms); updates {len(SEEN)} in the last rep, "
               f"ID types {kinds}, entries up to {n}")
    print("PROBE", out[-1], flush=True)


def main():
    sc = bpy.context.scene
    out = [f"objects {len(bpy.data.objects)}"]
    st, joints = m("pccheck.stress"), m("blender.joints")
    st.make_joints(sc, json.load(open(argv[0])))
    bpy.context.view_layer.update()
    name = st._joint(sc, ": Slew").name
    bpy.app.handlers.depsgraph_update_post.append(probe)
    run("drag step (the floor)", lambda k: joints.set_value(joints.find(sc, name), math.radians(3 * k + 3)), out)
    logic = m("blender.logic")
    mn, mx = logic.cached_bounds(sc)
    MS, MW = m("blender.maker_simple"), m("blender.maker_workshop")
    w, d = math.ceil(mx[0] - mn[0] + 20), math.ceil(mx[1] - mn[1] + 20)
    MS.make(sc, float(w), float(d), float(max(12.0, math.ceil(mx[2] - mn[2] + 4))))
    bpy.context.view_layer.update()
    nid = sorted(MW.get(sc).nodes)[0]

    def corner(k):
        x, y = MW.get(sc).nodes[nid]
        MW.move_corner(sc, nid, x - 0.5, y - 0.5)
    before = set(bpy.data.objects.keys())
    run("workshop: move a corner", corner, out, reps=3)
    after = set(bpy.data.objects.keys())
    out.append(f"  objects made / gone by 3 corner moves: {len(after - before)} / {len(before - after)}; meshes "
               f"{len(bpy.data.meshes)}, images {len(bpy.data.images)}")
    M, O = m("blender.maker_terrain"), m("blender.ops_maker_terrain")
    M.make(sc, 200.0, 200.0, 0.5)
    M.take_the_floor(sc)
    bpy.context.view_layer.update()
    cx, cy = float((mn[0] + mx[0]) / 2), float(mn[1]) - 15.0
    pa = O.painter(sc, O.terrain(sc), "PAINT", 5.0, 0.6, press=(cx, cy))

    def dab(k):
        pa.stroke.to(cx - 30 + 2.0 * k, cy, 1.0)
        O._mt().update(sc)
    run("terrain: one paint mouse point", dab, out, reps=10)
    SM, screens = m("blender.screen_models"), m("blender.screens")
    core, S_ = m("core.screen_models"), m("core.screens")
    ob = SM.add(sc, core.Choices(what=core.WALL, style=S_.TV, diagonal_in=32.0, mount=core.FLAT, cols=2, rows=2),
                SM.placement((cx, cy, 2.0), (0.0, 1.0, 0.0))[0])
    for it in ob.fresing_screens:
        screens.set_video(it, screens.test_video())
    bpy.context.view_layer.update()
    bpy.app.handlers.depsgraph_update_post.remove(probe)
    ts = []
    sc.frame_set(1)
    for f in range(2, 32):
        t0 = time.perf_counter(); sc.frame_set(f); ts.append(time.perf_counter() - t0)
    out.append(f"screens: a frame with a 2x2 wall playing {statistics.median(ts)*1000:.0f} ms")
    hs = list(bpy.app.handlers.frame_change_pre) + list(bpy.app.handlers.frame_change_post)
    for h in hs:
        t = []
        for f in range(10):
            t0 = time.perf_counter()
            try:
                h(sc, bpy.context.evaluated_depsgraph_get())
            except TypeError:
                h(sc)
            t.append(time.perf_counter() - t0)
        if statistics.median(t) > 0.002:
            out.append(f"  frame handler {getattr(h, '__module__', '')}.{getattr(h, '__name__', h)}: "
                       f"{statistics.median(t)*1000:.1f} ms")
    sc.frame_set(1)
    for o in [o for o in sc.objects if o.get("fr_screen") or o.fresing_screens]:
        o.hide_viewport = True
    bpy.context.view_layer.update()
    ts = []
    for f in range(2, 32):
        t0 = time.perf_counter(); sc.frame_set(f); ts.append(time.perf_counter() - t0)
    out.append(f"  the same frames with the screens hidden {statistics.median(ts)*1000:.0f} ms")
    open(argv[1], "w").write("\n".join(out) + "\n")
    print("\n".join(out))


main()
