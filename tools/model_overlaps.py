"""Parts of a maker's model that are drawn into each other (task 0425): the shapes themselves, with OpenCascade – no
Blender, no import. The app's "Check overlaps in the model itself" (6 Animation > Clash check) must find nothing in a
built-in crane (``fresing_render/lifting_model/``) or the test loads (``tools/make_test_loads.py``); this finds the same
kind of overlap in seconds, at the CAD pose, for every pair of parts (also parts that move against each other there).

    python tools/model_overlaps.py AT-40 CC-750 …      a built-in crane class (all of them without names)
    python tools/model_overlaps.py --loads             the test loads

Each overlap: the two part names and how deep (the smallest side of the box round their common volume, mm). Touching
faces are no overlap; a pair whose common volume is less than ``MIN_VOLUME`` mm³ neither (meshing noise).
"""

from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import numpy as np  # noqa: E402

DEPTH = 0.5            # mm: what the app's clash depth counts by default (0.5 mm)
MIN_VOLUME = 1.0       # mm³
SKIP = ("HOIST ROPE",)  # a cable: the app draws it as a cable and leaves it out of the clash check


def _box(shape):
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    b = Bnd_Box()
    BRepBndLib.Add_s(shape, b, False)
    lo, hi = b.CornerMin(), b.CornerMax()
    return np.array([lo.X(), lo.Y(), lo.Z()]), np.array([hi.X(), hi.Y(), hi.Z()])


def _depth(com) -> float:
    """How deep: the smallest side of the box round each piece of the common volume, the largest of those (two
    separate pieces – a hub 0.4 mm into a plate on each side – are not one 60 mm deep piece)."""
    from OCP.TopAbs import TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    from fresing_render.demo_model import geom as g
    best = 0.0
    ex = TopExp_Explorer(com, TopAbs_SOLID)
    while ex.More():
        sol = ex.Current()
        if g.volume(sol) >= MIN_VOLUME:
            lo, hi = _box(sol)
            best = max(best, float(np.min(hi - lo)))
        ex.Next()
    return best


def placed(root) -> list:
    """(name, world shape, box low, box high) of every part of a maker's tree (``demo_model.geom`` Asm)."""
    from fresing_render.demo_model import geom as g
    out = []
    for node, _uid, W, _label, _path in g.walk(root):
        if isinstance(node, g.Part) and node.name not in SKIP:
            sh = g.xform(node.shape, W)
            lo, hi = _box(sh)
            out.append((node.name, sh, lo, hi))
    return out


def overlaps(root, depth: float = DEPTH, skip_pair=None) -> list:
    """[(depth mm, name a, name b)] deepest first: pairs whose common volume is deeper than ``depth``. ``skip_pair``
    (name a, name b) -> True leaves a pair out (parts that move against each other)."""
    from fresing_render.demo_model import geom as g
    items = placed(root)
    lo = np.array([x[2] for x in items])
    hi = np.array([x[3] for x in items])
    out = []
    for i in range(len(items)):
        meet = np.all((np.minimum(hi[i], hi[i + 1:]) - np.maximum(lo[i], lo[i + 1:])) > depth, axis=1)
        for j in np.nonzero(meet)[0] + i + 1:
            a, b = items[i][0], items[j][0]
            if skip_pair is not None and skip_pair(a, b):
                continue
            com = g.common(items[i][1], items[j][1])
            if g.volume(com) < MIN_VOLUME:
                continue
            d = _depth(com)
            if d > depth:
                out.append((round(d, 1), a, b))
    return sorted(out, key=lambda r: (-r[0], r[1], r[2]))


MOVING = ("CYLINDER BARREL", "CYLINDER ROD", "PENDANT BAR", "PENDANT ROD")


def moving_pair(a: str, b: str) -> bool:
    """A crane's cylinders and pendants (top level: the app's cylinders move them) turn on their pins against
    everything they meet: never one body with it – the motion check judges them."""
    if any(m in a or m in b for m in MOVING):
        return True
    # a loader crane's hook without rope takes the rope hook's place: the app shows the one or the other (task 0833e)
    if a.startswith("FIXED HOOK") != b.startswith("FIXED HOOK"):
        return True
    # a crawler's track links turn against each other round the wheels, each shoe rides on its own link; and the hook
    # block hangs on the hoist (its CAD place can be inside the boom: the animation lowers it)
    track = ("TRACK LINK", "TRACK SHOE")
    if a.startswith(track) and b.startswith(track):
        return True
    from fresing_render.lifting_model import hooks
    # the rope's fixed end hangs at the boom's head: against the head it must be free, also before anything moves
    if {a.split(" ")[0], b.split(" ")[0]} & {"ROPE", "WIRE"} and \
            any(x.startswith(("BOOM HEAD", "HEAD SHEAVE", "JIB HEAD")) for x in (a, b)):
        return False
    return hooks.in_block(a) != hooks.in_block(b)


def crane(name: str) -> list:
    from fresing_render.lifting_model import make as M
    root, _L = M.model(name)
    return overlaps(root, skip_pair=moving_pair)


def loads() -> list:
    sys.path.insert(0, HERE)
    import make_test_loads
    return overlaps(make_test_loads.model())


def main(argv) -> int:
    if argv[1:] == ["--loads"]:
        todo = [("test loads", loads)]
    else:
        from fresing_render.lifting_model import classes as C
        todo = [(n, lambda n=n: crane(n)) for n in (argv[1:] or [*C.CLASSES, *C.ships()])]
    bad = 0
    for name, fn in todo:
        rows = fn()
        bad += len(rows)
        print(f"{name}: {len(rows)} overlaps" + "".join(f"\n  {a} × {b}: {d} mm" for d, a, b in rows))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
