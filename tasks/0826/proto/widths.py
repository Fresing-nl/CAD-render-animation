"""Half widths of a vehicle by length (rows of height), own skin, mirrors left out: python widths.py <van|truck> [cab]. For the comparison with a top and a front view."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np, importlib
_P, S = importlib.import_module(sys.argv[1]).build(near=False)
X = [float(v) for v in sys.argv[2].split(",")]
print("z \\ x  " + "".join(f"{x:7.2f}" for x in X))
for z in (.5, .8, 1.1, 1.3, 1.5, 1.7, 1.9, 2.1, 2.3, 2.4, 2.45):
    r = [S.on((x, 3, z), (0, -1, 0)) for x in X]
    print(f"{z:5.2f}  " + "".join("      -" if h is None else f"{h[0][1] * 1000:7.0f}" for h in r))
