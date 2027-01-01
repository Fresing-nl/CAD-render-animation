"""Twenty invented random streets through the real place and world checks."""
from collections import Counter
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path[:0] = [str(Path.cwd()), str(Path.cwd()/"tools")]
import make_test_places as places
from fresing_render.core import mapdata, place_details, place_fit, place_forecourt as fc, real_place, world_check


def run(seed):
    code = tuple(fc.FRONTAGES)[seed % len(fc.FRONTAGES)]
    data = mapdata.read(json.dumps(places.big("town", 194, seed=seed).data()).encode())
    ready = place_fit.work_out(lambda: real_place.make(data, places.LAT, places.LON, 194),
                               country=code, details=place_details.Options(frozenset({"drives"})))
    meshes = [m for m in ready.details.meshes if m.kind == "drive"]
    for m in meshes:
        assert np.isfinite(m.vertices).all() and len(m.faces) == len(m.finishes)
    report = world_check.inspect(ready, seed=seed)
    assert len(report.samples) == 100
    print(seed, code, len(meshes), Counter(f.code for f in report.findings), flush=True)


if __name__ == "__main__":
    for number in range(20):
        run(number)
