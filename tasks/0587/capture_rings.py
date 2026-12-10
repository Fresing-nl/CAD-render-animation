"""Task 0587: read a STEP file in one process (no helpers) and keep what ``tube_mesh.rings`` was given – the real inputs
the two prototypes are measured on.

    FRESING_IMPORT_WORKERS=0 ~/venv/bin/python tasks/0587/capture_rings.py <model.step> <work dir> [every]

Writes <work dir>/rings_inputs.npz (every <every>-th call: rows + gap + the answer) and rings_stats.json (every call:
D, n, seconds, the answer's length).
"""
import json
import os
import sys
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from fresing_render.importer import step_reader, tube_mesh  # noqa: E402

step, work = sys.argv[1], os.path.abspath(sys.argv[2])
every = int(sys.argv[3]) if len(sys.argv) > 3 else 4
os.makedirs(work, exist_ok=True)
orig = tube_mesh.rings
stats, kept = [], {}


def rings(rows, gap_mm):
    t = time.perf_counter()
    out = orig(rows, gap_mm)
    dt = time.perf_counter() - t
    k = len(stats)
    stats.append((rows.shape[0], rows.shape[1], dt, len(out)))
    if k % every == 0:
        kept[f"rows_{k}"] = np.asarray(rows, dtype=np.float64)
        kept[f"gap_{k}"] = np.float64(gap_mm)
        kept[f"keep_{k}"] = np.asarray(out, dtype=np.int64)
    return out


tube_mesh.rings = rings
t0 = time.perf_counter()
step_reader.read_step(step, os.path.join(work, "cache"), "normal")
wall = time.perf_counter() - t0
np.savez_compressed(os.path.join(work, "rings_inputs.npz"), **kept)
json.dump({"wall": wall, "calls": stats}, open(os.path.join(work, "rings_stats.json"), "w"))
s = np.array(stats)
print(f"reader {wall:.1f} s; rings calls {len(s)}, {s[:, 2].sum():.2f} s; D median {np.median(s[:, 0]):.0f} "
      f"max {s[:, 0].max():.0f}; n median {np.median(s[:, 1]):.0f} max {s[:, 1].max():.0f}; kept {len(kept) // 3}")
