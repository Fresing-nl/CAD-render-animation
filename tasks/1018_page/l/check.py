"""Run from either checkout. Pass the directory holding 1023a's core/build_check.py.
Example: git show ccce9b7a8:fresing_render/core/build_check.py > ../scratch/build_check.py
"""
import os
import statistics
import sys
import time

sys.path.insert(0, os.getcwd())
sys.path.insert(0, sys.argv[1])
import bpy  # noqa: F401   provides mathutils
import numpy as np
from build_check import inspect
from fresing_render.core import building_draw as D
from fresing_render.core import building_gen as G
from fresing_render.core.vehicles.kit import Part


def parts(d):
    """The building's place and what stands there are its finest persistent identifiers."""
    p = d.whole()
    triangles = p.fan()
    tags = np.repeat(p.tag, p.N)[triangles[:, 0]]
    order = np.argsort(tags, kind="stable")
    for group in np.split(order, np.flatnonzero(np.diff(tags[order])) + 1):
        place, what = d.place(int(tags[group[0]]))
        indices, inverse = np.unique(triangles[group].ravel(), return_inverse=True)
        v = p.V[indices]
        yield Part(place + " " + what, "", v, inverse.reshape(-1, 3), np.zeros_like(v), node=place)


def sample():
    for style in ("plain", "it_old_town", "gb_thirties", "nl_thirties"):
        for i in range(10):
            b = G.make("row" if i % 2 else "detached", (49 if i == 9 else i + 1), style)
            if i in (0, 2):
                b.looks["wall"] = "stone_rubble cream" if not i else "stone_ashlar grey"
                b.plot.update(front=4.25, fence="timber" if not i else "iron")
            yield style, i, b


def run():
    times, counts, whole, peaks = [], [], [], []
    for style, i, b in sample():
        t = time.process_time()
        d = D.draw(b, "close")
        times.append(time.process_time() - t)
        counts.append(d.mesh.triangles())
        whole.append(d.triangles())
        peaks.append(max((p.pack.triangles() for p in d.puts), default=0))
        assert not d.said and d.level == D.CLOSE
        assert counts[-1] <= D.MOST[D.CLOSE] and peaks[-1] <= D.SHARED_MOST
        found = inspect(list(parts(d)))
        print(style, i, counts[-1], whole[-1], peaks[-1], round(times[-1], 4), len(found), flush=True)
        for f in found:
            print("  ", f.kind, f.names, np.round(f.point, 3).tolist(), round(float(f.depth), 3))
    print("mean own, mean total, max own, max shared, mean CPU seconds",
          statistics.mean(counts), statistics.mean(whole), max(counts), max(peaks), statistics.mean(times))


if __name__ == "__main__":
    run()
