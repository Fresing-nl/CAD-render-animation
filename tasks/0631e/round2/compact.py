"""Route 2, step 2: the simulation's points -> ONE small file that loops: ``compact.py <points.npz> <out.npz> [points a
frame]``. 75 frames (3 s). Places as 16-bit steps in the box (0.09 mm), speeds as 8 bits; the water below as a height
field (4 cm); how much foam lies where as 8 bits. The loop: the first 25 frames go over from the simulation's frames 76-100
to its frames 1-25, place by place (soft noise decides which place goes when)."""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

LOOPF, OVER, CELL = 75, 25, 0.04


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


def speed_scale(z, first):
    """Mantaflow's speeds are in its own units: the factor to m/s from the loose drops' fall (they gain g a second)."""
    a, b = z[f"spray_{first + 10}"], z[f"spray_{first + 11}"]
    from mathutils import kdtree                                       # the same drop one frame later
    sel = np.flatnonzero(a[:, 5] < np.quantile(a[:, 5], 0.4))[:4000]
    kd = kdtree.KDTree(len(b))
    for i, q in enumerate(b[:, :3]):
        kd.insert(q, i)
    kd.balance()
    best = None
    for s in np.geomspace(1, 60, 60):
        e = np.median([kd.find(a[i, :3] + a[i, 3:] * s / 25)[2] for i in sel[:400]])
        if best is None or e < best[0]:
            best = (e, s)
    return best[1], best[0]


def main():
    src, dst = sys.argv[1:3]
    want = int(sys.argv[3]) if len(sys.argv) > 3 else 160_000
    z = np.load(src)
    lo, hi, first, frames = z["lo"], z["hi"], int(z["first"]), int(z["frames"])
    level = float(sys.argv[4])
    sc, err = speed_scale(z, first)
    print("speed x", round(sc, 2), "m/s; next place found within", round(float(err) * 1000, 1), "mm")
    n = first + LOOPF + OVER
    assert frames >= n - 1, (frames, n)
    nx, ny = int((hi[0] - lo[0]) / CELL), int((hi[1] - lo[1]) / CELL)
    parts = {"drop": [], "foam": []}
    surf, lay = np.zeros((LOOPF, nx, ny), np.float32), np.zeros((LOOPF, nx, ny), np.float32)
    share = None
    for k in range(LOOPF):
        got = {"drop": [], "foam": []}
        for src_k, new in ((first + k, True), (first + k + LOOPF, False)):
            if k >= OVER and not new:
                continue
            f = (k + 0.5) / OVER if k < OVER else 1.0
            wa = f if new else 1 - f
            for kind in ("flip", "spray", "foam", "bubble"):
                a = z[f"{kind}_{src_k}"]
                if k < OVER:
                    g = smooth_noise(a[:, :3] * (1, 1, 0.5), 3, 0.35)
                    m = (g < f) if new else (g >= f)
                    a = a[m]
                near = a[:, 2] < level + 0.16
                i = np.clip(((a[near, 0] - lo[0]) / CELL).astype(int), 0, nx - 1)
                j = np.clip(((a[near, 1] - lo[1]) / CELL).astype(int), 0, ny - 1)
                if kind == "flip":
                    h = np.full((nx, ny), level - 0.12, np.float32)
                    np.maximum.at(h, (i, j), a[near, 2])
                    surf[k] += wa * h
                    # the falling water itself: each liquid point becomes several drops
                    w = a[(a[:, 2] > level + 0.10) & (np.linalg.norm(a[:, 3:], axis=1) * sc > 1.2)]
                    got["drop"].append(np.concatenate([np.repeat(w, 6, 0), np.ones((len(w) * 6, 1))], 1))
                elif kind == "spray":
                    got["drop"].append(np.concatenate([a, np.zeros((len(a), 1))], 1))
                else:
                    np.add.at(lay[k], (i, j), 1.0)
                    if kind == "foam":
                        a = a[a[:, 2] > level - 0.05]
                        got["foam"].append(np.concatenate([a, np.zeros((len(a), 1))], 1))
        for key in parts:
            a = np.concatenate(got[key])
            if share is None:
                share = {}
            if key not in share:
                share[key] = min(1.0, want * (0.75 if key == "drop" else 0.25) / len(a))
            keep = np.random.default_rng(11).uniform(size=len(a)) < share[key]           # by its number: mostly the same drops
            parts[key].append(a[keep])
    out = dict(lo=lo.astype(np.float32), hi=hi.astype(np.float32), vscale=np.float32(12.0 / 127), level=np.float32(level))
    rng = np.random.default_rng(2)
    for key, fr in parts.items():
        cnt = np.array([len(a) for a in fr])
        a = np.concatenate(fr)
        p = a[:, :3] + np.where(a[:, 6:] > 0, rng.normal(0, 0.012, (len(a), 3)), 0)
        v = a[:, 3:6] * sc
        # points of one frame sorted by place: the file packs better
        s = 0
        for c in cnt:
            q = np.floor((p[s:s + c] - lo) / 0.15).astype(int)
            o = np.lexsort((q[:, 2], q[:, 1], q[:, 0]))
            p[s:s + c], v[s:s + c] = p[s:s + c][o], v[s:s + c][o]
            s += c
        out[key + "_n"] = cnt.astype(np.int32)
        out[key + "_p"] = np.clip((p - lo) / (hi - lo) * 65535 + 0.5, 0, 65535).astype(np.uint16)
        out[key + "_v"] = np.clip(v / 12.0 * 127, -127, 127).astype(np.int8)
    out["surf"] = np.clip((surf - (level - 0.12)) / 0.30 * 255, 0, 255).astype(np.uint8)
    out["lay"] = np.clip(np.sqrt(lay) / np.sqrt(np.quantile(lay[lay > 0], 0.99)) * 255, 0, 255).astype(np.uint8)
    np.savez_compressed(dst, **out)
    print("RESULT", json.dumps(dict(file_mb=round(os.path.getsize(dst) / 1e6, 2), drops=int(out["drop_n"].mean()),
                                    foam=int(out["foam_n"].mean()), share={k: round(v, 3) for k, v in share.items()})))


main()
