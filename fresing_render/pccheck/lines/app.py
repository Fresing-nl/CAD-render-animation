"""PC-check lines: the app itself - start, the graphics card, updates, backups, files, settings, projects, libraries, own model, outputs, the demo and the assets pack.

Task 0585d1: moved here from checks.py unchanged (a pure move); the lines run in the order of their ``order=``.
New lines of this area go at the end of this file with the next free ``order=`` (CLAUDE.md section 6).
"""

from __future__ import annotations

import math
import os
import shutil
import time

from ..core import Skipped
from ..checks import (CHECKS_FILE, CRANE_A, CRANE_B, DATA, DECALS, F, FACES, H, line, MACHINE, MATERIALS, MILL, OWN, Q,
                      _boom_joint, _check, _per_frame, _queue_job, _tip, _update)  # noqa: F401


@line("app.start", "App starts, test models present", "0.1.0", (Q, F),
      what="The extension is on in this Blender and the test models are inside it", order=10)
def app_start(ctx):
    import bpy
    _check(hasattr(bpy.types.Scene, "fresing"), "the Fresing Render settings are missing: run Install.bat again")
    _check(hasattr(bpy.ops.fresing, "import_step"), "the import button is missing: run Install.bat again")
    missing = [os.path.basename(p) for p in (MACHINE, MATERIALS, CRANE_A, CRANE_B, FACES, MILL, DECALS)
               if not os.path.isfile(p)]
    _check(not missing, f"test models missing: {', '.join(missing)}")
    return f"Blender {bpy.app.version_string}"


@line("gpu.device", "Graphics card found", "0.1.0", (Q, F), what="Cycles finds the graphics card (OptiX/CUDA)", order=20)
def gpu_device(ctx):
    ctx.need_gpu()
    return ctx.gpu


@line("pc.gpu", "Graphics card used: window and renders", "0.2.221", (Q, F),
      what="The graphics card draws the window and renders – not the processor's built-in graphics (task 0296)", order=30)
def pc_gpu(ctx):
    from ...blender import gpu_choice
    from ..runner import NO_GPU_TEXT, no_gpu_expected
    status, text = gpu_choice.check(no_gpu_expected())
    if status == "skip":
        raise Skipped(f"skipped: {NO_GPU_TEXT}")
    _check(status == "ok", text)
    return text


@line("project.reopen", "Save + reopen a project", "0.1.0",
      what="The project is saved, opened again, and its joint still works", order=1060)
def project_reopen(ctx):
    import bpy

    from ...blender import joints
    scene = ctx.fresh(CRANE_A)
    _boom_joint(scene)
    path = os.path.join(ctx.work, "PC check project.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    j = scene.fresing.joints.get("Boom")
    _check(j is not None, "the joint is gone after opening the project again")
    before = _tip(scene).copy()
    joints.set_value(j, math.radians(30))
    _update()
    _check((_tip(scene) - before).length > 0.5, "the joint does not move after opening the project again")
    size = os.path.getsize(path) / 1e6
    return f"{size:.1f} MB"


@line("project.long_day", "A short working day with the test crane", "next",
      what="Change the look, add a joint, a step, a camera and copies. Undo and redo twice, update the model, "
           "enter and leave Client view, save, change projects and come back. Check the objects and settings "
           "after each undo, redo and reopen. Measure the slowest action and memory back at the small project.", order=1065)
def project_long_day(ctx):
    from ..long_day import short
    return short(ctx)


@line("project.in_use_save", "Never save over a colleague's open project", "0.2.299",
      what="A project with a colleague's fresh in-use file: the app's Save is refused with the colleague's name, "
           "Blender's own save fails and leaves the file as it was, Save As works", order=1070)
def project_in_use_save(ctx):
    import json
    import time

    import bpy

    from ...blender import project_lock
    ctx.fresh(CRANE_A)
    folder = os.path.join(ctx.work, "Shared é")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "PC check colleague.blend")
    mine = os.path.join(folder, "PC check colleague (mine).blend")
    for p in (mine, mine + ".inuse"):
        if os.path.exists(p):
            os.remove(p)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    now = time.time()
    with open(project_lock.lock_path(path), "w", encoding="utf-8") as fh:
        json.dump({"user": "anna.berg", "computer": "WS-07", "pid": 4242, "since": now - 600, "heartbeat": now}, fh)
    st = os.stat(path)
    before = (st.st_size, st.st_mtime_ns)
    bpy.data.objects.new("PC check change", None)
    was = project_lock.GUARD_IN_BACKGROUND[0]
    project_lock.GUARD_IN_BACKGROUND[0] = True          # the PC check may run in a background Blender
    try:
        _check(bpy.ops.fresing.save("EXEC_DEFAULT") == {"CANCELLED"}, "Save wrote over a colleague's open project")
        _check(bpy.context.scene.fresing.last_message.startswith("In use by anna.berg"),
               "the refusal does not say who has the project open")
        try:
            bpy.ops.wm.save_mainfile()
            wrote = True
        except RuntimeError:
            wrote = False
        st = os.stat(path)
        _check(not wrote and (st.st_size, st.st_mtime_ns) == before,
               "Blender's own save wrote over a colleague's open project")
        _check(not os.path.exists(path + "@"), "the folder that stopped Blender's save was left behind")
        bpy.ops.wm.save_as_mainfile(filepath=mine)
        _check(os.path.isfile(mine), "Save As did not work while a colleague has the project open")
    finally:
        project_lock.GUARD_IN_BACKGROUND[0] = was
        project_lock._unguard()
        bpy.ops.wm.read_homefile(use_empty=True)
    return "Save refused, Blender's save refused, Save As works"


@line("project.read_only", "Open read-only: a colleague's project is looked at, never saved over", "0.2.373",
      what="A project with a colleague's fresh in-use file, opened read-only: the note says who and where, Save, a "
           "backup and Blender's own save are refused (also after the colleague closed it), Save As makes your own "
           "copy and ends read-only", order=1080)
def project_read_only(ctx):
    import json
    import time

    import bpy

    from ...blender import backups, compat, project_lock
    ctx.fresh(CRANE_A)
    folder = os.path.join(ctx.work, "Shared é")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "PC check read-only.blend")
    mine = os.path.join(folder, "PC check read-only (mine).blend")
    for p in (mine, mine + ".inuse", path + ".inuse"):
        if os.path.exists(p):
            os.remove(p)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    now = time.time()
    with open(project_lock.lock_path(path), "w", encoding="utf-8") as fh:
        json.dump({"user": "jan", "computer": "PC-7", "pid": 4242, "since": now - 600, "heartbeat": now}, fh)
    st = os.stat(path)
    before = (st.st_size, st.st_mtime_ns)
    was = project_lock.GUARD_IN_BACKGROUND[0]
    project_lock.GUARD_IN_BACKGROUND[0] = True
    try:
        _check(bpy.ops.fresing.open_read_only("EXEC_DEFAULT") == {"FINISHED"}, "Open read-only did nothing")
        title = project_lock.read_only_title()
        _check(title.startswith("Read-only – open by jan on PC-7"), f"the read-only line reads {title!r}")
        bpy.data.objects.new("PC check change", None)
        _check(bpy.ops.fresing.save("EXEC_DEFAULT") == {"CANCELLED"}, "Save wrote over a project opened read-only")
        _check(bool(backups.wait_reason(bpy.context.scene)), "a backup would be made of a read-only project")
        os.remove(project_lock.lock_path(path))       # the colleague closes it: still read-only
        try:
            bpy.ops.wm.save_mainfile()
            wrote = True
        except RuntimeError:
            wrote = False
        st = os.stat(path)
        _check(not wrote and (st.st_size, st.st_mtime_ns) == before, "Blender's own save wrote over the read-only file")
        res = bpy.ops.fresing.save_as("EXEC_DEFAULT", name=os.path.splitext(os.path.basename(mine))[0], folder=folder)
        _check(res == {"FINISHED"} and os.path.isfile(mine), f"Save As of a read-only project did not work ({res})")
        _check(project_lock.read_only() is None and not compat.blocked(), "the own copy is still read-only")
    finally:
        project_lock.GUARD_IN_BACKGROUND[0] = was
        project_lock._unguard()
        bpy.ops.wm.read_homefile(use_empty=True)
    return f"{title}; Save and Blender's save refused; Save As works"


@line("project.newer", "A project from a newer app is only looked at", "0.2.264",
      what="A project stamped by a newer Fresing Render opens with a plain message; Save is refused, Blender's own "
           "save keeps the newer file aside first, and no backup is made of it", order=1090)
def project_newer(ctx):
    import bpy

    from ...blender import backups, compat
    from ...core import compat as core
    scene = ctx.fresh(CRANE_A)
    path = os.path.join(ctx.work, "PC check newer project.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    scene = bpy.context.scene
    scene[core.STAMP], scene[core.STAMP_APP] = core.FORMAT + 1, "9.9.9"
    bpy.app.handlers.save_pre.remove(compat._before_save)     # written as a newer app would
    try:
        bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    finally:
        bpy.app.handlers.save_pre.insert(0, compat._before_save)
    with open(path, "rb") as fh:
        original = fh.read()
    bpy.ops.wm.open_mainfile(filepath=path)
    note = compat.blocked()
    _check("newer than this one" in note, "the project from a newer app opened without its message")
    _check(bpy.ops.fresing.save("EXEC_DEFAULT") == {"CANCELLED"}, "Save wrote over a project from a newer app")
    copy_path = os.path.join(ctx.work, "PC check newer copy.blend")    # task 0522 (F5): Save As is refused too
    if os.path.exists(copy_path):
        os.remove(copy_path)
    res = bpy.ops.fresing.save_as("EXEC_DEFAULT", name="PC check newer copy", folder=ctx.work)
    _check(res == {"CANCELLED"} and not os.path.exists(copy_path), "Save As made a copy of a project from a newer app")
    _check(bpy.context.scene.fresing.last_message.startswith("Made by version 9.9.9 – Update now"),
           f"Save As's refusal reads {bpy.context.scene.fresing.last_message[:60]!r}")
    _check(backups.wait_reason(bpy.context.scene) == "a project from a newer Fresing Render",
           "a backup would be made of a project from a newer app")
    bpy.ops.wm.save_mainfile()
    aside = core.aside_name(path, "9.9.9", exists=lambda _p: False)
    with open(aside, "rb") as fh:
        _check(fh.read() == original, "the newer file was not kept aside before Blender's own save")
    bpy.ops.wm.read_homefile(use_empty=True)
    compat.check_open()
    return "look only; Save As refused with Update now; the newer file kept aside"


@line("outputs.customer", "For the customer: one folder, the 3D page as one file, Film ticked by itself", "0.2.400",
      what="Task 0516 (user tests S1–S3): the test crane saved as a project in the check's folder, on the standard "
           "place (Next to the project): finished pictures and the 3D page go to \"<project> – for the customer\" next "
           "to it, Draft pictures and Time tests stay in Renders; the crane's page exported with the panel's Export "
           "lands there as ONE file that holds the model (the .glb stays in Renders) and the message says \"Saved to "
           "… – for the customer\"; with the camera-riding animation built, Animation (the page's Film) is ticked by "
           "itself, an untick is kept; a project not saved yet keeps today's folder", order=1350)
def outputs_customer(ctx):
    import bpy

    from ...blender import render, web3d, web3d_film as film_b
    from ...core import customer as C
    from ...core import web3d_env as env
    scene = ctx.fresh(CRANE_A)
    _check(render.finished_dir(scene) == render.default_output_dir(scene),
           "a project not saved yet does not keep today's folder")
    folder = os.path.join(ctx.work, "customer")
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    scene.fresing.out_folder, scene.fresing.out_place = "", "project"
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "PC check crane.blend"))
    scene = bpy.context.scene
    fin = os.path.join(folder, "PC check crane – for the customer")
    _check(render.finished_dir(scene) == fin, f"finished outputs go to {render.finished_dir(scene)}, not {fin}")
    _check(render.dir_for(scene, "STILL", "draft") == os.path.join(folder, "Renders")
           and render.dir_for(scene, "TEST", "final") == os.path.join(folder, "Renders"),
           "a Draft picture or a Time test does not stay in Renders")
    s = scene.fresing
    _check(os.path.dirname(render.output_path(scene, s, finished=True)) == fin,
           "a finished picture does not go to the customer folder")
    film_b.set_up_test(scene, extras=False)
    w = web3d.settings(scene)
    _check(web3d.include_animation(scene) and w.animation_shown, "Animation did not tick itself (the camera moves)")
    w.animation_shown = False
    _check(not web3d.include_animation(scene) and w.animation_unticked, "an untick of Animation is not kept")
    w.animation_shown = True
    w.texture_size = "512"
    w.light = "LIVE"    # task 0742: not about light – as before
    page = web3d.default_page_path(scene)
    _check(os.path.dirname(page) == fin, f"the 3D page would go to {os.path.dirname(page)}")
    _check(bpy.ops.fresing.web3d_export(filepath=page) == {"FINISHED"}, "the export did not finish")
    _check(sorted(os.listdir(fin)) == [os.path.basename(page)],
           f"the customer folder holds {sorted(os.listdir(fin))}, not just the page")
    with open(page, encoding="utf-8") as fh:
        text = fh.read()
    with open(w.last_path, "rb") as fh:
        glb = fh.read()
    _check(env.page_glb(text) == glb, "the page does not hold the model")
    _check(os.path.dirname(w.last_path) == os.path.join(folder, "Renders"), "the .glb is not in Renders")
    _check(len(env.page_settings(text).get("films") or []) == 1, "the page has no Film")
    _check(C.CUSTOMER in s.last_message, f"the message does not say where: {s.last_message[:80]}")
    ctx.metric("page", os.path.getsize(page) / 1e6, "MB")
    return (f"{os.path.basename(fin)}: {os.path.basename(page)} ({os.path.getsize(page) / 1e6:.1f} MB, the model "
            f"inside, Film ticked by itself); the .glb in Renders")


@line("app.layout", "The Fresing panel always comes back (layout on open, Live preview kept, header button)", "0.2.150",
      what="Checks the header button, the operator that shows the Fresing panel and the stored Live preview choice", order=1870)
def app_layout(ctx):
    import bpy

    from ...blender import prefs, ui_header
    _check(hasattr(bpy.ops.fresing, "show_panel"), "the operator 'Show the Fresing panel' is missing")
    _check(ui_header._on_load in bpy.app.handlers.load_post, "the layout is not put right when a project opens")
    _check(ui_header._draw_header in bpy.types.VIEW3D_HT_header.draw._draw_funcs,
           "the Fresing button is not in the 3D view's header")
    p = prefs.get()
    _check(p is not None and hasattr(p, "live_preview"), "the Live preview choice is not stored")
    return None


@line("app.editors", "Blender's Outliner and Properties hidden, Fresing > Show Blender's editors brings them back, "
      "a solid side panel", "0.2.179",
      what="Checks that the layout is put right when a project opens, the menu entry Fresing > Show / Hide Blender's "
           "editors and its own reason in the Client view, which areas count as "
           "Blender's column (only an Outliner or Properties editor right next to the 3D view), the width it comes "
           "back at, the choice file in the settings folder, and Region Overlap off once (a user's own on kept)", order=1880)
def app_editors(ctx):
    import bpy

    from ...blender import editors, lock, ui_header, ui_topbar
    _check(ui_topbar._has("fresing.blender_editors"), "the operator 'Show Blender's editors' is missing")
    _check("fresing.blender_editors" in ui_topbar.entries(), "Show Blender's editors is not in the Fresing menu")
    _check(ui_header._on_load in bpy.app.handlers.load_post, "the layout is not put right when a project opens")
    _check("fresing.blender_editors" in lock.ALLOWED, "the entry would be refused without its Client view reason")
    factory = [("PROPERTIES", 1579, 24, 339, 837), ("OUTLINER", 1579, 864, 339, 189),
               ("DOPESHEET_EDITOR", 2, 24, 1574, 74), ("VIEW_3D", 2, 101, 1574, 952)]
    _check(sorted(editors.column_indices(factory, editors.main_index(factory))) == [0, 1],
           "Blender's Outliner / Properties column is not recognised")
    own = [("OUTLINER", 2, 101, 300, 952), ("VIEW_3D", 305, 101, 1270, 952), ("IMAGE_EDITOR", 1579, 24, 339, 1029)]
    _check(editors.column_indices(own, editors.main_index(own)) == [], "a layout of the user's own would be changed")
    f = editors.split_factor(1920, 1916)
    _check(abs((1 - f) * 1916 - 339) < 2, f"the column would come back {int((1 - f) * 1916)} px wide, not 339")
    path = os.path.join(ctx.work, "Layout é", editors.FILE_NAME)
    _check(editors.read(path)["editors"] == "hidden", "a new user does not start with Blender's editors hidden")
    editors.write(path, {"editors": "shown", "overlap_off": True})
    _check({k: editors.read(path)[k] for k in ("editors", "overlap_off")} == {"editors": "shown", "overlap_off": True},
           "the choice is not kept in its file")
    real = editors.load()
    if not bpy.context.preferences.system.use_region_overlap:
        overlap = "off (solid side panel)"
    elif real["overlap_off"]:
        overlap = "on (your own choice, kept)"
    else:
        overlap = "on – the app switches it off at its next start"
    return f"your choice: Blender's editors {real['editors']}; Region Overlap {overlap}"


@line("files.model_name", "A model is named after its file, with its file and date; Rename", "0.2.373",
      requires=("import.crane",),
      what="Imports the test crane: the model is called test_crane_a (its STEP root TEST.CRANE stays on the object), "
           "its line reads \"from test_crane_a.step · imported <day>\"; Rename… gives it \"Crane rev B\"; a model "
           "update keeps that name and says \"updated <day>\"", order=1890)
def files_model_name(ctx):
    import time

    import bpy

    from ...blender import build, project_name
    scene = ctx.fresh(CRANE_A)
    root = build.model_roots(scene)[0]
    lab = project_name.label(root, scene)
    _check(lab == "test_crane_a", f"the model is called {lab!r}, not after its file test_crane_a")
    _check(root.get(build.PROP_NAME) == "TEST.CRANE", "the STEP's own root name is gone from the model")
    line = project_name.source_line(root)
    _check(line.startswith("from test_crane_a.step · imported "), f"the model's line reads {line!r}")
    res = bpy.ops.fresing.model_rename("EXEC_DEFAULT", root=root.name, name="Crane rev B")
    _check(res == {"FINISHED"} and project_name.label(root, scene) == "Crane rev B", f"Rename did not work ({res})")
    project_name.after_update("Crane rev B", root)
    upd = project_name.source_line(root)
    _check(" · updated " in upd and time.strftime("%b") in upd, f"after an update the line reads {upd!r}")
    return f"{lab}; {line}; renamed; {upd}"


@line("files.name", "Project names: a new project proposes its first model's name, Save As proposes \"(1)\"",
      "0.2.233", requires=("import.crane",),
      what="Imports the test crane into a new project: the first save proposes the crane's name in its folder, its "
           "backups carry it; saved under that name, Save As proposes \"(1)\", then \"(2)\" past a file that is "
           "there; saving as \"(2)\" leaves the first file as it was", order=1900)
def files_name(ctx):
    import bpy

    from ...blender import backups, project_name, ui_topbar
    from ...core import project_name as core
    for op in ("fresing.save", "fresing.save_as"):
        _check(ui_topbar._has(op), f"the operator {op} is missing")
    if not bpy.app.background:
        _check(project_name.menu_swapped(), "File > Save / Save As are not the app's")
    scene = ctx.fresh(CRANE_A)
    name = project_name.proposal(scene)
    _check(name not in ("", core.UNTITLED), f"the first save proposes {name!r}, not the crane's name")
    _check(core.clean(name) == name and " v" not in name, f"the proposal {name!r} is not a clean file name")
    path = project_name.proposed_path(scene)
    _check(os.path.basename(path) == name + ".blend", f"the browser would open with {os.path.basename(path)!r}")
    _check(backups.unsaved_name(scene) == name, f"the unsaved backups would be called {backups.unsaved_name(scene)!r}")
    folder = os.path.join(ctx.work, "Projects é")
    os.makedirs(folder, exist_ok=True)
    first = os.path.join(folder, name + ".blend")
    bpy.ops.wm.save_as_mainfile(filepath=first)
    p1 = project_name.save_as_proposal()
    _check(p1 == name + " (1)", f"Save As proposes {p1!r}")
    with open(os.path.join(folder, name + " (1).blend"), "wb") as f:
        f.write(b"x")
    p2 = project_name.save_as_proposal()
    _check(p2 == name + " (2)", f"with a (1) there, Save As proposes {p2!r}")
    size = os.path.getsize(first)
    res = bpy.ops.fresing.save_as("EXEC_DEFAULT", name=p2)
    _check(res == {"FINISHED"} and bpy.data.filepath == os.path.join(folder, p2 + ".blend"),
           f"Save As did not save {p2}.blend ({res})")
    _check(os.path.getsize(first) == size, "the first project file changed")
    return f"proposed \"{name}\", then \"{p1}\" and \"{p2}\""


@line("backups.makes_one", "Automatic backups: a copy of the open project, the keep rule, nothing else deleted",
      "0.2.187",
      what="Saves a backup copy of the open project into a temporary folder (the project keeps its file name and its "
           "unsaved mark, the save handlers keep out), then runs the keep rule on made-up backups next to other files "
           "and checks that only old backups of that project were deleted", order=1910)
def backups_makes_one(ctx):
    import time
    from datetime import date, datetime, timedelta

    import bpy

    from ...blender import backups, ui_topbar
    from ...core import backups as core
    _check(ui_topbar._has("fresing.backups_window"), "the operator 'Restore a backup…' is missing")
    _check("fresing.backups_window" in ui_topbar.entries(), "Restore a backup… is not in the Fresing menu")
    folder = os.path.join(ctx.work, "Backups é")
    os.makedirs(folder, exist_ok=True)
    before, dirty = bpy.data.filepath, bpy.data.is_dirty
    path = os.path.join(folder, core.backup_name("PC check", datetime.now()))
    t0 = time.perf_counter()
    backups.write_copy(path)
    secs = time.perf_counter() - t0
    _check(os.path.isfile(path) and os.path.getsize(path) > 0, "no backup file was written")
    _check(bpy.data.filepath == before, "the open project's file name changed with the backup")
    _check(bpy.data.is_dirty == dirty, "the open project's unsaved mark changed with the backup")
    _check(not backups.saving(), "the 'saving a backup' flag stayed on")
    keep = os.path.join(ctx.work, "Keep é")
    os.makedirs(keep, exist_ok=True)
    today = date.today()
    made = []
    for i in range(12):                                # 12 backups, one every 6 hours back from now
        t = datetime.now() - timedelta(hours=6 * i)
        p = os.path.join(keep, core.backup_name("Mill", t))
        with open(p, "wb") as f:
            f.write(b"x")
        made.append((t, p))
    others = ["Mill.blend", "Mill.blend1", "Lathe backup 2020-01-01 10-00.blend", "notes.txt"]
    for n in others:
        with open(os.path.join(keep, n), "wb") as f:
            f.write(b"y")
    gone = core.clean(keep, "Mill", 5, 7, today)
    left = set(os.listdir(keep))
    _check(all(n in left for n in others), "a file that is not a backup of this project was deleted")
    kept = core.keep(core.listing(keep, "Mill") + [core.Backup(p, t, 1, 0.0) for t, p in made if p in gone], 5, 7,
                     today)
    _check(not (kept & set(gone)), "a backup the keep rule keeps was deleted")
    _check(len(core.listing(keep, "Mill")) == len(kept) and len(kept) >= 5, f"{len(kept)} backups kept")
    ctx.metric("backup", secs, "s")
    # task 0525: the label in the name, the folder the user picks (a missing share falls back, with one line), the age
    when = datetime(2026, 12, 9, 10, 30)
    for label in core.LABELS:
        name = core.backup_name("Mill", when, label=label)
        _check(core.parse_full(name, "Mill") == (when, label) and core.label_of(name) == label,
               f"the label '{label}' is not read back from {name}")
    _check(core.parse_full(core.backup_name("Mill", when), "Mill") == (when, ""), "an unlabelled name changed")
    share = os.path.join(ctx.work, "Share é")
    os.makedirs(share, exist_ok=True)
    mine = core.custom_folder(share, os.path.join(ctx.work, "Mill.blend"))
    _check(os.path.dirname(mine) == share
           and core.folders(os.path.join(ctx.work, "Mill.blend"), ctx.work, share)[0].startswith(share),
           "the picked folder is not the first place backups are looked for")
    _check(core.folders("", ctx.work, share) == [core.unsaved_folder(ctx.work)],    # task 0706: stays on this PC
           "a never-saved project's backups are looked for on the share")
    from ...blender import prefs
    p = prefs.get()
    if p is not None:
        was = p.backup_folder
        try:
            p.backup_folder = os.path.join(ctx.work, "No such share", "x")
            blocked = os.path.join(ctx.work, "A file é")
            with open(blocked, "wb") as f:
                f.write(b"x")
            p.backup_folder = os.path.join(blocked, "inside")           # cannot be made: like a share that is gone
            got, note = backups.target_folder(os.path.join(ctx.work, "Mill.blend"))
            _check(bool(got) and got != p.backup_folder and "cannot be written" in note,
                   f"a missing backup folder did not fall back with a line: {got!r} {note!r}")
            p.backup_folder = share
            got, note = backups.target_folder(os.path.join(ctx.work, "Mill.blend"))
            _check(got.startswith(share) and not note, f"the picked folder was not used: {got!r} {note!r}")
        finally:
            p.backup_folder = was
    return f"a backup of {core.size_text(os.path.getsize(path))} in {secs:.2f} s; {len(gone)} old backups deleted, " \
           f"{len(kept)} kept, other files left alone"


