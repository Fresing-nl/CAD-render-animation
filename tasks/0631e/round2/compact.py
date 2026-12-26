"""Route 2, step 2: the simulation's points -> ONE small file that loops: ``compact.py <points folder> <out.npz> <points a
frame> <water level below> <x of the lip>``. 75 frames (3 s). Places to 0.6 mm, speeds to 0.3 m/s; the water below as a height
field (4 cm); how much foam lies where as 8 bits. The loop: the first 25 frames go over from the simulation's frames 76-100
to its frames 1-25, place by place (soft noise decides which place goes when)."""
import json
import os
import sys

import bpy  # noqa: F401  (mathutils comes with it)
import numpy as np
from mathutils import kdtree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

LOOPF, OVER, CELL, BOX = 75, 25, 0.04, 0.16


def smooth_noise(p, seed, cell):
    rng = np.random.default_rng(seed)
    g = rng.uniform(size=(64, 64, 64))
    q = p / cell + 1000.0
    i = np.floor(q).astype(int)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0
    for c in range(8):
        o = np.array([c & 1, c >> 1 & 1, c >> 2])
        w = np.prod(np.where(o, f, 1 - f), axis=1)
        j = (i + o) % 64
        out = out + w * g[j[:, 0], j[:, 1], j[:, 2]]
    return np.clip((out - 0.2) / 0.6, 0, 1)


def tree(p):
    kd = kdtree.KDTree(len(p))
    for i, q in enumerate(p.tolist()):
        kd.insert(q, i)
    kd.balance()
    return kd


def speed_scale(z, first, level):
    """Mantaflow's speeds are in its own units: the factor to m/s that finds the falling drops again a frame later."""
    a, b = z[f"spray_{first + 20}"], z[f"spray_{first + 21}"]
    b = b[b[:, 2] > level + 0.2]
    a = a[(a[:, 2] > level + 0.4) & (a[:, 5] < 0)]
    a = a[np.random.default_rng(1).permutation(len(a))[:500]]
    kd = tree(b[:, :3])
    best = (9, 0)
    for s in np.arange(5, 40, 0.5):
        p = a[:, :3] + a[:, 3:] * s / 25 - (0, 0, 0.5 * 9.81 / 625)
        best = min(best, (float(np.median([kd.find(q)[2] for q in p])), float(s)))
    return best[1], best[0]


def thin(fr, share, sc, cell=0.10):
    """Fewer points, but the SAME ones from frame to frame (found again by their speed), as dense everywhere as ``share``."""
    rng = np.random.default_rng(6)
    out, kept = [], None
    for a in fr:
        n = len(a)
        on = np.zeros(n, bool)
        if kept is None:
            on = rng.uniform(size=n) < share
        else:
            kd = tree(a[:, :3])
            for q in (kept[:, :3] + kept[:, 3:6] * sc / 25).tolist():
                _c, i, d = kd.find(q)
                if d < 0.03:
                    on[i] = True
            c = np.floor(a[:, :3] / cell).astype(int)
            _u, c = np.unique(c @ np.array([1, 4096, 4096 * 4096]), return_inverse=True)
            tot, have = np.bincount(c), np.bincount(c, on)
            need = share * tot - have                                     # born here since: made up, cell by cell
            on |= rng.uniform(size=n) < (np.maximum(need, 0) / np.maximum(tot - have, 1))[c]
            on &= rng.uniform(size=n) < np.where(need < 0, share * tot / np.maximum(have, 1), 1)[c]
        kept = a[on]
        out.append(kept)
    return out


class Points(dict):
    """sim.py's folder of files, read when asked for."""

    def __init__(self, folder):
        self.f = folder
        super().__init__(np.load(os.path.join(folder, "info.npz")))

    def __missing__(self, key):
        p = os.path.join(self.f, key + ".npy")
        return np.load(p) if os.path.exists(p) else np.zeros((0, 6), np.float32)


