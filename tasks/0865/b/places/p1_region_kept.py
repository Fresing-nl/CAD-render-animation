"""0818a/b: plants that stood before a region was picked: same places after picking, saving, opening, a copied scene, and
back to no region; a layer made of a library prop keeps its prop."""
from common import *
import hashlib
from fresing_render.blender import maker_scatter as MS, maker_terrain as MT, asset_use as AU
sc = fresh("test_car.step")
ids = MS.set_up_test(sc)
# a layer of a "library prop"
c = bpy.data.collections.new("FR lib Rock"); me = bpy.data.meshes.new("rock"); me.from_pydata([(0,0,0),(1,0,0),(0,1,0),(0,0,1)], [], [(0,1,2),(0,1,3),(1,2,3),(0,2,3)]); c.objects.link(bpy.data.objects.new("rock", me)); c[AU.KEY] = "own:Rock"; c["fr_size"] = [1.,1.,1.]
lp = MS.add_layer(sc, "boulder", source_collection=c).id; MS.paint(sc, lp, 30., -30., 9.)
def sig(scene, tag):
    out = {}
    for ly in MS.layers(scene):
        p = MS.live(scene).layer_points(ly.id)
        xy = np.round(np.stack([p["x"], p["y"]], 1), 4) if len(p) else np.zeros((0, 2))
        ob = MS.layer_object(scene, ly.id)
        src = MS.source_collection(scene, ly.id)
        out[ly.id] = (len(xy), hashlib.md5(xy.tobytes()).hexdigest()[:6], len(ob.data.vertices), src.name[:34] if src else None)
    print(tag, "region", repr(MS.region(scene)), "handler shapes", len(MS._shape_meshes())); [print("    ", k, v) for k, v in out.items()]
    return {k: v[:3] for k, v in out.items()}, {k: v[3] for k, v in out.items()}
a, sa = sig(sc, "before")
MS.set_region(sc, "temperate"); b, sb = sig(sc, "temperate"); print("places same:", a == b)
MS.change_layer(sc, lp, density=1.3) if False else None
sc2 = sc.copy(); print("copied scene:", MS.collection(sc2) is MS.collection(sc), "region", MS.region(sc2))
p = "/tmp/claude-0/s/057026957399/scratchpad/p1.blend"
bpy.ops.wm.save_as_mainfile(filepath=p); d, _ = sig(bpy.context.scene, "after the save"); print("same:", d == b)
bpy.ops.wm.open_mainfile(filepath=p); sc = bpy.data.scenes[sc.name] if False else bpy.context.scene
e, se = sig(sc, "opened"); print("same:", e == b, se == sb)
MS.set_region(sc, ""); f, sf = sig(sc, "no region again"); print("same as before:", f == a, sf == sa)
