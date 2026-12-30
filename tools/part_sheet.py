"""A picture of one drawing function on its own, while drawing (task 0891d).

    ~/venv/bin/python tools/part_sheet.py <package.module:function> <out.jpg> [close|near|light] [--way -1,.8,.5] [--v long=2,wide=.8]

``function(v)`` -> a ``kit.Model`` as a module's ``make`` gives (``@_lift.drawn``); a module file outside the repository is found in the folder one is in."""
from __future__ import annotations

import argparse
import importlib
import os
import sys
from types import SimpleNamespace

for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools"), os.getcwd()]


class Values(SimpleNamespace):
    def key(self):
        return tuple(sorted((k, repr(q)) for k, q in vars(self).items()))


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what")
    p.add_argument("out")
    p.add_argument("level", nargs="?", default="close")
    p.add_argument("--way", default="-1,.8,.5")
    p.add_argument("--v", default="")
    p.add_argument("--width", type=int, default=900)
    a = p.parse_args(argv)
    import bpy
    import numpy as np
    from mathutils import Vector
    import machine_sheet as MS
    from fresing_render.blender import vehicles as B
    from fresing_render.core.vehicles import bake, kit, machine_frame as F
    given = {}
    for q in filter(None, a.v.split(",")):
        k, x = q.split("=")
        try:
            given[k] = float(x)
        except ValueError:
            given[k] = x
    B.FOLDER[0] = ""
    scene = MS.ready(12)
    cam, sun = MS.stage(scene, False, False)
    mod, fn = a.what.split(":")
    m = getattr(importlib.import_module(mod), fn)(Values(level=a.level, close=a.level == "close", near=a.level != "light", **given))
    print("triangles", kit.triangles(m.parts))
    arrays, names = bake._arrays(m.parts, m, {})
    me = B._mesh("part", arrays, names, m.lamps)
    ob = bpy.data.objects.new("part", me)
    scene.collection.objects.link(ob)
    for k, x in B.numbers(next(iter(F.starts().values()))[1]).items():
        ob[k] = x
    ob["fr_far"] = 0
    P = np.concatenate([q.V for q in m.parts])
    lo, hi = P.min(0), P.max(0)
    ob.location.z = -min(0.0, float(lo[2])) + .02
    at = Vector(((lo + hi) / 2).tolist()) + ob.location
    way = Vector([float(q) for q in a.way.split(",")]).normalized()
    MS.shoot(scene, cam, sun, a.out, tuple(at + way * float(np.linalg.norm(hi - lo)) * 1.75), tuple(at), 60, .8, a.width)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
