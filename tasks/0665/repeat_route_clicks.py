import sys, bpy, addon_utils
sys.path.insert(0, '/root/fr_tag')
import fresing_render
from fresing_render.blender import paths, drawn, hover, build
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc = bpy.context.scene
sc.fresing.out_folder = '/tmp/claude-0/s/w/out'
def load():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    paths.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = '/tmp/claude-0/s/w/out'
    assert bpy.ops.fresing.import_step(filepath='/root/fr_tag/fresing_render/data/test_lay.step', quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    return sc, bpy.context.evaluated_depsgraph_get()
C = paths.LAY_CLICKS
def hits(idx):
    got = []
    for i in idx:
        (o, d), want = C[i]
        r = hover.cast(sc, dg, Vector(o) * 0.001, Vector(d).normalized())
        got.append(r)
    ob, index, loc, normal = got[0]
    return drawn.spot(ob, index, loc, normal), [(ob, __import__('numpy').array(loc), False) for ob, _, loc, _ in got[1:]]
for label, idx in [("all 9 (as the test)", range(9)), ("no tensioner rollers", [0,1,6,7,8]),
                   ("no tensioner rollers, one deck roller", [0,1,7,8]), ("chute twice", [0,1,2,3,4,5,6,7,8,8])]:
    sc, dg = load()
    try:
        start, wheels = hits(idx)
        item, notes = paths.draw_cable(sc, start, wheels, None, name="T " + label[:10], look="POWER", diameter=0.12, wind=True)
        it = paths.find(sc, item.name)
        print("RESULT", label, "->", "problem:", repr(it.problem)[:300], "| notes:", [n[:120] for n in notes][:2])
    except Exception as exc:
        print("RESULT", label, "-> raised", type(exc).__name__, str(exc)[:300])
