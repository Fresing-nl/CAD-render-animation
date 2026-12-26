"""Test tour set "faces": Painted faces – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import os

from ..tour import Build, LOOK, OUT, _camera, _check, _ob, _shot, _studio, stop, tour_set


@tour_set("faces", "Painted faces", "test_faces_r.step", added="0.2.47", changed="0.2.463", order=30)
def build_faces(b: Build):
    import bpy

    from .. import logic, ops_panels, welds
    sc, s = b.scene, b.s
    _studio(b)                                      # task 0235: a studio – the painted faces are the picture
    cover = _ob(sc, "COVER")
    logic.ensure_group(s, "Painted by hand (tour)")
    s.groups["Painted by hand (tour)"].material = "paint_gloss"
    s.groups["Painted by hand (tour)"].color = "RAL 3020"
    s.face_group = "Painted by hand (tour)"
    bpy.context.view_layer.objects.active = cover
    top = welds.face_at(cover, (0.2, 0.15, 0.006), (0, 0, 1))      # the sheet's top face (its number is not fixed)
    _check(top >= 0, "the cover's top face was not found")
    ops_panels.paint_click(bpy.context, cover, top)
    _camera(b, "ISO", "Tour view")
    _shot(b, "@faces")


def _check_faces(scene):
    from .. import faces
    sets = faces.get_sets(_ob(scene, "HOUSING").data)
    _check(len(sets) == 2, f"the housing should have 2 painted faces from CAD, has {len(sets)}")
    _check(faces.groups_on(_ob(scene, "COVER")) == ["Painted by hand (tour)"], "the face painted by hand lost its paint")
    return "2 CAD faces, 1 by hand"


stop("faces", LOOK, "faces", "Painted faces",
     "The housing's two faces painted in CAD keep their own colours; one face of the cover is painted red by hand, "
     "the rest of the cover keeps its colour.", where="3 Looks > Paint faces", check=_check_faces, since="0.2.47",
     order=50)


def _backup_setup(scene):
    """Task 0246: a backup of the Learning hub project, made now (as the timer does after 5 minutes of work). Task 0521
    (B8 F1 row 11): it is marked dealt with, so opening the project again never asks "A newer backup … replace?"."""
    from ...core import backups as core
    from .. import backups
    backups.make(scene, force=True)
    names = [b.path for b in backups.project_backups()]
    if names:
        try:
            core.mark_handled(backups.state_path(), names)
        except OSError as exc:
            print("Fresing Render (Learning hub): backup not marked:", exc)
        backups._S["offered"].update(names)


def _check_backups(scene):
    import bpy

    from ...core import backups as core
    from .. import backups, ui_topbar
    _check("fresing.backups_window" in ui_topbar.entries(), "Restore a backup… is not in the Fresing menu")
    _check(bool(bpy.data.filepath), "the tour project has no file: no Backups folder next to it")
    found = backups.project_backups()
    _check(bool(found), "no backup of the tour project: " + (backups._S.get("last_reason") or "none was made"))
    folder = os.path.dirname(found[0].path)
    _check(folder == core.folder_next_to(bpy.data.filepath), f"the backup is not next to the project but in {folder}")
    _check(found[0].label == "" and core.label_text(found[0].label) == "automatic",
           f"the timer's backup is labelled '{found[0].label}'")
    others = [n for n in os.listdir(folder) if core.parse(n, core.project_name(bpy.data.filepath)) is None]
    _check(not others, f"other files in the Backups folder: {others}")
    return f"{len(found)} backup(s) of the tour project, {core.size_text(core.total_size(found))}"


stop("backups", OUT, "faces", "Automatic backups",
     "Fresing > Restore a backup… opens a window of its own (it stays open while you work) listing a backup of this "
     "Learning hub project made just now (Today and the time, its size), with Restore and a folder button. Restore keeps your work as a backup first, then opens the backup. In "
     "Fresing Settings > Backups the switch Automatic backups is, every 5 minutes (1–30), keep the last 5 "
     "and one a day for 7 days; a Backup folder (a share for a team) and Back up now. Each backup in the list says "
     "why it was made – this one says automatic.",
     where="Fresing menu > Restore a backup…; Fresing menu > Settings… > Backups",
     since="0.2.187", changed="0.2.463", shot="Painted faces", check=_check_backups, setup=_backup_setup, order=1800)
