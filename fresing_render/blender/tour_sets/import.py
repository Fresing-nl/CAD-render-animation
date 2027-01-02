"""Test tour set "import": Import a model again – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import os

from ..tour import ALL, Build, LOOK, _camera, _check, _look, _shot, _surround, _update, stop, tour_set


@tour_set("import", "Import a model again", "test_crane_a.step", added="0.2.218", changed="0.2.685", order=550)
def build_import(b: Build):
    """Task 0289: the crane imported, then a second copy from 1 Import > Imported models > Import again (the stored
    copy, nothing read) – it lands beside the first by itself (task 0523) – turned to Y up on its line: it lies on its
    side, as a Y-up file would."""
    import bpy

    from .. import build, ops_import
    from ...core import import_cache
    sc = b.scene
    _look("PRODUCT")
    first = build.model_roots(sc)[0]
    src = os.path.normcase(os.path.abspath(first.get(build.PROP_SOURCE, "")))
    own = os.path.normcase(os.path.abspath(str(first.get("fr_cache", "") or "")))
    stored = import_cache.entries(ops_import.cache_root())
    # task 0521 (B8 F1 row 15): the crane's OWN stored import – the cache can hold the same file read with other
    # settings (other sets), and such a copy had 18 parts instead of 20
    e = next((x for x in stored if os.path.normcase(os.path.abspath(x.folder)) == own), None) or \
        next((x for x in stored if os.path.normcase(os.path.abspath(x.source)) == src), None)
    _check(e is not None, "the crane's import is not in the cache")
    res = bpy.ops.fresing.import_step("EXEC_DEFAULT", again=e.id)
    _check(res == {"FINISHED"}, f"Import again returned {res}")
    second = build.model_roots(sc)[1]
    _update()
    res = bpy.ops.fresing.model_up_axis("EXEC_DEFAULT", root=second.name, axis="Y")
    _check(res == {"FINISHED"}, f"Up axis returned {res}")
    res = bpy.ops.fresing.model_rename("EXEC_DEFAULT", root=second.name, name=MODEL_RENAMED)   # task 0522 (F1)
    _check(res == {"FINISHED"}, f"Rename returned {res}")
    _update()
    _surround(b, "FACTORY")
    _camera(b, "ISO", "Tour view")
    _shot(b, "@import_again")                      # the stop "model_name" shows the same scene


MODEL_RENAMED = "Crane rev B"


def _check_model_name(scene):
    """Task 0522 (user tests F1): the first copy is named after its file, the second was renamed; both keep the STEP's
    own root name on the object and show where they came from."""
    from .. import build, project_name
    roots = sorted(build.model_roots(scene), key=lambda r: float(r.get(build.PROP_IMPORTED, 0)))
    _check(len(roots) == 2, f"expected 2 copies of the crane, there are {len(roots)}")
    names = [project_name.label(r, scene) for r in roots]
    _check(names == ["test_crane_a", MODEL_RENAMED], f"the models are called {names}")
    _check(all(r.get(build.PROP_NAME) == "TEST.CRANE" for r in roots), "the STEP's root name is gone from a model")
    lines = [project_name.source_line(r) for r in roots]
    _check(all(x.startswith("from test_crane_a.step · imported ") for x in lines), f"the models' lines read {lines}")
    return f"{names[0]} and {names[1]}, {lines[0]}"


def _check_import(scene):
    from .. import build, logic
    roots = build.model_roots(scene)
    _check(len(roots) == 2, f"expected 2 copies of the crane, there are {len(roots)}")
    axes = [logic.up_axis_of(r) for r in roots]
    _check(axes == ["Z", "Y"], f"the copies' up axes are {axes}, expected Z and Y")
    from .. import place                      # task 0523: the second import landed beside the first
    (lo1, hi1), (lo2, hi2) = place.bounds(scene, roots[0]), place.bounds(scene, roots[1])
    _check(lo2.x > hi1.x or lo1.x > hi2.x, "the second copy stands in the first (it should land beside it)")
    n = [len([o for o in build.iter_parts(scene) if build.logical_parent(o) is not None and _root_is(o, r)])
         for r in roots]
    _check(n[0] == n[1] and n[0] > 10, f"the copies have {n[0]} and {n[1]} parts")
    return f"2 copies of {n[0]} parts, Z up and Y up"


def _root_is(ob, root) -> bool:
    from .. import build
    while ob is not None:
        if ob == root:
            return True
        ob = build.logical_parent(ob)
    return False


stop("import_again", LOOK, "import", "Import again and Up axis",
     "Two copies of the test crane. The left one was imported as usual; the right one came from 1 Import > Imported "
     "models > Import again – the stored copy, in a second, nothing read –, landed beside the first by itself (the "
     "same file is never put on top of itself), and its line's Up axis was set to Y up: it "
     "lies on its side, as a model drawn Y up in its CAD would stand. Imported models lists the crane with its parts, "
     "date and size; Z up / Y up on each model's line turns it back.",
     where="1 Import: the model's line (Up axis), Imported models", since="0.2.218", changed="0.2.382", check=_check_import,
     models=ALL, order=320)

stop("model_name", LOOK, "import", "A model named after its file",
     "1 Import shows each model under the name of its file: the left crane \"test_crane_a\" with the line \"from "
     "test_crane_a.step · imported <today>\" under it; the right one was given its own name with Rename… beside the "
     "name: \"Crane rev B\". 2 Structure's top rows say the same; the parts below keep the names from the CAD file.",
     where="1 Import: the model's name, its line and Rename…", since="0.2.373",
     shot="Import again and Up axis", check=_check_model_name, models=ALL, order=330)


def _check_samples(scene):
    from .. import samples
    _check(len(samples.KINDS) == 7, "1 Import should offer seven test pieces")
    return ", ".join(samples.KINDS.values())


stop("test_pieces", LOOK, "import", "Try the scene before importing",
     "Open Put in something to test with. These seven choices also work in an empty project. A box can mark "
     "where the machine will stand. Remove test pieces leaves both imported cranes here. In 5 Scene & Render, "
     "Saved scenes can keep the active camera and light for New project.",
     where="1 Import > Put in something to test with", since="next",
     shot="Import again and Up axis", check=_check_samples, models=ALL, order=335)
