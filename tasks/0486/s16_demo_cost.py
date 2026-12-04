from h import *
from fresing_render.blender import spool, paths, animation
start()
fn = "/tmp/claude-0/s/demo/made/Demo é/9.9.9/Vessel in a wind park 9.9.9.blend"
bpy.ops.wm.open_mainfile(filepath=fn); sc = bpy.context.scene
print("scenes", [s.name for s in bpy.data.scenes], "frames", sc.frame_start, sc.frame_end, "objects", len(sc.objects))
for sp in sc.fresing.spools:
    print("spool", sp.name, sp.kind, sp.groove, "wound", round(sp.wound, 2), spool.status(sc, sp)[0][:70])
    print("  table keys:", {k: len(v[0]) for k, v in spool.tables(sc, sp).items()})
built = [a.name for a in sc.fresing.animations]
print("animations", built)
for f0 in (sc.frame_start, (sc.frame_start + sc.frame_end) // 2):
    print(f"frame cost from {f0} (best of 2 x 40) ms:", round(frame_cost(sc, 40, 2, f0), 2))
# the same with the drum switched off (what the drum costs)
for sp in sc.fresing.spools: sp.enabled = False
upd()
print("drum switched off: ms", round(frame_cost(sc, 40, 2, (sc.frame_start + sc.frame_end) // 2), 2))
