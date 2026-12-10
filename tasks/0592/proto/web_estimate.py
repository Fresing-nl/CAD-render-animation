"""Task 0592: how big the 200 cartons' motion would be on the 3D web page, with the app's own key thinning for moving
parts (``core/web3d_keys.node_track``: every frame within 0.1 mm / 0.05° as the page plays it). Branch / study only.

    ~/venv/bin/python web_estimate.py
"""
from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))
import numpy as np  # noqa: E402

import flow  # noqa: E402
from fresing_render.core import web3d_keys as K  # noqa: E402
from make_conveyor import LINE  # noqa: E402

r = flow.run(LINE, n=200)
F, n = r.alive.shape
keys = 0
bytes_ = 0
for i in range(n):
    al = np.flatnonzero(r.alive[:, i])
    f0, f1 = al[0], al[-1]
    t = r.P[f0:f1 + 1, i].astype(np.float64)
    y = r.yaw[f0:f1 + 1, i].astype(np.float64)
    q = np.column_stack([np.zeros_like(y), np.zeros_like(y), np.sin(y / 2), np.cos(y / 2)])
    tr = K.node_track(t, q, reach=math.hypot(*LINE["carton"][:2]) / 2, frames=np.arange(len(t)) / r.fps)
    k = len(tr.keys)
    keys += k
    paths = len(tr.paths)
    bytes_ += k * (2 + 6 * ("translation" in tr.paths) + 6 * ("rotation" in tr.paths))  # time + 3x16 bit + quat 3x16
out = {"products": n, "frames": F, "kept_moments": keys, "per_product": keys / n,
       "estimate_kb_before_compression": bytes_ / 1024}
print(json.dumps(out, indent=1))
json.dump(out, open(os.path.join(HERE, "out", "web_estimate.json"), "w"), indent=1)
