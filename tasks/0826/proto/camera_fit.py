"""Fit a camera to a reference photo (task 0826, tasks/0826/FROM-PICTURES.md) and lay the own model over it.
python camera_fit.py <points.json> [<van|truck> <out.png> [cab]]
points.json: {"photo": path, "free": ["pp"] or [], "set": {name: [u, v, x, y, z]}, "check": {...}}  (pixels; metres in the vehicle's
frame). "set" places the camera, "check" never does: its errors are the honest ones. A coordinate that no sheet gives is null in "set": it is
solved along with the camera (such a point still gives one equation) and printed. The photo stays on this machine."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw


def rot(r):
    a = np.linalg.norm(r)
    if a < 1e-12: return np.eye(3)
    k = r / a; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def look(eye, at):
    f = np.subtract(at, eye); f = f / np.linalg.norm(f); r = np.cross(f, [0, 0, 1.]); r /= np.linalg.norm(r)
    return np.stack([r, np.cross(f, r), f])                # picture right, picture down, depth


class Fit:
    def __init__(s, size, start_eye, free=(), at=(-1.8, 0, 1.1)):
        s.W, s.H, s.R0, s.free = *size, look(start_eye, at), free
        s.p = np.array([0, 0, 0, *start_eye, np.log(1.5 * max(size)), 0, 0], float)

    def project(s, X, p=None):
        p = s.p if p is None else p
        c = (np.atleast_2d(X) - p[3:6]) @ (rot(p[:3]) @ s.R0).T
        f = np.exp(p[6])
        return np.stack([s.W / 2 + p[7] * 1000 + f * c[:, 0] / c[:, 2], s.H / 2 + p[8] * 1000 + f * c[:, 1] / c[:, 2]], 1), c[:, 2] / f

    def solve(s, U, X):
        n = [0, 1, 2, 3, 4, 5] + ([6] if "f" in s.free else []) + ([7, 8] if "pp" in s.free else [])
        lam = 1e-2
        gap = np.argwhere(np.isnan(X)); s.X = np.where(np.isnan(X), [-1., 0., 1.], X); m = len(gap)      # unknown coordinates
        def res(p):
            Y = s.X.copy(); Y[gap[:, 0], gap[:, 1]] = p[9:]
            return (s.project(Y, p)[0] - U).ravel()
        s.p = np.concatenate([s.p[:9], s.X[gap[:, 0], gap[:, 1]]]); n = n + list(range(9, 9 + m)); I9 = np.eye(9 + m)
        e = res(s.p)
        for _ in range(400):
            J = np.stack([(res(s.p + d) - res(s.p - d)) / 2e-5 for d in (I9[i] * 1e-5 for i in n)], 1)
            A = J.T @ J; step = np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-9), -J.T @ e)
            q = s.p.copy(); q[n] += step; eq = res(q)
            if eq @ eq < e @ e and (s.project(s.X, q)[1] > 0).all():
                done = np.abs(step).max() < 1e-9; s.p, e, lam = q, eq, lam * .4
                if done: break
            else: lam *= 3
            if lam > 1e12: break
        s.X[gap[:, 0], gap[:, 1]] = s.p[9:]; s.gap = gap
        return np.sqrt((e @ e) / len(U))


def main():
    J = json.load(open(sys.argv[1])); I = Image.open(J["photo"]).convert("RGB")
    get = lambda k: (list(J.get(k, {})), np.array([v[:2] for v in J.get(k, {}).values()], float), np.array([v[2:5] for v in J.get(k, {}).values()], float))
    n, U, X = get("set"); best = None
    for eye in J["eyes"]:
        for f in (1.0, 1.8, 3.5):
            t = Fit(I.size, eye, ("f", *J.get("free", ()))); t.p[6] = np.log(f * max(I.size))
            try: e = t.solve(U, X)
            except np.linalg.LinAlgError: continue
            if best is None or e < best[0]: best = (e, t)
    e, t = best
    print(f"camera at {np.round(t.p[3:6], 2)} m, focal length {np.exp(t.p[6]) / max(I.size) * 36:.0f} mm (36 mm picture), fit error {e:.1f} px")
    for k in ("set", "check"):
        nn, u, x = get(k)
        if not nn: continue
        if k == "set":
            x = t.X
            for i, c in t.gap: print(f"  found {nn[i]:26s} {'xyz'[c]} = {x[i, c]:.3f} m")
        q, d = t.project(x); r = np.linalg.norm(q - u, axis=1)
        for a, b, c, dd in zip(nn, q - u, r, d): print(f"  {k:5s} {a:26s} {b[0]:+6.1f} {b[1]:+6.1f} px  = {c * dd * 1000:4.0f} mm")
        print(f"  {k}: middle {np.median(r * d) * 1000:.0f} mm, largest {(r * d).max() * 1000:.0f} mm")
    np.savez(sys.argv[1] + ".npz", p=t.p, R0=t.R0, size=I.size)
    if len(sys.argv) > 2:
        import bpy, importlib
        kw = {"cab": sys.argv[4]} if len(sys.argv) > 4 else {}
        P, _S = importlib.import_module(sys.argv[2]).build(near=False, **kw)
        E = np.zeros((I.height, I.width), bool); whole = Image.new("L", I.size, 0); dw = ImageDraw.Draw(whole)
        for p in P:
            if p.mat in ("interior", "seat", "dark") or p.name in ("INNER SHELL", "UNDERSIDE"): continue
            q, d = t.project(p.V); T = p.T
            a, b, c = q[T[:, 0]], q[T[:, 1]], q[T[:, 2]]; face = (b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0] < 0
            m = Image.new("L", I.size, 0); dr = ImageDraw.Draw(m)
            for tri in q[T[face]]: dr.polygon([tuple(v) for v in tri], fill=255)
            for tri in q[T]: dw.polygon([tuple(v) for v in tri], fill=255)
            z = np.asarray(m) > 0; E |= z ^ (z & np.roll(z, 1, 0) & np.roll(z, -1, 0) & np.roll(z, 1, 1) & np.roll(z, -1, 1))
        g = np.asarray(I).copy(); w = np.asarray(whole) > 0
        o = w ^ (w & np.roll(w, 2, 0) & np.roll(w, -2, 0) & np.roll(w, 2, 1) & np.roll(w, -2, 1))
        g[E] = (255, 60, 40); g[o] = (255, 230, 0); Image.fromarray(g).save(sys.argv[3])


main()
