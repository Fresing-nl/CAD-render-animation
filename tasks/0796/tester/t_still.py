"""Still water: banks, island, a creeping thing, a wheel spinning on the spot, a tall pile, strips, spray on small cells."""
from t_util import *
sys.path.insert(0, os.path.join(HERE, "..", "proto"))
import bpy  # noqa (only so that numpy is the same)
Wm = shapes.wheel(.4, .25, .02)
def pond(closed, island=True, n=120, dx=.05):
    X, Y = np.meshgrid((np.arange(n) + .5) * dx, (np.arange(n) + .5) * dx); c = n * dx / 2
    r = np.hypot(X - c, Y - c); b = -.8 + (r / c) ** 2 * 1.0 + .02 * np.sin(9 * X) * np.cos(7 * Y)
    if island: b = np.maximum(b, .3 - np.hypot(X - c - .6, Y - c) * 1.2)
    return FP.Patch(0, 0, dx, b, np.zeros_like(b), closed=closed)
def rest(closed):
    p = pond(closed); V = water(p)
    for _ in range(24 * 10): p.frame()
    return f"max |h-h0| {np.abs(p.h-p.h0).max()*1e3:.4f} mm, |u| {np.abs(p.u).max():.5f}, drawn off (depth>4mm) {np.abs((p.surface()-p.app)[p.h0>.004]).max()*1e3:.4f} mm, dV {water(p)-V:.2e}"
run("pond+banks+island at rest closed 10 s", lambda: rest(True))
run("pond+banks+island at rest open 10 s", lambda: rest(False))
def after(closed):
    p = pond(closed); b = FP.Body(Wm); V = water(p)
    for k in range(48): p.frame([(b, M(3 + math.cos(k * .2), 3 + math.sin(k * .2), -.3), (0, 0))], spray=False)
    p.frame(); out = []
    for s in range(6):
        for _ in range(24 * 5): p.frame(spray=False)
        out.append(round(float(np.abs((p.surface() - p.app)[p.h0 > .1]).max() * 1e3), 2))
    return f"mm off each 5 s after the thing left {out}; dV {water(p)-V:+.4f} m3 of {V:.2f} (border {p.border:+.4f}) sub {p.nsub}"
run("pond stirred then left, closed", lambda: after(True))
run("pond stirred then left, open", lambda: after(False))
def creep(v, h=.6, body=None, z=-.2, n=96):
    p = flat(100, 100, .05, h, closed=True, waves=True); b = FP.Body(Wm if body is None else body); m0 = M(2, 2.5, z)
    for _ in range(120): p.frame([(b, m0, (0, 0))])
    d = []; T = []; prev = p.surface().copy(); fl = 0
    probe = (slice(20, 80), slice(20, 80))
    for k in range(n):
        p.frame([(b, M(2 + v * k / 24, 2.5, z), (v, 0))]); s = p.surface(); far = p.Tw == 0
        fl = max(fl, float(np.abs(s - prev)[probe][far[probe]].max())); d.append(float(np.abs(s)[probe][far[probe]].max())); T.append(float(p.Tw.sum()) * .0025); prev = s.copy()
    T = np.array(T)
    return f"largest height in the water {max(d)*1e3:.1f} mm, biggest change picture to picture {fl*1e3:.1f} mm, volume under water {T.min()*1e3:.1f}..{T.max()*1e3:.1f} l, picture-to-picture jump {np.abs(np.diff(T)).max()*1e3:.1f} l, sub {p.nsub}"
run("thing standing still", lambda: creep(0.))
for v in (.002, .02, .1): run(f"thing creeping {v} m/s", lambda: creep(v))
run("tall pile 0.3 creeping .02", lambda: creep(.02, body=shapes.cylinder(.3, -1, 1, .02), z=0))
def spin(mesh_like):
    # points sampled over a perfect cylinder as live.py does, spinning about its axle: the shape does not change
    n = 64; a = np.arange(n) * 2 * np.pi / n
    V = np.concatenate([np.stack([.5 * np.cos(a), np.full(n, y), .5 * np.sin(a)], 1) for y in (-.18, .18)]); T = []
    for i in range(n):
        j = (i + 1) % n; T += [(i, j, n + j), (i, n + j, n + i)]
        if 0 < i < n - 1: T += [(0, i, i + 1), (n, n + i, n + i + 1)]
    P = shapes.of_mesh(V, T, .05 * .45); b = FP.Body(P, wheel=.5); p = flat(100, 100, .05, .45, closed=True); d = []; tot = 0; prev = None; S = []
    for k in range(120): p.frame([(b, M(2.5, 2.5, .05), (0, 0))])
    for k in range(96):
        p.frame([(b, M(2.5, 2.5, .05, Ry(k * .35)), (0, 0))]); s = p.surface(); far = p.Tw == 0; d.append(float(np.abs(s[far]).max()))
        if prev is not None: tot = max(tot, float(np.abs(s - prev)[far].max()))
        prev = s.copy(); S.append(p.Tw.sum() * 2.5)
    return f"height {max(d)*1e3:.1f} mm, picture-to-picture {tot*1e3:.1f} mm, volume under water {min(S):.1f}..{max(S):.1f} l (should not change), drops {len(p.drops.r)}"
run("round wheel spinning on the spot", lambda: spin(True))
def tall(U, h, r=.4):
    p = flat(200, 120, .05, h, U, .025, waves=False); b = FP.Body(shapes.cylinder(r, -h - 2, 3, .02)); q = []; over = []
    for k in range(24 * 8):
        p.frame([(b, M(3, 3), (0, 0))], spray=False)
        if k > 96:
            i = int(3 / .05); q.append(float((p.u[:, i] * p.h[:, i - 1])[p.Tw[:, i] > 0].sum() * .05)); over.append(float(p.h[p.Tw > 0].mean()))
    return f"pile top 3 m above the water: flow THROUGH the pile {np.mean(q):.3f} m3/s of {U*h*2*r:.3f} that meets it ({100*np.mean(q)/(U*h*2*r):.0f} %), water standing on it {np.mean(over)*1e2:.1f} cm"
for U, h in ((1.2, .6), (2., .6), (3., .6), (4., 1.), (3., .3)): run(f"tall pile {U} m/s, {h} m", lambda: tall(U, h))
def strips():
    rng = np.random.default_rng(1); n, m = 70, 300
    p = FP.Patch(0, 0, .05, rng.random((m, n)) * .2 - .5, np.zeros((m, n)), waves=False, closed=False)
    p.h = (p.h + rng.random((m, n)) * .2 * (rng.random((m, n)) > .2)).astype(F); p.u += rng.normal(0, 1, p.u.shape).astype(F); p.v += rng.normal(0, 1, p.v.shape).astype(F); p.h[rng.random((m, n)) > .8] = 0
    a = p._step(.004, strips=True); b = p._step(.004, strips=False)
    return [float(np.abs(x - y).max()) for x, y in zip(a, b)]
run("strips = whole (random state)", strips)
def fine():
    p = flat(200, 200, .01, .05, closed=True); b = FP.Body(shapes.wheel(.4, .25, .006), wheel=.4); V = water(p); w = []
    for k in range(48): p.frame([(b, M(.5 + .8 * (k % 12) / 11, 1, .35), (8, 0))]); w.append(water(p) - V)
    return f"cells 1 cm, 5 cm deep, wheel 8 m/s: water changes by {min(w)*1e6:+.0f} .. {max(w)*1e6:+.0f} cm3 of {V*1e6:.0f}; drops {len(p.drops.r)}"
run("spray on small cells", fine)
