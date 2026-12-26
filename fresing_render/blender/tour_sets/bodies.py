"""Test tour set "bodies": a supplier's unit sent as ONE part of many bodies, split into its bodies (task 0760).

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import LOOK, Build, _camera, _check, _look, _shot, _surround, _update, stop, tour_set


@tour_set("bodies", "Split a part into its bodies", "test_bodies_a.step", added="0.2.594", order=575)
def build_bodies(b: Build):
    """The invented unit (one part of 11 bodies and a loose fin, twice on a frame) split by its right-click Split into
    its bodies, as the button does it."""
    import bpy

    from .. import build
    sc, s = b.scene, b.s
    _look("PRODUCT")
    unit = next(o for o in build.iter_parts(sc) if o.get(build.PROP_NAME) == "SUPPLIER UNIT")
    res = bpy.ops.fresing.split_bodies("EXEC_DEFAULT", part=unit.name)
    _check(res == {"FINISHED"}, f"Split into its bodies returned {res}: {s.last_message}")
    _update()
    _surround(b, "FACTORY")
    _camera(b, "ISO", "Tour view")
    _shot(b, "@bodies")


def _check_bodies(scene):
    from .. import bodies, build, logic
    tree = logic.Tree(scene)
    split = [o for o in scene.objects if bodies.is_split(o)]
    _check(len(split) == 2, f"{len(split)} split sub-assemblies instead of 2")
    n = [len(bodies.body_parts(o, tree)) for o in split]
    _check(n == [12, 12], f"the sub-assemblies hold {n} parts, not 12 each")
    bolts = [o for o in build.iter_parts(scene) if o.get(build.PROP_NAME) == "ISO 4017 - M10 x 30"]
    _check(len(bolts) == 8 and all("astener" in str(o.get(build.PROP_GROUP, "")) for o in bolts),
           "the bolts among the bodies are not sorted as bolts")
    colours = {o.get(build.PROP_COLOR) for o in bodies.body_parts(split[0], tree)}
    _check(len(colours) >= 4, f"only {len(colours)} colours on the bodies")
    return f"2 sub-assemblies of 12 parts, 8 bolts sorted as bolts, {len(colours)} colours"


stop("bodies", LOOK, "bodies", "Split a part into its bodies",
     "A supplier's unit that came in as ONE part (11 bodies and a fin), twice. Right-click it > Split into its "
     "bodies…: each copy is now a sub-assembly of the same name with a part per body – BASE, COLUMN, ARM, the cylinder, "
     "four bolts (sorted as bolts) and \"SUPPLIER UNIT body 1\" / \"body 2\" for the bodies without a name – each in "
     "its own colour, in the same place. 2 Structure shows them; right-click a body > One part again… puts it back.",
     where="Right-click a part in the 3D view, or its row in 2 Structure: Split into its bodies… / One part again…",
     since="0.2.594", check=_check_bodies, order=10)