def main():
    src, dst = sys.argv[1:3]
    want = int(sys.argv[3]) if len(sys.argv) > 3 else 160_000
    z = Points(src)
    lo, hi, first, frames = z["lo"], z["hi"], int(z["first"]), int(z["frames"])
    level = float(sys.argv[4])
    sc, err = speed_scale(z, first, level)
    print("speed x", round(sc, 2), "m/s; next place found within", round(float(err) * 1000, 1), "mm")
    n = first + LOOPF + OVER
    assert frames >= n - 1, (frames, n)
    nx, ny = int((hi[0] - lo[0]) / CELL), int((hi[1] - lo[1]) / CELL)
    parts = {"drop": [], "foam": []}
    surf, lay = np.zeros((LOOPF, nx, ny), np.float32), np.zeros((LOOPF, nx, ny), np.float32)
    share = None
    out_x, lip = hi[0] - 0.45, float(sys.argv[5])                        # the simulation's pool stands higher: laid on the river's
    off = np.median([np.percentile(q[q[:, 0] > out_x - 0.6][:, 2], 90) for q in (z[f"flip_{first + 7 * i}"] for i in range(12))]) - level
    print("pool in the simulation stands", round(float(off), 3), "m higher")

    def sstep(a, b, x):
        t = np.clip((x - a) / (b - a), 0, 1)
        return t * t * (3 - 2 * t)

    def lay_on(a, seed):
        a = a.copy()
        a[:, 2] -= off * sstep(level + off + 0.9, level + off + 0.15, a[:, 2])
        a = a[(a[:, 0] > lip - 0.05)]
        return a[np.random.default_rng(seed).uniform(size=len(a)) < sstep(out_x, out_x - 1.3, a[:, 0])]
    for k in range(LOOPF):
        got = {"drop": [], "foam": []}
        for src_k, new in ((first + k, True), (first + k + LOOPF, False)):
            if k >= OVER and not new:
                continue
            f = (k + 0.5) / OVER if k < OVER else 1.0
            wa = f if new else 1 - f
            for kind in ("flip", "spray", "foam", "bubble"):
                a = z[f"{kind}_{src_k}"]
                if kind == "flip":
                    raw = a.copy()
                    raw[:, 2] -= off * sstep(level + off + 0.9, level + off + 0.15, raw[:, 2])
                a = lay_on(a, src_k)
                if k < OVER:
                    g = smooth_noise(a[:, :3] * (1, 1, 0.5), 3, 0.35)
                    m = (g < f) if new else (g >= f)
                    a = a[m]
                if kind == "flip":
                    near = raw[:, 2] < level + 0.16
                    i = np.clip(((raw[near, 0] - lo[0]) / CELL).astype(int), 0, nx - 1)
                    j = np.clip(((raw[near, 1] - lo[1]) / CELL).astype(int), 0, ny - 1)
                    h = np.full((nx, ny), level - 0.12, np.float32)
                    np.maximum.at(h, (i, j), raw[near, 2])
                    surf[k] += wa * h
                near = a[:, 2] < level + 0.16
                i = np.clip(((a[near, 0] - lo[0]) / CELL).astype(int), 0, nx - 1)
                j = np.clip(((a[near, 1] - lo[1]) / CELL).astype(int), 0, ny - 1)
                if kind == "flip":
                    # the falling water itself: the liquid points stand for drops
                    w = a[(a[:, 2] > level + 0.10) & (np.linalg.norm(a[:, 3:], axis=1) * sc > 1.9)]
                    got["drop"].append(np.concatenate([w, np.ones((len(w), 1))], 1))
                elif kind == "spray":
                    got["drop"].append(np.concatenate([a, np.zeros((len(a), 1))], 1))
                else:
                    np.add.at(lay[k], (i, j), 4.0 if kind == "bubble" else 1.0)
                    if kind == "foam":
                        a = a[a[:, 2] > level - 0.05]
                        got["foam"].append(np.concatenate([a, np.zeros((len(a), 1))], 1))
        for key in parts:
            a = np.concatenate(got[key])
            if share is None:
                share = {}
            if key not in share:
                loose = int((a[:, 6] == 0).sum()) if key == "drop" else 0           # spray: all of it
                share[key] = min(1.0, max(want * (0.75 if key == "drop" else 0.25) - loose, 0) / max(len(a) - loose, 1))
            parts[key].append(a if key == "foam" else a[(a[:, 6] == 0) | (np.random.default_rng(11 + k).uniform(size=len(a)) < share[key])])
    if share["foam"] < 1:
        parts["foam"] = thin(parts["foam"], share["foam"], sc)
    out = dict(lo=lo.astype(np.float32), hi=hi.astype(np.float32), vscale=np.float32(12.0 / 40), level=np.float32(level))
    rng = np.random.default_rng(2)
    for key, fr in parts.items():
        cnt = np.array([len(a) for a in fr])
        a = np.concatenate(fr)
        p = a[:, :3] + np.where(a[:, 6:] > 0, rng.normal(0, 0.012, (len(a), 3)), 0)
        v = a[:, 3:6] * sc
        # points of one frame sorted by 16 cm box; stored: the box (as a step from the last one) + 8 bits a side in it
        dim = np.ceil((hi - lo) / BOX).astype(int) + 1
        p = np.clip(p, lo, hi - 1e-4)
        q = np.floor((p - lo) / BOX).astype(int)
        cid = q[:, 0] * dim[1] * dim[2] + q[:, 1] * dim[2] + q[:, 2]
        o = np.lexsort((cid, np.repeat(np.arange(len(cnt)), cnt)))
        p, v, q, cid = p[o], v[o], q[o], cid[o]
        out[key + "_n"] = cnt.astype(np.int32)
        out[key + "_c"] = np.diff(cid, prepend=0).astype(np.int32)
        out[key + "_p"] = np.clip(((p - lo) / BOX - q) * 256, 0, 255).astype(np.uint8).T
        out[key + "_v"] = np.clip(np.round(v / 12.0 * 40), -40, 40).astype(np.int8).T
        out["dim"] = dim
    out["surf"] = np.clip((surf - (level - 0.12)) / 0.30 * 255, 0, 255).astype(np.uint8)
    out["lay"] = np.clip(np.sqrt(lay) / np.sqrt(np.quantile(lay[lay > 0], 0.99)) * 255, 0, 255).astype(np.uint8)
    np.savez_compressed(dst, **out)
    print("RESULT", json.dumps(dict(file_mb=round(os.path.getsize(dst) / 1e6, 2), drops=int(out["drop_n"].mean()),
                                    foam=int(out["foam_n"].mean()), share={k: round(v, 3) for k, v in share.items()})))


main()
