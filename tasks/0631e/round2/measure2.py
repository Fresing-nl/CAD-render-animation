"""Route 2's limits in numbers: ``measure2.py fit`` = how many drops lie inside rock when the kept simulation is used on a
site it was not made for (moved sideways, stretched, thinner); ``measure2.py seam <folder of clip PNGs>`` = how much the
picture changes from the last frame to the first, against any other step."""
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if sys.argv[1] == "seam":
    from PIL import Image
    fr = [np.asarray(Image.open(p).convert("L"), float) for p in sorted(glob.glob(os.path.join(sys.argv[2], "*.png")))]
    d = np.array([np.abs(fr[(i + 1) % len(fr)] - fr[i]).mean() for i in range(len(fr))])
    lum = np.array([f.mean() for f in fr])
    print("RESULT frames", len(fr), "change step to step: median", round(float(np.median(d[:-1])), 3),
          "highest", round(float(d[:-1].max()), 3), "last to first", round(float(d[-1]), 3), "brightness", lum.min().round(2), "-", lum.max().round(2))
else:
    import lib2 as L
    import r1
    import r2
    sc, bvh, stones, wn, mesh = L.scene2()
    gr = r1.Ground(bvh, L.X0 - 0.8, L.X0 + 4.2, -3.4, 3.4)
    mats = {"drop": L.mat_drops("a"), "foam": L.mat_drops("b")}
    for name, st, mv in (("as made", (1, 1, 1), 0), ("moved 0.1 m along the lip", (1, 1, 1), 0.1), ("moved 0.25 m", (1, 1, 1), 0.25),
                         ("moved 0.5 m", (1, 1, 1), 0.5), ("mirrored", (1, -1, 1), 0),
                         ("0.8 x as wide", (1, 0.8, 1), 0), ("1.25 x as wide", (1, 1.25, 1), 0)):
        pl = r2.Player(os.path.join(os.environ.get("FR2_SIM") or os.path.join(r2.HERE, "sim"), "r2_fall.npz"), mats, (0, mv, 0), st)
        at, P, V = pl.d["drop"]
        p = pl.place(P[::11].astype(float))
        p = p[(p[:, 2] > L.FOOT + 0.15) & (p[:, 2] < L.TOP - 0.1) & (np.abs(p[:, 1]) < 3.2)]
        inside = p[:, 2] < gr.at(p[:, 0], p[:, 1]) - 0.03
        print("RESULT", name, "drops inside rock", round(100 * float(inside.mean()), 1), "%")
