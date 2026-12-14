"""Task 0669: which step of a workshop corner move (and of an eaves change) makes Blender rebuild its relations. Each
step of ``maker_workshop.rebuild`` (store the settings, the parts' meshes, the lamps, the hooks, each ``AFTER`` hook) is
wrapped: the step, then a scene update, timed, with the ID types the update lists (SCENE / COLLECTION = relations).
Background Blender on a project from prep.py.

    BLENDER_USER_RESOURCES=~/fr_user blender -b <project.blend> --python tasks/0669/workshop_bisect.py -- <out.txt>
"""
import importlib, math, sys, time
import addon_utils, bpy

argv = sys.argv[sys.argv.index("--") + 1:]
mod_ = next(m for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
addon_utils.enable(mod_.__name__, default_set=True)
P = mod_.__name__
m = lambda n: importlib.import_module(P + "." + n)  # noqa: E731
TYPES = ("SCENE", "COLLECTION", "OBJECT", "MESH", "IMAGE", "NODETREE", "MATERIAL", "LIGHT")
SEEN = []
out = []


def probe(scene, depsgraph):
    SEEN.append([t for t in TYPES if depsgraph.id_type_updated(t)])


def wrap(owner, name, label):
    fn = getattr(owner, name)

    def w(*a, **k):
        SEEN.clear()
        t0 = time.perf_counter()
        r = fn(*a, **k)
        t1 = time.perf_counter()
        bpy.context.view_layer.update()
        t2 = time.perf_counter()
        out.append(f"    {label}: the step {1000 * (t1 - t0):.0f} ms, the update after it {1000 * (t2 - t1):.0f} ms "
                   f"{sorted({x for s in SEEN for x in s})}")
        return r
    w.__name__ = getattr(fn, "__name__", name)
    setattr(owner, name, w)


def main():
    sc = bpy.context.scene
    out.append(f"objects {len(bpy.data.objects)}")
    MS, MW, logic = m("blender.maker_simple"), m("blender.maker_workshop"), m("blender.logic")
    mn, mx = logic.cached_bounds(sc)
    MS.make(sc, float(math.ceil(mx[0] - mn[0] + 20)), float(math.ceil(mx[1] - mn[1] + 20)),
            float(max(12.0, math.ceil(mx[2] - mn[2] + 4))))
    bpy.context.view_layer.update()
    bpy.app.handlers.depsgraph_update_post.append(probe)
    wrap(MW, "put", "store the settings (put)")
    wrap(MW, "_put_parts", "the parts' meshes (_put_parts)")
    wrap(MW, "lamps", "the lamps")
    wrap(MW, "_hooks_after", "the hooks (_hooks_after)")
    for i, fn in enumerate(list(MW.AFTER)):
        holder = type("H", (), {})()
        setattr(holder, "f", fn)
        wrap(holder, "f", f"AFTER[{i}] {fn.__module__.rsplit('.', 1)[-1]}.{fn.__name__}")
        MW.AFTER[i] = holder.f
    nid = sorted(MW.get(sc).nodes)[0]
    rid = MW.get(sc).rooms[0].id
    for k in range(2):
        x, y = MW.get(sc).nodes[nid]
        out.append(f"move a corner, run {k + 1}:")
        t0 = time.perf_counter()
        MW.move_corner(sc, nid, x - 0.5, y - 0.5)
        bpy.context.view_layer.update()
        out.append(f"  total {1000 * (time.perf_counter() - t0):.0f} ms")
    for k in range(2):
        out.append(f"change the eaves, run {k + 1}:")
        t0 = time.perf_counter()
        MW.set_room(sc, rid, eaves=20.0 + k)
        bpy.context.view_layer.update()
        out.append(f"  total {1000 * (time.perf_counter() - t0):.0f} ms")
    open(argv[0], "w").write("\n".join(out) + "\n")
    print("\n".join(out))


main()
