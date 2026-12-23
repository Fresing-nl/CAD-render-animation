"""25,000 objects in the file: seconds of each Places tool (4-core web machine, Blender as a module, no window)."""
from common import *
import sys
N = int(sys.argv[1]) if len(sys.argv) > 1 else 25000
OR, OP, MP = mod("ops_maker_roads"), mod("ops_maker_scatter"), mod("maker_scatter")
sc = scene(); root = machine(sc); build = mod("build"); box = root.children[0]
col = bpy.data.collections.new("parts")
k = math.ceil(N ** (1 / 3))
for i in range(N):
    o = bpy.data.objects.new(f"P{i}", box.data); o.parent = root
    o.scale = (.02,) * 3; o.location = ((i % k) * 2 / k - 1, (i // k % k) * 2 / k - 1, (i // k // k) * 2 / k)
    o[build.PROP_KIND] = "part"; o[build.PROP_NAME] = o.name; col.objects.link(o)
sc.collection.children.link(col); mod("panel_cache").drop(); bpy.context.view_layer.update()
def t(what, f, n=1):
    best = []; r = None
    for _ in range(n):
        a = time.perf_counter(); r = f(); bpy.context.view_layer.update(); best.append(time.perf_counter() - a)
    print(f"  {what:44s} {min(best):7.2f} s" + (f"  (worst {max(best):.2f})" if n > 1 else ""), flush=True); return r
print(N, "parts")
t("an empty scene update", lambda: root.update_tag(refresh={"OBJECT"}))
t("terrain with hills made", lambda: hills(sc))
s = t("building added (store)", lambda: MS.add(sc, "store", 45., 0.))
t("building moved 1 m", lambda: MS.move(sc, s, 1., 0.), 3)
y = t("yard drawn", lambda: MS.draw_yard(sc, [(30, 20), (50, 20), (50, 40), (30, 40)]))
r = t("road drawn", lambda: OR.draw(sc, "lane", [(-60, -40), (0, -45), (60, -40)]))
t("road point dragged", lambda: OR.shift(sc, mod("maker_roads").roads(sc)[0].id, 1, (0., -40.)), 2)
t("plants layer added", lambda: MP.add_layer(sc, "grass"))
t("trees layer added", lambda: MP.add_layer(sc, "broadleaf"))
h = t("hall round the machine", lambda: MS.add(sc, "hall", 0., 0.))
t("hall moved with the machine", lambda: MS.move(sc, h, 1., 0.), 2)
t("machine dragged (0797), whole", lambda: D.drag_to(sc, [root], 30., -10.))
t("machine dragged again", lambda: D.drag_to(sc, [root], 31., -10.))
t("building removed", lambda: MS.remove(sc, s))
