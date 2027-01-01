"""Reproduce the 1018m sample. Run from the checkout with Blender's Python and PYTHONPATH=.

    python tasks/1018_page/m/check.py
    python tasks/1018_page/m/check.py --inspect  # also put 1023a's build_check.py on PYTHONPATH

The first command times drawing, the second checks contacts and supports. The latter uses
build_check.py at ccce9b7a8. It sees a group per placement, slot and tag, not every bolt.
"""

import sys
import time
from types import SimpleNamespace

import numpy as np

from fresing_render.core import building as B, building_draw as D, building_gen as G, building_pieces as pieces


def buildings():
    for style in ("nl_thirties", "it_old_town", "gb_thirties", "plain"):
        for i in range(10):
            b = G.make("shop" if i <= 6 else "row", i, style)
            if i % 2 == 0:
                b.plot = {"front": 4.5, "fence": "none"}
            if i >= 7:
                for j in range(len(b.parts[0].walls)):
                    for opening in B.openings(b, b.parts[0], j):
                        if opening.storey != 1 or opening.bay != 0:
                            continue
                        if opening.kind == "balcony":
                            b.things[opening.slot("main", j)] = ("washing", "dish", "plants")[i-7]
                        elif opening.kind == "window":
                            b.things[opening.slot("main", j)] = ("aircon", "flower box", "awning")[i-7]
            yield b


def parts(drawing):
    for pack, name in [(drawing.mesh, "body"), *((p.placed(), p.key[0]) for p in drawing.puts)]:
        triangles = pack.fan()
        # Pack.fan groups triangles by polygon size, then by fan index.
        tags = np.repeat(pack.tag, pack.N)[triangles[:, 0]]
        for tag in np.unique(tags):
            slot, what = drawing.place(tag)
            ix, local = np.unique(triangles[tags == tag].reshape(-1), return_inverse=True)
            yield SimpleNamespace(V=pack.V[ix], T=local.reshape(-1, 3), node=slot, name=f"{slot}.{name}.{what}")


def measure(sample):
    for level in ("full", "close"):
        pieces._kept.clear()
        start = time.perf_counter()
        drawings = [D.draw(b, level) for b in sample]
        elapsed = time.perf_counter() - start
        print(level, "seconds per house", round(elapsed / len(sample), 5),
              "largest body", max(d.mesh.triangles() for d in drawings),
              "largest shared", max(p.pack.triangles() for d in drawings for p in d.puts),
              "mean placed", round(sum(d.triangles() for d in drawings) / len(sample), 1),
              "largest placed", max(d.triangles() for d in drawings), flush=True)


def inspect(sample):
    import bpy  # noqa: F401  initialise mathutils
    import build_check
    problems = 0
    for i, b in enumerate(sample):
        for level in ("full", "close"):
            drawing = D.draw(b, level)
            faults = build_check.inspect(list(parts(drawing)))
            print(b.style, i % 10, level, len(faults), drawing.said, flush=True)
            problems += len(faults) + len(drawing.said)
            for fault in faults:
                print(fault.kind, fault.names, fault.point)
    return int(problems > 0)


if __name__ == "__main__":
    houses = list(buildings())
    if "--inspect" in sys.argv:
        sys.exit(inspect(houses))
    measure(houses)
