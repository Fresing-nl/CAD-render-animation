"""A frame range rendered in the background against the same frames set by hand. python t_render.py [blur]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t_live_util import *
import hashlib, tempfile
sc, W, i = scenes.wheels(0.15); sc.frame_start = 1
scenes.light(sc, (64, 36), 1); sc.cycles.use_denoising = False
x, y, z = *i["at"], i["level"]; scenes.camera(sc, (x + 6, y + 5.2, z + 2.3), (x - .2, y - .5, z + .1), 26)
if "blur" in sys.argv: sc.render.use_motion_blur = True
ref = {}; refm = {}
for f in range(1, 41): sc.frame_set(f); ref[f] = full(); refm[f] = [np.array(bpy.data.objects[n].matrix_world) for n, _ in W.things]
W.drop(-999); sc.frame_set(1); got = {}; eva = {}; calls = []
def after(s, dg):
    calls.append((s.frame_current, round(s.frame_subframe, 2)))
def written(s, *a):
    got[s.frame_current] = full(); eva[s.frame_current] = np.abs(np.array(bpy.data.objects[W.things[0][0]].matrix_world) - refm[s.frame_current][0]).max(); live_path[s.frame_current] = np.abs(W.path[s.frame_current][0] - refm[s.frame_current][0]).max()
live_path = {}
bpy.app.handlers.render_post.append(written); bpy.app.handlers.frame_change_post.append(after)
d = tempfile.mkdtemp(); sc.render.filepath = d + "/a_"; sc.frame_start = 1; sc.frame_end = 40; sc.frame_step = 1; t = time.time()
sc.render.image_settings.file_format = "PNG"
sc.frame_start = 30; sc.frame_end = 40
bpy.ops.render.render(animation=True, scene=sc.name)
print("rendered", len(got), "frames in", round(time.time() - t, 1), "s; frame changes seen", calls[:8])
for f in sorted(got)[:12]: print(f, "water drawn differs:", differ(got[f], ref[f]) or "same", f"{np.abs(np.frombuffer(got[f][0],'f')-np.frombuffer(ref[f][0],'f')).max()*1e3:.0f} mm", "| wheel's place as the handler read it off by", round(float(live_path[f]), 3), "m")