@line("backups.opens_first", "Restore: a backup is opened by a second Blender first; one cut off half-way is refused and "
      "the project stays; a taken name is never written over", "0.2.730",
      what="Saves a copy of the open project into a temporary folder and cuts a copy of that off half-way, as a power cut does. Checks "
           "that a second, hidden Blender opens the whole one and refuses the other within a minute, that a copy onto a "
           "file that is there is refused, and that 40 backups made in one minute get 40 names", order=1913)
def backups_opens_first(ctx):
    import time
    from datetime import datetime

    import bpy

    from ...blender import backups, open_check
    from ...core import backups as core
    folder = os.path.join(ctx.work, "Open first é")
    os.makedirs(folder, exist_ok=True)
    whole, half = os.path.join(folder, "Whole é.blend"), os.path.join(folder, "Half é.blend")
    if os.path.isfile(whole):
        os.remove(whole)
    before = bpy.data.filepath
    backups.write_copy(whole)
    _check(bpy.data.filepath == before, "the open project's file name changed with the copy")
    with open(whole, "rb") as f:
        data = f.read()
    with open(half, "wb") as f:
        f.write(data[:len(data) // 2])
    t0 = time.perf_counter()
    said = open_check.problem(whole)
    secs = time.perf_counter() - t0
    how = open_check.USED[0]
    _check(said == "", f"a whole project was called broken: {said}")
    _check(how == "blender", "the second Blender did not answer (the file's blocks were read instead)")
    _check(open_check.problem(half) != "", "a project cut off half-way was called whole")
    try:
        core.copy_new(half, whole)
        _check(False, "a copy was written over a file that is there")
    except FileExistsError:
        pass
    when, names = datetime(2026, 12, 29, 14, 35, 10), set()
    many = os.path.join(folder, "Many")
    os.makedirs(many, exist_ok=True)
    for _i in range(40):
        p = core.free_name(many, "Mill", when)
        _check(not os.path.exists(p), f"a taken name came back: {os.path.basename(p)}")
        with open(p, "wb") as f:
            f.write(b"x")
        names.add(p)
    _check(len(core.listing(many, "Mill")) == len(names) == 40, "not every one of 40 backups is found again")
    _check(not backups.saving(), "the 'saving a backup' flag stayed on")
    ctx.metric("second Blender opens a project", secs, "s")
    return f"a second Blender opened the project in {secs:.1f} s and refused the half one; 40 backups, 40 names"


@line("backups.after_a_crash", "After a crash: Blender's newer autosave is offered with \"closed by itself at …\", "
      "Recover Last Session opens it with a plain line, a recovered copy's Save asks where, never-saved backups stay "
      "on this PC", "0.2.545",
      what="Writes a made-up Blender autosave and crash file in a temporary folder that stands in for Blender's own, "
           "as if the app had stopped: checks the start offers it (newer than the app's backup) with the plain line, "
           "that Recover Last Session would take it (no raw 'Cannot read file …quit.blend'), that a copy in Recovered "
           "projects and an autosave count as never saved (their first Save asks where, their outputs do not go next "
           "to them), and that with a backup folder on a share a never-saved project's backups stay in Documents",
      order=1915)
def backups_after_a_crash(ctx):
    import time
    from datetime import datetime, timedelta

    from ...blender import backups, quiet, ui_topbar
    from ...core import backups as core
    _check(ui_topbar._has("fresing.recover_last"), "the operator 'Recover Last Session' of the app is missing")
    _check("fresing.recover_last" in quiet.splash_lines(), "the splash's Recover Last Session is still Blender's")
    temp = os.path.join(ctx.work, "Blender temp é")
    docs = os.path.join(ctx.work, "Documents é")
    os.makedirs(temp, exist_ok=True)
    unsaved = os.path.join(core.unsaved_folder(docs), core.backup_name("Mill", datetime.now() - timedelta(hours=9)))
    os.makedirs(os.path.dirname(unsaved), exist_ok=True)
    for path, minutes in ((unsaved, 9 * 60), (os.path.join(temp, "4242_autosave.blend"), 3),
                          (os.path.join(temp, "blender.crash.txt"), 2)):
        with open(path, "wb") as f:
            f.write(b"x")
        t = time.time() - minutes * 60
        os.utime(path, (t, t))
    auto = os.path.join(temp, "4242_autosave.blend")
    keep = (backups.temp_base, backups.documents, backups.state_path, backups._S.get("prev"))
    try:
        backups.temp_base = lambda: temp
        backups.documents = lambda: docs
        backups.state_path = lambda: os.path.join(ctx.work, "state é", core.STATE_FILE)
        backups._S["prev"] = {"project": "", "ended": False, "pid": 4242}
        got = backups.autosave_offer(at_start=False)          # (the PC check has a project open)
        _check(got is not None and got[0] == auto, f"Blender's newer autosave is not offered ({got})")
        line_text = core.closed_text(got[1], os.path.getmtime(auto))
        _check(line_text.startswith("Fresing Render closed by itself at "), line_text)
        last = backups.last_work()
        _check(last is not None and last[1] == auto, f"Recover Last Session would not take the autosave ({last})")
        rec = os.path.join(core.recovered_folder(docs), "Recovered project 2026-12-13 23-09.blend")
        _check(backups.stand_in(rec) and backups.stand_in(auto), "a recovered copy / an autosave counts as saved")
        _check(not backups.stand_in(os.path.join(ctx.work, "Mill.blend")), "a saved project counts as a recovered copy")
        share = os.path.join(ctx.work, "Share é")
        os.makedirs(share, exist_ok=True)
        _check(core.custom_folder(share, "") == "" and core.folders("", docs, share) == [core.unsaved_folder(docs)],
               "a never-saved project's backups would go to the share")
    finally:
        backups.temp_base, backups.documents, backups.state_path, backups._S["prev"] = keep
    return f"{line_text} Recover: the autosave; never-saved backups stay on this PC"


@line("app.quiet", "A quiet window: the 3D view header shows View, shading and Make, no Object / Add menus; the "
      "splash shows Fresing's lines; Fresing > Show all of Blender brings Blender's menus back, Back to the Fresing "
      "window hides them", "0.2.184",
      what="Checks that the quiet drawings swap only Blender's own part of the 3D view header, the splash and File > "
           "New (an add-on's appended items stay, also after switching back and forth), the splash's lines, and "
           "Fresing > Show all of Blender / Back to the Fresing window on a project: Full access and back to the "
           "workspace it came from, greyed in the Client view. Task 0332: Edit without Rename and Preferences, "
           "the rendered picture's header in the app's words, F2 / Ctrl+F2 / Ctrl+, swallowed, no redo panel for "
           "the workspace buttons, a Blender workspace to go back to", order=1920)
def app_quiet(ctx):
    import bpy

    from ...blender import quiet, ui_topbar, workspaces
    _check(ui_topbar._has("fresing.blender_all"), "the operator 'Show all of Blender' is missing")
    e = ui_topbar.entries()
    _check("fresing.blender_all" in e and e.index("fresing.blender_all")
           == e.index("fresing.blender_editors") + 1, "Show all of Blender is not below Show Blender's editors")
    for cls in (bpy.types.VIEW3D_HT_header, bpy.types.WM_MT_splash, bpy.types.TOPBAR_MT_file_new):
        _check(quiet._own(cls, quiet.draw_funcs(cls)) >= 0 or quiet.blender_draw(cls) is not None,
               f"Blender's own drawing of {cls.__name__} is not found: the quiet window cannot replace it")

    class FR_MT_pccheck_quiet(bpy.types.Menu):
        bl_label = "PC check"

        def draw(self, context):
            pass

    def addon_item(self, context):
        pass

    def quiet_draw(self, context):
        pass

    bpy.utils.register_class(FR_MT_pccheck_quiet)
    try:
        FR_MT_pccheck_quiet.append(addon_item)
        own = quiet.draw_funcs(FR_MT_pccheck_quiet)[0]
        for _ in range(2):                              # patch / unpatch / patch
            _check(quiet.swap(FR_MT_pccheck_quiet, quiet_draw), "Blender's own drawing could not be swapped")
            _check(quiet.draw_funcs(FR_MT_pccheck_quiet) == [quiet_draw, addon_item],
                   "an add-on's item was lost when the quiet drawing came in")
            quiet.unswap(FR_MT_pccheck_quiet)
            _check(quiet.draw_funcs(FR_MT_pccheck_quiet) == [own, addon_item], "Blender's own drawing did not come back")
    finally:
        quiet.unswap(FR_MT_pccheck_quiet)
        bpy.utils.unregister_class(FR_MT_pccheck_quiet)
    lines = quiet.splash_lines()
    _check(lines[:3] == ["fresing.close_ask", "wm.open_mainfile", "fresing.recover_last"],
           f"the splash does not start with New project, Open, Recover ({lines})")
    # task 0332: Edit without Rename / Preferences, the picture's header in the app's words, F2 / Ctrl+F2 / Ctrl+,
    # swallowed, no redo panel for the workspace buttons, Back to the app's own Blender workspace
    from ...blender import lock, ops_workspace
    for cls in (bpy.types.TOPBAR_MT_edit, bpy.types.TOPBAR_MT_file_context_menu, bpy.types.IMAGE_HT_header):
        _check(quiet._own(cls, quiet.draw_funcs(cls)) >= 0 or quiet.blender_draw(cls) is not None,
               f"Blender's own drawing of {cls.__name__} is not found: the quiet window cannot replace it")
    _check(not set(quiet.EDIT_DROPS) & set(quiet.EDIT_KEEPS), "the quiet Edit menu keeps Rename or Preferences")
    swallowed = {lock.key_label(k, m) for _n, _sp, k, m, _w in lock.BLENDER_KEYS}
    _check({"F2", "Ctrl+F2", "Ctrl+,"} <= swallowed, "F2 / Ctrl+F2 / Ctrl+, are not swallowed outside Full access")
    _check("REGISTER" not in ops_workspace.FRESING_OT_workspace_pick.bl_options,
           "picking a workspace still offers Blender's redo panel")
    _check(bpy.data.workspaces.get(quiet.back_workspace() or "-") is not None or not bpy.data.workspaces.get("Layout"),
           "no Blender workspace to go back to from Full access")
    scene = bpy.context.scene
    before = workspaces.name_of(scene)
    try:
        workspaces.switch(scene, "Product design & R&D")
        _check(quiet.menu_text(scene) == quiet.SHOW_TEXT, f"the entry reads '{quiet.menu_text(scene)}'")
        for _ in range(2):
            bpy.ops.fresing.blender_all()
            _check(workspaces.name_of(scene) == "Full access", "Show all of Blender did not switch to Full access")
            _check(quiet.menu_text(scene) == quiet.BACK_TEXT, f"the entry reads '{quiet.menu_text(scene)}'")
            bpy.ops.fresing.blender_all()
            _check(workspaces.name_of(scene) == "Product design & R&D",
                   f"Back to the Fresing window went to '{workspaces.name_of(scene)}'")
        workspaces.switch(scene, "Client view")
        _check(not bpy.ops.fresing.blender_all.poll(), "Show all of Blender is not greyed in the Client view")
    finally:
        workspaces.switch(scene, "Full access")
        try:
            workspaces.switch(scene, before if before != "Client view" else "All functions")
        except KeyError:                               # an own workspace whose file is not here
            workspaces.switch(scene, "All functions")
    if bpy.app.background:
        shown = "not drawn here (the check runs without a window)"
    else:
        shown = "quiet" if quiet.ON[0] else "Blender's own (Full access)"
    return f"the window's drawing: {shown}"


@line("app.keys", "Blender's keys: Delete, Shift+D, Ctrl+J … do nothing outside Full access and say how to get them; F12 / "
      "Ctrl+F12 render with the app; right-click on a part opens a short Fresing menu", "0.2.202",
      what="Checks the list of swallowed keys (and that H, A, G, Ctrl+Z stay Blender's), that they are swallowed in "
           "every workspace but Full access and come back in Full access, that a swallowed key changes nothing in the "
           "project, the Client view's own message, F12 / Ctrl+F12 bound to the app's render, and the right-click "
           "menu: Blender's own drawing found, the Fresing menu's entries on empty space", order=1930)
def app_keys(ctx):
    import bpy

    from ...blender import context_menu, lock, quiet, workspaces
    labels = {lock.key_label(k, m) for _km, _sp, k, m, _w in lock.BLENDER_KEYS}
    for want in ("X", "Delete", "Tab", "Shift+D", "Alt+D", "Ctrl+J", "Ctrl+P", "Ctrl+A", "Shift+M", "Shift+A", "Ctrl+H",
                 "Ctrl+1", "Ctrl+Page Up", "I", "K"):
        _check(want in labels, f"the key {want} is not swallowed outside Full access")
    for keep in ("H", "A", "G", "R", "S"):
        _check(keep not in labels, f"the key {keep} should stay Blender's")
    app = {(k, bool(m.get("ctrl"))): op for _km, _sp, k, m, op, _p in lock.APP_KEYS}
    _check(app.get(("F12", False)) == "fresing.key_render" and app.get(("F12", True)) == "fresing.key_render",
           "F12 / Ctrl+F12 are not bound to the app's render")
    plain_m = [op for _km, _sp, k, m, op, _p in lock.APP_KEYS if k == "M" and not m]
    _check(plain_m == ["fresing.measure_key"], "the key M does not open Measure (task 0322)")
    cls = bpy.types.VIEW3D_MT_object_context_menu
    _check(quiet._own(cls, quiet.draw_funcs(cls)) >= 0 or quiet.blender_draw(cls) is not None,
           "Blender's own right-click menu is not found: the Fresing menu cannot replace it")
    if not bpy.app.background:
        kc = bpy.context.window_manager.keyconfigs.addon
        items = [(kmi.idname, kmi.type) for km in kc.keymaps for kmi in km.keymap_items
                 if kmi.idname.startswith("fresing.")]
        _check(("fresing.key_render", "F12") in items, "the F12 key is not in the app's key map")
        _check(("fresing.view_menu", "RIGHTMOUSE") in items, "the right mouse is not in the app's key map")
    scene = bpy.context.scene
    before = workspaces.name_of(scene)

    def state():
        return (sorted((o.name, o.parent.name if o.parent else "", o.hide_render) for o in scene.objects),
                bpy.context.mode, len(bpy.data.actions), len(bpy.data.collections))

    try:
        workspaces.switch(scene, "Product design & R&D")
        _check(lock.keys_quiet() and bpy.ops.fresing.blender_key.poll() and bpy.ops.fresing.key_render.poll(),
               "Blender's keys are not swallowed outside Full access")
        was, kept = state(), lock.KEPT[0]
        for _km, _sp, k, m, _w in lock.BLENDER_KEYS:
            bpy.ops.fresing.blender_key(key=lock.key_label(k, m))
        _check(lock.KEPT[0] - kept == len(lock.BLENDER_KEYS), "not every Blender key was swallowed")
        _check(state() == was, "a swallowed key changed the project")
        context_menu.HIT.update(target="", part="")

        class Layout:
            def __init__(self):
                self.texts, self.operator_context = [], ""

            def label(self, text="", icon="NONE"):
                pass

            def separator(self, **_kw):
                pass

            def operator(self, idname, text="", icon="NONE"):
                self.texts.append(text)
                return type("Props", (), {})()

        lay = Layout()
        context_menu._draw(type("Menu", (), {"layout": lay})(), bpy.context)
        from ...blender import ops_copy                 # task 0293: Paste only once something was copied
        want = tuple(t for t in context_menu.ON_EMPTY if t != "Paste" or ops_copy.can_paste(scene))
        _check(tuple(lay.texts) == want, f"the right-click menu on empty space shows {lay.texts}")
        workspaces.switch(scene, "Client view")
        sw = lock.SWALLOWED[0]
        bpy.ops.fresing.blender_key(key="Shift+D")
        _check(lock.SWALLOWED[0] == sw + 1, "the Client view does not give its own message for a Blender key")
        workspaces.switch(scene, "Full access")
        _check(not lock.keys_quiet() and not bpy.ops.fresing.blender_key.poll()
               and not bpy.ops.fresing.view_menu.poll(),
               "Full access does not give Blender's keys back")
        _check(bpy.ops.fresing.key_render.poll(), "F12 is not the app's render in Full access")   # task 0388
    finally:
        workspaces.switch(scene, "Full access")
        try:
            workspaces.switch(scene, before if before != "Client view" else "All functions")
        except KeyError:                               # an own workspace whose file is not here
            workspaces.switch(scene, "All functions")
    return f"{len(lock.BLENDER_KEYS)} Blender keys swallowed outside Full access, back in Full access; F12 = the app's render"


@line("app.click_pick", "A click on a part picks the front part under the pointer, at the level the header row says; the same "
      "spot again goes one level deeper, then back", "0.2.423",
      what="On the test crane: the app's left click is in the 3D view's key map (plain and Shift, before Blender's own "
           "select); a ray aimed at the trolley's wheel finds the front part (the one Blender's own ray finds first); "
           "the click picks its sub-assembly (level 1) with the wheel active, again picks the wheel, once more the "
           "sub-assembly; the ms of the ray, the click at level 1 and the click again", order=1940)
def app_click_pick(ctx):
    import bpy
    from mathutils import Vector

    from ...blender import build, hover, logic, pick
    scene = ctx.fresh(CRANE_A, quality="draft")
    if not bpy.app.background:
        got = {(km, op, k, v, tuple(sorted(m))) for km, op, k, v, m in pick.items()}
        _check(("3D View", "fresing.click_pick", "LEFTMOUSE", "CLICK", ()) in got
               and ("3D View", "fresing.click_pick", "LEFTMOUSE", "CLICK", ("shift",)) in got,
               f"the app's click is not in the 3D view's key map: {sorted(got)}")
    wheel = next((o for o in scene.objects if o.get(build.PROP_NAME) == "WHEEL"), None)
    _check(wheel is not None, "the test crane has no WHEEL")
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    mid = sum((wheel.matrix_world @ Vector(c) for c in wheel.bound_box), Vector()) / 8
    ray = None
    for d in ((0, -1, 0), (0, 1, 0), (1, 0, 0), (-1, 0, 0), (0, 0, -1), (1, -1, -1), (-1, -1, -1)):
        d = Vector(d).normalized()
        origin = mid - d * 30.0
        t0 = time.perf_counter()
        part, index, _loc, _n = hover.cast(scene, dg, origin, d)
        ray_ms = (time.perf_counter() - t0) * 1000
        if part == wheel and index >= 0:
            ray = (origin, d)
            break
    _check(ray is not None, "no ray from outside the crane reaches the trolley's wheel first")
    hit, _loc, _n, _i, first, _m = scene.ray_cast(dg, ray[0], ray[1])
    _check(hit and getattr(first, "original", first) == wheel,
           f"the app's ray and Blender's own ray find different parts ({getattr(first, 'name', None)})")
    vl = bpy.context.view_layer
    old = pick.row_id()
    try:
        pick.set_row("L1", create=True)
        pick.forget()
        got, ms = [], []
        for _k in range(3):
            t0 = time.perf_counter()
            got.append(pick.click(bpy.context, wheel, 500, 400).get(build.PROP_NAME))
            ms.append((time.perf_counter() - t0) * 1000)
            _check(vl.objects.active == wheel and wheel.select_get(), "the clicked wheel is not the active part")
        sub = logic.node_at(wheel, 1)
        _check(got == [sub.get(build.PROP_NAME), "WHEEL", sub.get(build.PROP_NAME)],
               f"click, again, again picked {got} (wanted {sub.get(build.PROP_NAME)}, WHEEL, "
               f"{sub.get(build.PROP_NAME)})")
        _check(logic.pick_target(scene, wheel) == sub, "after the third click the right-click target is not the "
               "sub-assembly")
    finally:
        pick.set_row(old, create=True)
        pick.forget()
    ctx.metric("ray", ray_ms, "ms")
    ctx.metric("click level 1", ms[0], "ms")
    ctx.metric("click again", ms[1], "ms")
    _check(ms[0] < 500 and ms[1] < 500, f"a click took {max(ms):.0f} ms on the test crane")
    return f"picked {got[0]}, again {got[1]}, again {got[2]}"


@line("app.pick_row", "The level row in the 3D view's header: Top, Page Down, Page Up, a crumb; the row is kept per user",
      "0.2.481", (F,),
      what="On the test crane: the row's preference is one of the settings kept in the settings file; with the row on "
           "Top a click picks the whole model; Page Down / Page Up (the operator the keys run) go one level down / up "
           "and the row follows, they stop at the ends; a breadcrumb button picks that level; the keys are in the "
           "app's own key list (Settings > Keys can change them) and the folded-crumbs menu is there", order=1945)
def app_pick_row(ctx):
    import bpy

    from ...blender import build, lock, logic, pick, pick_header, settings_store
    scene = ctx.fresh(CRANE_A, quality="draft")
    _check("pick_level" in settings_store.spec(), "the level row is not one of the settings the app keeps")
    _check(hasattr(bpy.ops.fresing, "pick_step") and hasattr(bpy.types, "FRESING_MT_pick_folded"),
           "the key operator or the folded-crumbs menu is missing")
    bound = {(k, op, tuple(sorted(p.items()))) for _n, _sp, k, _m, op, p in lock.app_keys({})}
    _check(("PAGE_UP", "fresing.pick_step", (("up", True),)) in bound
           and ("PAGE_DOWN", "fresing.pick_step", (("up", False),)) in bound, "Page Up / Page Down are not app keys")
    wheel = next((o for o in scene.objects if o.get(build.PROP_NAME) == "WHEEL"), None)
    _check(wheel is not None, "the test crane has no WHEEL")
    ctx_ = bpy.context
    chain = logic.chain_of(wheel, logic.cached_tree(scene))
    old = pick.row_id()
    try:
        pick.set_row("TOP", create=True)
        pick.forget()
        top = pick.click(ctx_, wheel, 300, 200)
        _check(top == chain[0], f"with the row on Top a click picked {top.get(build.PROP_NAME)}")
        _check(bpy.ops.fresing.pick_step(up=True) == {"CANCELLED"}, "Page Up went past the whole model")
        _check(bpy.ops.fresing.pick_step(up=False) == {"FINISHED"} and pick.picked_depth(ctx_)[2] == 1,
               "Page Down did not pick the first level")
        _check(pick.row_id() == pick_header.core.id_of_depth(1, len(chain)), f"the row says {pick.row_id()}")
        _check(bpy.ops.fresing.pick_step(up=True) == {"FINISHED"} and pick.row_id() == "TOP", "Page Up did not go back")
        _check(bpy.ops.fresing.pick_crumb(depth=len(chain) - 1) == {"FINISHED"} and pick.row_id() == "PART"
               and [o.name for o in ctx_.selected_objects] == [wheel.name], "a crumb on the part did not pick the part")
        _check(bpy.ops.fresing.pick_step(up=False) == {"CANCELLED"}, "Page Down went past the part")
    finally:
        pick.set_row(old, create=True)
        pick.forget()
        for o in ctx_.selected_objects:
            o.select_set(False)
    return f"Top: {top.get(build.PROP_NAME)}, a level down, up, the part by its crumb"


@line("app.pick_list", "Alt+click: Pick from list – the levels and the parts behind; a row's parts shown, a part behind "
      "picked alone", "0.2.581", (F,),
      what="On the test crane: Alt+click is in the 3D view's key map (before Blender's own Select Menu) and the right-"
           "click menu offers Pick from list…; a ray at the boom's luff pin (as an Alt+click there) opens the list: the "
           "levels from the whole model down to the pin and at least one part behind, front to back; resting on level "
           "1 shows its parts; the first part behind is picked alone; the ms of opening (ray + rows) and of showing "
           "level 1", order=1947)
def app_pick_list(ctx):
    import bpy

    from ...blender import build, context_menu, pick_list
    scene = ctx.fresh(CRANE_A, quality="draft")
    if not bpy.app.background:
        got = {(kmi.idname, kmi.type, kmi.value, bool(kmi.alt)) for _km, kmi in pick_list._KEYMAPS}
        _check(("fresing.pick_from_list", "LEFTMOUSE", "CLICK", True) in got,
               f"Alt+click is not in the 3D view's key map: {sorted(got)}")
    _check("Pick from list…" in context_menu.ON_PART, "the right-click menu does not offer Pick from list…")
    pin = next((o for o in scene.objects if o.get(build.PROP_NAME) == "BOOM.LUFF.PIN"), None)
    _check(pin is not None, "the test crane has no BOOM.LUFF.PIN")
    bpy.context.view_layer.update()
    ray = pick_list.aim(scene, pin)
    _check(ray is not None, "no ray from outside the crane meets the luff pin first with a part behind it")
    ctx_ = bpy.context
    sel = list(ctx_.selected_objects)
    try:
        _check(pick_list.open_at(ctx_, None, (400, 300), ray[0], ray[1]), "the list did not open on the pin")
        _check(selected_names(ctx_) == sorted(o.name for o in sel), "opening the list changed the selection")
        t = pick_list.TIMES[-1]
        rows = pick_list._S["rows"]
        levels = [r.text for r in rows if r.kind == "level"]
        behind = list(pick_list._S["behind"])
        _check(levels[0] == "TEST.CRANE" and levels[-1] == "BOOM.LUFF.PIN" and behind,
               f"the rows are {levels}, behind {behind}")
        l1 = next(i for i, r in enumerate(rows) if r.kind == "level" and r.depth == 1)
        shown = pick_list.show_row(l1)
        _check(shown["parts"] >= 2, f"level 1 showed {shown['parts']} parts")
        i = next(i for i, r in enumerate(rows) if r.kind == "behind")
        _check(pick_list.pick_row(ctx_, i) == 1 and selected_names(ctx_) == [behind[0]],
               f"the part behind was not picked alone: {selected_names(ctx_)}")
    finally:
        pick_list.close()
    ctx.metric("open (ray + rows)", t["ray_ms"] + t["rows_ms"], "ms")
    ctx.metric("show level 1", shown["show_ms"] + shown.get("members_ms", 0), "ms")
    return f"{' > '.join(levels)}; {len(behind)} behind; picked {behind[0]} alone"


def selected_names(context) -> list:
    return sorted(o.name for o in context.selected_objects)


@line("app.menus", "Shorter top-bar menus: File, Render, Window and Help hold what the app uses (Blender's help in a "
      "sub-menu Blender); Blender's side-panel tabs Tool, View, Animation, Item, glTF Variants hidden; Blender's key "
      "settings greyed in the Client view", "0.2.270",
      what="Checks that Blender's own drawing of File, Render, Window and Help is found (the quiet window can replace "
           "it and an add-on's items stay), what the quiet File / Render / Window menus hold and leave out, the Help "
           "menu's sub-menu Blender, Blender's side-panel tabs (their Python panels hidden, another add-on's tab "
           "kept; the Item tab's Transform panel – C code – where the check runs with a window) and the Keys tab's "
           "Blender button greyed in the Client view", order=1950)
def app_menus(ctx):
    import types

    import bpy

    from ...blender import keys, ops_settings, panels, project_name, quiet, workspaces
    for cls in (bpy.types.TOPBAR_MT_render, bpy.types.TOPBAR_MT_window, bpy.types.TOPBAR_MT_help):
        _check(quiet._own(cls, quiet.draw_funcs(cls)) >= 0 or quiet.blender_draw(cls) is not None,
               f"Blender's own drawing of {cls.__name__} is not found: the quiet window cannot replace it")
    _check(project_name.menu_swapped() or quiet._own(bpy.types.TOPBAR_MT_file,
                                                     quiet.draw_funcs(bpy.types.TOPBAR_MT_file)) >= 0,
           "Blender's own File menu is not found")
    screen = types.SimpleNamespace(show_statusbar=True)
    for name, fn, keeps, drops in (("File", quiet._file, quiet.FILE_KEEPS, quiet.FILE_DROPS),
                                   ("Render", quiet._render, quiet.RENDER_KEEPS, quiet.RENDER_DROPS),
                                   ("Window", quiet._window, quiet.WINDOW_KEEPS, quiet.WINDOW_DROPS)):
        seen = quiet.lines(fn, types.SimpleNamespace(screen=screen, scene=bpy.context.scene))
        _check(seen == list(keeps), f"the quiet {name} menu holds {seen}, not {list(keeps)}")
        _check(not set(seen) & set(drops), f"the quiet {name} menu still has {sorted(set(seen) & set(drops))}")
    _check(quiet.lines(quiet._help) == [], "the quiet Help menu still draws Blender's own lines at the top")
    _check(hasattr(bpy.types, quiet.HELP_MENU), "the Help menu's sub-menu Blender is not registered")
    blender_help = quiet.lines(getattr(bpy.types, quiet.HELP_MENU).draw)
    _check("wm.sysinfo" in blender_help and "wm.url_open_preset" in blender_help,
           f"the sub-menu Blender does not hold Blender's help lines ({blender_help})")
    _check(set(ops_settings.QUIET_TABS) >= {"Item", "Tool", "View", "Animation", "glTF Variants"},
           f"Blender's tabs hidden: {ops_settings.QUIET_TABS}")
    shown = [c.__name__ for c in ops_settings.tab_panels() if c.__name__ not in ops_settings._QUIET]
    _check(not shown, f"Blender's side-panel panels without the hiding poll: {shown}")
    scene = bpy.context.scene
    before = workspaces.name_of(scene)
    try:
        workspaces.switch(scene, "Client view")
        _check(not bpy.ops.fresing.keys_blender.poll(), "Blender's key settings are not greyed in the Client view")
        workspaces.switch(scene, "Full access")
        _check(bpy.ops.fresing.keys_blender.poll(), "Blender's key settings are greyed in Full access")
        workspaces.switch(scene, "All functions")       # task 0388: greyed in every workspace but Full access
        _check(not bpy.ops.fresing.keys_blender.poll(), "Blender's key settings are not greyed in All functions")
    finally:
        try:
            workspaces.switch(scene, before if before != "Client view" else "All functions")
        except KeyError:
            workspaces.switch(scene, "All functions")
    if bpy.app.background:
        item = "the Item tab's Transform panel not checked here (no window)"
    elif panels.C_PANEL["transform"]:
        item = "Item tab: " + ("hidden" if panels.c_panels_hidden() else "Blender's own (Full access)")
    else:
        item = "Item tab: Blender's Transform panel not found – the tab stays"
    return f"{len(ops_settings._QUIET)} Blender side-panel panels with the hiding poll; {item}"


@line("app.start_here", "Start here: the Fresing menu, the welcome and What's new after an update", "0.2.155",
      what="Checks the Fresing menu in the top bar, the start file (welcome three times, What's new once after an "
           "update, nothing after the same version), the page that opens the user guide at a section, and that What's "
           "new lists functions and a tour of the new and changed test models", order=2040)
def app_start_here(ctx):
    import bpy

    from ...blender import ui_topbar, welcome
    from ...core import start
    _check(ui_topbar._draw_in_editor_menus in bpy.types.TOPBAR_MT_editor_menus._dyn_ui_initialize(),
           "the Fresing menu is not in the top bar")
    for idname in ("fresing.tour_take", "fresing.whats_new", "fresing.welcome", "fresing.show_panel"):
        _check(ui_topbar._has(idname), f"the Fresing menu's operator {idname} is missing")
    path = os.path.join(ctx.work, "Start é", start.FILE_NAME)          # the settings folder's file, with an accent
    state, now = start.load(path), welcome.version()
    shown = []
    for _ in range(4):                                                   # a new user: the set-up three starts (0276)
        kind = start.decide(state, now)
        shown.append(kind)
        state = start.started(state, now, kind)
        start.save(path, state)
        state = start.load(path)
    _check(shown == ["setup"] * 3 + [""], f"the first-start set-up showed {shown} (expected three times, then not)")
    older = welcome.previous_version() or "0.2.0"
    state = dict(start.load(path), last_run=older)
    _check(start.decide(state, now) == "whats_new", "What's new does not show after an update")
    state = start.started(state, now, "whats_new")
    _check(start.decide(state, now) == "", "What's new shows twice for the same version")
    page = welcome.guide_link_file("start-here")
    _check(os.path.isfile(page) and "#start-here" in open(page, encoding="utf-8").read(),
           "the page that opens the user guide at a section was not written")
    n_f, n_s = len(welcome.functions_new(older)), len(welcome.sets_new("0.2.0"))
    if n_f == 0:            # (task 0202: a release that brings no new function – What's new can still list functions)
        n_f = len(welcome.functions_new("0.2.0"))
    _check(n_f > 0 and n_s > 0, f"What's new lists {n_f} functions and {n_s} test models")
    return f"What's new since {older}: {n_f} functions"


@line("app.first_setup", "First-start set-up: no Blender quick set-up, every step, Skip, a company's skip",
      "0.2.235", what="Checks that Blender's own first-start window cannot come (the app template saves Blender's "
                       "preferences first), that a new user gets the set-up (three starts at most), Fresing > Set up "
                       "again…, that every step draws, the work ticks' workspace, the PC lines in plain words, and that "
                       "a company's set-up file with \"first_setup\": \"skip\" skips it", order=2050)
def app_first_setup(ctx):
    import bpy

    from ...blender import first_setup, ui_settings, ui_topbar
    from ...core import first_setup as core
    from ...core import locations as L
    from ...core import start
    template = os.path.join(bpy.utils.user_resource("SCRIPTS"), "startup", "bl_app_templates_user", "fresing_render",
                            "__init__.py")
    if os.path.isfile(template):          # the installed app: its template saves Blender's preferences at once
        with open(template, encoding="utf-8") as fh:
            _check("first_setup" in fh.read(), "the app template does not skip Blender's own quick set-up: run "
                                               "Install.bat again")
    _check(ui_topbar._has("fresing.first_setup") and "fresing.first_setup" in ui_topbar.entries(),
           "Fresing > Set up again… is missing")
    st = start.fresh()
    _check(start.decide(st, "9.9.9") == "setup", "a new user does not get the set-up")
    _check(start.decide(start.setup_finished(st, "9.9.9", "skipped"), "9.9.9") == "",
           "the set-up shows again after Skip")
    _check(start.decide(dict(start.fresh(), last_run="0.2.150"), "9.9.9") == "whats_new",
           "an update shows the set-up instead of What's new")
    v = first_setup.values()
    _check(v is not None, "the set-up's values are not there")
    for key in core.STEP_KEYS:
        first_setup.DRAW[key](ui_settings._Any(), bpy.context, v)
    _check(core.workspace_for([])[0] == "" and core.workspace_for(["cnc"])[0] == "CNC & machining"
           and core.workspace_for(["cnc", "sales"])[0] == "CNC & machining + Sales",
           "the work ticks give the wrong workspace")             # task 0519: two ticks are joined
    probe = {"pc": {"cpu": "Test CPU", "cores": 24, "ram_gb": 64},
             "results": [{"id": "app.start", "status": "OK"}, {"id": "gpu.device", "status": "OK", "note": "GPU"},
                         {"id": "render.gpu", "status": "OK", "metrics": {"render": [4.0, "s"]}}]}
    summary = core.pc_summary(probe)
    _check(summary["gpu"] and summary["live_preview"] and not summary["slow"], f"PC lines: {summary}")
    _check(core.pc_summary({"pc": {"cores": 4, "ram_gb": 8}, "results": [{"id": "gpu.device", "status": "SKIPPED"}]})
           ["slow"].startswith("Big models will be slow"), "a slow PC is not called slow")
    path = os.path.join(ctx.work, "Skip é" + L.SETUP_EXT)
    L.write_setup(path, L.from_data({"id": "pccheck-skip", "name": "Managed PCs", "first_setup": "skip"}))
    _check(core.from_setups([L.read_setup(path).first_start])["skip"], "a set-up file's \"first_setup\": \"skip\" "
                                                                        "is not read")
    return f"{len(core.STEPS)} steps draw; skip read from a set-up file"


@line("app.first_start_view", "First start and the view: joined workspace, the house, tidy up, text size, zoom, whole "
      "model, Done", "0.2.368",
      what="Checks the user tests' picks of task 0519: two work ticks give one workspace with just those kinds joined "
           "(saved as your own, here in a test folder), the set-up's last page offers the House Planner scene, Hide "
           "what I don't use… lists unused panels and the question comes after 3 starts, the text-size question on a "
           "screen over 2000 px, Zoom to Mouse Position switched on once, Show the whole model frames the crane "
           "without the surroundings, and the CNC Set-up window's Done always closes with \"Still to set up\" in "
           "the side panel. Your own preferences, workspaces and usage are not changed", order=2060)
def app_first_start_view(ctx):
    import bpy

    from ...blender import first_setup, ops_setup, ui_header, ui_setup, view_start
    from ...core import places
    from ...core import start
    from ...core import usage as U
    from ...core import workspaces as W
    from ...core import first_setup as core
    ws = W.joined(core.joined_keys(["sales", "animator"]))
    both = W.shown_functions(W.builtin("sales")) | W.shown_functions(W.builtin("animator"))
    _check(ws.name == "Sales + Animator" and W.shown_functions(ws) == both, "two ticks do not join their workspaces")
    folder = os.path.join(ctx.work, "Workspaces é")
    path = W.save_in(folder, ws)
    _check(W.scan(folder).get("Sales + Animator") is not None and os.path.isfile(path),
           "the joined workspace is not saved as a workspace file")
    _check(first_setup.first_buttons(["houses"]) == (True, False) and
           first_setup.first_buttons(["houses", "cnc"]) == (True, True), "the last page does not offer the house")
    s = U.fresh()
    s["sessions"] = U.THRESHOLD_DEFAULT
    _check(U.THRESHOLD_DEFAULT == 3 and U.declutter_candidate(s, set(U.F.FUNCTIONS), set()),
           "the tidy-up question does not come after 3 starts")
    tidy = U.tidy_candidates(s, set(U.F.FUNCTIONS), set(), titles=list(places.PLACES))
    _check(bool(tidy) and hasattr(bpy.ops.fresing, "usage_tidy"), "Hide what I don't use… lists nothing")
    st = start.fresh()
    _check(start.text_size_asked(st, 2560, 1.0, True) and not start.text_size_asked(st, 1920, 1.0, True),
           "the text-size question is not asked on a 2560 px screen only")
    _check(hasattr(bpy.ops.fresing, "text_size_pick") and hasattr(bpy.ops.fresing, "text_size"),
           "the text-size buttons are missing")
    zoom = bpy.context.preferences.inputs.use_zoom_to_mouse
    _check(hasattr(view_start, "zoom_once"), "Zoom to Mouse Position is not switched on at the start")
    scene = ctx.fresh(CRANE_A)
    objs = ui_header.whole_model_objects(scene)
    _check(bool(objs) and ui_header.frame_box(objs) is not None and hasattr(bpy.ops.fresing, "view_whole"),
           "Show the whole model finds no model")
    left = ui_setup.still_open(bpy.context, "CNC")
    _check(len(left) == len(ui_setup.SETUPS["CNC"][1]), f"Still to set up on a crane: {left}")
    closed = []
    was = ops_setup.close_from
    ops_setup.close_from = lambda context: closed.append(1)
    try:
        bpy.ops.fresing.setup_kind(kind="CNC")
        bpy.ops.fresing.setup_go(step=len(ui_setup.SETUPS["CNC"][1]) - 1, done=True)
    finally:
        ops_setup.close_from = was
    _check(closed == [1], "Done does not close the Set-up window while steps are open")
    return (f"joined: {ws.name}; {len(tidy)} panels to tidy; {len(objs)} parts framed; Zoom to Mouse Position is "
            f"{'on' if zoom else 'off'} here")


@line("app.window_place", "App windows: the first one beside the side panel, the next ones offset; the set-up stays",
      "0.2.257", what="Checks where the app's windows (the set-up, Settings, function and output windows, the Set-up "
                      "window) open the first time – beside the side panel, each next one offset, over the view's "
                      "middle when they do not fit –, that the set-up window is closed at a load only when the opened "
                      "project brought it, that 'Your PC' says who draws the window in plain words, and that Product "
                      "video's own window shows its settings open", order=2070)
def app_window_place(ctx):
    import bpy

    from ...blender import first_setup, ops_setup, ui_motion, ui_settings, ui_setup
    from ...core import first_setup as core
    from ...core import window_place as P
    view, size = (100, 50, 1600, 900), (400, 500)
    places = [P.first_place(view, size, 300, 220, n) for n in range(P.CYCLE)]
    _check(places[0][0] + size[0] == 100 + 1600 - 300 - P.MARGIN and places[0][0] >= 100 + 220,
           f"the first window does not stand beside the side panel: {places[0]}")
    _check(len(set(places)) == P.CYCLE, f"two windows open on top of each other: {places}")
    _check(P.first_place(view, (1200, 500), 300, 220)[0] == 300, "a wide window is not put over the view's middle")
    _check(P.moved((0, 0, 400, 500), (10, 700, 400, 500), 60, 1100) == (50, 100, 450, 600),
           "a place is turned into the wrong outer rectangle")
    _check(hasattr(first_setup, "_window_key") and hasattr(ops_setup, "_tidy") and hasattr(ops_setup, "first_place"),
           "the windows' fixes of 0.2.257 are missing")
    words = core.window_words("draws: llvmpipe (LLVM); renders: CPU")
    _check(words and "draws:" not in words and "llvmpipe" not in words, f"'Your PC' is not in plain words: {words!r}")
    _check("Full access" in ui_setup.LOCKED_TEXT, "the Set-up window does not say why it is grey in the Client view")
    folds = []

    class Watch(ui_settings._Any):
        def panel(self, idname, *a, **k):
            folds.append(idname)
            return self, self
    ui_motion._draw_product_video(Watch(), bpy.context, window=True)
    _check(not folds, f"Product video's own window draws its settings in a fold: {folds}")
    return f"{P.CYCLE} first places apart; set-up kept; words plain"


@line("app.tools", "One shortcut only: Fresing Render on the Desktop and in the Start menu, the extras in the Tools folder "
      "and in Fresing > Tools and checks", "0.2.167",
      what="Checks the menu Fresing > Tools and checks (Run the self-test, PC check, Open the app folder) and, in an "
           "installed app on Windows, that the Desktop and the Start menu hold only the Fresing Render shortcut of this "
           "install (no PC check or self-test shortcuts there any more, no Start-menu folder) and that the Tools folder "
           "of the app holds the self-test, the three PC checks, the safe start and the user guide", order=2080)
def app_tools(ctx):
    import bpy

    from ... import appicon
    from ...blender import apptools, ui_topbar
    for idname in apptools.entries():
        _check(ui_topbar._has(idname), f"the operator {idname} is missing")
        _check(idname in ui_topbar.entries(), f"{idname} is not in the Fresing menu")
    _check(hasattr(bpy.types, apptools.MENU), "the menu Fresing > Tools and checks is missing")
    folder = appicon.install_dir(bpy.app.binary_path)
    if not folder or os.name != "nt":
        return "menu checked; not an app installed with Install.bat on Windows: shortcuts not checked"
    desktop, programs, _ = appicon.known_folders()
    for path in appicon.old_shortcuts(desktop, programs):
        target = appicon.read_shortcut(path).get("target", "")
        _check(not appicon.is_inside(target, folder),
               f"an old shortcut of this install is still there: {path} (it should be in the Tools folder now)")
    gone = [where for where, d in (("Desktop", desktop), ("Start menu", programs))
            if not os.path.isfile(os.path.join(d, appicon.APP_LNK))]          # removed by the user: a note only
    from ... import winexe
    want = appicon.tools_specs(folder, winexe.blender_exe_of(bpy.app.binary_path), desktop, appicon.HERE)
    tools = appicon.tools_dir(folder)
    have = sorted(n for n in os.listdir(tools) if n.lower().endswith(".lnk")) if os.path.isdir(tools) else []
    missing = sorted({s["path"] for s in want.values()} - {os.path.join(tools, n) for n in have})
    _check(not missing, f"missing in the Tools folder: {', '.join(os.path.basename(m) for m in missing)}")
    if gone:
        return f"no Fresing Render shortcut on the {' or in the '.join(gone)} (removed?); Tools folder: {len(have)} shortcuts"
    return f"Desktop and Start menu: Fresing Render only; Tools folder: {len(have)} shortcuts"


@line("app.licences", "Licence files in this install, About Fresing Render, Blender's extension sync off", "0.2.162",
      what="Checks that the licence (GPL), the third-party notices, the page for companies and the licence texts of the "
           "libraries are inside this install, the About window and its buttons are there (Fresing and Help menu), a "
           "copy of a licence opens as a text file, Blender's own licence folder is next to its program, and Blender's "
           "own extension repositories do not sync at start", order=2090)
def app_licences(ctx):
    import bpy

    from ...blender import about, ext_sync, ui_topbar
    from ...core import about as core
    pkg = about.package_dir()
    gone = core.missing(pkg)
    _check(not gone, f"licence files missing from this install: {', '.join(gone)}")
    path = core.find(pkg, core.LICENCE)
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    _check("GNU GENERAL PUBLIC LICENSE" in text and "Version 3" in text, "LICENSE is not the GPL version 3")
    texts = os.path.join(core.folder(pkg), core.THIRD_PARTY)
    n_texts = len([f for f in os.listdir(texts) if f != "SOURCES.txt"]) if os.path.isdir(texts) else 0
    _check(n_texts >= 20, f"only {n_texts} third-party licence texts in {texts}")
    for idname in ("fresing.about", "fresing.about_open"):
        _check(ui_topbar._has(idname), f"the operator {idname} is missing")
    _check("fresing.about" in ui_topbar.entries(), "About is not in the Fresing menu")
    _check(about._draw_about_help in bpy.types.TOPBAR_MT_help._dyn_ui_initialize(), "About is not in the Help menu")
    copy = about.readable_copy(path, "Licence")
    _check(copy.endswith(".txt") and os.path.isfile(copy), "the licence copy for the text program was not made")
    binary = bpy.app.binary_path or ""
    if os.path.basename(binary).lower().startswith("blender"):
        _check(os.path.isdir(os.path.join(os.path.dirname(binary), "license")),
               "Blender's own licence folder is not next to its program")
    on = ext_sync.synced()
    _check(not on or os.path.isfile(ext_sync.state_path()),
           f"Blender's extension repository syncs at start: {', '.join(on)}")
    return None


@line("app.fr_mark", "The Fr mark stands at the left of the top bar in place of Blender's logo; its menu has About "
      "Fresing Render…, Fresing Settings… and Blender", "0.2.209",
      what="Checks that the top bar draws the Fr mark (with its picture) as its first item and File, Edit, Render, "
           "Window, Help, Fresing after it, that its menu has its three lines, and that switching the app's part off "
           "gives Blender's logo back", order=2100)
def app_fr_mark(ctx):
    import bpy

    from ...blender import ui_topbar

    class _Rec:
        def __init__(self):
            self.menus = []
            self.operator_context = ""

        def menu(self, menu, **kw):
            self.menus.append((menu, kw))

        def operator(self, *a, **kw):
            pass

        def separator(self, *a, **kw):
            pass

        def popover(self, panel="", **kw):             # task 0309: Lead motions, right of the Fresing menu
            self.menus.append((panel, kw))

    class _Area:
        show_menus = True

    class _Ctx:
        area = _Area()

    def top():
        rec = _Rec()
        holder = type("M", (), {"layout": rec})()
        for f in bpy.types.TOPBAR_MT_editor_menus._dyn_ui_initialize():
            f(holder, _Ctx())
        return [m for m, _kw in rec.menus], rec.menus

    _check(ui_topbar.mark_shown(), "Blender's logo is still drawn at the left of the top bar")
    names, menus = top()
    _check(names[:1] == [ui_topbar.MARK_MENU], f"the top bar's first item is {names[:1]}")
    _check(names[1:7] == ["TOPBAR_MT_file", "TOPBAR_MT_edit", "TOPBAR_MT_render", "TOPBAR_MT_window",
                          "TOPBAR_MT_help", ui_topbar.MENU], f"the top bar's menus after the mark: {names[1:]}")
    _check(names[7:8] == ["TOPBAR_PT_fresing_lead"], f"Lead motions is not right after the Fresing menu: {names[7:8]}")
    _check(bpy.app.background or ui_topbar.mark_icon() > 0, "the Fr mark's picture did not load")
    _check(ui_topbar.mark_entries() == ["fresing.about", "fresing.settings", "TOPBAR_MT_blender"],
           f"the Fr menu's lines: {ui_topbar.mark_entries()}")
    ui_topbar.unregister_handlers()
    try:
        off, _m = top()
        _check(off[:1] == ["TOPBAR_MT_blender"], "switched off, Blender's logo did not come back")
    finally:
        ui_topbar.register_handlers()
    _check(ui_topbar.mark_shown(), "the Fr mark did not come back")
    return "Fr mark first; its menu: About, Settings, Blender"


@line("app.settings", "Fresing Settings: one window with tabs; only your own input counts as time in My usage",
      "0.2.201",
      what="Every tab of the Settings window draws (General, Side panel, Lessons, Backups, Updates, My usage, About), "
           "the window's buttons are in the Fresing menu, the left panel and the Add-ons page, a tab is kept for the "
           "next opening, and a played animation with no mouse or key adds no time to My usage", order=2110)
def app_settings(ctx):
    import bpy

    from ...blender import ops_settings, prefs, ui_settings, ui_topbar, usage
    from ...core import usage as core
    _check("fresing.settings" in ui_topbar.entries(), "Settings… is not in the Fresing menu")
    for idname in ("fresing.settings", "fresing.settings_tab", "fresing.settings_close", "fresing.presence"):
        _check(ui_topbar._has(idname), f"the operator {idname} is missing")
    drawn = ui_settings.draw_all(bpy.context)
    _check(drawn == list(ui_settings.KEYS), f"only these tabs draw: {', '.join(drawn)}")
    p = prefs.get()
    _check(p is not None, "the add-on's preferences are missing")
    was = p.settings_tab
    try:
        _check(ops_settings.set_tab("usage") and ui_settings.current() == "usage", "the tab My usage is not kept")
    finally:
        p.settings_tab = was
    s = core.fresh()
    clock = core.Clock()
    clock.tick(s, now=0.0, stage="render")              # a click, then 10 minutes of playback with no input
    clock.tick(s, now=600.0)
    _check(s["stages"].get("render", 0.0) == 0.0, f"10 min away counted {s['stages'].get('render')} s")
    _check(usage._on_change.__code__.co_names.count("activity") == 0, "a change of the project still counts as you")
    return f"{len(drawn)} tabs draw; 10 min of playback with no input: 0 s counted"


@line("settings.keys", "Keys: every key of the app in one list; Fresing's own keys changed, refused on a clash, reset",
      "0.2.256",
      what="Settings > Keys lists every key in five groups, made from the app's live key lists; a changed Fresing key "
           "goes into the keys the app adds, a key another Fresing key has is refused, Reset puts it back, and the "
           "printable key sheet is written (your own keys are put back as they were)", order=2120)
def settings_keys(ctx):
    import os

    import bpy

    from ...blender import keys, lock, prefs, ui_settings, ui_topbar
    from ...core import keys as core
    _check("fresing.keys" in ui_topbar.entries() and ui_topbar._has("fresing.keys"), "Keys… is not in the Fresing menu")
    _check("keys" in ui_settings.draw_all(bpy.context), "the tab Keys does not draw")
    p = prefs.get()
    _check(p is not None, "the add-on's preferences are missing")
    was = p.key_changes
    try:
        rows = keys.rows()
        groups = {r.group for r in rows}
        _check(groups == set(core.GROUP_KEYS), f"groups missing: {set(core.GROUP_KEYS) - groups}")
        own = [r for r in rows if r.group == "own"]
        _check(len(own) == len(lock.APP_KEYS), f"{len(own)} own keys listed, {len(lock.APP_KEYS)} in the app")
        keys.reset()
        res = keys.change("render_image", "F9", {"ctrl": True})
        _check(res.ok, f"Ctrl+F9 for Render image was refused: {res.refusal}")
        bound = [(k, core.norm(m)) for _n, _sp, k, m, op, pr in lock._wanted()
                 if op == "fresing.key_render" and not pr.get("animation")]
        _check(bound == [("F9", {"ctrl": True})], f"Render image is bound to {bound}")
        clash = keys.change("copy", "F9", {"ctrl": True})
        _check(not clash.ok and "Render" in clash.refusal, "a key Render image has was not refused for Copy")
        keys.reset()
        bound = [k for _n, _sp, k, m, op, pr in lock._wanted() if op == "fresing.key_render"]
        _check(bound == ["F12", "F12"], f"after Reset the render keys are {bound}")
        path = keys.write_sheet(os.path.join(ctx.work, "Fresing keys é.html"))
        with open(path, encoding="utf-8") as fh:
            page = fh.read()
        _check("Fresing's own keys" in page and "F12" in page, "the key sheet has no keys")
    finally:
        p.key_changes = was
        lock.refresh_keys()
    return f"{len(rows)} keys in {len(groups)} groups; {len(own)} Fresing keys; a change, a clash and Reset work"


@line("app.units", "Units: Fresing > Units, Settings > Units, Imperial in a file of its own, Blender's fields follow",
      "0.2.480",
      what="The Fresing menu has Units ▸, the tab Units draws; Imperial written to a units file of its own reads back, "
           "writes 13.5 mm as 0.531 in and 1.61 m as 5′ 3 3/8″, a queued render's units read back, a changed kind reads \"(changed)\", Save as… / rename / delete work, a scene of "
           "its own gets inches and the plan sheet keeps millimetres, a project's Units for outputs are kept; a made-up "
           "company set-up file in a temporary folder (task 0536c): its preset is the standard of a new user (0,531 in "
           "with its comma), read-only, Copy to mine works, a user's own choice wins, and removed it stays as "
           "\"(kept)\" – your own units file, set-ups and screen are never touched", order=2125)
def app_units(ctx):
    from ...blender import units_choice
    return units_choice.check()


@line("assets.pack", "Fresing Settings > Assets: the pack found (version, size, place, licence), Check the pack, the "
      "switch for new projects", "0.2.294",
      what="A small made-up pack is put where the app looks for one: Settings > Assets draws it with its version, size, "
           "place and licence, Check the pack reads every file and passes, a changed file is found, the switch decides "
           "what a new project starts with, and with no pack the page says so and the app still works (the pack of "
           "your own PC is never touched)", order=2130)
def assets_pack(ctx):
    import os
    import shutil
    import time

    import bpy

    from ...blender import assets, ops_assets, prefs, ui_settings
    from ...core import assets_pack as ap
    from ...core import assets_view as view
    from .. import assets_test_pack as tp
    _check("assets" in ui_settings.KEYS, "the tab Assets is not in Fresing Settings")
    p = prefs.get()
    _check(p is not None and hasattr(p, "assets_use"), "the switch for new projects is missing")
    _check(hasattr(bpy.ops.fresing, "assets_check"), "the button Check the pack is missing")
    was_env, was_switch = os.environ.get(ap.ENV), p.assets_use
    folder = os.path.join(ctx.work, "assets pack é", ap.FOLDER)
    empty = os.path.join(ctx.work, "assets none")
    try:
        os.makedirs(empty, exist_ok=True)
        tp.make(folder, "1.0.0")
        os.environ[ap.ENV] = folder
        assets.forget()
        ops_assets.reset()
        reg = assets.registry()
        _check(reg.pack is not None and reg.version == "1.0.0", "the test pack was not found")
        _check("assets" in ui_settings.draw_all(bpy.context), "the tab Assets does not draw")
        rows = dict(view.facts(reg.found))
        _check(rows["Version"] == "1.0.0" and rows["Place"] == folder and rows["Licence"], f"facts: {rows}")
        _check(os.path.isfile(view.licence_path(reg.found)), "the licence file is not there")
        t0 = time.time()
        good = ops_assets.check_now()
        took = time.time() - t0
        _check(ops_assets.STATE["ok"] is True, f"Check the pack: {good}")
        p.assets_use = True
        _check(assets.new_source(reg) == "pack", "a new project does not start with the pack")
        p.assets_use = False
        _check(assets.new_source(reg) == "code", "the switch does not stop the pack for new projects")
        p.assets_use = True
        bad = os.path.join(ctx.work, "assets pack changed", ap.FOLDER)
        shutil.copytree(folder, bad)
        rel = next(r for r in sorted(reg.pack.files) if r.endswith(".blend"))
        with open(os.path.join(bad, rel), "ab") as fh:
            fh.write(b"x")
        os.environ[ap.ENV] = bad
        assets.forget()
        _check(ops_assets.check_now().find(rel) >= 0 and ops_assets.STATE["ok"] is False,
               "a changed file was not found by Check the pack")
        os.environ[ap.ENV] = empty
        assets.forget()
        ops_assets.reset()
        _check(assets.registry().pack is None and "assets" in ui_settings.draw_all(bpy.context),
               "with no pack the page does not draw")
        _check(assets.new_source() == "code", "with no pack a new project does not use the built-in looks")
    finally:
        p.assets_use = was_switch
        if was_env is None:
            os.environ.pop(ap.ENV, None)
        else:
            os.environ[ap.ENV] = was_env
        assets.forget()
        ops_assets.reset()
    return f"{rows['Version']}, {rows['Size']}; checked in {took:.1f} s; a changed file found; the switch and no pack work"


@line("assets.update", "Fresing assets pack update: offered under Updates, downloaded, checked, put in place at the "
      "next start", "0.2.304",
      what="A made-up pack 1.0.0 is put into a test install folder and a made-up 1.1.0 into a test update folder (as an "
           "IT department's approved one): Updates offers 1.1.0 with its size, Download fetches it and checks every "
           "file, nothing changes until the next start, then it is put in place with a file of your own kept; a "
           "damaged download is refused and changes nothing (the pack of your own PC is never touched)", order=2140)
def assets_update(ctx):
    import json
    import os
    import time
    import zipfile

    import bpy

    from ...blender import assets, assets_install as bai, ui_settings
    from ...core import assets_install as ai
    from ...core import assets_pack as ap
    from .. import assets_test_pack as tp
    _check(hasattr(bpy.ops.fresing, "assets_download"), "the button Download is missing")
    base = os.path.join(ctx.work, "assets update é")
    inst = os.path.join(base, "FresingRender")
    approved = os.path.join(base, "approved folder")
    os.makedirs(inst, exist_ok=True)
    os.makedirs(approved, exist_ok=True)
    zips = {}
    for v in ("1.0.0", "1.1.0"):
        src = os.path.join(base, "made " + v, ap.FOLDER)
        tp.make(src, v)
        zips[v] = ai.write_zip(src, os.path.join(approved if v == "1.1.0" else base, f"FresingAssets-{v}.zip"))
    with zipfile.ZipFile(zips["1.0.0"]) as zf:
        zf.extractall(inst)                                  # what Install.bat leaves
    with open(os.path.join(inst, ap.FOLDER, "my notes.txt"), "w", encoding="utf-8") as fh:
        fh.write("mine")
    with open(os.path.join(approved, ai.LISTING), "w", encoding="utf-8") as fh:
        json.dump(ai.listing_from_pin(ai.pin_for(zips["1.1.0"], "1.1.0")), fh)
    index = os.path.join(approved, "index.json")
    with open(index, "w", encoding="utf-8") as fh:
        fh.write('{"version": "v1", "data": []}')
    saved = {k: os.environ.get(k) for k in (ap.ENV,)}
    keep = (dict(bai.STATE), dict(bai.DL), dict(bai.TEST), bai.download_dir)
    try:
        os.environ.pop(ap.ENV, None)
        bai.TEST.update(install_dir=inst, online=True)       # (the test's own folder: no network)
        bai.STATE.update(company={"folder": "", "update": True, "badge": ""}, swap={}, check={"state": "idle"})
        bai.download_dir = lambda: os.path.join(base, "download")
        offer = bai.check(index)
        _check(offer["state"] == "available" and offer["version"] == "1.1.0", f"no pack update offered: {offer}")
        bai.STATE["check"] = offer
        _check("updates" in ui_settings.draw_all(bpy.context), "the tab Updates does not draw")
        bad = dict(offer, listing=dict(offer["listing"], sha256="0" * 64))
        bai.STATE["check"] = bad
        bai.start_download(blocking=True)
        _check("checksum" in (bai.DL.get("error") or "") and not ai.staged(inst),
               f"a damaged download was not refused: {bai.DL.get('error')}")
        bai.STATE["check"] = offer
        t0 = time.time()
        bai.start_download(blocking=True)
        took = time.time() - t0
        _check(not bai.DL.get("error") and ai.staged(inst) == "1.1.0", f"Download: {bai.DL.get('error')}")
        _check(bai.installed() == "1.0.0", "the pack changed before the next start")
        res = bai.swap_at_start()
        _check(res.get("state") == "swapped" and bai.installed() == "1.1.0", f"the swap at the start: {res}")
        _check(os.path.isfile(os.path.join(inst, ap.FOLDER, "my notes.txt")), "a file of your own was not kept")
        _check(bai.check(index)["state"] == "none", "the same pack is offered again")
    finally:
        bai.STATE.clear()
        bai.STATE.update(keep[0])
        bai.DL.clear()
        bai.DL.update(keep[1])
        bai.TEST.update(keep[2])
        bai.download_dir = keep[3]
        for k, v in saved.items():
            if v is not None:
                os.environ[k] = v
        assets.forget()
    return f"1.1.0 offered, downloaded and checked in {took:.2f} s, put in place at the start; a damaged one refused"


@line("app.windows", "Function windows: Make a crane and the other forms in a window of their own", "0.2.217",
      what="Every function that opens a form (Make a crane, Save as my own workspace, Restore a backup, the PC check, "
           "Learn … 23 of them) has its values as the window's own, draws its form there, and its Make runs the "
           "function with those values – a refused one says why and the window stays; window sizes and places are "
           "kept in the settings file", order=2150)
def app_windows(ctx):
    import bpy

    from ...blender import form_window as fw
    from ...blender import ops_make, ui_settings
    bad = []
    for idname in fw.WINDOWS:
        cls = fw.op_class(idname)
        if cls is None:
            bad.append(f"{idname} missing")
            continue
        fw.make_group(cls)
        fw._FORMS.setdefault(idname, {"cls": cls, "title": "", "confirm": "OK", "icon": "WINDOW",
                                      "extra": {"_told": []}, "error": ""})
        try:
            if not fw.draw_form(ui_settings._Any(), bpy.context, idname):
                bad.append(f"{idname} has no values")
        except Exception as exc:  # noqa: BLE001 - the line names every form that does not draw
            bad.append(f"{idname}: {exc}"[:120])
    _check(not bad, "these windows do not draw: " + "; ".join(bad))
    fw.data("fresing.gcode_go_line").line = 99999999   # a line no program has
    res, why = fw.run("fresing.gcode_go_line")                 # no CNC machine, or no such line: refused, with a reason
    _check(res == {"CANCELLED"} and bool(why), f"a refused Make gave {res} '{why}'")
    places, sizes = ops_make.parse(ops_make.dump({"settings": [1, 2, 300, 400]}, {"form:fresing.pose_save": [340, 150]}))
    _check(places == {"settings": [1, 2, 300, 400]} and sizes == {"form:fresing.pose_save": [340, 150]},
           "window sizes and places are not read back as written")
    return f"{len(fw.WINDOWS)} function windows draw their forms; a refused Make says why"


@line("settings.kept", "Settings kept over a restart: the app's own settings file", "0.2.206",
      what="Changes a setting of each tab of the Settings window, starts the settings as at a new start (Blender's "
           "own preferences forgotten) and reads them back from the app's settings file (in a folder with an accent); "
           "a damaged file gives the defaults, one note and a copy of the damaged file", order=2160)
def settings_kept(ctx):
    from ...blender import prefs, settings_store
    from ...core import settings_file as sf
    p = prefs.get()
    _check(p is not None, "the add-on's preferences are missing")
    spec = settings_store.spec()
    was = {n: settings_store.current_one(p, n, k) for n, k in spec.items()}
    chosen = {"hover_highlight": False, "keep_sections": True, "lesson_part": "1", "lesson_colour": (0.9, 0.1, 0.4),
              "backup_minutes": 12, "check_updates": False}
    env = settings_store.ENV
    old_env = os.environ.get(env)
    os.environ[env] = os.path.join(ctx.work, "settings é", sf.FILE_NAME)
    try:
        settings_store.forget()
        _check(settings_store.load(), "the settings file was not started")
        for n, v in chosen.items():
            setattr(p, n, v)
        _check(settings_store.save(), "a change was not written to the settings file")
        for n, k in spec.items():                     # a new start: Blender gives the defaults
            setattr(p, n, k.default)
        settings_store.forget()
        settings_store.load()
        got = {n: settings_store.current_one(p, n, spec[n]) for n in chosen}
        _check(all(sf.same(got[n], v) for n, v in chosen.items()), f"after a restart the settings are {got}")
        with open(settings_store.path(), "w", encoding="utf-8") as fh:
            fh.write('{"format": "fresing-settings", "settings": {')
        settings_store.forget()
        settings_store.load()
        _check(p.keep_sections is False and p.backup_minutes == 5, "a damaged file did not give the defaults")
        _check(len(settings_store.notes()) == 1, f"a damaged file gave the notes {settings_store.notes()}")
        copies = [f for f in os.listdir(os.path.dirname(settings_store.path())) if ".broken-" in f]
        _check(len(copies) == 1, f"the damaged file was not kept aside: {copies}")
    finally:
        for n, v in was.items():
            try:
                setattr(p, n, v)
            except Exception:  # noqa: BLE001
                pass
        if old_env is None:
            os.environ.pop(env, None)
        else:
            os.environ[env] = old_env
        settings_store.forget()
    return f"{len(chosen)} settings kept over a restart; {len(spec)} settings in the file; a damaged file: defaults"


@line("settings.locations", "Locations: folders of the company, a department and your own; set-up files; export places",
      "0.2.210",
      what="In a folder of its own (with an accent): a new user's ready-made folders are made and on; a company set-up "
           "file (copied) and a department one (linked) bring a logo and a rule set each – both listed with their "
           "badges next to your own, the same logo name twice shown twice; saving asks where (your own folder first); "
           "a renamed newer set-up is the same one with its change list; a folder on a server that does not answer "
           "does not slow the reading; Save to and Also save a copy to put a picture into two places", order=2170)
def settings_locations(ctx):
    import time as _time

    from ...blender import decals, locations, ops_rule_sets, prefs, settings_store
    from ...core import locations as L
    from ...core import rule_sets as RS
    p = prefs.get()
    _check(p is not None, "the add-on's preferences are missing")
    work = os.path.join(ctx.work, "locations é")
    was_prefs = settings_store.current(p)
    was_env = {k: os.environ.get(k) for k in (locations.ENV, "FRESING_RULE_SETS_DIR", L.SLOW_ENV)}
    was_docs = locations.documents
    os.environ[locations.ENV] = os.path.join(work, "config", L.STATE_FILE)
    os.environ.pop("FRESING_RULE_SETS_DIR", None)
    locations.documents = lambda: os.path.join(work, "Documents")
    try:
        locations.forget()
        locations.load()
        root = L.ready_root(locations.documents())
        _check(all(os.path.isdir(os.path.join(root, k.sub)) for k in L.KINDS), "the ready-made folders were not made")
        with open(os.path.join(root, "Logos", "acme.png"), "wb") as fh:
            fh.write(b"mine")

        def folder(name, files=()):
            d = os.path.join(work, name)
            os.makedirs(d, exist_ok=True)
            for f in files:
                with open(os.path.join(d, f), "wb") as fh:
                    fh.write(b"x")
            return d
        rules = folder("company rules")
        RS.save_in(rules, RS.empty("Acme rules"))
        c = os.path.join(work, "Company.frsetup")
        L.write_setup(c, L.Setup(id="pc-check-co", name="Company", version=1, locations={"rule_sets": [rules]}),
                      {"logos": folder("company logos", ("acme.png",))})
        d = os.path.join(work, "Offshore.frsetup")
        L.write_setup(d, L.Setup(id="pc-check-dep", name="Offshore", level="department", label="Offshore", version=1),
                      {"logos": folder("dep logos", ("buoy.png",))})
        locations.install(c, "copy")
        locations.install(d, "link")
        locations.wait_reach()
        pics = [lbl for lbl, _p in decals.library_pictures()]
        _check({"Logos: acme  ·  Company", "Logos: acme  ·  Mine", "Logos: buoy  ·  Offshore"} <= set(pics),
               f"the logos listed are {pics}")
        labels = [e[1] for e in ops_rule_sets._library_entries()]
        _check("Acme rules  ·  Company" in labels, f"the rule sets listed are {labels}")
        ch = [lbl.split(":")[0] for _p, lbl in locations.save_choices("rule_sets")]
        _check(ch[:2] == ["Mine", "Company"], f"saving offers {ch}")
        renamed = os.path.join(work, "Offshore NEW.frsetup")
        L.write_setup(renamed, L.Setup(id="pc-check-dep", name="Offshore", level="department", label="Offshore",
                                       version=2))
        new, old, lines = locations.check(renamed)
        _check(old is not None and "Version 1 → 2" in lines, f"a renamed newer set-up gave {lines}")
        dead = os.path.join(work, "dead server")
        os.environ[L.SLOW_ENV] = f"{dead}=5"
        locations.add_mine("logos", os.path.join(dead, "Logos"))
        locations.forget()
        t0 = _time.perf_counter()
        locations.load()
        decals.library_pictures()
        took = _time.perf_counter() - t0
        _check(took < 1.0, f"a folder on a server that does not answer slowed the reading to {took:.1f} s")
        ctx.metric("locations.dead_server_ms", round(took * 1000), "ms")
        share = folder("marketing")
        locations.state()["exports"]["own"].append({"name": "Marketing", "path": share, "project_sub": False})
        locations.state()["exports"].update(also=True, also_to="mine:Marketing")
        pic = os.path.join(work, "still.png")
        with open(pic, "wb") as fh:
            fh.write(b"png")
        import bpy
        copy = locations.copy_also(bpy.context.scene, pic)
        _check(bool(copy) and os.path.dirname(copy) == share, f"the copy went to {copy!r}")
    finally:
        os.environ.pop(L.SLOW_ENV, None)
        for k, v in was_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        locations.documents = was_docs
        for n, v in was_prefs.items():
            try:
                setattr(p, n, v)
            except Exception:  # noqa: BLE001
                pass
        locations.forget()
        try:
            locations.load()
        except Exception:  # noqa: BLE001
            pass
    return f"{len(pics)} logos from 3 places with badges; dead server: {took * 1000:.0f} ms; also a copy: ok"


@line("app.usage", "Usage tracker: counting on this PC, the favourites bar, unused panels, My usage", "0.2.158",
      what="Counts clicks into a usage file of its own (never yours; with an accent in its folder), checks every "
           "Fresing button counts, the bar is sorted at a start only, a panel is offered for hiding after 10 starts "
           "and never while the project uses it, a broken file starts empty and keeps a copy, and what one counted "
           "click costs", order=2180)
def app_usage(ctx):
    import time

    import bpy

    from ...blender import usage, workspaces
    from ...core import places
    from ...core import usage as core
    missing = [c.bl_idname for c in bpy.types.Operator.__subclasses__()
               if getattr(c, "bl_idname", "").startswith("fresing.") and c.bl_idname not in core.NOT_COUNTED
               and not any(getattr(getattr(c, a, None), "_fr_usage", False) for a in ("invoke", "execute"))]
    _check(not missing, f"{len(missing)} Fresing buttons do not count their clicks: {', '.join(missing[:5])}")
    folder = os.path.join(ctx.work, "Usage é")
    path = os.path.join(folder, core.FILE_NAME)
    old = {k: os.environ.get(k) for k in (usage.FILE_ENV, core.TEST_ENV)}
    os.environ[usage.FILE_ENV], os.environ[core.TEST_ENV] = path, "1"
    usage.forget()
    try:
        _check(usage.counting(), "the usage tracker does not count")
        for _ in range(3):
            usage.record("fresing.turntable")
        usage.record("fresing.render")
        n = 300
        t0 = time.perf_counter()
        for _ in range(n):
            usage.record("fresing.render")
        ms = (time.perf_counter() - t0) / n * 1000
        ctx.metric("usage_click", ms, "ms")
        _check(ms < 2.0, f"one counted click costs {ms:.2f} ms")
        usage.start()
        s = usage.state()
        _check(s["bar"]["order"][:2] == ["scene.still", "scene.turntable"], f"the bar is {s['bar']['order']}")
        _check(usage.save(force=True) and os.path.isfile(path), "the usage file was not written")
        s["sessions"] = core.THRESHOLD_DEFAULT
        scene = ctx.fresh(CRANE_A)
        usage._S["prompted"] = ""
        usage.project_changed(scene)
        panel = usage.prompt()
        _check(bool(panel), "no unused panel is offered after 10 starts")
        used = set(workspaces.used_functions(scene))
        _check(not used & set(core.panel_functions(panel)), "a panel the project uses is offered for hiding")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("{broken")
        usage.forget()
        _check(usage.state() == core.fresh() and os.path.isfile(path + ".broken"),
               "a broken usage file does not start empty with a copy kept")
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        usage.forget()
        workspaces.PERSONAL["hide"] = ()
    return f"one counted click {ms:.3f} ms; after 10 starts '{places.PLACES[panel][1]}' would be offered for hiding"


@line("app.learning", "Learn as you go: the question teaches, the learning list, next to learn", "0.2.160",
      what="The question about an unused panel offers the guide, the Learning hub and the learning list beside Hide (and "
           "only Hide when teaching is off); a function on the list is ticked by itself after use on 3 days and the "
           "list says so once; the quiet 'next to learn' never offers what was hidden, turned down or is used by the "
           "project; the usage file keeps the list (with an accent in its folder) and an older file without it reads", order=2190)
def app_learning(ctx):
    import bpy

    from ...blender import learning, ops_learning, usage, workspaces
    from ...core import learning as L
    from ...core import usage as core
    for op in ("learn_show", "learn_add", "learn_add_new", "learn_done", "learn_remove", "learn_next", "learn_window"):
        _check(hasattr(bpy.ops.fresing, op), f"the button fresing.{op} is missing")
    folder = os.path.join(ctx.work, "Learning é")
    path = os.path.join(folder, core.FILE_NAME)
    old = {k: os.environ.get(k) for k in (usage.FILE_ENV, core.TEST_ENV)}
    os.environ[usage.FILE_ENV], os.environ[core.TEST_ENV] = path, "1"
    usage.forget()
    try:
        s = usage.state()
        for _ in range(3):
            usage.record("fresing.turntable")
        s["sessions"] = core.THRESHOLD_DEFAULT
        scene = ctx.fresh(CRANE_A)
        usage._S["prompted"] = ""
        usage.project_changed(scene)
        panel = usage.prompt()
        _check(bool(panel), "no unused panel is offered after 10 starts")
        q = learning.question(panel)
        _check(bool(q["fid"]) and bool(q["guide"]), f"the question about '{panel}' has nothing to show")
        s["learning"]["teach"] = False
        _check(not learning.question(panel)["fid"], "the question teaches although teaching is off")
        s["learning"]["teach"] = True
        usage.answer(scene, "learn")
        _check(L.find(s, q["fid"]) is not None, "'Add to my learning list' did not put it on the list")
        _check(usage.save(force=True) and os.path.isfile(path), "the usage file was not written")
        usage.forget()
        _check(L.find(usage.state(), q["fid"]) is not None, "the learning list is not kept in the usage file")
        s = usage.state()
        got = []
        for day in ("2026-11-01", "2026-11-02", "2026-11-03"):
            got += L.note_use(s, q["fid"], day)
        _check(got == [q["fid"]] and L.take_told(s) == [q["fid"]] and not L.take_told(s),
               "a function used on 3 days is not ticked by itself, or the list says so twice")
        used = set(workspaces.used_functions(scene))
        shown = set(workspaces._state(scene)[1] or ())
        cands = [c[0] for c in L.candidates(s, shown, used)]
        _check(not used & set(cands), "'next to learn' offers a function the project uses")
        _check(ops_learning.learning.idname_of("FRESING_OT_sort_parts") == "fresing.sort_parts",
               "a right-clicked button's operator is not found")
        legacy = {k: v for k, v in core.fresh().items() if k != "learning"}
        legacy[core.MARKER] = 1
        _check(core.clean(legacy)["learning"] == L.fresh(), "an older usage file does not read")
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        usage.forget()
        workspaces.PERSONAL["hide"] = ()
    return f"'{L.one_line(q['fid'])}' offered, listed, ticked after 3 days; next to learn: {len(cands)} candidates"


@line("app.search", "Search the app: functions, the guide and the lessons in one window (Fresing > Search…)", "0.2.428",
      what="Fresing > Search… is there; the index reads the guide's index shipped beside the guide; turntabel (a slip) finds "
           "the Turntable's function first with Go there and Guide; where are my renders gives the guide's section first; "
           "the boom turns finds the crane lesson's step; Go there opens 5 Scene & Render down to Turntable; every search "
           "is timed (at most 50 ms) and never reads the model", order=2200)
def app_search(ctx):
    import time

    from ...blender import panels, search_window, ui_topbar
    from ...core import app_search as A
    _check("fresing.search" in ui_topbar.entries(), "Search… is not in the Fresing menu")
    t0 = time.perf_counter()
    idx = search_window.index(fresh=True)
    ctx.metric("search_index", 1000.0 * (time.perf_counter() - t0), "ms")
    _check(search_window._IDX["source"] == "index",
           f"the guide's index beside the guide was not read ({search_window._IDX['source'] or 'none found'})")
    # each search timed 3 times, its best counts: a one-off pause of the process (Python tidying its memory after the
    # index was made, another program) is not the search's cost (task 0405: one search of 8 read 160–182 ms on a slow
    # Windows runner, 9–21 ms everywhere else)
    import gc
    gc.collect()
    worst = 0.0
    for q in ("turntabel", "where are my renders", "the boom turns", "hose", "logo", "clash check", "render in the "
              "background", "drag chain"):
        best = None
        for n in range(10):                       # over the limit after 3 tries: up to 7 more (task 1022: 53 ms once on a busy
            if n >= 3 and best < 0.05:            # Windows runner)
                break
            t = time.perf_counter()
            idx.find(q)
            best = min(best, time.perf_counter() - t) if best is not None else time.perf_counter() - t
        worst = max(worst, best)
    ctx.metric("search_worst", 1000.0 * worst, "ms")
    _check(worst < 0.05, f"a search took {1000 * worst:.0f} ms (at most 50)")
    rows = idx.find("turntabel")
    _check(rows and rows[0].kind == "function" and rows[0].guide == "turntable",
           f"turntabel did not find the Turntable first ({rows[0].title if rows else 'nothing'})")
    _check(search_window.show_me_of(rows[0]) or rows[0].guide, "the Turntable's row has neither Show me nor Guide")
    first = idx.find("where are my renders")
    _check(first and first[0].kind == "guide" and first[0].guide == "renders-folder",
           "where are my renders did not give the guide's section first")
    les = [r for r in idx.find("the boom turns") if r.kind == "lesson"]
    _check(les and les[0].lesson.startswith("crane:"), "the crane lesson's step was not found")
    _check([t for t, _r in A.groups(idx.find("joint"))][0] == "Functions", "the functions do not come first")
    import bpy

    from ...core import functions as F
    fid = rows[0].fid
    if search_window.shown(bpy.context, fid):
        why = search_window.go_there(bpy.context, fid)
        _check(not why, f"Go there did not work: {why}")
        _check(panels.is_open(F.FUNCTIONS[fid].panel), "Go there did not open the Turntable's panel")


@line("app.lessons", "Lessons: the crane in Build it yourself to the end, Show me's first four steps", "0.2.189",
      what="Fresing > Learn… is there; the crane lesson in Build it yourself does every step with Do it for me and goes "
           "on by itself through all 19 steps, including film notes and Look through my film. "
           "Show me points, does steps 2 to 5 itself and waits for Next. A boom joint "
           "that turns the boom down is not accepted and Do it for me flips it (task 0446); nothing of the lesson runs "
           "after Stop", order=2210)
def app_lessons(ctx):
    import time

    import bpy

    from ...blender import highlight, lesson, ui_topbar
    _check("fresing.learn_lessons" in ui_topbar.entries(), "Learn… is not in the Fresing menu")
    les = lesson.LESSONS.get("crane")
    _check(les is not None and len(les.steps) == 19, "Expected 19 steps in the crane lesson")
    _check([st.function for st in les.steps[-2:]] == ["motion.film_notes", "motion.film_remarks"],
           "Expected film notes and Look through my film at the end of the crane lesson")
    t0 = time.time()
    scene = ctx.fresh(CRANE_A)
    lesson.start(scene, "crane", "BUILD")
    try:
        _check(lesson.state()["step"] == 1, f"Build it yourself starts at step {lesson.state()['step'] + 1}, not 2")
        k = 1
        while lesson.step() is not None:
            st = lesson.step()
            _check(not lesson.is_done(scene, st), f"step {k + 1} '{st.title}' counts as done before it was done")
            _check(lesson.do_step(scene), f"Do it for me failed at step {k + 1} '{st.title}': {lesson.state()['failed']}")
            now = time.time()
            lesson.tick(scene, now=now + lesson.DONE_PAUSE + 0.1)       # "Done", then on by itself
            k += 1
            _check(lesson.state()["step"] == k or lesson.step() is None, f"the lesson did not go on after step {k}")
        _check(k == len(les.steps), f"Build it yourself stopped at step {k} of {len(les.steps)}")
        done_steps = k - 1
        build_s = time.time() - t0
        s = scene.fresing
        _check(len(s.joints) >= 2 and len(s.shots) >= 1 and len(s.exploded_views) == 1 and s.anim_baked
               and len(s.queue) == 1 and len(s.lead_motions) == 1,      # (task 0480c: an exploded view, not a scene)
               "the crane lesson's project misses its joints, scene, exploded view, built animation, queued picture or "
               "lead motion")
    finally:
        lesson.stop(forget=True)
    _check(lesson.handlers_left() == [] and highlight.handlers_left() == [],
           f"left running after Stop: {lesson.handlers_left() + highlight.handlers_left()}")
    t1 = time.time()
    scene = ctx.fresh(CRANE_A)
    lesson.start(scene, "crane", "SHOW")
    try:
        for k in (2, 3, 4, 5):
            st = lesson.step()
            _check(lesson.state()["phase"] == "point", f"Show me does not point at step {k}")
            now = time.time()
            lesson.tick(scene, now=now)
            _check(lesson.state()["phase"] == "point", f"Show me did step {k} before pointing at it")
            lesson.tick(scene, now=now + lesson.SHOW_LATEST + 0.1)
            _check(lesson.state()["phase"] == "done" and lesson.is_done(scene, st),
                   f"Show me did not do step {k} '{st.title}': {lesson.state()['failed']}")
            lesson.tick(scene, now=now + lesson.SHOW_LATEST + lesson.PLAY_PAUSE + 5.0)
            _check(lesson.state()["phase"] == "done", "Show me went on without Next (Play on is off)")
            bpy.ops.fresing.lesson_next()
        _check(lesson.state()["step"] == 5, f"Show me is at step {lesson.state()['step'] + 1}, not 6")
    finally:
        lesson.stop(forget=True)
    # task 0446 (B3 row 2): a boom joint whose plus angle turns the boom down is not accepted; Do it for me flips it
    from mathutils import Vector

    from ...blender import joints, tour
    from ...blender.lessons import crane as crane_lesson
    scene = ctx.fresh(CRANE_A)
    lesson.start(scene, "crane", "BUILD", at=3)
    try:
        pin = tour._ob(scene, "BOOM.PIN").matrix_world.translation.copy()
        j = joints.create(scene, "ROTATE", [tour._ob(scene, "BOOM.ASM")], pin, Vector((0, 1, 0)), name="Down")
        _check(crane_lesson.lift(scene, j) < 0, "the test joint does not turn the boom down")
        lesson.tick(scene)
        _check(lesson.state()["step"] == 3 and lesson.state()["phase"] == "wait",
               "a boom joint that turns the boom down was accepted")
        _check(lesson.do_step(scene) and crane_lesson.lift(scene, scene.fresing.joints["Down"]) > 0,
               "Do it for me did not flip the boom's joint")
    finally:
        lesson.stop(forget=True)
    ctx.metric("lesson build", build_s, "s")
    return (f"Build it yourself: {done_steps} steps done for you in {build_s:.1f} s; Show me: steps 2–5 in "
            f"{time.time() - t1:.1f} s; a boom joint pointing down refused and flipped; nothing left running")


@line("app.lesson_lay", "Lesson Lay vessel: a cable from the carousel into the sea, step by step by its own buttons",
      "0.2.523",
      what="The lay lesson in Build it yourself on the lay line (test_lay_lesson.step, no quadrant): each of its 10 steps "
           "not done before Do it for me and done after it – the arm's joint, ONE cable drawn from the carousel over "
           "the tensioners and the chute, into the sea (20 m, layback 30 m), both tensioners grip, the 10 s lay at "
           "12 m/min, Build & play (timed), the camera in the cut-away sees the touch-down, a Draft picture in the "
           "queue (task 0535)", order=2215)
def app_lesson_lay(ctx):
    import time

    from ...blender import highlight, lesson
    from ...blender.lessons import lay as L
    les = lesson.LESSONS.get("lay")
    _check(les is not None and len(les.steps) == 10, "the lay lesson is missing or not 10 steps")
    t0 = time.time()
    scene = ctx.fresh(os.path.join(DATA, "test_lay_lesson.step"))
    build_s = 0.0
    lesson.start(scene, "lay", "BUILD")
    try:
        k = 1
        while lesson.step() is not None:
            st = lesson.step()
            _check(not lesson.is_done(scene, st), f"step {k + 1} '{st.title}' counts as done before it was done")
            t = time.time()
            _check(lesson.do_step(scene), f"Do it for me failed at step {k + 1} '{st.title}': {lesson.state()['failed']}")
            if st.function == "animation.build":
                build_s = time.time() - t
            lesson.tick(scene, now=time.time() + lesson.DONE_PAUSE + 0.1)
            k += 1
            _check(lesson.state()["step"] == k or lesson.step() is None, f"the lesson did not go on after step {k}")
        s = scene.fresing
        _check(len(L.grips(scene)) == 2, f"the grips are {L.grips(scene)} (two tensioners)")
        _check(s.anim_baked == L.ANIM and len(s.queue) == 1, "the lay is not built, or no Draft picture is queued")
        _check(L.sees(scene, scene.camera, L.touchdown(scene)), "the camera does not see the touch-down")
    finally:
        lesson.stop(forget=True)
    _check(lesson.handlers_left() == [] and highlight.handlers_left() == [],
           f"left running after Stop: {lesson.handlers_left() + highlight.handlers_left()}")
    ctx.metric("lay lesson, every step", time.time() - t0, "s")
    ctx.metric("Build & play of the 10 s lay", build_s, "s")
    return (f"10 steps done for you in {time.time() - t0:.1f} s, Build {build_s:.1f} s; two grips, the touch-down in "
            "the camera's picture, a Draft picture queued")


@line("app.lesson_winch_film", "Lessons Winch and A short film, and the practice path that ticks them",
      "0.2.599",
      what="The two lessons of task 0766 in Build it yourself, each step not done before Do it for me and done after "
           "it: Winch, sheaves and a moving end (a wire drawn from the drum over two sheaves to the chute, kept tight, a "
           "davit wire read with its swivel, one lead-motion slider, built) and A short film with three cameras (a "
           "flight, the boom up beside it, a cut, the boom down, built and queued); the practice path ticks each "
           "(a folder of its own, not your ticks)", order=2217)
def app_lesson_winch_film(ctx):
    import tempfile
    import time

    from ...blender import highlight, lesson
    from ...core import practice
    folder = tempfile.mkdtemp(prefix="frpractice_")
    os.environ["FRESING_PRACTICE_DIR"] = folder
    said = []
    try:
        for lid in ("winch", "film"):
            les = lesson.LESSONS.get(lid)
            _check(les is not None and 8 <= len(les.steps) <= 12, f"the lesson '{lid}' is missing or not 8–12 steps")
            t0 = time.time()
            scene = lesson.new_project(lid)
            lesson.start(scene, lid, "BUILD")
            try:
                k = 1
                while lesson.step() is not None:
                    st = lesson.step()
                    _check(not lesson.is_done(scene, st), f"{lid}: step {k + 1} '{st.title}' counts as done before")
                    _check(lesson.do_step(scene),
                           f"{lid}: Do it for me failed at step {k + 1} '{st.title}': {lesson.state()['failed']}")
                    lesson.tick(scene, now=time.time() + lesson.DONE_PAUSE + 0.1)
                    k += 1
                    _check(lesson.state()["step"] == k or lesson.step() is None,
                           f"{lid}: the lesson did not go on after step {k}")
                _check(bool(scene.fresing.anim_baked), f"{lid}: the animation is not built at the end")
            finally:
                lesson.stop(forget=True)
            ctx.metric(f"{lid} lesson, every step", time.time() - t0, "s")
            said.append(f"{lid} {len(les.steps)} steps in {time.time() - t0:.1f} s")
        kept = practice.read(folder)
        _check(practice.ticked(kept, "winch") and practice.ticked(kept, "film"),
               f"the practice path did not tick both lessons: {kept}")
    finally:
        os.environ.pop("FRESING_PRACTICE_DIR", None)
    _check(lesson.handlers_left() == [] and highlight.handlers_left() == [],
           f"left running after Stop: {lesson.handlers_left() + highlight.handlers_left()}")
    return "Build it yourself: " + "; ".join(said) + "; both ticked on the practice path"


def _lesson_built(ctx, lid: str, steps: tuple, check: str) -> str:
    """Task 0771: one cable-lay lesson in Build it yourself – every step not done before Do it for me and done after it,
    the tour stop's check on the end, the practice path's tick (a folder of its own, not your ticks)."""
    import tempfile
    import time

    from ...blender import highlight, lesson, tour
    from ...core import practice
    folder = tempfile.mkdtemp(prefix="frpractice_")
    os.environ["FRESING_PRACTICE_DIR"] = folder
    try:
        les = lesson.LESSONS.get(lid)
        _check(les is not None and steps[0] <= len(les.steps) <= steps[1],
               f"the lesson '{lid}' is missing or not {steps[0]}–{steps[1]} steps")
        t0 = time.time()
        scene = lesson.new_project(lid)
        lesson.start(scene, lid, "BUILD")
        try:
            k = 1
            while lesson.step() is not None:
                st = lesson.step()
                _check(not lesson.is_done(scene, st), f"{lid}: step {k + 1} '{st.title}' counts as done before")
                _check(lesson.do_step(scene),
                       f"{lid}: Do it for me failed at step {k + 1} '{st.title}': {lesson.state()['failed']}")
                lesson.tick(scene, now=time.time() + lesson.DONE_PAUSE + 0.1)
                k += 1
                _check(lesson.state()["step"] == k or lesson.step() is None,
                       f"{lid}: the lesson did not go on after step {k}")
            took = time.time() - t0
            stop = next(s for s in tour.STOPS if s.id == check)
            said = stop.check(scene)             # before Stop: it takes the lesson's renders out of the queue (0851b)
        finally:
            lesson.stop(forget=True)
        ctx.metric(f"{lid} lesson, every step", took, "s")
        _check(practice.ticked(practice.read(folder), lid), f"the practice path did not tick '{lid}'")
    finally:
        os.environ.pop("FRESING_PRACTICE_DIR", None)
    _check(lesson.handlers_left() == [] and highlight.handlers_left() == [],
           f"left running after Stop: {lesson.handlers_left() + highlight.handlers_left()}")
    return f"Build it yourself: {len(les.steps)} steps in {took:.1f} s, ticked; {said}"


@line("app.lesson_drums", "Lesson Drums and carousels in Build it yourself", "0.2.603",
      what="The lesson of task 0771 step by step with Do it for me: the level wind's slide joint, the wire read and made "
           "a Wire rope, Add drum (a fleet-angle warning) and the level wind following it, a full drum, the arm's joint, "
           "the power cable Ø 40 with the served look, Add carousel with the arm following, the wire paid out and built; "
           "the practice path ticks it", order=2218)
def app_lesson_drums(ctx):
    return _lesson_built(ctx, "drums", (10, 14), "drums")


@line("app.lesson_tensioner", "Lesson Tensioners in Build it yourself", "0.2.603",
      what="The lesson of task 0771 step by step with Do it for me: the lay line's cable drawn, four tracks added from "
           "their wheels, a link and a pad, two grips closing on the cable, the cable into the sea, a Back tension and "
           "what each tensioner holds, the lay built; the practice path ticks it", order=2219)
def app_lesson_tensioner(ctx):
    return _lesson_built(ctx, "tensioner", (6, 10), "tensioner")


@line("app.lesson_into_sea", "Lesson Cable into the sea in Build it yourself", "0.2.603",
      what="The lesson of task 0771 step by step with Do it for me: the cable read, into the sea with its layback, an "
           "Offshore power cable whose standard MBR the horn bends under, the North Sea's current, a camera at the "
           "touch-down through the cut-away, the lay built, the data sheet's MBR; the practice path ticks it",
      order=2221)
def app_lesson_into_sea(ctx):
    return _lesson_built(ctx, "into_sea", (6, 10), "into_sea")


@line("app.lesson_ship_at_sea", "Lesson The ship at sea in Build it yourself", "0.2.603",
      what="The lesson of task 0771 step by step with Do it for me: Baltic, vessel motion, Ahead at 4 knots (the wake), "
           "the lay built, the sea changed to Shallow coast after Build (the cable worked out again), a picture and the "
           "video queued; the practice path ticks it", order=2222)
def app_lesson_ship_at_sea(ctx):
    return _lesson_built(ctx, "ship_at_sea", (6, 10), "ship_at_sea")


@line("app.lesson_second_end", "Lesson The second end over the quadrant in Build it yourself", "0.2.621",
      what="The lesson step by step with Do it for me: the cable's second end comes off the carousel, the quadrant is added "
           "as a wheel it reaches later, holds the end, goes down, lets go; it settles, built; the practice path ticks "
           "it (task 0772; on one cable since task 0532g)", order=2223)
def app_lesson_second_end(ctx):
    return _lesson_built(ctx, "second_end", (7, 9), "second_end")


@line("app.lesson_lay_film", "Lesson A lay as a client film in Build it yourself", "0.2.621",
      what="The lesson of task 0772 step by step with Do it for me: a lead motion for the lay, the cameras, the tensioner "
           "opening, captions, a label and the logo, built, queued as a Draft video, the 3D page with the Film; the "
           "practice path ticks it", order=2224)
def app_lesson_lay_film(ctx):
    return _lesson_built(ctx, "lay_film", (10, 14), "lay_film")


@line("assets.small", "Fresing assets pack: the small looks and the Fresing projects in the Learn window", "0.2.293",
      what="The test pack's tool marks, marine growth, weld, chip and sticker looks are used when the project takes the "
           "pack's looks and the code looks are built when it does not (same nodes as before); the Learn window lists "
           "the pack's learning project and a copy of it opens; without the pack nothing of it is listed", order=2220)
def assets_small(ctx):
    import shutil
    import tempfile

    import bpy

    from ...blender import assets, assets_looks, chips, decals, learning, marine_looks, ops_learning, toolmarks
    from ...blender import weld_looks
    from ...blender.materials import _Nodes
    from ...core import assets_pack as ap
    from .. import assets_test_pack
    base = tempfile.mkdtemp(prefix="fr_assets_small_")
    old = {k: os.environ.get(k) for k in (ap.ENV,)}
    try:
        pack = os.path.join(base, ap.FOLDER)
        assets_test_pack.make(pack, "1.0.0")
        os.environ[ap.ENV] = pack
        assets.forget()
        assets_looks.forget()
        scene = ctx.fresh(CRANE_A)
        assets._set_source("pack", assets.registry().version)

        def groups(mat):
            return [n.node_tree.name for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeGroup"]
        found = {}
        mat = bpy.data.materials.new("pc small")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        b = _Nodes(nt)
        bsdf = b.node("ShaderNodeBsdfPrincipled", 300, 0)
        toolmarks.apply(b, bsdf, {}, 0.4, None, None, None, 1.0)
        found["tool marks"] = any(g.startswith("FRP toolmarks") for g in groups(mat))
        mat2 = bpy.data.materials.new("pc small 2")
        mat2.use_nodes = True
        mat2.node_tree.nodes.clear()
        b2 = _Nodes(mat2.node_tree)
        bsdf2 = b2.node("ShaderNodeBsdfPrincipled", 300, 0)
        marine_looks.apply(b2, bsdf2, {"kind": "GROWTH"}, (0.2, 0.3, 0.2, 1.0), 0.0, 0.5, None, coat=1.0)
        found["marine"] = any(g.startswith("FRP paint_marine_growth") for g in groups(mat2))
        bead = weld_looks.bead_material(weld_looks.bead_look("STEEL", "MAG", "AS_WELDED", False, False, {}))
        found["weld"] = any(g.startswith("FRP weld_bead") for g in groups(bead))
        found["chips"] = any(g.startswith("FRP chips_ALU") for g in groups(chips._material("ALU")))
        art = decals._pack_art("CE")
        found["sticker"] = art is not None and art.masks.shape[:2] == (64, 64)
        missing = [k for k, v in found.items() if not v]
        _check(not missing, f"the pack's look was not used for: {', '.join(missing)}")
        rows = learning.pack_projects()
        _check(len(rows) == 1, f"the Learn window lists {len(rows)} Fresing projects, not 1")
        _check(callable(getattr(ops_learning, "draw_lessons", None)), "the Learn window cannot be drawn")
        os.environ[ap.ENV] = os.path.join(base, "none")                 # a PC without the pack
        assets.forget()
        _check(learning.pack_projects() == [], "a PC without the pack lists Fresing projects")
        scene = ctx.fresh(CRANE_A)                                       # a project made there: the code looks
        _check(decals._pack_art("CE") is None, "a PC without the pack takes a pack sticker")
        _check(assets_looks.group("effect:toolmarks") is None, "a PC without the pack takes a pack look")
        _check(scene is not None, "the project is gone")
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        assets.forget()
        assets_looks.forget()
        shutil.rmtree(base, ignore_errors=True)
    return "tool marks, marine growth, weld, chips and a sticker took the pack's look; 1 Fresing project listed; none without the pack"


@line("assets.looks", "Fresing assets pack: materials and finishes take the pack's look; kept at a reload; none without it",
      "0.2.362",
      what="On the test crane with the made-up test pack: a group in satin paint and one with the diamond knurl take the "
           "pack's look between the app's own colour, wear and BSDF, are stamped and are not built again when the "
           "project is opened again (also with the pack hidden); the Materials window marks them; without the pack the "
           "same groups get the built-in looks", order=2230)
def assets_looks_line(ctx):
    import shutil
    import tempfile

    import bpy

    from ...blender import assets, assets_looks, logic, materials, ui_material_picker
    from ...core import assets_pack as ap
    from ...core import material_files as MF
    from .. import assets_test_pack
    base = tempfile.mkdtemp(prefix="fresing_assets_looks_")
    old = os.environ.get(ap.ENV)
    picks = (("paint_satin", "FRP paint_satin"), ("knurl_diamond", "FRP knurl_diamond"))

    def set_up():
        scene = ctx.fresh(CRANE_A)
        s = scene.fresing
        _check(len(s.groups) >= 2, "the crane has fewer than two material groups")
        for g, (mid, _grp) in zip(s.groups, picks):
            g.material = mid
        logic.refresh_group_materials(scene)
        return scene, [bpy.data.materials[materials.material_name(g.name)] for g in list(s.groups)[:2]]

    def groups(mat):
        return {getattr(n.node_tree, "name", "") for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeGroup"}
    try:
        pack = os.path.join(base, ap.FOLDER)
        assets_test_pack.make(pack, "1.0.0")
        os.environ[ap.ENV] = pack
        assets.forget()
        assets_looks.forget()
        t0 = time.time()
        scene, mats = set_up()
        assets._set_source("pack", assets.registry().version)
        logic.refresh_group_materials(scene)                         # what a new project made with the pack gets
        mats = [bpy.data.materials[materials.material_name(g.name)] for g in list(scene.fresing.groups)[:2]]
        build_s = time.time() - t0
        for mat, (mid, grp) in zip(mats, picks):
            _check(grp in groups(mat), f"{mid}: the pack's look was not used ({sorted(groups(mat))})")
            _check(materials.look_src_of(mat) == "pack:1.0.0", f"{mid}: stamped {materials.look_src_of(mat)}")
        _check(ui_material_picker.pack_look(MF.builtin("builtin:paint_satin"), scene)[0],
               "the Materials window does not mark the pack's satin paint")
        for mat in mats:
            mat.node_tree.nodes.new("NodeFrame").name = "pc probe"
        path = os.path.join(base, "pc check pack looks.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path)
        for folder in (pack, os.path.join(base, "none")):            # the same PC, then a PC without the pack
            os.environ[ap.ENV] = folder
            assets.forget()
            bpy.ops.wm.open_mainfile(filepath=path)
            scene = bpy.context.scene
            logic.refresh_group_materials(scene)
            for g in list(scene.fresing.groups)[:2]:
                mat = bpy.data.materials[materials.material_name(g.name)]
                _check("pc probe" in mat.node_tree.nodes, f"{g.material}: built again when the project was opened")
        os.environ[ap.ENV] = os.path.join(base, "none")
        assets.forget()
        assets_looks.forget()
        scene, mats = set_up()                                       # a PC without the pack: the built-in looks
        for mat, (mid, grp) in zip(mats, picks):
            _check(not any(x.startswith("FRP ") for x in groups(mat)) and "fr_look_src" not in mat,
                   f"{mid}: a PC without the pack took a pack look")
        _check(not ui_material_picker.pack_look(MF.builtin("builtin:paint_satin"), scene)[0],
               "the Materials window marks a pack look without the pack")
    finally:
        if old is None:
            os.environ.pop(ap.ENV, None)
        else:
            os.environ[ap.ENV] = old
        assets.forget()
        assets_looks.forget()
        shutil.rmtree(base, ignore_errors=True)
    ctx.metric("build with the pack", build_s, "s")
    return (f"satin paint and the diamond knurl took the pack's look ({build_s:.1f} s), kept at two reloads (pack there, "
            "pack hidden); the built-in looks without the pack")


@line("assets.use_new", "Use the new Fresing looks: two Draft pictures, the list, OK with a backup", "0.2.307",
      what="On the test crane made with the built-in looks and the made-up test pack put beside it: the list names the "
           "group with the marine look and the world's light picture, a background Blender makes the two small Draft "
           "pictures (now / with the new looks) from a copy without changing the project, and OK saves a backup and "
           "gives the group and the world the pack's looks while the group keeps its colour and wear", order=2240)
def assets_use_new(ctx):
    import shutil
    import tempfile

    import bpy

    from ...blender import assets, materials, ops_assets, world
    from ...core import assets_pack as ap
    from ...core import assets_use as use
    from .. import assets_test_pack
    base = tempfile.mkdtemp(prefix="fresing_use_looks_")
    old = os.environ.get(ap.ENV)
    try:
        os.environ[ap.ENV] = os.path.join(base, "none")                 # the project is made without a pack
        os.makedirs(os.environ[ap.ENV])
        assets.forget()
        scene = ctx.fresh(CRANE_A)
        s = scene.fresing
        _check(len(s.groups) > 0, "the crane has no material groups")
        g = s.groups[0]
        g.material = "paint_marine_growth"
        materials.group_material(g)
        from ...blender import logic
        logic.refresh_group_materials(scene)
        s.lighting = "PRODUCT"
        world.apply(scene, s)
        g = s.groups[0]
        if scene.camera is None:
            cam = bpy.data.objects.new("PC camera", bpy.data.cameras.new("PC camera"))
            cam.location = (6.0, -9.0, 5.0)
            cam.rotation_euler = (1.1, 0.0, 0.58)
            scene.collection.objects.link(cam)
            scene.camera = cam
        assets._set_source("code")
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(base, "pc check looks.blend"))
        colour, wear = g.color, round(g.wear, 4)
        pack = os.path.join(base, ap.FOLDER)
        assets_test_pack.make(pack, "1.0.0")
        os.environ[ap.ENV] = pack
        assets.forget()
        why = ops_assets.why_not(bpy.context)
        _check(not why, f"not offered: {why}")
        rows = [r.text for r in use.rows(ops_assets.changes(scene))]
        _check(any(r.startswith("Groups") and g.name in r for r in rows) and any(r.startswith("World") for r in rows),
               f"the list is {rows}")
        mat = bpy.data.materials[materials.material_name(g.name)]
        nodes_before = len(mat.node_tree.nodes)
        t0 = time.time()
        st = ops_assets.pictures_start(scene, wait=True)
        pics = time.time() - t0
        res = ops_assets.PICTURES.get("result") or {}
        _check(st == "done", f"the pictures were not made: {ops_assets.PICTURES.get('text')}")
        if st == "done":
            ctx.picture(res["after"], "assets_use_new", "With the new looks (Draft)")
        ops_assets.pictures_clear()
        _check(len(mat.node_tree.nodes) == nodes_before and assets.source(scene) == "code",
               "making the pictures changed the project")
        ctx.metric("pictures", pics, "s")
        t1 = time.time()
        r = bpy.ops.fresing.assets_use_new("EXEC_DEFAULT")
        change = time.time() - t1
        _check(r == {"FINISHED"} and ops_assets.LAST.get("backup"), f"OK did not finish: {ops_assets.LAST}")
        _check(os.path.isfile(ops_assets.LAST["backup"]), "no backup was saved first")
        mat = bpy.data.materials[materials.material_name(g.name)]
        _check(any(getattr(getattr(n, "node_tree", None), "name", "") == "FRP paint_marine_growth"
                   for n in mat.node_tree.nodes), "the group did not get the pack's look")
        g = scene.fresing.groups[0]
        _check((g.color, round(g.wear, 4)) == (colour, wear), "the group's colour or wear changed")
        _check(assets.source(scene) == "pack", "the project does not use the pack after OK")
        ctx.metric("change", change, "s")
    finally:
        ops_assets.pictures_clear()
        if old is None:
            os.environ.pop(ap.ENV, None)
        else:
            os.environ[ap.ENV] = old
        assets.forget()
        shutil.rmtree(base, ignore_errors=True)
    return f"{'; '.join(rows)}; pictures {pics:.1f} s, the change {change:.2f} s with a backup first"


@line("demo.kit", "Demo kits: add a kit, make its demo, remove it", "0.2.178",
      what="Adds the made-up test kit (a box on a deck plate) to a kits folder of the check's own, makes its demo the "
           "way Help > Make demo project… does (the kit's model maker as a program of its own, its stage, Build), "
           "checks that the box's slide joint moves the box and that the saved camera is there, then removes the kit", order=2360)
def demo_kit(ctx):
    import bpy

    from ... import __version__
    from ...blender import demo, joints
    from ...core import demo_kits
    kits = os.path.join(ctx.work, "Demo kits é")                 # never the user's own kits folder
    old = os.environ.get(demo_kits.ENV)
    os.environ[demo_kits.ENV] = kits
    try:
        info = demo_kits.add(os.path.join(DATA, "demo_kit_test.zip"), demo.kits_dir(), __version__)
        _check([k.id for k in demo_kits.list_kits(kits)] == ["test-kit"], "the added kit is not in the list")
        folder = demo.kit_folder(os.path.join(ctx.work, "Demo é"), info.id)
        t0 = time.time()
        out = demo.build_project(folder, __version__, small=True, kit=info)
        ctx.metric("make", time.time() - t0, "s")
        _check(list(out["seconds"]) == ["kit_model", "box", "finish", "films"],
               f"the kit's build ran {list(out['seconds'])}")
        _check(len(out.get("films") or []) == 1, f"the kit's build gave {len(out.get('films') or [])} films, not 1")
        _check(demo.exists(folder, __version__, info.title), "the kit's demo project was not saved")
        bpy.ops.wm.open_mainfile(filepath=out["path"])
        sc = bpy.context.scene
        jt = sc.fresing.joints.get("Box slide")
        _check(jt is not None, "the kit's demo has no joint 'Box slide'")
        box = next((o for o in sc.objects if o.get("fr_name") == "TEST BOX"), None)
        _check(box is not None, "the kit's demo has no box")
        x0 = box.matrix_world.translation.x
        joints.set_value(jt, 1.5)
        bpy.context.view_layer.update()
        moved = box.matrix_world.translation.x - x0
        _check(abs(moved - 1.5) < 1e-3, f"the joint moved the box {moved:.3f} m, not 1.5 m")
        _check(any(s.name == "Box from the side" for s in sc.fresing.shots), "the kit's saved camera is missing")
        _check(demo_kits.remove(kits, info.id) and not demo_kits.list_kits(kits), "the kit could not be removed")
    finally:
        if old is None:
            os.environ.pop(demo_kits.ENV, None)
        else:
            os.environ[demo_kits.ENV] = old
    return f"test kit made in {time.time() - t0:.0f} s, its joint moves the box"


@line("demo.cancel", "Demo project: Cancel stops every program of the build", "0.2.277",
      what="Starts the STEP reader on a test model from a program that then ends at once, as a cancelled demo build "
           "leaves it, inside the group Make demo project… keeps its build in (a job object on Windows): the group "
           "still runs, Cancel's stop ends the reader and its helpers, and nothing of it runs afterwards; a whole read "
           "inside such a group finishes as usual", order=2370)
def demo_cancel(ctx):
    import subprocess
    import sys

    from ...core import proctree
    from ...importer import runner
    app_parent = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(CHECKS_FILE))))
    package = os.path.basename(os.path.dirname(os.path.dirname(os.path.abspath(CHECKS_FILE))))
    model = os.path.join(DATA, "test_crane_b.step")
    work = os.path.join(ctx.work, "Demo cancel é")
    os.makedirs(work, exist_ok=True)
    env = dict(os.environ, FRESING_IMPORT_WORKERS="2")
    for var in ("PYTHONHOME", "PYTHONSTARTUP", "PYTHONUSERBASE"):
        env.pop(var, None)
    # this Blender's module path (OpenCascade is in the extension's own folder), as ImportJob.start hands it on
    env["PYTHONPATH"] = os.pathsep.join(p for p in sys.path if p and os.path.isdir(p))

    def script(name: str, wait: bool) -> str:
        return ("import importlib, os, sys, time\n"
                f"sys.path.insert(0, {app_parent!r})\n"
                f"runner = importlib.import_module({package!r} + '.importer.runner')\n"
                f"job = runner.ImportJob({model!r}, 'fine', {os.path.join(work, name)!r})\n"
                + ("job.start()\nwhile not job.poll():\n    time.sleep(0.1)\n"
                   f"open({os.path.join(work, name + '.txt')!r}, 'w').write(job.error or 'ok')\n" if wait else
                   # the reader's output into nothing: it must not stop by itself when this program has gone
                   "import subprocess\n"
                   "subprocess.Popen(job.command(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n"
                   "os._exit(0)\n"))

    t0 = time.time()
    left = proctree.Tree([runner.python_executable(), "-c", script("left", False)], env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        _check(not proctree.WINDOWS or left.in_job, "the demo build could not be put in a job object of its own: "
               f"{left.job_error}")
        left.proc.wait(timeout=120)
        _check(left.alive(), "the reader was not counted as part of the build after the build's own program ended")
        left.kill()
        _check(left.wait(30), "the reader or a helper was still running 30 s after Cancel's stop")
    finally:
        left.kill()
        left.close()
    stop = time.time() - t0
    whole = proctree.Tree([runner.python_executable(), "-c", script("whole", True)], env=env,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        whole.proc.wait(timeout=300)
        _check(whole.wait(30), "a program of a finished read was still running 30 s later")
    finally:
        whole.kill()
        whole.close()
    try:
        with open(os.path.join(work, "whole.txt"), encoding="utf-8") as fh:
            said = fh.read()
    except OSError:
        said = "no answer"
    _check(said == "ok", f"a read inside the build's group failed: {said[:200]}")
    ctx.metric("stop", stop, "s")
    return f"a reader left running was stopped ({stop:.1f} s); a whole read inside the group finished"


@line("updates.check", "Update check", "0.2.16", what="The update address answers (nothing is installed)", order=2380)
def updates_check(ctx):
    import bpy

    from ... import __version__
    from ...core import updates as core
    url, source = core.index_url_from(bpy.utils.user_resource("CONFIG"))
    if not bpy.app.online_access:
        raise Skipped("Blender's online access is off, so the app does not look for updates")
    res = core.check(url, __version__, tuple(bpy.app.version), timeout=20,
                     allowed=lambda: bool(bpy.app.online_access))
    state = res.get("state")
    if state == "error":
        if source == "GitHub" and "HTTP 404" in res.get("message", ""):
            return "GitHub answers; no version published there yet"
        raise RuntimeError(f"{res.get('message')}: the app cannot look for updates on this PC")
    if state == "available":
        return f"update {res['version']} available"
    return f"{__version__} is the newest" if state != "needs_installer" else f"{res['version']} needs a new installer"


@line("updates.window", "Update window: each step of an update in a small window of its own", "0.2.446",
      what="A made-up update (nothing is downloaded or installed) runs through the update window: Downloading … 34 of "
           "120 MB, closes to install, Installing …, Starting again, open again – then it closes by itself. Windows "
           "only; on Linux the line checks the texts and that the program ends", order=2390)
def updates_window(ctx):
    import os
    import sys
    import time

    from ... import update_window as W
    from ...blender import updates
    v = W.view({"stage": "failed", "message": "a test", "from": "0.2.1", "t": time.time()}, time.time(), time.time())
    _check(v["failed"] and "0.2.1 still works" in v["sub"], f"a failure does not say the old version works: {v}")
    ex = updates.example_window(os.path.join(ctx.work, "update window é"))
    end = time.time() + updates.EXAMPLE_SECONDS + 30
    while time.time() < end and ex["proc"].poll() is None:
        updates.example_step(ex)
        time.sleep(0.1)
    if ex["proc"].poll() is None:
        ex["proc"].kill()
        raise RuntimeError("the update window did not close by itself: " + updates.example_log(ex)[-300:])
    log = updates.example_log(ex)
    if sys.platform == "win32":
        _check("window: shown" in log, "the update window did not show: " + log[-300:])
        _check("Installing 9.9.9" in log and "is open again" in log, "the window did not follow the update: " + log[-300:])
        _check("closed (by itself)" in log, "the window did not close by itself: " + log[-300:])
        return f"shown, followed 7 steps, closed by itself ({time.time() - ex['t0']:.1f} s)"
    _check("no window on this system" in log or "could not show the window" in log, "the window program said: " + log[-300:])
    return "no window on this system (Windows only); the texts are right"


@line("online.allow", "Allow online access: the button where Updates and Assets say it is off", "0.2.446",
      what="Online access off for a moment: Settings > Updates shows Allow online access, the button switches Blender's "
           "own setting on (this PC's preferences are not written); with a made-up company set-up that keeps the app "
           "off line there is no button and the line says who decides. Online access is put back as it was", order=2400)
def online_allow(ctx):
    import os

    import bpy

    from ...blender import libraries, online
    from ...core import online as core
    system = bpy.context.preferences.system
    was, env, policy = system.use_online_access, os.environ.get(online.SAVE_ENV), libraries.policy
    os.environ[online.SAVE_ENV] = "1"
    try:
        system.use_online_access = False
        s = online.state()
        if online.started_offline():
            raise Skipped("Blender was started with --offline-mode")
        _check(s["button"] and s["lines"][0] == core.OFF, f"no button while online access is off: {s}")
        _check(bpy.ops.fresing.allow_online() == {"FINISHED"}, "the button did not work")
        _check(bpy.app.online_access, "online access is still off after the button")
        system.use_online_access = False
        libraries.policy = lambda: {"user_addresses": False, "sources": [], "setup_addresses": [], "rows": []}
        s = online.state()
        _check(not s["button"] and "decides" in s["lines"][0], f"a company set-up still shows the button: {s}")
        _check(not bpy.ops.fresing.allow_online.poll(), "the button works against the company set-up")
    finally:
        libraries.policy = policy
        system.use_online_access = was
        if env is None:
            os.environ.pop(online.SAVE_ENV, None)
        else:
            os.environ[online.SAVE_ENV] = env
    return "button switches it on; a company set-up: no button, says who decides"


@line("updates.safe", "Safe updates (other windows, backup, old notes)", "0.2.42",
      what="Update now finds other Fresing Render windows, can put the old version back, ignores a note left by a "
           "stopped update and puts half a version right again (nothing is installed)", order=2410)
def updates_safe(ctx):
    import json
    import shutil
    import subprocess
    import sys
    import tempfile
    import zipfile

    import bpy

    from ... import update_helper as H
    from ...blender import project_lock
    me = os.getpid()
    exe = bpy.app.binary_path
    others: list = []
    if os.path.basename(exe).lower() in H.BLENDER_NAMES:      # (not Blender as a Python module: the tests)
        image = H.process_image(me)                  # Windows: QueryFullProcessImageNameW
        _check(bool(image), "the app cannot read which program a process runs: it cannot tell a second window")
        _check(os.path.basename(image).lower() in H.BLENDER_NAMES, f"this process is {os.path.basename(image)}")
        _check(me in H._all_pids(), "the list of running programs does not hold this one")
        _check(H._norm(image).startswith(H._norm(os.path.dirname(exe)).rstrip("\\/") + os.sep),
               "this Blender's own folder does not match its program's place")
        others = H.other_blenders(os.path.dirname(exe))
    work = tempfile.mkdtemp(prefix="fresing pc check é ")
    try:
        # a note left by an update that stopped: its number now belongs to another program (here: this Blender),
        # or its helper has ended
        note = os.path.join(work, H.BUSY_FILE)
        if os.path.basename(exe).lower() in H.BLENDER_NAMES:
            with open(note, "w", encoding="utf-8") as fh:
                json.dump({"pid": me, "to": "9.9.9", "started": time.time(), "exe": "python.exe"}, fh)
            _check(H.busy_helper(note) is None and not os.path.exists(note),
                   "an old update note would block Update now")
        from ...importer.runner import python_executable
        child = subprocess.Popen([python_executable(), "-c", "pass"], creationflags=H._child_flags())
        child.wait()
        with open(note, "w", encoding="utf-8") as fh:
            json.dump({"pid": child.pid, "to": "9.9.9", "started": time.time(), "exe": "python.exe"}, fh)
        _check(H.busy_helper(note) is None, "a note of an update whose helper has ended would block Update now")
        # backup and put back (a rename on the same disk), with a space and an accent in the path
        ext = os.path.join(work, "extensions", "fresing_render")
        os.makedirs(os.path.join(ext, "wheels"))
        with open(os.path.join(ext, "blender_manifest.toml"), "w", encoding="utf-8") as fh:
            fh.write('version = "0.0.1"\n')
        with open(os.path.join(ext, "wheels", "x.whl"), "wb") as fh:
            fh.write(b"x" * 1000)
        plan = {"ext_dir": ext, "backup_dir": os.path.join(work, "backup", "fresing_render"),
                "log_file": os.path.join(work, "log.txt"), "zip": os.path.join(work, "new.zip"), "expected_version": "0.0.2"}
        with zipfile.ZipFile(plan["zip"], "w") as zf:
            zf.writestr("blender_manifest.toml", 'version = "0.0.2"\n')
        backup = H.make_backup(plan)
        _check(bool(backup), "no backup of the extension could be made")
        # stopped with half of the version gone (task 0973): the next start finds the note and puts it right
        os.remove(os.path.join(ext, "wheels", "x.whl"))
        _check(H.standing(H.read_note(H.note_path(work)), ext, backup) == "mixed", "half a version is taken for a whole one")
        _check(H.mend_here(work, ext) == 0 and os.path.isfile(os.path.join(ext, "wheels", "x.whl")) and
               H.read_note(H.note_path(work)) is None, "half a version could not be put right")
        backup = H.make_backup(plan)
        shutil.rmtree(ext)
        _check(H.restore_backup(plan, backup) and H.installed_version(ext) == "0.0.1",
               "the old version could not be put back")
        # this window's own project lock is not "someone else"
        _check(project_lock._is_me(project_lock.me()), "this window counts its own project lock as someone else's")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return "no other Fresing Render running" if not others else f"{len(others)} other Fresing Render running"


@line("own.import", "Your model: import + sorting", "0.2.24", (OWN,),
      what="Import time, parts, unique parts, triangles, share sorted by the rules", order=2420)
def own_import(ctx):
    from ...blender import build
    from ...core import rules as R
    t0 = time.time()
    scene = ctx.fresh(ctx.model, quality="normal", read_again=True)
    ctx.metric("import", time.time() - t0, "s")
    parts = list(build.iter_parts(scene))
    ctx.add_secrets(parts)
    unsorted = sum(1 for o in parts if o.get(build.PROP_GROUP) == R.FALLBACK_GROUP)
    ctx.metric("parts", len(parts), "")
    ctx.metric("unique parts", len({o.data.name for o in parts}), "")
    tris = 0
    for o in parts:
        o.data.calc_loop_triangles()
        tris += len(o.data.loop_triangles)
    ctx.metric("triangles", round(tris / 1e6, 2), "M")
    ctx.metric("sorted", round(100.0 * (len(parts) - unsorted) / max(1, len(parts)), 1), "%")
    return None


@line("own.gpu", "Your model: still on the graphics card", "0.2.24", (OWN,), requires=("own.import",),
      what="An HD picture of your model on the graphics card (Preview quality)", order=2430)
def own_gpu(ctx):
    import bpy

    from ...blender import render
    ctx.need_gpu()
    scene = ctx.scene_of("own.import")
    bpy.ops.fresing.light_look(look="PRODUCT")
    s = scene.fresing
    s.use_gpu, s.background, s.out_format, s.out_resolution = True, "COLOR", "presentation", "hd"
    path = os.path.join(ctx.work, "own_gpu.png")
    info = render.render_still(scene, s, "preview", filepath=path)
    ctx.metric("render", info["seconds"], "s")
    ctx.picture(path, "own_gpu", "Your model on the graphics card (this PC only)")
    return None


def _own_time_test(ctx, quality: str):
    from ...blender import turntable
    scene = ctx.scene_of("own.import")
    s = scene.fresing
    s.use_gpu = ctx.has_gpu
    s.turntable_quality = quality
    a = turntable.make(scene)["animation"]
    a.quality = quality
    job = _queue_job(ctx, scene, "TEST", animation=a.name, minutes=30, quality=quality)
    ctx.metric("per frame", _per_frame(job.message), "s/frame")
    return None


@line("own.time_preview", "Your model: Time test, Preview", "0.2.24", (OWN,), requires=("own.import",),
      what="Time per frame of a turntable at HD, Preview quality (Cycles)", order=2440)
def own_time_preview(ctx):
    return _own_time_test(ctx, "preview")


@line("own.time_eevee", "Your model: Time test, EEVEE", "0.2.24", (OWN,), requires=("own.import",),
      what="Time per frame of a turntable at HD with Fast preview (EEVEE)", order=2450)
def own_time_eevee(ctx):
    try:
        return _own_time_test(ctx, "eevee")
    except RuntimeError as exc:
        ctx.gpu_optional(exc)
        raise


@line("settings.colours", "Colours: the app colour and the highlight colour", "0.2.367",
      what="Settings > Colours: each of the four colours picked for the app and read back – Blender's accent (the "
           "picked rows, ticks and blue buttons) in its button shade, the joint display and the lesson highlight in "
           "it; a highlight colour of its own; an own colour that looks like a lesson marker is drawn a few counts "
           "off it; Back to … puts the start colour back (your own colours are put back as they were)", order=2460)
def settings_colours(ctx):
    import bpy

    from ...blender import app_colour, highlight, joint_show, prefs, ui_settings
    from ...core import colours as C
    p = prefs.get()
    _check(p is not None, "the add-on's preferences are missing")
    _check("colours" in ui_settings.draw_all(bpy.context), "the tab Colours does not draw")
    was = (tuple(p.app_colour), p.highlight_same, tuple(p.lesson_colour))
    themed = not bpy.app.background
    try:
        for key, title, hexc, _tip in C.PRESETS:
            app_colour.set_preset("app", key, p)
            _check(app_colour.app(p) == hexc, f"{title} picked, the app colour is {app_colour.app(p)}")
            fill = C.shades(hexc).fill
            if themed:
                bad = [f"{a}.{b}" for a, b in app_colour.FIELDS if app_colour.theme_colour(a, b) != fill]
                _check(not bad, f"{title}: Blender's accent is not {fill} in {', '.join(bad[:3])}")
            _check(C.same(joint_show.colours()[0], hexc), f"{title}: the joint display is not drawn in it")
            _check(C.same(highlight.colour(), hexc), f"{title}: the lesson highlight is not drawn in it")
        app_colour.set_preset("highlight", "violet", p)
        _check(not p.highlight_same and C.same(highlight.colour(), C.BY_KEY["violet"][1])
               and app_colour.app(p) == C.BY_KEY["blender"][1], "a highlight colour of its own did not take")
        p.app_colour = (1.0, 0.0, 1.0)                     # exactly the lesson's button marker
        bad = [n for n in ("fill", "line", "rider", "icon") if not C.is_safe(getattr(app_colour.shades(p), n))]
        _check(not bad, f"an own colour like a lesson marker is drawn as one: {bad}")
        app_colour.back(p)
        _check(app_colour.is_back(p), f"{app_colour.back_title()} did not put the start colour back")
    finally:
        with app_colour.quiet():
            p.app_colour, p.highlight_same, p.lesson_colour = was
        app_colour.apply(p, force=True)
    return f"{len(C.PRESETS)} colours read back{' in the theme' if themed else ''}, a highlight colour of its own, Back"


@line("look.modes", "Look: Dark, Fresing Light and back", "0.2.513",
      what="Settings > Look: the app switched from Dark to Fresing Light and back – the side panel's ground and text "
           "read back from Blender's theme (#C4C4C4 with black text in Fresing Light), the text's contrast at least "
           "4.5 : 1 in both, the app colour still on its buttons, the switch's time; it always ends on the look you "
           "use (your choice is never changed)", order=2465)
def look_modes(ctx):
    import bpy

    from ...blender import app_colour, modes, prefs, ui_colours, ui_settings
    from ...core import colours as C
    from ...core import modes as M
    p = prefs.get()
    _check(p is not None, "the add-on's preferences are missing")
    _check(ui_settings.tab("colours")[1] == "Look", "the Settings tab is not called Look")
    _check("colours" in ui_settings.draw_all(bpy.context), "the tab Look does not draw")
    was_choice, was_shown = modes.choice(p), modes.shown()
    themed = not bpy.app.background
    times, seen = [], []
    try:
        for key in (M.DARK_KEY, M.LIGHT_KEY, M.DARK_KEY):
            modes.apply(key)
            times.append(modes._S["ms"])
            g = ui_colours.ground()
            want = M.ground(key)
            _check(g.panel == want.panel and g.text == want.text,
                   f"{M.TITLES[key]}: the side panel is {g.panel} with text {g.text}, not {want.panel} / {want.text}")
            r = C.contrast(g.text, g.panel)
            _check(r >= 4.5, f"{M.TITLES[key]}: the side panel's text reads only {r:.1f} : 1")
            if themed:
                fill = app_colour.shades().fill
                _check(app_colour.theme_colour() == fill, f"{M.TITLES[key]}: the app colour left the buttons")
            seen.append(f"{M.TITLES[key]} {g.panel}/{g.text} {r:.1f}:1")
    finally:
        modes.apply(was_shown if was_choice == M.FOLLOW_KEY else modes.wanted(p))
    _check(modes.choice(p) == was_choice, "your look choice was changed")
    ctx.metric("look_switch_ms", max(times), "ms")
    return f"{' -> '.join(seen)}; slowest switch {max(times):.1f} ms; back on {M.TITLES[was_choice]}"


@line("libraries.start", "Asset libraries: Blender's Online Essentials off at the start, a library by address added, "
      "read from Blender's cache and removed", "0.2.377",
      what="Blender's own \"Online Essentials\" library is switched off (no red \"Could not read asset listing\" line "
           "at the start when the PC is offline or behind a firewall) – or you switched it back on yourself; the guard "
           "that keeps Blender from asking for it anyway is in place; a made-up library by address is checked (no "
           "network: its files are handed over on this PC), added as a Blender library, read from Blender's cache "
           "the way the app reads it offline, drawn in Settings > Assets and removed (your own libraries and settings "
           "are never touched)", order=2470)
def libraries_start(ctx):
    import io

    import bpy

    from ...blender import libraries, ops_libraries, ui_settings
    from ...core import libraries as core
    real = core.read(os.path.join(bpy.utils.user_resource("CONFIG"), core.FILE_NAME))
    ess = libraries.essentials_on()
    if "essentials_off" in real:
        state = "off" if not ess else "switched back on by you in Blender's Preferences (your choice is kept)"
    else:
        _check(not ess or bpy.app.background, "Online Essentials is on and the app never switched it off")
        state = "off" if not ess else "on – the app switches it off at its next normal start"
    try:
        import bl_pkg
        guarded = getattr(bl_pkg.remote_asset_library_sync, "fresing_guard", None) is not None
    except ImportError:
        guarded = None
    _check(guarded is not False, "the guard against Blender's own Essentials request is not in place")
    own = len(real["libraries"])
    was_env = os.environ.get(libraries.ENV)
    folder = os.path.join(ctx.work, "library by address é")
    core.sample_listing(folder, name="PC check library", files={"prop_pallet.blend": b"x" * 1000})
    url = "https://pccheck.invalid/library/"

    def opener(req, timeout=0):                    # the library's files from this PC: no network
        rel = req.full_url[len(url):]
        return io.BytesIO(open(os.path.join(folder, *rel.split("/")), "rb").read())

    found = core.probe(url, "0.0.0", opener=opener)
    _check(found.name == "PC check library" and found.count == 2, f"the check read {found}")
    os.environ[libraries.ENV] = os.path.join(ctx.work, core.FILE_NAME)
    try:
        libraries.add("PC check library", url)
        lb = libraries.entry_of(url)
        _check(lb is not None and lb.import_method == "PACK", "the library is not a Blender library that packs")
        lib = libraries.state()["libraries"][0]
        cache = libraries.folder_of(lib)
        core.sample_listing(cache, name="PC check library", files={"prop_pallet.blend": b"x" * 1000})
        lst = libraries.listing_of(lib)
        _check(lst is not None and len(lst.assets) == 2, "the app's reader did not read the cache")
        _check([a.name for a in libraries.assets_on_pc(lib)] == ["Sample pallet"], "the download is not seen")
        _check(lst.assets[0].licence == "CC0-1.0" and lst.assets[0].size_m == (1.2, 0.8, 0.144),
               "licence or size not read from the listing")
        _check("assets" in ui_settings.draw_all(bpy.context), "the tab Assets does not draw")
        libraries.remove("PC check library")
        _check(libraries.entry_of(url) is None and not libraries.state()["libraries"], "Remove left it behind")
    finally:
        shutil.rmtree(core.cache_dir(url, bpy.app.cachedir), ignore_errors=True)   # nothing left in Blender's cache
        if libraries.entry_of(url) is not None:
            libraries.remove("PC check library")
        if was_env is None:
            os.environ.pop(libraries.ENV, None)
        else:
            os.environ[libraries.ENV] = was_env
        ops_libraries.reset()
    return (f"Online Essentials {state}; guard {'in place' if guarded else 'not needed (no Blender add-on)'}; "
            f"your libraries by address: {own}; a test library added, read offline from the cache, removed")


@line("libraries.keep", "Asset libraries: Keep… a downloaded asset, + Add my own (a photo and a .blend), the stamp "
      "fr_lib, the company switch", "0.2.389",
      what="A made-up library's downloaded prop is kept into a test folder with its asset.json (where it came from, "
           "its licence) – the same name twice becomes \"(2)\", nothing is overwritten; a small 360° photo of your own "
           "and a small .blend are added the way + Add my own adds them, the photo's picture carries the stamp "
           "fr_lib; a set-up with \"online\": false switches libraries you added off and the app asks them nothing; "
           "the kinds Environments and Props are in the Locations list. All in a test folder: your own folders, "
           "libraries and settings are never touched", order=2480)
def libraries_keep(ctx):
    import bpy

    from ...blender import libraries, locations, ops_library_keep, world
    from ...core import libraries as core
    from ...core import locations as L
    work = os.path.join(ctx.work, "kept é")
    cache = os.path.join(work, "cache")
    core.sample_listing(cache, name="PC check library", files={"prop_pallet.blend": b"x" * 1500})
    lst = core.listing(cache)
    a = next(x for x in lst.assets if x.name == "Sample pallet")
    _check(core.kind_of(a) == "prop" and "prop_pallet.blend" in core.on_pc(cache, lst), "the download is not seen")
    dest = os.path.join(work, "Mine", "Props")
    side = core.sidecar_of_asset(a, {"url": "https://pccheck.invalid/library/"}, app="pc check")
    p1 = core.keep_file(os.path.join(cache, "prop_pallet.blend"), dest, a.name, side)
    p2 = core.keep_file(os.path.join(cache, "prop_pallet.blend"), dest, a.name, side)
    got = core.read_sidecar(os.path.dirname(p1))
    _check(got is not None and got["licence"] == "CC0-1.0" and got["pass_on"] is True and got["kind"] == "prop",
           f"the asset.json beside the kept prop says {got}")
    _check(os.path.basename(os.path.dirname(p2)) == "Sample pallet (2)" and os.path.isfile(p1), "a keep overwrote")
    _check(core.newer_online(got, lst) == "same", "the kept prop is not the one online")
    photo = os.path.join(work, "own", "my photo.exr")
    os.makedirs(os.path.dirname(photo), exist_ok=True)
    img = bpy.data.images.new("fr pccheck photo", 8, 4, float_buffer=True)
    img.filepath_raw, img.file_format = photo, "OPEN_EXR"
    img.save()
    bpy.data.images.remove(img)
    _check(ops_library_keep.kinds_of_file(photo)[0] == ["hdri"], "a .exr is not taken as a 360° photo")
    own = core.keep_file(photo, os.path.join(work, "Mine", "HDRI"), "my photo",
                         core.sidecar("my photo", "hdri", core.OWN, licence=core.OWN, pass_on=True))
    img = world._load_hdri(own, bpy.context.scene)
    try:
        st = core.read_stamp(img)
        _check(st is not None and st["source"] == "own" and st["sha256"] == core.file_sha256(own),
               f"the photo's picture carries {st}")
    finally:
        bpy.data.images.remove(img)
    blend = os.path.join(work, "own", "crate.blend")
    ob = bpy.data.objects.new("fr pccheck crate", None)
    bpy.data.libraries.write(blend, {ob}, path_remap="NONE")
    bpy.data.objects.remove(ob)
    kinds, info = ops_library_keep.kinds_of_file(blend)
    _check(kinds == ["prop"] and not info["missing"], f"the .blend was read as {kinds} {info}")
    setup = L.Setup(id="pccheck", name="PC check", assets={"online": False, "addresses": [
        {"name": "Ours", "url": "https://ours.invalid/"}]})
    pol = core.allowed({"assets": L.assets_policy([(L.from_data(setup.to_data()), "", "")])})
    calls = []

    def opener(req, timeout=0):
        calls.append(req.full_url)
        raise OSError("the PC check asks nothing")
    try:
        core.probe("https://yours.invalid/", "0", opener=opener, policy=pol)
        _check(False, "a library you added was asked although the set-up switched online sources off")
    except ValueError:
        pass
    _check(not calls and not core.source_allowed("polyhaven", pol), "the company switch let a request through")
    _check("environments" in L.KIND_KEYS and "props" in L.KIND_KEYS, "the kinds Environments and Props are missing")
    n = len(locations.folders("props", include_off=True)) + len(locations.folders("environments", include_off=True))
    return (f"a prop kept twice (\"(2)\"), its asset.json read back; a photo and a .blend of your own read; the "
            f"stamp fr_lib on the photo; the company switch asked nothing; {n} Environments / Props folders; your "
            f"{len(libraries.state()['libraries'])} libraries by address untouched")


@line("libraries.travel_check", "Travel check: an asset that may not be passed on is asked about before a web page "
      "or a project copy leaves the PC", "0.2.399",
      what="The test crane gets a made-up Blendkit chair (Royalty Free) and a look whose licence says no, both "
           "stamped the way the asset libraries stamp them: the web 3D page lists both, the project copy only the "
           "look (the chair is fine as part of a project); Leave out and Grey box keep them out of a saved copy and "
           "put everything back; the crane alone asks nothing. Nothing is uploaded or reported anywhere", order=2490)
def libraries_travel_check(ctx):
    import bpy

    from ...blender import travel_check as tc
    from ...core import libraries as core
    scene = ctx.fresh(CRANE_A)
    t0 = time.perf_counter()
    res = tc.check(scene, "page")
    ctx.metric("the walk on the crane, nothing from a library", (time.perf_counter() - t0) * 1000.0, "ms")
    _check(not res.asks and not res.info, f"the plain crane asks: {_travel_question(res)}")
    me = bpy.data.meshes.new("fr pccheck chair")
    me.from_pydata([(0, 0, 0), (0.5, 0, 0), (0, 0.5, 0), (0, 0, 0.8)], [],
                   [(0, 1, 2), (0, 1, 3), (1, 2, 3), (0, 2, 3)])
    chair = bpy.data.objects.new("fr pccheck chair", me)
    scene.collection.objects.link(chair)
    look = bpy.data.materials.new("fr pccheck look")
    me.materials.append(look)
    core.stamp(chair, core.sidecar("Chair", "prop", "blendkit", licence="royalty_free"))
    core.stamp(look, core.sidecar("Look", "material", "address", licence="Editorial", pass_on=False))
    _update()
    page = tc.check(scene, "page")
    proj = tc.check(scene, "project")
    _check({r.item.name for r in page.listed} == {chair.name, look.name},
           f"the page lists {_travel_question(page)}")
    _check([r.item.name for r in proj.listed] == [look.name] and [r.item.name for r in proj.info] == [chair.name],
           f"the project copy lists {_travel_question(proj)}")
    a = tc.apply(scene, "page", "grey")
    try:
        _check(not chair.visible_get() and any(o.name.startswith(tc.STAND_IN) for o in scene.objects),
               "Grey box did not put a box where the chair stood")
    finally:
        a.restore()
    _check(chair.visible_get() and me.materials[0] == look, "the project was not put back after the page")
    out = os.path.join(ctx.work, "travel é", "copy.blend")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    core.stamp(chair, core.sidecar("Chair", "prop", "address", licence="Editorial", pass_on=False))
    _check(bpy.ops.fresing.save_copy("EXEC_DEFAULT", filepath=out, travel="leave") == {"FINISHED"},
           "Save Copy did not save")
    with bpy.data.libraries.load(out) as (src, _dst):
        names = set(src.objects) | set(src.materials)
    _check(chair.name not in names and look.name not in names, "the copy still holds what was left out")
    _check(chair.name in scene.objects and me.materials[0] == look, "the open project changed")
    return (f"the page asks about {len(page.listed)} items, the project copy about {len(proj.listed)} (+1 info "
            f"line); Grey box and Leave out put everything back; the copy holds neither item")


@line("libraries.blendkit", "Blendkit: Get… or Open under the Assets window's Source list, and what you downloaded "
      "from Blendkit listed with its licence", "0.2.437",
      what="Reports whether Blendkit's own add-on is installed on this PC (yes / no – either is fine). With two "
           "made-up downloads in a made-up folder standing in for theirs, the source \"Blendkit (on this PC)\" lists "
           "them with the licence from the file's own metadata (Royalty Free = RF, CC0), a file with no licence says "
           "\"see Blendkit\", the company switch hides the line, and Get… opens only their page (not opened here). "
           "Nothing is sent to Blendkit", order=2500)
def libraries_blendkit(ctx):
    import bpy

    from ...blender import libraries
    from ...blender import lib_blendkit as bk
    from ...core import blendkit as core
    from ...core import libraries as lcore
    root = os.path.join(ctx.work, "blendkit é", "blenderkit_data")
    old_env = os.environ.get("XDG_DATA_HOME")
    os.environ["XDG_DATA_HOME"] = os.path.dirname(root)
    real_name = bk.module_name
    really = bk.installed()
    try:
        for sub, folder, name, lic in (("models", "bench_abc", "Bench", "royalty_free"),
                                       ("models", "cone_def", "Cone", "cc_zero")):
            me = bpy.data.meshes.new(name)
            me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)], [], [(0, 1, 2), (0, 1, 3), (1, 2, 3), (0, 2, 3)])
            ob = bpy.data.objects.new(name, me)
            ob.asset_mark()
            ob.asset_data.tags.new(f"license:{lic}")
            path = os.path.join(root, sub, folder, folder + ".blend")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            bpy.data.libraries.write(path, {ob}, path_remap="NONE")
            bpy.data.objects.remove(ob)
            bpy.data.meshes.remove(me)
        junk = os.path.join(root, "models", "junk_1")
        os.makedirs(junk, exist_ok=True)
        with open(os.path.join(junk, "junk_1.blend"), "wb") as f:
            f.write(b"not a blend file")
        bk.module_name = lambda: "bl_ext.user_default.blenderkit"
        bk.forget()
        bk.sync()
        _check(("blendkit", core.SOURCE_LABEL) in libraries.picker_sources(), "the source Blendkit (on this PC) is missing")
        bk.refresh(force=True, wait=True)
        bk.read_all_now()
        got = {i.name: i for i in bk.entries("prop")}
        _check(set(got) == {"Bench", "Cone", "junk"}, f"the downloads listed: {sorted(got)}")
        _check(got["Bench"].badge == "RF" and got["Cone"].badge == "CC0" and got["junk"].badge == "?",
               "the licences read from the files are not RF / CC0 / ?")
        _check(got["Bench"].may_travel == "no" and got["Cone"].may_travel == "yes", "the travel words are wrong")
        pol = libraries.policy
        libraries.policy = lambda: lcore.allowed({"assets": {"online": False}}) | {"rows": []}
        try:
            _check(not bk.allowed() and "blendkit" not in [k for k, _ in libraries.picker_sources()],
                   "the company switch did not hide Blendkit")
        finally:
            libraries.policy = pol
        _check(core.GET_URL == "https://blendkit.com/get-blendkit", "the address of their page changed")
    finally:
        bk.module_name = real_name
        bk.forget()
        bk.sync()
        if old_env is None:
            os.environ.pop("XDG_DATA_HOME", None)
        else:
            os.environ["XDG_DATA_HOME"] = old_env
    return (f"their add-on is {'installed' if really else 'not installed'} on this PC; 3 made-up downloads listed "
            f"(RF, CC0, \"see Blendkit\"), the company switch hides it")


