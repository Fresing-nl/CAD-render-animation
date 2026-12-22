"""Kit of study 0799: makes the app's own invented 11,000-part test model and saves it as a project (background)."""
import importlib
import os
import sys
import time

import bpy

OUT = sys.argv[sys.argv.index("--") + 1]
os.makedirs(OUT, exist_ok=True)
blend = os.path.join(OUT, "machine.blend")
if not os.path.isfile(blend):
    base = next(m[: -len(".core.scatter")] for m in list(sys.modules) if m.endswith(".core.scatter"))
    stress = importlib.import_module(base + ".pccheck.stress")
    step = os.path.join(OUT, "machine.step")
    t = time.time()
    info = stress.make_model(step)
    print(f"made {info['placed']} parts in {time.time() - t:.0f} s", flush=True)
    t = time.time()
    bpy.ops.fresing.import_step(filepath=step, quality="draft")
    print(f"read in {time.time() - t:.0f} s", flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
