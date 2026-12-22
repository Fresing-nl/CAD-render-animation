"""t_render with the place read from the handler's own depsgraph (patched in memory, the prototype untouched)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from t_live_util import live
def mats(self, dg=[None]):
    return [None if bpy.data.objects.get(n) is None else np.array((bpy.data.objects[n].evaluated_get(live.DG) if live.DG else bpy.data.objects[n]).matrix_world, dtype=np.float64) for n, _ in self.things]
live.DG = None; live.Water.mats = mats; old = live.on_frame
@bpy.app.handlers.persistent
def on_frame(scene, dg=None):
    live.DG = dg
    try: old(scene, dg)
    finally: live.DG = None
live.on_frame = on_frame; live.HANDLERS = (("frame_change_post", on_frame),) + live.HANDLERS[1:]
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "t_render.py")).read())
