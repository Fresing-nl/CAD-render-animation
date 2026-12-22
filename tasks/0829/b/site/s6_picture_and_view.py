"""Picture against 3D view: every object the Places tools make – shown in one and not in the other?"""
from common import *
OR, OP, MP, MR = mod("ops_maker_roads"), mod("ops_maker_scatter"), mod("maker_scatter"), mod("maker_roads")
sc = scene(); root = machine(sc); hills(sc)
MS.add(sc, "hall", 0., 0.); MS.add(sc, "store", 45., 0.); MS.draw_yard(sc, [(30, 20), (50, 20), (50, 40), (30, 40)])
OR.draw(sc, "street", [(-60, -40), (0, -45), (60, -40)])
for k in ("grass", "broadleaf", "boulder"):
    try: MP.add_layer(sc, k)
    except Exception as e: print("layer", k, e)
def modifiers(o): return [(m.name, m.show_viewport, m.show_render) for m in o.modifiers if m.show_viewport != m.show_render]
def look(when):
    bpy.context.view_layer.update(); n = 0
    print("---", when)
    for o in sorted(sc.objects, key=lambda o: o.name):
        n += 1; view = o.visible_get(); pic = not o.hide_render
        if (view != pic and o.type != 'EMPTY' and not o.name.startswith('FR ')) or modifiers(o): print("  differs:", o.name, "| 3D view", view, "| picture", pic, modifiers(o))
    ex = {}
    def walk(l, off=False):
        off = off or l.exclude; ex[l.collection.name] = off
        for c in l.children: walk(c, off)
    walk(bpy.context.view_layer.layer_collection)
    left = [o.name for o in sc.objects if not o.visible_get() and not o.hide_render and o.type != "EMPTY" and not all(ex.get(c.name, True) for c in o.users_collection)]
    print("  of those, NOT in a collection switched off for the view layer (so they would render):", left)
    lc = [c.name for c in bpy.data.collections if c.hide_render != c.hide_viewport]
    print("  objects looked at:", n, "| collections that differ:", lc)
look("all made")
mk = sc.fresing.maker
print([p.identifier for p in mk.bl_rna.properties if any(w in p.identifier for w in ("show", "hide", "view", "cut", "roof", "map"))])
