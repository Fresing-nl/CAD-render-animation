"""The border between the patch and the app's river, in numbers: python seam.py <rock|wheels> <frame>"""
import sys, json, numpy as np, scenes, live
c, f = sys.argv[1], int(sys.argv[2])
sc, W, i = getattr(scenes, c)(.05)
p, me = W.p, None
import bpy
def z():
    me = bpy.data.objects[live.NAME].data; a = np.zeros(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', a); a = a.reshape(-1, 3)
    Z = np.full((p.ny + 1) * (p.nx + 1), np.nan); Z[W.used] = a[:, 2]; return Z.reshape(p.ny + 1, p.nx + 1)
wet = np.pad(p.h0 > .05, ((0, 1), (0, 1)))
out = dict(case=c)
worst = [0, 0, 0]
for k in range(2, f + 1):
    sc.frame_set(k); Z = z(); d = np.abs(Z - W.edge_app)
    e = np.concatenate([d[0][wet[0]], d[-1][wet[-2]], d[:, 0][wet[:, 0]], d[:, -1][wet[:, -2]]])
    # kink: how much steeper than the app's river the first cells inside are
    g = [np.nanmax(np.abs(np.where(wet, d, 0)[1:5]), initial=0), np.nanmax(np.abs(np.where(wet, d, 0)[:, 1:5]), initial=0), np.nanmax(np.abs(np.where(wet, d, 0)[:, -5:-1]), initial=0)]
    F = p.foam * p.show
    r = [float(np.nanmax(e)), float(max(g)), float(max(F[:, :3].max(), F[:, -3:].max(), F[:3].max(), F[-3:].max()))]
    worst = [max(a, b) for a, b in zip(worst, r)]
out.update(height_jump_at_border_mm=worst[0] * 1e3, largest_change_in_first_4_cells_mm=worst[1] * 1e3, foam_at_border=worst[2])
print('SEAM', json.dumps(out))
