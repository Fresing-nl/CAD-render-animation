"""Dragging: does the water ever calm down, how long can one picture take, how long does the settling block? python t_drag.py <dx>"""
from t_live_util import *
dx = float(sys.argv[1]); sc, W, i = scenes.rock(dx); print("cells", W.p.nx, W.p.ny, "solver", type(W.p).__name__)
ob = bpy.data.objects["Rock"]; ob.location.x += .3; bpy.context.view_layer.update(); n = 0; best = 0; z0 = None; fl = []; t0 = time.time(); T = []
while n < 24 * 12 and time.time() - t0 < 45:
    t = time.perf_counter(); r = live._drag(); T.append(time.perf_counter() - t); n += 1; best = max(best, W.calm); z = Zs()
    if z0 is not None: fl.append((np.abs(z - z0).max(), int((np.abs(z - z0) > .01).sum())))
    z0 = z
    if r is None: break
fl = np.array(fl[24:]); print(f"after the mouse let go: {n/24:.0f} s of water worked out, came to rest: {r is None}; longest calm run {best} of the 72 needed; points DRAWN moving > 1 cm from picture to picture: median {np.median(fl[:,1]):.0f}, largest jump median {1e3*np.median(fl[:,0]):.0f} mm")
k = np.argmax(np.abs(z - z0)) if 0 else None
print(f"ms per picture median {1e3*np.median(T):.0f}")
def one(what, f):
    f(); bpy.context.view_layer.update(); t = time.perf_counter(); live._drag(); print(f"  {what}: one picture {time.perf_counter()-t:.2f} s, sub-steps {W.p.nsub}, drops {len(W.p.drops.r)}", flush=True)
for v in (5, 10, 20, 29): one(f"mouse pulls the rock {v} m/s", lambda: setattr(ob.location, "x", ob.location.x + (v / 24) * (-1 if ob.location.x > 2 else 1)))
for v in (29, 29, 29): one(f"again {v} m/s", lambda: setattr(ob.location, "x", ob.location.x + (v / 24) * (-1 if ob.location.x > 2 else 1)))
t = time.perf_counter(); W.drop(-9999); sc.frame_set(2); print(f"settling after a drag blocks for {time.perf_counter()-t:.1f} s")
sc.frame_set(1); t = time.perf_counter(); W.drop(2); sc.frame_set(25); print(f"a jump of 24 frames blocks {time.perf_counter()-t:.1f} s (in the window up to 24 frames have no time box)")
