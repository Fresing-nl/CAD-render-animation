"""Test tour set "paste_across": Paste in another project – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ...core import places
from ..tour import ALL, Build, MOTION, _camera, _check, _shot, _studio, _update, stop, tour_set

PASTE_CLIP = "paste clipboard"                 # the tour's own clipboard folder (never the user's)


@tour_set("paste_across", "Paste in another project", "test_paths_a.step", added="0.2.391", changed="0.2.391",
          order=640)
def build_paste_across(b: Build):
    """The cable paths model with its wire rope read from CAD and the winch drum, copied with Copy as in the project
    "winch project" (Copy writes the clipboard file, here in a folder of the tour's own), then pasted from that file as
    Paste does in another project – with Paste here, 1 m beside the winch: a second winch with its own wire rope
    "Wire rope (2)" and its own drum; the note says "Pasted 'TEST.PATHS' from project winch project"."""
    from .. import build, clip_file, copy, paths, place
    sc = b.scene
    paths.set_up_test_model(sc, winch=True)
    _studio(b)
    where = b.file(PASTE_CLIP)
    root = build.model_roots(sc)[0]
    why = clip_file.write(sc, [root], root.get(build.PROP_NAME, ""), where=where, project="winch project")
    _check(not why, why)
    lo, hi = place.bounds(sc, root)
    at = ((lo.x + hi.x) / 2 + (hi.x - lo.x) + 1.0, (lo.y + hi.y) / 2, lo.z)
    clip_file.paste(sc, clip_file.core.read_note(where), at=at, where=where)
    sc.fresing.last_message = copy.NOTE[0]
    import shutil
    shutil.rmtree(where, ignore_errors=True)    # (the tour keeps no clipboard file)
    _update()
    _camera(b, "ISO", "Tour view")
    _shot(b, "@paste_across")


def _paste_setup(scene):
    from .. import panels
    try:
        panels.open_to("FRESING_PT_place")
    except Exception:  # noqa: BLE001 - the stop still opens
        pass


def _check_paste_across(scene):
    import bpy

    from .. import build, copy, paths, place
    s = scene.fresing
    roots = sorted(build.model_roots(scene), key=lambda r: r.matrix_world.translation.x)
    _check(len(roots) == 2, f"expected the winch and the one pasted beside it, there are {len(roots)} models")
    names = sorted(c.name for c in s.cables)
    _check(names == ["Wire rope", "Wire rope (2)"], f"the cables are {names}")
    broken = [paths.broken(scene, c) for c in s.cables]
    _check(not any(broken), f"a cable is broken: {broken}")
    _check(len(s.spools) == 2 and len({sp.cable for sp in s.spools}) == 2, "the pasted winch has no drum of its own")
    (lo1, hi1), (lo2, hi2) = place.bounds(scene, roots[0]), place.bounds(scene, roots[1])
    _check(lo2.x > hi1.x, "the pasted winch stands in the first (Paste here was 1 m beside it)")
    _check(not [o for o in bpy.data.objects if o.name.startswith(copy.TMP)], "something of the clipboard file was left")
    return f"2 winches {(lo2.x - hi1.x) * 1000:.0f} mm apart, cables {names}, {len(s.spools)} drums"


stop("paste_across", MOTION, "paste_across", "Paste in another project",
     "Two winches with their wire ropes: the right one was copied in the project \"winch project\" (Copy or Ctrl+C) "
     "and pasted here (Paste or Ctrl+V – here with right-click > Paste here, beside the first). It came with its own "
     "wire rope 'Wire rope (2)' (4 Motion > Cables and paths) and its own winch drum (4 Motion > Drums and "
     "carousels): drag its Pay out and only its rope moves. A plain Paste puts it where it stood in its own project. "
     "The copy lasts until the next Copy or until the app closes – also for a second app window.",
     where=places.where("FRESING_PT_place") + " > Copy / Paste", since="0.2.391",
     select=("TEST.PATHS (2)",), check=_check_paste_across, setup=_paste_setup, models=ALL, order=1020)
