"""Things done to the water in a CLOSED box (every litre must stay) and an open river."""
from t_util import *
W = shapes.wheel(.4, .25, .02)
def go(p, mats, vels=None, body=None, spray=True):
    b = body if body is not None else FP.Body(W, wheel=.4)
    V = water(p); top = 0; bad = None
    for k, m in enumerate(mats):
        v = (0, 0) if vels is None else vels[k]
        t = time.time(); p.frame([(b, x, v) for x in (m if isinstance(m, list) else [m])], spray=spray); top = max(top, time.time() - t)
        if bad is None and not (np.isfinite(p.h).all() and np.isfinite(p.u).all() and np.isfinite(p.v).all()): bad = k
    return head(p, V) + f" badframe={bad} slowest={top*1e3:.0f}ms"
box = lambda h=.6, dx=.05, n=100, **k: flat(n, n, dx, h, closed=True, **k)
FAR = M(2.5, 2.5, 50)
run("dropped in from above", lambda: go(box(), [FAR] * 3 + [M(2.5, 2.5, -.2)] * 48))
run("pulled out", lambda: go(box(), [M(2.5, 2.5, -.2)] * 24 + [FAR] * 48))
run("in/out every frame", lambda: go(box(), [M(2.5, 2.5, -.2), FAR] * 48))
run("teleport every frame", lambda: go(box(), [M(1 + 3 * (k % 2), 1 + 3 * (k // 2 % 2), -.2) for k in range(96)]))
for v in (20, 29, 60):
    run(f"{v} m/s back and forth", lambda: go(box(), [M(2.5 + 1.8 * math.sin(k * v / 24 / 1.8), 2.5, -.2) for k in range(72)], [(v * math.cos(k * v / 24 / 1.8), 0) for k in range(72)]))
run("much larger than patch, below surface", lambda: go(box(), [M(2.5, 2.5, 0)] * 24 + [FAR] * 24, body=FP.Body(shapes.box(20, 20, -2, 1, .04))))
run("half outside", lambda: go(box(), [M(0 + .1 * math.sin(k), 2.5, -.2) for k in range(48)]))
run("corner, all but one cell outside", lambda: go(box(), [M(-.37, -.0, -.2)] * 24))
run("below the bed", lambda: go(box(), [M(2.5, 2.5, -5)] * 24))
run("rotated + scaled 3x", lambda: go(box(), [M(2.5, 2.5, -.2, Rz(k * .1) @ Ry(k * .2), 3) for k in range(48)]))
run("scale 0", lambda: go(box(), [M(2.5, 2.5, -.2, s=0)] * 12))
run("mirrored (-1)", lambda: go(box(), [M(2.5, 2.5, -.2, s=-1)] * 12))
run("NaN / inf matrix", lambda: go(box(), [M(np.nan, 2.5), M(np.inf, 1), M(1e30, 1)] * 4))
run("two overlapping", lambda: go(box(), [[M(2.4 + .02 * k, 2.5, -.2), M(2.8 - .02 * k, 2.5, -.2)] for k in range(24)]))
run("very thin plate 1 mm edge on", lambda: go(box(), [M(1 + k * .03, 2.5, 0) for k in range(72)], [(.72, 0)] * 72, FP.Body(shapes.box(.001, 1.5, -1, 1, .02))))
for h in (.005, .02, 20.):
    run(f"depth {h} m, wheel 3 m/s", lambda: go(box(h), [M(1 + .125 * (k % 24), 2.5, -h + .4 if h < 1 else -.1) for k in range(72)], [(3, 0)] * 72))
for fps in (1, 5, 60, 240):
    run(f"fps {fps}, wheel 3 m/s", lambda: go(box(fps=fps), [M(2.5 + 1.5 * math.sin(2 * k / fps), 2.5, -.2) for k in range(int(4 * fps))], [(3 * math.cos(2 * k / fps), 0) for k in range(int(4 * fps))]))
run("fps 1, 20 m/s, dx 2 cm", lambda: go(box(fps=1, dx=.02, n=200), [M(1 + (k % 2) * 2, 2, -.2) for k in range(4)], [(20, 0)] * 4))
for n, m in ((1, 1), (2, 2), (3, 3), (4, 4), (5, 60), (1, 40), (40, 1), (9, 9), (300, 6)):
    for cl in (True, False):
        def f():
            p = flat(n, m, .05, .6, U=0 if cl else 1., man=0 if cl else .03, closed=cl); V = water(p)
            for k in range(24): p.frame([(FP.Body(W, wheel=.4), M(n * .025, m * .025, -.2), (1, 0))])
            return head(p, V)
        run(f"patch {n}x{m} {'closed' if cl else 'open'}", f)
