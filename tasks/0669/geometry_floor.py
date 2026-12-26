"""Task 0669: is a terrain point's update (0.23 s at 25k, 0.94 s at 100k) the app's or Blender's? The update after a
change of ONE small mesh that nothing else uses (a new 8-point cube), next to a move of that cube and a joint drag
step, in the same project – then the cube's mesh change again with every model part disabled in the viewport.
Background Blender on a project from prep.py.

    BLENDER_USER_RESOURCES=~/fr_user blender -b <project.blend> --python tasks/0669/geometry_floor.py -- <out.txt>
"""
import importlib, statistics, sys, time
import addon_utils, bpy

argv = sys.argv[sys.argv.index("--") + 1:]
mod_ = next(m for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
addon_utils.enable(mod_.__name__, default_set=True)
P = mod_.__name__
out = []


def timed(label, fn, reps=15):
    ts = []
    for k in range(reps):
        fn(k)
        t0 = time.perf_counter()
        bpy.context.view_layer.update()
        ts.append(time.perf_counter() - t0)
    out.append(f"{label}: the update after it {statistics.median(ts) * 1000:.1f} ms (median of {reps})")
    print("PROBE", out[-1], flush=True)


def main():
    sc = bpy.context.scene
    out.append(f"objects {len(bpy.data.objects)}")
    me = bpy.data.meshes.new("0669 cube")
    me.from_pydata([(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ob = bpy.data.objects.new("0669 cube", me)
    sc.collection.objects.link(ob)
    bpy.context.view_layer.update()

    def move(k):
        ob.location.x = 0.01 * k
    timed("the cube moved", move)

    def reshape(k):
        me.vertices[0].co.z = 0.01 * k
        me.update()
    timed("the cube's mesh changed (one vertex)", reshape)

    def attr(k):
        a = me.attributes.get("fr_x") or me.attributes.new("fr_x", "FLOAT", "POINT")
        a.data[0].value = 0.01 * k
        me.update()
    timed("the cube's mesh: one point attribute written", attr)
    parts = [o for o in sc.objects if o.get("fr_kind") == "part"]
    for o in parts:
        o.hide_viewport = True
    bpy.context.view_layer.update()
    timed(f"the cube's mesh changed, all {len(parts)} parts disabled in the viewport", reshape)
    open(argv[0], "w").write("\n".join(out) + "\n")


main()