def _travel_question(res) -> str:
    from ...core import travel_check
    return travel_check.question(res) or "nothing"


@line("assets.picker", "Assets window: the tabs, ~200 items of your own, Use a prop at its real size and a 360° photo",
      "0.2.425",
      what="A test folder of your own gets about 200 props, a real crate (1.2 x 0.8 x 0.5 m) and a small 360° photo; "
           "the Assets window draws each tab (Materials, Environments, 360° photos, Props) – the time it takes is "
           "measured; Fresing's own looks come first; the crate is put beside the crane at its real size with the "
           "stamp fr_lib; the photo becomes the background, packed into the project once; Fresing's own hall and pallet "
           "get their small pictures, kept on this PC and never in the project. All in a test folder: your "
           "own folders and libraries are never touched", order=2520)
def assets_picker(ctx):
    import time as _time

    import bpy

    from ...blender import asset_sources, asset_use, libraries, locations, ops_asset_picker, surroundings
    from ...blender import ui_asset_picker, ui_material_picker, ui_settings
    from ...core import libraries as core
    from ...core import locations as L
    scene = ctx.fresh(CRANE_A)
    work = os.path.join(ctx.work, "assets é")
    was_env = {k: os.environ.get(k) for k in (locations.ENV, libraries.ENV)}
    was_docs = locations.documents
    os.environ[locations.ENV] = os.path.join(work, "config", L.STATE_FILE)
    os.environ[libraries.ENV] = os.path.join(work, "config", core.FILE_NAME)
    locations.documents = lambda: os.path.join(work, "Documents")
    st = bpy.context.window_manager.fresing_matpick
    try:
        locations.forget()
        locations.load()
        asset_sources.forget()
        ops_asset_picker.SEEN.clear()
        root = L.ready_root(locations.documents())
        for i in range(200):
            d = os.path.join(root, "Props", f"Item {i:03d}")
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "x.blend"), "wb") as fh:
                fh.write(b"BLENDER")
        me = bpy.data.meshes.new("fr pccheck crate")
        x, y, z = 1.2, 0.8, 0.5
        me.from_pydata([(0, 0, 0), (x, 0, 0), (x, y, 0), (0, y, 0), (0, 0, z), (x, 0, z), (x, y, z), (0, y, z)], [],
                       [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        ob = bpy.data.objects.new("Crate", me)
        crate = os.path.join(root, "Props", "Crate", "crate.blend")
        os.makedirs(os.path.dirname(crate), exist_ok=True)
        bpy.data.libraries.write(crate, {ob}, path_remap="NONE")
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
        core.write_sidecar(os.path.dirname(crate), core.sidecar("Crate", "prop", "own", licence="own", pass_on=True))
        photo = os.path.join(root, "HDRI", "Yard", "yard.exr")
        os.makedirs(os.path.dirname(photo), exist_ok=True)
        img = bpy.data.images.new("fr pccheck yard", 8, 4, float_buffer=True)
        img.filepath_raw, img.file_format = photo, "OPEN_EXR"
        img.save()
        bpy.data.images.remove(img)
        asset_sources.refresh_local(force=True, wait=True)
        props = libraries.items("prop")
        _check(len(props) >= 200, f"the Props tab lists {len(props)} items, not the 200 of the test folder")
        _check(props[0].source == "pack", f"the first prop comes from {props[0].source_label}, not Fresing")
        worst = 0.0
        for tab in ("MATERIALS", "ENVIRONMENTS", "PHOTOS", "PROPS"):
            st.tab = tab
            t0 = _time.perf_counter()
            ui_material_picker.draw_window(ui_settings._Any(), bpy.context)
            worst = max(worst, _time.perf_counter() - t0)
        ctx.metric("assets.window_ms", round(worst * 1000), "ms")
        _check(worst < 3.0, f"a tab of the Assets window took {worst:.1f} s to draw")
        it = next((i for i in props if i.file == crate), None)
        _check(it is not None and it.badge == "own", "the crate of your own is not in the Props tab")
        asset_use.use(bpy.context, it)
        placed = [o for o in surroundings.props(scene) if o.get(asset_use.KEY) == it.key]
        _check(len(placed) == 1 and tuple(round(v, 6) for v in placed[0].scale) == (1.0, 1.0, 1.0),
               "the crate was not put in once at its real size")
        stamp = core.read_stamp(placed[0])
        _check(stamp is not None and stamp["source"] == "own" and stamp["name"] == "Crate",
               f"the crate carries the stamp {stamp}")
        _check(asset_use.LAST["scale"] is None, "a crate of 1.2 m was taken for one of the wrong size")
        ph = next((i for i in libraries.items("hdri") if i.file == photo), None)
        _check(ph is not None, "the 360° photo of your own is not in its tab")
        asset_use.use(bpy.context, ph)
        asset_use.use(bpy.context, ph)
        imgs = [i for i in bpy.data.images if bpy.path.abspath(i.filepath) == photo]
        _check(scene.fresing.background == "HDRI" and len(imgs) == 1 and imgs[0].packed_file is not None,
               "the photo did not become the background, packed into the project once")
        from ...blender import asset_pictures            # Fresing's own pictures: drawn once, kept per PC, not in the file
        asset_pictures.FOLDER_OVERRIDE[:] = [os.path.join(work, "pictures")]
        asset_pictures.forget()
        n_images = len(bpy.data.images)
        t0 = _time.perf_counter()
        for kind, code in (("environment", "FACTORY"), ("prop", "PALLET")):
            img = asset_pictures.image(kind, code, wait=True)
            _check(img is not None and float((img[..., 3] > 0.5).mean()) > 0.05, f"no picture of Fresing's {code}")
        pic_ms = (_time.perf_counter() - t0) * 500
        ctx.metric("assets.picture_ms", round(pic_ms), "ms")
        _check(len(os.listdir(asset_pictures.folder())) >= 2 and len(bpy.data.images) == n_images,
               "the pictures were not kept on this PC, or went into the project")
    finally:
        st.tab = "MATERIALS"
        from ...blender import asset_pictures
        asset_pictures.FOLDER_OVERRIDE[:] = []
        asset_pictures.forget()
        for k, v in was_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        locations.documents = was_docs
        locations.forget()
        asset_sources.forget()
        ops_asset_picker.SEEN.clear()
        ui_asset_picker.forget_used()
        asset_use.LAST["scale"] = None
        try:
            locations.load()
        except Exception:  # noqa: BLE001
            pass
    return (f"{len(props)} props listed, Fresing first; the slowest tab drew in {worst * 1000:.0f} ms; the crate put "
            f"in 1:1 with fr_lib; the photo packed once; a picture of Fresing's own made in {pic_ms:.0f} ms")


@line("assets.poly_haven", "Poly Haven: reachable or not checked; a texture folder of your own becomes a material",
      "0.2.433",
      what="Says whether Poly Haven answers (\"reachable\"), or why it was not asked: Blender's online access off, or "
           "a company set-up with the online sources off – never a failure for that; nothing is downloaded. Then a "
           "made-up texture folder (colour, roughness and height pictures, \"Planks 50 cm\") is added the way "
           "Materials > Add my own: a texture folder… adds it: a material of its own with box mapping at 0.5 m, the "
           "pictures packed inside, an asset.json beside it. All in a test folder: your own folders are never "
           "touched", order=2530)
def assets_poly_haven(ctx):
    import json

    import bpy

    from ...blender import lib_polyhaven, texture_material
    from ...core import libraries as core
    from ...core import texture_maps as TM
    online = lib_polyhaven.reachable()
    src = os.path.join(ctx.work, "texture é", "Planks 50 cm")
    os.makedirs(src, exist_ok=True)
    for n, rgb in (("planks_diff_1k.png", (0.6, 0.4, 0.2)), ("planks_rough_1k.png", (0.5, 0.5, 0.5)),
                   ("planks_disp_1k.png", (0.3, 0.3, 0.3))):
        img = bpy.data.images.new("fr pccheck texture", 16, 16)
        img.pixels = list(rgb + (1.0,)) * 256
        img.filepath_raw, img.file_format = os.path.join(src, n), "PNG"
        img.save()
        bpy.data.images.remove(img)
    size = TM.guess_size("Planks 50 cm")
    _check(abs(size - 0.5) < 1e-6, f"the real size read from \"Planks 50 cm\" is {size} m")
    folder = texture_material.add_folder(src, size, os.path.join(ctx.work, "texture é", "Mine"))
    with open(os.path.join(folder, "material.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    side = core.read_sidecar(folder)
    _check(side is not None and side["source"] == "own", f"the material's asset.json says {side}")
    blend = os.path.join(folder, "material.blend")
    name = data["blend"]["material"]
    with bpy.data.libraries.load(blend, link=False) as (src_data, dst):
        _check(name in src_data.materials, f"material.blend holds {list(src_data.materials)}, not {name!r}")
        dst.materials = [name]
    mat = dst.materials[0]
    try:
        imgs = [n.image for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeTexImage" and n.image]
        _check(len(imgs) == 3 and all(i.packed_file for i in imgs), f"{len(imgs)} pictures, packed: "
               f"{[bool(i.packed_file) for i in imgs]}")
        _check(all(n.projection == "BOX" for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeTexImage"),
               "the pictures are not box-mapped")
        _check(abs(mat["fr_texture"]["size_m"] - 0.5) < 1e-6, "the material does not keep its real size")
    finally:
        for im in imgs:
            bpy.data.images.remove(im)
        bpy.data.materials.remove(mat)
        for lib in [lb for lb in bpy.data.libraries if os.path.normpath(bpy.path.abspath(lb.filepath)) ==
                    os.path.normpath(blend)]:
            bpy.data.libraries.remove(lib)
    return f"Poly Haven: {online}; a texture folder became the material {name!r} ({TM.summary(TM.recognise(TM.folder_files(src)))}, 0.5 m)"


@line("assets.ambientcg", "ambientCG: reachable or not checked; its zip's maps become a material", "0.2.522",
      what="Says whether ambientCG answers (\"reachable\", one small request), or why it was not asked: Blender's online "
           "access off, or a company set-up with the online sources off – never a failure for that, and a server that is "
           "down gives its one plain line, not a failure either; nothing is downloaded. Then a made-up zip in ambientCG's "
           "file names (colour, roughness, height, ambient occlusion, a normal map, a preview) is unpacked the way a "
           "download is – only the used maps come out – and made into a material with box mapping, the pictures packed "
           "inside and ambientCG, CC0 and its short link on it. All in a test folder", order=2535)
def assets_ambientcg(ctx):
    import json
    import zipfile

    import bpy

    from ...blender import lib_ambientcg, texture_material
    from ...core import ambientcg as AC
    from ...core import libraries as core
    from ...core import texture_maps as TM
    online = lib_ambientcg.reachable()
    _check(online == "reachable" or online.startswith(("not checked", "not reachable")), f"reachable() said {online!r}")
    _check(AC.OFFLINE.startswith("ambientCG cannot be reached right now"), "the one line for a down server changed")
    work = os.path.join(ctx.work, "ambientcg é")
    os.makedirs(work, exist_ok=True)
    names = ("Color", "Roughness", "Displacement", "AmbientOcclusion", "NormalGL")
    with zipfile.ZipFile(os.path.join(work, "T_2K-JPG.zip"), "w") as z:
        for n in names:
            img = bpy.data.images.new("fr pccheck ambientcg", 16, 16)
            img.pixels = [0.5, 0.4, 0.3, 1.0] * 256
            tmp = os.path.join(work, f"{n}.png")
            img.filepath_raw, img.file_format = tmp, "PNG"
            img.save()
            bpy.data.images.remove(img)
            z.write(tmp, f"T_2K-JPG_{n}.jpg")
        z.writestr("T_PREVIEW.png", b"x")
        z.writestr("T.usda", b"x")
    folder = os.path.join(work, "T_2k")
    got = AC.extract(os.path.join(work, "T_2K-JPG.zip"), folder, "material")
    _check(len(got["files"]) == 4, f"{len(got['files'])} maps came out of the zip: {got['files']}")
    maps = TM.recognise([os.path.join(folder, f) for f in got["files"]])
    entry = {"id": "T", "name": "T 001"}
    texture_material.write_folder(folder, "T 001", maps, 1.0, AC.sidecar(entry, "material", "0"), ident="acg-T")
    with open(os.path.join(folder, "material.json"), encoding="utf-8") as fh:
        name = json.load(fh)["blend"]["material"]
    blend = os.path.join(folder, "material.blend")
    with bpy.data.libraries.load(blend, link=False) as (src_data, dst):
        _check(name in src_data.materials, f"material.blend holds {list(src_data.materials)}, not {name!r}")
        dst.materials = [name]
    mat = dst.materials[0]
    try:
        imgs = [n.image for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeTexImage" and n.image]
        _check(len(imgs) == 4 and all(i.packed_file for i in imgs), f"{len(imgs)} pictures, packed: "
               f"{[bool(i.packed_file) for i in imgs]}")
        st = core.read_stamp(mat)
        _check(st and st["source"] == "ambientcg" and st["licence"] == "CC0-1.0"
               and st["source_url"] == "https://ambientcg.com/a/T", f"fr_lib on the material says {st}")
    finally:
        for im in imgs:
            bpy.data.images.remove(im)
        bpy.data.materials.remove(mat)
        for lib in [lb for lb in bpy.data.libraries if os.path.normpath(bpy.path.abspath(lb.filepath)) ==
                    os.path.normpath(blend)]:
            bpy.data.libraries.remove(lib)
    return f"ambientCG: {online}; a zip's maps ({TM.summary(maps)}) became the material {name!r} with fr_lib ambientcg"


@line("app.view_nav", "Moving the view: zoom into the part under the mouse, turn about it, a way home", "0.2.424",
      what="Task 0564: the crane with the sea on, a view from the front right; the mouse wheel's work over a part (the "
           "view's centre moved to the part's depth without moving the picture), 80 wheel ticks that must reach the "
           "part (Blender's own zoom stops in front of it), a turn about the point under the mouse (it stays under "
           "the mouse), the double-click of the middle mouse and Home in the app's keys, Show the whole model without "
           "the sea; the time of the app's own work per wheel tick and per turn", order=2540)
def app_view_nav(ctx):
    import bpy

    from ...blender import ui_header, view_nav
    scene = ctx.fresh(CRANE_A)
    scene.fresing.background = "SEA"
    objs = ui_header.whole_model_objects(scene)
    _check(bool(objs) and not any(o.name.startswith("FR ") for o in objs),
           "Show the whole model frames the sea with the crane")
    try:
        got = view_nav.check_on(scene)
    except RuntimeError as exc:
        raise RuntimeError(f"zoom / turn where the mouse is: {exc}") from None
    ctx.metric("view_nav wheel tick", got["tick_ms"], "ms")
    ctx.metric("view_nav first tick", got["first_ms"], "ms")
    ctx.metric("view_nav turn start", got["turn_ms"], "ms")
    ctx.metric("view_nav closest", got["closest"] * 1000, "mm")
    _check(got["tick_ms"] < 20 and got["turn_ms"] < 20,
           f"the app's work per wheel tick is {got['tick_ms']:.1f} ms, per turn {got['turn_ms']:.1f} ms")
    keys = {(t[1], t[2], t[0]) for t in view_nav._ITEMS}
    _check(("MIDDLEMOUSE", "DOUBLE_CLICK", "fresing.view_whole") in keys and
           ("HOME", "PRESS", "fresing.view_home") in keys, "the double-click / Home keys are not in the app's list")
    if not bpy.app.background:
        kc = bpy.context.window_manager.keyconfigs.addon
        km = kc.keymaps.get("3D View") if kc is not None else None
        ops = {k.idname for k in km.keymap_items} if km is not None else set()
        _check({"fresing.view_pivot", "fresing.view_turn", "fresing.view_whole"} <= ops,
               "the app's mouse keys are not in the 3D view's keys")
    return (f"wheel tick {got['tick_ms']:.2f} ms, turn {got['turn_ms']:.2f} ms; the wheel reached "
            f"{got['closest'] * 1000:.0f} mm from a part (step {got['step'] * 1000:.0f} mm); {got['parts']} parts")


def _lost_views(near_of, away=1000.0, n=60):
    """How many of ``n`` views 1 km from a wall (turned every way, fixed numbers) Blender could not invert when the near
    clip is ``near_of(location, turn, distance)`` – worked out as Blender does, in 32-bit numbers (task 0747)."""
    import random

    from mathutils import Matrix, Quaternion, Vector
    rnd = random.Random(747)
    lost = 0
    for _ in range(n):
        q = Quaternion((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
        q.normalize()
        loc = (rnd.uniform(-20, 20), rnd.uniform(-20, 20), rnd.uniform(0, 10))
        near, far = near_of(loc, tuple(q), away), max(1000.0, away * 2.0)
        eye = Vector(loc) + q @ Vector((0.0, 0.0, away))
        view = (Matrix.Translation(eye) @ q.to_matrix().to_4x4()).inverted()
        r = near * 36.0 / 100.0
        t = r * 900.0 / 1600.0
        win = Matrix(((near / r, 0, 0, 0), (0, near / t, 0, 0),
                      (0, 0, -(far + near) / (far - near), -2 * far * near / (far - near)), (0, 0, -1, 0)))
        lost += not _inverts(win @ view)
    return lost


def _inverts(m) -> bool:
    try:
        m.inverted()
        return m.determinant() != 0.0
    except ValueError:
        return False


class _Wheel:
    """A wheel tick's operator and event for ``view_nav``'s operators, called as the keymap calls them."""

    def __init__(self, region):
        self.said = []
        self.mouse_x = region.x + region.width // 2
        self.mouse_y = region.y + region.height // 2
        self.type, self.value = "WHEELUPMOUSE", "PRESS"
        self.ctrl = self.shift = self.alt = self.oskey = False

    def report(self, kind, text):
        self.said.append(text)


@line("app.view_heals", "A lost 3D view heals itself: one wheel tick puts a view that went blank right again",
      "0.2.579",
      what="Task 0747: views 1 km out turned every way with the near clip of 0.01 mm that made the owner's view go blank (its "
           "matrix could not be inverted, every wheel tick raised an error), worked out as Blender does: some are lost, "
           "none with the app's near-clip floor. With a window: the main 3D view broken on purpose that way (3 km "
           "out), one wheel tick through the app's own operator – the clips put right, no error, the quiet line; the "
           "page windows' empty place in the main window – one wheel tick shows the whole crane; the time of the "
           "check on a normal tick", order=2545)
def app_view_heals(ctx):
    import bpy

    from ...blender import ops_setup, ui_header, view_nav
    from ...core import view_nav as core
    loc, rot, dist = (3.0, -0.15, 2.5), (0.70710678, 0.70710678, 0.0, 0.0), 241.2
    tiny = _lost_views(lambda *_: 1e-5)
    floored = _lost_views(lambda l, q, d: core.clip_near_safe(1e-5, l, q, d))
    ctx.metric("view_heals lost views without the floor", tiny, "")
    _check(tiny > 0, "no view 1 km out with a 0.01 mm near clip was lost (the fault is not made)")
    _check(floored == 0, f"{floored} of 60 views 1 km out are still lost with the near-clip floor")
    floor = core.clip_near_safe(1e-5, loc, rot, dist)
    scene = ctx.fresh(CRANE_A)
    if bpy.app.background:
        return (f"1 km out {tiny} of 60 views lost with a 0.01 mm near clip, none with the floor "
                f"({floor * 1000:.2f} mm 241 m out); no window: no view broken")
    win = bpy.context.window_manager.windows[0]
    areas = [a for a in win.screen.areas if a.type == "VIEW_3D"]
    _check(bool(areas), "there is no 3D view in the main window")
    area = max(areas, key=lambda a: a.width * a.height)
    region = next(r for r in area.regions if r.type == "WINDOW")
    rv3d, space = region.data, area.spaces.active
    kept = (rv3d.view_perspective, tuple(rv3d.view_location), tuple(rv3d.view_rotation), rv3d.view_distance,
            space.clip_start, space.clip_end)
    try:
        # a normal tick: what the check costs (best of 5 x 2,000)
        rv3d.view_perspective = "PERSP"
        rv3d.update()
        best = []
        for _ in range(5):
            t0 = time.perf_counter()
            for _ in range(2000):
                view_nav.lost(win, area, rv3d)
            best.append((time.perf_counter() - t0) / 2000 * 1000.0)
        check_ms = min(best)
        ctx.metric("view_heals check per tick", check_ms * 1000.0, "us")
        _check(view_nav.lost(win, area, rv3d) == "", "the crane's own view counts as lost")
        _check(check_ms < 0.05, f"the check costs {check_ms:.4f} ms per wheel tick")

        def tick():
            wheel = _Wheel(region)
            with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=scene):
                got = view_nav.FRESING_OT_view_pivot.invoke(wheel, bpy.context, wheel)
            return got, wheel.said

        # broken on purpose the owner's way: a near clip of 0.01 mm, 3 km out
        rv3d.view_location = (0.0, 0.0, 1.0)
        rv3d.view_rotation = (0.7544, 0.6330, 0.1116, 0.1330)
        rv3d.view_distance = 3000.0
        space.clip_start, space.clip_end = 1e-5, 10000.0
        rv3d.update()
        _check(view_nav.lost(win, area, rv3d) == "clip", "the view broken on purpose is not seen as lost")
        got, said = tick()
        rv3d.update()
        _check(got == {"FINISHED"} and said == [view_nav.LOST_CLIP] and _inverts(rv3d.perspective_matrix),
               f"one wheel tick did not put the clips right ({got}, {said})")
        near = space.clip_start
        # the page windows' empty place in the main window
        rv3d.view_location, rv3d.view_distance = ops_setup.FAR, 1.0
        rv3d.update()
        got, said = tick()
        lo, hi = ui_header.whole_model_box(scene)
        mid = [(a + b) / 2.0 for a, b in zip(lo, hi)]
        off = sum((a - b) ** 2 for a, b in zip(rv3d.view_location, mid)) ** 0.5
        _check(got == {"FINISHED"} and said == [view_nav.LOST_PLACE] and off < 0.01,
               f"one wheel tick did not show the whole crane ({got}, {said}, {off:.3f} m off its middle)")
    finally:
        (rv3d.view_perspective, rv3d.view_location, rv3d.view_rotation, rv3d.view_distance,
         space.clip_start, space.clip_end) = kept
    return (f"1 km out {tiny} of 60 views lost with a 0.01 mm near clip, none with the floor; one wheel tick: the "
            f"near clip 0.01 mm -> {near * 1000:.1f} mm 3 km out, the empty place -> the whole "
            f"crane; the check {check_ms * 1000:.1f} us per tick")


@line("app.switch", "The Blender switch: with Settings > Colours > Show the Blender switch on, a pill Fresing Render | "
      "Blender at the top bar's right end; a click on Blender shows all of Blender, the fill slides back and forth", "0.2.472",
      what="Turns the setting on for the check (your own choice is put back after it), checks that the pill is in the "
           "top bar only while it is on, switches the test crane to all of Blender and back with the pill's button "
           "(ms each), and – with a window – counts the top bar's frames during one slide, the time from the click "
           "until the fill rests, and a playing animation's frames per second with and without the pill sliding", order=2590)
def app_switch(ctx):
    import bpy

    from ...blender import blender_switch as B
    from ...blender import workspaces
    scene = ctx.fresh(CRANE_A)
    ws_before = workspaces.name_of(scene)
    out = ""
    try:
        B.show_for_a_while()
        B.set_setting(False, save=False)
        _check(not B.drawn_in_bar(), "the pill is in the top bar with its setting off")
        B.set_setting(True, save=False)
        _check(B.drawn_in_bar(), "the pill is not in the top bar with its setting on")
        _check(B.SLIDE_MS == 150 or B.SLIDE_MS == 0, f"the slide takes {B.SLIDE_MS} ms")
        workspaces.switch(scene, "Essentials")
        ms = {}
        for to in ("blender", "fresing"):
            t0 = time.perf_counter()
            res = bpy.ops.fresing.blender_switch(to=to)
            ms[to] = (time.perf_counter() - t0) * 1000.0
            _check(res == {"FINISHED"} and B.where(scene) == to, f"the switch to {to} did not happen ({res})")
        _check(workspaces.name_of(scene) == "Essentials", f"back in {workspaces.name_of(scene)}, not Essentials")
        _check(bpy.ops.fresing.blender_switch(to="fresing") == {"CANCELLED"}, "the filled half switched")
        ctx.metric("switch to Blender", ms["blender"], "ms")
        ctx.metric("switch back", ms["fresing"], "ms")
        out = f"switch {ms['blender']:.0f} ms, back {ms['fresing']:.0f} ms"
        wins = bpy.context.window_manager.windows
        if bpy.app.background or not wins:
            return out + "; no window in this run (the slide is checked by the real-app test)"
        win = wins[0]
        area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
        region = next(r for r in area.regions if r.type == "WINDOW")

        def draw_once():
            area.tag_redraw()
            B.redraw_bar()
            B._tag_right()
            bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)

        with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
            draw_once()
            _check(bool(B.REGIONS), "the pill was not drawn in the top bar")
            n0 = B.DRAWN["slide"]
            B.S["clicked"] = time.perf_counter()
            bpy.ops.fresing.blender_switch(to="blender")
            t0 = time.perf_counter()
            while time.perf_counter() - t0 < 1.0:
                draw_once()                     # the window as a screen draws it: one frame each, at the screen's rate
                if not B.S["busy"] and B.DRAWN["slide"] > n0:
                    draw_once()
                    break
            frames = B.DRAWN["slide"] - n0
            rest = B.S["rest_ms"]
            bpy.ops.fresing.blender_switch(to="fresing")
            fps = {}
            for key, sliding in (("still", False), ("sliding", True)):
                t0, n = time.perf_counter(), 0
                while time.perf_counter() - t0 < 1.5:
                    if sliding and not B.S["busy"]:
                        B._start("fresing", "blender")        # the fill slides again and again (no switch)
                    scene.frame_set(scene.frame_start + n % 50)
                    draw_once()
                    n += 1
                fps[key] = n / (time.perf_counter() - t0)
            B.stop()
        ctx.metric("top-bar frames in one slide", frames, "")
        ctx.metric("click to rest", rest, "ms")
        ctx.metric("animation, pill still", fps["still"], "frames/s")
        ctx.metric("animation, pill sliding", fps["sliding"], "frames/s")
        _check(frames >= 1, "the fill did not slide")
        return out + (f"; {frames} top-bar frames in one slide, at rest after {rest:.0f} ms; an animation "
                      f"{fps['still']:.0f} frames/s, {fps['sliding']:.0f} while the pill slides")
    finally:
        B.stop()
        if B.where(scene) != "fresing":
            bpy.ops.fresing.blender_switch(to="fresing")
        B.put_back()
        try:
            workspaces.switch(scene, ws_before)
        except KeyError:
            pass


@line("app.client_pin", "Client view with a PIN: set, a wrong PIN stays locked, the right PIN leaves, none after leaving", "0.2.585",
      what="Locks the test crane in the Client view with a PIN (the dialog's own steps), tries Unlock… with a wrong PIN "
           "(it stays locked and says so; five wrong tries in a row make it wait), then with the right one (it leaves "
           "and the PIN is gone). The PIN keeps a visitor in the Client view; it protects no data", order=2600)
def app_client_pin(ctx):
    import bpy

    from ...blender import client_pin, lock, workspaces
    scene = ctx.fresh(MACHINE)
    was = workspaces.name_of(scene)
    clock = [1000.0]
    real, client_pin.CLOCK[0] = client_pin.CLOCK[0], (lambda: clock[0])
    try:
        _check(bpy.ops.fresing.client_pin_set.poll(), "Client view with a PIN… cannot be pressed")
        _check(bpy.ops.fresing.client_pin_set("EXEC_DEFAULT", pin1="1234", pin2="1235") == {"CANCELLED"},
               "two different PINs were taken")
        _check(not lock.ON[0] and not client_pin.active(), "a PIN set with two different entries changed something")
        _check(bpy.ops.fresing.client_pin_set("EXEC_DEFAULT", pin1="1234", pin2="1234") == {"FINISHED"},
               "Client view with a PIN did not lock")
        _check(lock.ON[0] and client_pin.active(), "the PIN is not on in the Client view")
        _check(not bpy.ops.fresing.client_pin_set.poll(), "Client view with a PIN… can be pressed inside the Client view")
        _check(bpy.ops.fresing.client_unlock("EXEC_DEFAULT", pin="0000") == {"CANCELLED"} and lock.ON[0],
               "a wrong PIN left the Client view")
        for _ in range(3):
            bpy.ops.fresing.client_unlock("EXEC_DEFAULT", pin="1111")
        bpy.ops.fresing.client_unlock("EXEC_DEFAULT", pin="2222")        # the 5th wrong try: the wait starts
        _check(client_pin.waiting() > 0, "five wrong tries did not start the wait")
        bpy.ops.fresing.client_unlock("EXEC_DEFAULT", pin="1234")
        _check(lock.ON[0], "the right PIN worked during the wait")
        clock[0] += 31
        _check(bpy.ops.fresing.client_unlock("EXEC_DEFAULT", pin="1234") == {"FINISHED"} and not lock.ON[0],
               "the right PIN did not leave the Client view")
        _check(not client_pin.active() and workspaces.name_of(scene) == was, "the PIN stayed or the workspace is not back")
        return "set; wrong PIN stays; 5 wrong tries wait 30 s; the right PIN leaves; no PIN afterwards"
    finally:
        client_pin.CLOCK[0] = real
        client_pin.clear()
        if workspaces.locked(scene):
            workspaces.switch(scene, was)
