"""Scrubbing in any order against a straight play-through, bit for bit; the kept frames thrown away in between."""
from t_live_util import *
sc, W, i = scenes.wheels(0.12)
sc.frame_end = 60
t = time.time(); live._reread(); ref = {}
print("cells", W.p.nx, W.p.ny, type(W.p).__name__)
for f in range(1, 61): sc.frame_set(f); ref[f] = full()
print("played", round(time.time() - t, 1), "s; memory of 60 pictures MB", round(W.bytes() / 1e6, 1), "drops at 60:", len(W.p.drops.r))
rng = np.random.default_rng(5); bad = {}
for rnd in range(3):
    if rnd == 1: W.seen.clear()
    if rnd == 2: W.drop(-10**6)
    for f in rng.integers(1, 61, 25):
        if rnd == 2 and rng.random() < .2: W.drop(int(rng.integers(1, 61)))
        sc.frame_set(int(f)); d = differ(full(), ref[int(f)])
        if d: bad.setdefault((rnd, int(f)), d)
    print("round", rnd, ("kept", "pictures thrown away", "all thrown away, random drops")[rnd], "different:", {k: v for k, v in bad.items() if k[0] == rnd} or "none", flush=True)
# a drag in between, then back to the time
ob = bpy.data.objects[W.things[0][0]]
sc.frame_set(30); ob.location.x += .4; bpy.context.view_layer.update(); print("mode after a move by hand:", W.mode)
for _ in range(10): live._drag()
sc.frame_set(31); sc.frame_set(30); print("after a drag, frame 30 different:", differ(full(), ref[30]) or "none")
