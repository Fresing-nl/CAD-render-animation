"""Odds: an open barge (single skin), foam/flicker in the empty river as DRAWN, seam, height of things under a ring, spray in 0.02 m, two at a time."""
from t_live_util import *
def shell(L, B, D, H, dx):   # an open box of sheet: bottom + four sides, no deck
    V = np.array([(x, y, z) for x in (-L / 2, L / 2) for y in (-B / 2, B / 2) for z in (-D, H)], float); T = [(0, 2, 6), (0, 6, 4)]
    for a, b, c, d in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6)): T += [(a, b, c), (a, c, d)]
    return V, T
def barge(deck):
    V, T = shell(3, 1.5, .4, .3, .05); T = T + ([(1, 3, 7), (1, 7, 5)] if deck else []); b = FP.Body(shapes.of_mesh(V, T, .0225)); p = flat(120, 120, .05, 1., closed=True)
    R = p.raster([(b, M(3, 3), (0, 0))]); s = f"pushes {R.sum()*2.5:.0f} l under water (true {3*1.5*.4*1e3:.0f} l)"
    for k in range(48): p.frame([(b, M(3, 3 , 0), (0, 0))])
    return s + f"; middle of the hold: water drawn {float(p.surface()[60,60]):+.2f} m, Tw there {float(p.Tw[60,60]):.3f}"
run("barge, open hold", lambda: barge(False)); run("barge with a deck", lambda: barge(True))
sc, W, i = scenes.rock(0.05, live=False); far = bpy.data.objects["Rock"]; far.location.x += 300; bpy.context.view_layer.update(); x, y = i["at"]
W = live.add(sc, "river 1", [(far, 0)], (x - 3.5, y - 5.0, x + 9.0, y + 5.5), .05); app = W.edge_app.reshape(-1)[W.used]; pr = None; n = []; wetc = W._corner((W.p.h0 > .004).astype(F)) >= .999
for f in range(60):
    W.p.frame([]); P = W.picture(); z = P["z"]
    if pr is not None: n.append(((np.abs(z - pr) > .003).sum(), np.abs(z - pr).max()))
    pr = z
e = np.abs(z - app); print(f"empty river as DRAWN after 2.5 s: off the app's river up to {e.max()*1e3:.0f} mm, where the water is all round the point {e[wetc].max()*1e3:.0f} mm ({(e[wetc]>.005).sum()} points over 5 mm), flickering: {np.median([a for a,_ in n]):.0f} points move > 3 mm every picture, by up to {1e3*np.median([b for _,b in n]):.0f} mm; foam drawn up to {P['foam'].max():.2f}, stir {P['stir'].max():.2f}")
ny, nx = W.p.ny, W.p.nx; Z = W.edge_app.copy().reshape(-1); Z[W.used] = z; Z = Z.reshape(ny + 1, nx + 1); D = Z - W.edge_app
print("border row off the app:", max(np.abs(D[0]).max(), np.abs(D[-1]).max(), np.abs(D[:, 0]).max(), np.abs(D[:, -1]).max()))
