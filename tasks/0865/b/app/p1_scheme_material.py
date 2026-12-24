"""0865b: paste / Add model from project, with a paint scheme whose look is a material of the project's own that the group does not use NOW."""
from common import *
from fresing_render.blender import material_picker as MP
P = tempfile.mkdtemp() + "/A.blend"
CR = "test_crane_a.step"
def boom(sc): return [o for o in build.iter_parts(sc) if o.get(build.PROP_NAME) == "BOOM"][-1]
def state(sc):
    g = sc.fresing.groups[boom(sc)[build.PROP_GROUP]]; return dict(group=g.name, material=g.material, color=g.color, key=g.mat_key, wear=round(g.wear, 2), rust=round(g.rust, 2))
sc = fresh(CR); s = sc.fresing; gn = boom(sc)[build.PROP_GROUP]; g = s.groups[gn]
pm = s.project_materials.add(); pm.name, pm.title, pm.listed = "own:rusty1", "My rusty paint", True
pm.data = json.dumps({"format": "fresing-material", "format_version": "1.1", "id": "rusty1", "name": "My rusty paint", "base": "paint_gloss", "changes": {"color": "#884400", "wear": 0.8, "rust": 0.9}})
print("the entry as the picker reads it:", (e := MP.find(sc, "own:rusty1")) and (e.ok, e.name))
logic.save_scheme(s, "Standard")
MP.apply(bpy.context, g, MP.find(sc, "own:rusty1")); logic.save_scheme(s, "Night"); 
logic.apply_scheme(sc, "Standard"); print("in A, Standard:", state(sc)); logic.apply_scheme(sc, "Night"); print("in A, Night   :", state(sc)); logic.apply_scheme(sc, "Standard"); g.wear = g.rust = 0.0; print("in A, saved in :", state(sc))
bpy.ops.wm.save_as_mainfile(filepath=P)
for how in ("bring", "paste"):
    sc = fresh(CR) if how == "bring" else fresh("test_car.step")
    if how == "bring": copy.bring(sc, P)
    else:
        bpy.ops.wm.open_mainfile(filepath=P); r = build.model_roots(bpy.context.scene)[0]; bpy.ops.fresing.copy(names=r.name); sc = fresh("test_car.step"); bpy.ops.fresing.paste(open_place=False)
    print(how, "| project materials:", [m.name for m in sc.fresing.project_materials], "| schemes:", [(x.name, [(l.group, l.color, l.key) for l in x.looks if l.key]) for x in sc.fresing.schemes])
    print("  after the paste:", state(sc), "\n  notes:", [n for n in copy.NOTE if n] if hasattr(copy, "NOTE") else ""); logic.apply_scheme(sc, "Night"); print("  Night applied  :", state(sc))
