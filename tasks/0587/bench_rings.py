"""Task 0587: today's ``tube_mesh.rings`` against the two prototypes, on the inputs capture_rings.py kept.

    ~/venv/bin/python tasks/0587/bench_rings.py <rings_inputs.npz> [--rust]
"""
import os
import sys
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fresing_render.importer import tube_mesh  # noqa: E402
import rings_numpy  # noqa: E402

data = np.load(sys.argv[1])
keys = sorted((k for k in data.files if k.startswith("rows_")), key=lambda k: int(k[5:]))
cases = [(data[k], float(data["gap_" + k[5:]]), list(data["keep_" + k[5:]])) for k in keys]
impls = [("today (NumPy)", tube_mesh.rings), ("better NumPy", rings_numpy.rings)]
if "--rust" in sys.argv:
    import fr_fast
    impls.append(("Rust (PyO3)", lambda rows, gap: fr_fast.rings(np.ascontiguousarray(rows, dtype=np.float64), gap)))
base = None
for name, f in impls:
    best = None
    for _rep in range(3):
        t = time.perf_counter()
        outs = [f(r, g) for r, g, _ in cases]
        dt = time.perf_counter() - t
        best = dt if best is None else min(best, dt)
    same = sum(list(map(int, o)) == list(map(int, k)) for o, (_, _, k) in zip(outs, cases))
    base = base or best
    print(f"{name:15} {best:7.3f} s for {len(cases)} tubes  x{base / best:6.1f}   same answer: {same}/{len(cases)}")
