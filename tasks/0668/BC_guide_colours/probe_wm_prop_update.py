"""0668 B+C: what a keystroke in the search window costs on a big scene: the field is a property of a group on the
window manager with update= (form_window.make_group); the real app showed 1 depsgraph update + 1 main 3D view redraw
per key (probe_search_redraws.py). Here: the update after such a set, at 25k objects, vs nothing changed, vs a get/set
property (0498's fix).

    ~/venv/bin/python tasks/0668/BC_guide_colours/probe_wm_prop_update.py
"""
import time
import bpy
bpy.ops.wm.read_homefile(use_empty=True)


def f(self, context):
    pass


class PG(bpy.types.PropertyGroup):
    text: bpy.props.StringProperty(update=f, options={"TEXTEDIT_UPDATE"})
    plain: bpy.props.StringProperty()
    gs: bpy.props.StringProperty(get=lambda s: s.get("_gs", ""), set=lambda s, v: s.__setitem__("_gs", v))


bpy.utils.register_class(PG)
bpy.types.WindowManager.fr_probe = bpy.props.PointerProperty(type=PG)
me = bpy.data.meshes.new("m"); me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
col = bpy.context.scene.collection
for i in range(25000):
    ob = bpy.data.objects.new(f"o{i}", me); ob.location.x = i * 0.01; col.objects.link(ob)
bpy.context.view_layer.update()
wm = bpy.context.window_manager
dg = bpy.context.evaluated_depsgraph_get()


def timed(label, fn):
    ts = []
    for k in range(8):
        fn(k)
        t = time.perf_counter(); bpy.context.view_layer.update(); ts.append(time.perf_counter() - t)
    ts.sort()
    print(f"{label:48} update after it: median {1000 * ts[4]:7.1f} ms")


timed("nothing changed", lambda k: None)
timed("wm group property WITH update= set", lambda k: setattr(wm.fr_probe, "text", "t" * (k + 1)))
timed("wm group property without update set", lambda k: setattr(wm.fr_probe, "plain", "t" * (k + 1)))
timed("wm group property get/set", lambda k: setattr(wm.fr_probe, "gs", "t" * (k + 1)))
timed("one object moved (reference)", lambda k: setattr(bpy.data.objects["o5"].location, "x", k))
