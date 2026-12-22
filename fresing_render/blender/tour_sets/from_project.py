"""Test tour set "from_project": Add model from project – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ...core import places
from ..tour import ALL, Build, MOTION, _camera, _check, _shot, _studio, _update, stop, tour_set

FROM_PROJECT = "winch project.blend"


@tour_set("from_project", "Add model from project", "test_paths_a.step", added="0.2.382", changed="0.2.604", order=630)
def build_from_project(b: Build):
    """The cable paths model with its wire rope read from CAD and the winch drum is saved as a project of its own
    ("winch project.blend", next to the tour), then brought into this project with 1 Import > Add model from
    project… with "Beside what is there" ticked: a second winch beside the first with its own wire rope
    "Wire rope (2)", its own drum and its own sheaves' joints."""
    import bpy

    from .. import copy, paths
    sc = b.scene
    paths.set_up_test_model(sc, winch=True)
    _studio(b)
    path = b.file(FROM_PROJECT)
    bpy.data.libraries.write(path, {sc}, compress=False)
    copy.bring(sc, path, beside=True)
    _update()
    _camera(b, "ISO", "Tour view")
    _shot(b, "@from_project")


def _check_from_project(scene):
    import bpy

    from .. import build, copy, paths, place
    s = scene.fresing
    roots = sorted(build.model_roots(scene), key=lambda r: r.matrix_world.translation.x)
    _check(len(roots) == 2, f"expected the winch and the one brought beside it, there are {len(roots)} models")
    names = sorted(c.name for c in s.cables)
    _check(names == ["Wire rope", "Wire rope (2)"], f"the cables are {names}")
    broken = [paths.broken(scene, c) for c in s.cables]
    _check(not any(broken), f"a cable is broken: {broken}")
    _check(len(s.spools) == 2 and len({sp.cable for sp in s.spools}) == 2, "the brought winch has no drum of its own")
    (lo1, hi1), (lo2, hi2) = place.bounds(scene, roots[0]), place.bounds(scene, roots[1])
    _check(lo2.x > hi1.x, "the brought winch stands in the first (Beside what is there was ticked)")
    _check(not [o for o in bpy.data.objects if o.name.startswith(copy.TMP)], "something of the other project was left")
    return f"2 winches {(lo2.x - hi1.x) * 1000:.0f} mm apart, cables {names}, {len(s.spools)} drums"


stop("from_project", MOTION, "from_project", "Add model from project",
     "Two winches with their wire ropes: the right one was brought from the project \"winch project.blend\" with 1 "
     "Import > Add model from project… (Beside what is there ticked). It came with its own wire rope 'Wire rope (2)' "
     "(4 Motion > Cables and paths), its own winch drum (4 Motion > Drums and carousels) and its sheaves' joints: "
     "drag its Pay out and only its rope moves and its drum turns. Without the tick it would stand where it stands "
     "in its own project – modules of one ship line up that way.",
     where=places.where("FRESING_PT_import") + " > Add model from project…", since="0.2.382",
     select=("TEST.PATHS (2)",), check=_check_from_project, models=ALL, order=1010)
