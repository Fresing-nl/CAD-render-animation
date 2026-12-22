"""The graphics card's solver against NumPy (software Vulkan / OpenGL under xvfb). python t_gpu.py [pkl ...]"""
from t_util import *
import bpy, gpu
try: gpu.init()
except Exception as e: print("init", e)
import flow_gpu as FG, pickle
print(gpu.platform.renderer_get(), gpu.platform.backend_type_get())
def cmp(mk, bodies, n, marks=(1, 5, 24, 48, 96)):
    A, B = mk(FP.Patch), mk(FG.GpuPatch); out = []
    for f in range(n):
        b = bodies(f); A.frame(b); B.frame(b)
        if f + 1 in marks:
            out.append(f"f{f+1}: h {np.abs(A.h-B.h).max():.1e} u {max(np.abs(A.u-B.u).max(), np.abs(A.v-B.v).max()):.1e} foam {np.abs(A.foam-B.foam).max():.1e} drawn {np.abs(A.surface()-B.surface()).max()*1e3:.1f}mm V {A.volume()-B.volume():+.1e} drops {len(A.drops.r)}/{len(B.drops.r)}")
    return " | ".join(out) + f" | GPU dV {water(B)-V0(B):+.1e} finite {np.isfinite(B.h).all()}"
V0 = lambda p: float(p.h0.sum(dtype=np.float64)) * p.dx ** 2
W = FP.Body(shapes.wheel(.4, .25, .02), wheel=.4)
run("closed box, wheel round (one step, same numbers)", lambda: cmp(lambda c: flat(100, 80, .05, .5, closed=True, cls=c), lambda f: [(W, M(2.5 + math.cos(f * .1), 2, -.1), (-2.4 * math.sin(f * .1), 0))], 96))
def shore(c):
    rng = np.random.default_rng(2); X, Y = np.meshgrid(np.arange(90) * .05, np.arange(70) * .05); b = -.5 + (Y - 1.75) ** 2 * .3 + .05 * np.sin(6 * X) * np.cos(5 * Y)
    return c(0, 0, .05, b, np.zeros_like(b), closed=True)
run("pond with banks", lambda: cmp(shore, lambda f: [(W, M(2 + .02 * f, 1.7, -.1), (.48, 0))], 96))
def state():
    a, b = shore(FP.Patch), shore(FG.GpuPatch); r = np.random.default_rng(3); h = (a.h0 + r.random(a.h.shape) * .2 * (r.random(a.h.shape) > .3)).astype(F); u = r.normal(0, 1, a.u.shape).astype(F); v = r.normal(0, 1, a.v.shape).astype(F); u[:, 0] = u[:, -1] = 0; v[0] = v[-1] = 0
    for p in (a, b): p.h, p.u, p.v = h.copy(), u.copy(), v.copy(); p._run(p.T, p.T, 1, .003, False)
    d = np.abs(a.u - b.u); j, i = np.unravel_index(d.argmax(), d.shape); return f"h {np.abs(a.h-b.h).max():.1e} u {d.max():.1e} (cells over 1e-3: {(d>1e-3).sum()} of {d.size}; worst: depth beside {a.h[j,max(i-1,0)]:.2e} {a.h[j,min(i,89)]:.2e}, numpy {a.u[j,i]:.3f} gpu {b.u[j,i]:.3f}) v {np.abs(a.v-b.v).max():.1e} V {a.volume()-b.volume():+.1e}"
run("ONE step from a random wild state", state)
for path in sys.argv[1:]:
    d = pickle.load(open(path, "rb")); Bd = [FP.Body(P, n, w) for n, w, P in d["bodies"]]; path_ = d["path"]
    def at(f):
        f = min(f + 40, max(path_)); m = path_[f]; l = path_.get(f - 1, m); return [(b, A, ((A[0, 3] - L[0, 3]) * d["fps"], (A[1, 3] - L[1, 3]) * d["fps"])) for b, A, L in zip(Bd, m, l)]
    run(os.path.basename(path), lambda: cmp(lambda c: c(d["x0"], d["y0"], d["dx"], d["bed"], d["surf"], d["u0"], d["v0"], fps=24, manning=.035), at, 48, (1, 5, 24, 48)))
for n, m in ((3, 3), (7, 9), (8, 8), (257, 3)): run(f"GPU patch {n}x{m}", lambda: cmp(lambda c: flat(n, m, .05, .6, U=1., man=.03, cls=c), lambda f: [], 12, (12,)))
