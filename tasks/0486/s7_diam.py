from h import *
from fresing_render.blender import spool, paths
from fresing_render.core import spool as S
import chk
sc = fresh("test_spool.step"); spool.set_up_test_model(sc)
sp = spool.find(sc, "Drum"); cab = paths.find(sc, sp.cable)
print("barrel CAD: groove bottom r 150 mm, flanges ±200 mm, flange Ø600")
for dd in (0.02, 0.03, 0.1, 0.3):
    cab = paths.find(sc, sp.cable); cab.diameter = dd; upd(); sp = spool.find(sc, "Drum")
    path = spool.path_of(sc, sp)
    print(f"Ø{dd*1000:.0f}: r1 {sp.r1*1000:.1f} mm (rope surface at r {1000*(sp.r1-dd/2):.1f}), spool d {path.spool.d*1000:.1f}, pitch {path.spool.pitch*1000:.1f}, layers {path.layer_count}, holds {path.total:.1f} m, status '{spool.status(sc, sp)[0][:80]}'")
    bpy.ops.fresing.spool_read() if False else None
# Read it again with Ø300
sc.fresing.spools_index = spool.index_of(sc, sp) if hasattr(spool, 'index_of') else 0
try:
    r = bpy.ops.fresing.spool_read(); sp = spool.find(sc, "Drum")
    print("Read it again:", r, "r1", round(sp.r1*1000,1), sc.fresing.last_message[:200])
except Exception as e:
    print("read raised", e)
