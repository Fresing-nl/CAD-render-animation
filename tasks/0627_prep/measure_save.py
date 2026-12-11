# Prep 0627: saving the terrain without its meshes (a store string + emptied tiles). Run: ~/venv/bin/python tasks/0627_prep/measure_save.py <out dir> (from the repo root; reuses site() of measure_blender.py). Numbers: data/save.json
import sys, os, time, zlib, json
sys.path.insert(0, '.')
import bpy, numpy as np
from fresing_render.blender import maker_terrain as M
from fresing_render.core import terrain as T
sys.path.insert(0, 'tasks/0627_prep')
OUT = sys.argv[1]
R = {}
# bytes in an ID property?
bpy.ops.wm.read_factory_settings(use_empty=True)
c = bpy.data.collections.new("x")
try:
    c["b"] = b"\x00\x01\xff"
    R["id prop bytes"] = repr(c["b"])[:40]
except Exception as e:
    R["id prop bytes"] = "refused: " + str(e)[:80]
exec(open('tasks/0627_prep/measure_blender.py').read().split("def fresh():")[0].split("R: dict = {}")[1].replace("argv =", "_argv =").replace("PART, OUT = argv[0], argv[1]", "").replace("os.makedirs(OUT, exist_ok=True)", ""))
t = site()
M.build(bpy.context.scene, t)
def pack(t):
    meta, arrays = t.to_data()
    base = t.base.astype(np.float32)
    paint = np.clip(np.round(t.paint * 255.0), 0, 255).astype(np.uint8)
    blob = zlib.compress(base.tobytes(), 6) , zlib.compress(paint.tobytes(), 6)
    return meta, blob
a = time.perf_counter(); meta, blob = pack(t); R["pack s"] = time.perf_counter() - a
R["blob MB (base f32 + paint u8, zlib)"] = (len(blob[0]) + len(blob[1])) / 1e6
import base64
a = time.perf_counter()
txt = bpy.data.texts.new(".fr_terrain_store")
txt.from_string(json.dumps(meta) + "\n" + base64.b85encode(blob[0]).decode() + "\n" + base64.b85encode(blob[1]).decode())
R["text write s"] = time.perf_counter() - a
coll = bpy.data.collections[M.COLL]
a = time.perf_counter()
for ob in coll.objects:
    ob.data.clear_geometry()
R["clear 100 tiles s"] = time.perf_counter() - a
p = os.path.join(OUT, "light.blend")
bpy.ops.wm.save_as_mainfile(filepath=p, compress=False)
R["blend with tiles emptied + text store MB"] = os.path.getsize(p) / 1e6
a = time.perf_counter()
t.dirty = set(t.tile_ids())
for tx, ty in t.tile_ids():
    ob = bpy.data.objects[M.tile_name(tx, ty)]
    me = M._new_tile_mesh(ob.data.name + "_n", t.tile_arrays(tx, ty))
    old = ob.data
    # rebuild IN the same mesh: copy geometry from the new one (keeps pointers, no relations change)
    ob.data = me
    bpy.data.meshes.remove(old)
R["rebuild 100 tiles s"] = time.perf_counter() - a
# empty-scene reference
bpy.ops.wm.read_factory_settings(use_empty=True)
p2 = os.path.join(OUT, "empty.blend")
bpy.ops.wm.save_as_mainfile(filepath=p2, compress=False)
R["empty project MB"] = os.path.getsize(p2) / 1e6
# open + unpack
bpy.ops.wm.open_mainfile(filepath=p)
a = time.perf_counter()
s = bpy.data.texts[".fr_terrain_store"].as_string().split("\n")
meta = json.loads(s[0])
base = np.frombuffer(zlib.decompress(base64.b85decode(s[1])), np.float32)
paint = np.frombuffer(zlib.decompress(base64.b85decode(s[2])), np.uint8)
u = T.Terrain.from_data(meta, {"base": base.reshape(T.Terrain.from_data(meta).shape), "paint": paint.reshape((8,) + T.Terrain.from_data(meta).shape).astype(np.float32) / 255.0})
R["unpack s"] = time.perf_counter() - a
R["base equal"] = bool(np.array_equal(u.base, t.base))
R["paint max error"] = float(np.abs(u.paint - t.paint).max())
print(json.dumps(R, indent=1))
