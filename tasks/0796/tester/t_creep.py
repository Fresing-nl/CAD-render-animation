"""Clean start (the thing already stands in level water): what a creeping / spinning / breathing thing does to still water."""
from t_util import *
Wm = shapes.wheel(.4, .25, .02)
def start(body, m, h, n=120):
    p = flat(n, n, .05, h, closed=True); p.Tw = p.raster([(body, m, (0, 0))]); p.T = p.soften(p.Tw); p.B = p.b0 + p.T
    p.h = np.maximum(p.s0 - p.B, 0).astype(F); return p
def go(body, mats, vels, h, wait=48):
    p = start(body, mats[0], h); V = water(p); prev = p.surface().copy(); D = []; Q = []; T = []
    for k in range(wait): p.frame([(body, mats[0], (0, 0))])
    rest = float(np.abs(p.surface())[p.Tw == 0].max())
    for m, v in zip(mats, vels):
        p.frame([(body, m, v)]); s = p.surface(); q = (p.Tw == 0); D.append(float(np.abs(s[q]).max())); Q.append(float(np.abs(s - prev)[q].max())); prev = s.copy(); T.append(float(p.Tw.sum()) * 2.5)
    return f"level at rest off {rest*1e3:.2f} mm | highest wave {max(D)*1e3:.1f} mm, change picture to picture max {max(Q[1:])*1e3:.1f} median {1e3*np.median(Q[1:]):.1f} mm | litres under water {min(T):.1f}..{max(T):.1f}, jump {max(np.abs(np.diff(T))):.2f}"
for nm, body, z in (("wheel on the bed", FP.Body(Wm), -.2), ("pile", FP.Body(shapes.cylinder(.3, -1, 1, .02)), 0), ("box 1x1 floating 20 cm deep", FP.Body(shapes.box(1, 1, -.2, 1, .02)), 0)):
    for v in (0, .005, .02, .1, .5):
        n = 72; run(f"{nm}, {v} m/s", lambda: go(body, [M(2.5 + v * k / 24, 3, z) for k in range(n)], [(v, 0)] * n, .6))
def cyl_mesh(n=64):
    a = np.arange(n) * 2 * np.pi / n; T = []
    V = np.concatenate([np.stack([.5 * np.cos(a), np.full(n, y), .5 * np.sin(a)], 1) for y in (-.18, .18)])
    for i in range(n):
        j = (i + 1) % n; T += [(i, j, n + j), (i, n + j, n + i)]
        if 0 < i < n - 1: T += [(0, i, i + 1), (n, n + i, n + i + 1)]
    return V, T
V, T = cyl_mesh(); P = shapes.of_mesh(V, T, .05 * .45)
run("smooth round wheel spinning on the spot", lambda: go(FP.Body(P, wheel=.5), [M(3, 3, .05, Ry(k * .35)) for k in range(96)], [(0, 0)] * 96, .45))
run("  the same standing still", lambda: go(FP.Body(P, wheel=.5), [M(3, 3, .05)] * 48, [(0, 0)] * 48, .45))
run("upright pile turning about its own axis", lambda: go(FP.Body(shapes.of_mesh(V[:, [0, 2, 1]] * (1, 1, 5), T, .0225)), [M(3, 3, 0, Rz(k * .1)) for k in range(96)], [(0, 0)] * 96, .45))
bar = FP.Body(shapes.box(3, .1, -1, 1, .02) + np.array([1.5, 0, 0]))
def sweep():
    p = start(bar, M(3, 3), .5)
    for k in range(72): p.frame([(bar, M(3, 3, 0, Rz(k * .15)), (0, 0))])
    return f"a 3 m arm sweeping round its own origin, tip {3*.15*24:.0f} m/s: drops {len(p.drops.r)}, sub {p.nsub}, {head(p)}"
run("arm", sweep)
