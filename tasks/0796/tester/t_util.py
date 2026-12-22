"""0796 independent tester: helpers. Invented data only."""
import math, os, sys, time, traceback, warnings
os.environ.setdefault("OMP_NUM_THREADS", "1")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "proto"))
import numpy as np
warnings.filterwarnings("ignore")
import flowpatch as FP, shapes
F = np.float32


def M(x, y, z=0, R=None, s=1.0):
    m = np.eye(4); m[:3, 3] = (x, y, z)
    if R is not None: m[:3, :3] = R
    m[:3, :3] = m[:3, :3] * s
    return m


def Ry(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def Rz(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def flat(n, m, dx, h, U=0., man=0.0, closed=False, cls=None, **k):
    X = (np.arange(n) + .5) * dx; S = (man * U / h ** (2 / 3)) ** 2
    s = np.broadcast_to(-S * X, (m, n)).astype(F)
    return (cls or FP.Patch)(0, 0, dx, s - h, s, np.full((m, n + 1), U), np.zeros((m + 1, n)), manning=man, closed=closed, **k)


def water(p):
    return p.volume() + p.drops.volume() + p.drops.lost


def run(name, fn):
    t = time.time()
    try:
        r = fn()
    except Exception as e:
        r = "CRASH " + type(e).__name__ + ": " + str(e)[:150] + " @ " + traceback.format_exc().strip().splitlines()[-3].strip()[-60:]
    print(f"{name:42s} {r}  [{time.time() - t:.1f}s]", flush=True)


def head(p, V0=None):
    ok = all(np.isfinite(a).all() for a in (p.h, p.u, p.v, p.foam, p.surface()) + tuple(p.c) + ((p.waves.z,) if p.waves else ()))
    wet = p.h > .02
    s = "finite=%s hmin=%.2g umax=%.1f sub=%d drops=%d" % (ok, p.h.min(), max(np.abs(p.u).max(), np.abs(p.v).max()), p.nsub, len(p.drops.r))
    if V0 is not None: s += " dV/V=%.2e" % ((water(p) - V0) / V0)
    s += " surf %.2f..%.2f" % ((p.surface() - p.app).min(), (p.surface() - p.app).max())
    return s
