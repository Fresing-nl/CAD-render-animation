"""One fresh Linux process per distance. Supply far, normal or near on the command line."""

import resource
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from fresing_render.core import landmarks

start = time.perf_counter()
models = [landmarks.build(key, sys.argv[1]) for key in landmarks.CATALOGUE]
print(
    sys.argv[1],
    round(time.perf_counter() - start, 3),
    "seconds",
    sum(m.triangles for m in models),
    "triangles",
    round(sum(a.nbytes for m in models for p in m.parts.values() for a in p.values()) / 2**20, 2),
    "MiB arrays",
    round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 2),
    "MiB peak process",
)
