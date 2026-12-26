"""Study 0590 – print what the finder made of one model: its bodies (parts) and joints.

    ~/venv/bin/python tasks/0590/proto/debug.py <cache root> <model> [--names]
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finder  # noqa: E402
import model  # noqa: E402

root, name = sys.argv[1], sys.argv[2]
m = model.load(os.path.join(root, name), name)
r = finder.find(m, names="--names" in sys.argv)
for k, b in enumerate(r.bodies):
    print(f"B{k}{'*' if k == r.base else ''}: " + ", ".join(m.parts[i].name for i in b)[:200])
for j in r.joints:
    o = None if j.o is None else np.round(j.o, 1)
    print(f"  {j.kind:5s} B{j.a}->B{j.b} loop={j.loop} d={np.round(j.d, 3)} o={o} n={len(j.moving)} {j.why}")
print(r.loops, r.times)
