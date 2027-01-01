"""PC-check lines: workspaces, side panels and the test tour.

Task 0585d1: moved here from checks.py unchanged (a pure move); the lines run in the order of their ``order=``.
New lines of this area go at the end of this file with the next free ``order=`` (CLAUDE.md section 6).
"""

from __future__ import annotations

import json
import math
import os
import time

from ..checks import (CRANE_A, F, line, MACHINE, _boom_joint, _check, _tip, _update)  # noqa: F401


@line("panel.workspaces", "Workspaces: families hidden and shown, an own workspace, the Client view's lock", "0.2.152",
      what="A workspace hides panels and keeps the work; an own workspace is one file in a folder with a space and "
           "an accent; the Client view locks every part and Full access unlocks them exactly", order=480)
def panel_workspaces(ctx):
    import shutil
    import tempfile

    import bpy

    from ...blender import lock, panels, workspaces
    from ...core import workspaces as W
    scene = ctx.fresh(MACHINE)
    s = scene.fresing
    folder = os.path.join(tempfile.mkdtemp(prefix="fr_pc_"), "Werkplek één", W.FOLDER)
    old_env = os.environ.get(workspaces.ENV_FOLDER)
    os.environ[workspaces.ENV_FOLDER] = folder
    workspaces.forget_scan()
    try:
        # a workspace hides panels and keeps the work
        before = (len(scene.objects), len(s.groups), s.cnc.x_joint)
        s.cnc.x_joint = "X"
        workspaces.switch(scene, "Offshore & cable laying")
        _check(workspaces.panel_hidden(scene, "FRESING_PT_cnc") and not workspaces.panel_hidden(scene, "FRESING_PT_cables"),
               "the workspace Offshore & cable laying does not hide the CNC machine and show Cables and paths")
        _check(not bpy.types.FRESING_PT_cnc.poll(bpy.context), "a hidden panel is still drawn")
        _check(workspaces.hidden_in_use(scene) == ["cnc"], "the project's CNC machine is not seen as in use")
        _check("a CNC machine" in W.hide_warning("cnc", workspaces.in_use(scene)["cnc"]),
               "the question before hiding does not name what is set up")
        _check(workspaces.show_used(scene) == ["cnc"] and workspaces.family_on(scene, "cnc"),
               "Show what the project uses did not bring the CNC machine back")
        workspaces.set_tick(scene, "web", False)
        hidden = len(workspaces._state(scene)[0])
        # an own workspace is one file
        path = workspaces.save_own(scene, "PC check – eigen")
        _check(os.path.isfile(path) and os.listdir(folder) == [os.path.basename(path)],
               f"the own workspace was not saved as one file in {folder}")
        workspaces.switch(scene, W.DEFAULT)
        _check(not workspaces.panel_hidden(scene, "FRESING_PT_web3d"), "All functions does not show everything")
        workspaces.switch(scene, "PC check – eigen")
        _check(workspaces.panel_hidden(scene, "FRESING_PT_web3d") and workspaces.family_on(scene, "cnc")
               and len(workspaces._state(scene)[0]) == hidden, "the own workspace does not show what was saved")
        workspaces.delete_own(scene, "PC check – eigen")
        _check(os.listdir(folder) == [] and workspaces.panel_hidden(scene, "FRESING_PT_web3d"),
               "deleting the own workspace's file did not leave the project its copy")
        s.cnc.x_joint = before[2]
        # the Client view's lock, and back
        was = {ob.name: (ob.hide_select, tuple(ob.lock_location), tuple(ob.lock_rotation), tuple(ob.lock_scale))
               for ob in scene.objects}
        workspaces.switch(scene, "Client view")
        _check(lock.ON[0] and all(ob.hide_select and all(ob.lock_location) for ob in scene.objects),
               "the Client view did not lock every part")
        _check(bpy.ops.fresing.group_add.poll() is False and bpy.ops.fresing.light_look.poll(),
               "the Client view does not refuse editing buttons (or refuses the light looks too)")
        # task 0518: a look tried in the Client view is not saved, and Unlock puts the project's own one back
        own_light = s.lighting
        _check(lock.own_look(scene) is not None, "the Client view did not keep the project's own look")
        bpy.ops.fresing.light_look(look="DARK" if own_light != "DARK" else "WHITE")
        lock._before_save()
        _check(s.lighting == own_light, "a save in the Client view would write the look tried there")
        lock._after_save()
        _check(s.lighting != own_light, "the look tried in the Client view was not put back after the save")
        # task 0227: Ctrl+Z never leaves the Client view, a part freed or selected while locked is taken back
        part = next((ob for ob in scene.objects if ob.type == "MESH"), None)
        workspaces._before_undo()                     # what an undo to before the pick leaves, as the handlers see it
        lock._unlock_all()
        s.ws_name = W.DEFAULT
        if part is not None:
            part.select_set(True)
        workspaces._after_undo()
        _check(workspaces.name_of(scene) == "Client view" and lock.ON[0] and not bpy.context.selected_objects
               and all(ob.hide_select for ob in scene.objects),
               "Ctrl+Z took the project out of the Client view (or left a part selected)")
        if part is not None:
            part.hide_select = False
            part.select_set(True)
            lock._after_change()
            _check(part.hide_select and not bpy.context.selected_objects,
                   "a part made clickable and selected in the Client view was not taken back")
        workspaces.switch(scene, "Full access")
        _check(s.lighting == own_light, "Unlock did not put the project's own look back")
        now = {ob.name: (ob.hide_select, tuple(ob.lock_location), tuple(ob.lock_rotation), tuple(ob.lock_scale))
               for ob in scene.objects}
        _check(not lock.ON[0] and lock.marked() == 0 and now == was,
               "Full access did not put every part back as it was before the lock")
        _check((len(scene.objects), len(s.groups)) == before[:2], "hiding or locking changed the project")
        _check(not any(panels.is_open(sec) for sec in panels.SECTIONS) or bool(panels.OPEN),
               "the side panel's sections have no open / folded state")
        return f"{hidden} panels hidden and back, {len(was)} objects locked and unlocked"
    finally:
        try:
            workspaces.switch(scene, W.DEFAULT)
        except Exception:  # noqa: BLE001 - the other lines must find the app as it was
            lock.apply(scene, False)
        if old_env is None:
            os.environ.pop(workspaces.ENV_FOLDER, None)
        else:
            os.environ[workspaces.ENV_FOLDER] = old_env
        workspaces.forget_scan()
        shutil.rmtree(os.path.dirname(os.path.dirname(folder)), ignore_errors=True)


@line("panel.client_unlock", "Client view: the customer stays in the project – no Learning hub, File menu with only "
      "Save, Unlock… the one way out", "0.2.323",
      what="In the Client view the Learning hub, lessons, test tour and demo are off; the Workspace list offers no "
           "workspace without the lock; File has only Save (and Unlock…); Unlock… leaves to Full access", order=490)
def panel_client_unlock(ctx):
    import bpy

    from ...blender import lock, ops_workspace, quiet, workspaces
    scene = ctx.fresh(MACHINE)
    try:
        _check(not bpy.types.Scene.bl_rna.properties["fresing"].fixed_type.properties["tree_index"].is_animatable,
               "the parts tree's row setting can still be keyed (Insert Keyframe in its right-click menu)")
        was = workspaces.name_of(scene)
        workspaces.switch(scene, "Client view")
        _check(lock.ON[0], "the Client view did not lock the project")
        _check(workspaces.panel_hidden(scene, "FRESING_PT_hub"), "the Learning hub still shows in the Client view")
        open_ops = ("learn_lessons", "hub_mode", "tour_take", "tour_make", "demo_make")
        still = [o for o in open_ops if getattr(bpy.ops.fresing, o).poll()]
        _check(not still, f"these still open another project in the Client view: {', '.join(still)}")
        top, rest = ops_workspace.menu_rows(scene)
        names = [r[0] for r in top + rest]
        _check(names and "Full access" not in names and all(not ops_workspace.leaves_lock(scene, n) for n in names),
               f"the Workspace list in the Client view offers a way out: {', '.join(names)}")
        seen = quiet.lines(lock._file_menu_locked)
        _check("fresing.save" in seen and not set(seen) & set(lock.FILE_LEFT_OUT),
               f"the Client view's File menu is not Save only: {', '.join(seen)}")
        _check(bpy.ops.fresing.client_unlock.poll(), "Fresing > Unlock… cannot be pressed in the Client view")
        _check(bpy.ops.fresing.client_unlock("EXEC_DEFAULT") == {"FINISHED"}, "Unlock… did not leave the Client view")
        _check(not lock.ON[0] and workspaces.name_of(scene) == was,
               f"after Unlock… the project is not back in Workspace {was}")
        _check(not bpy.ops.fresing.client_unlock.poll(), "Unlock… can still be pressed outside the Client view")
        return f"{len(open_ops)} ways to another project off, {len(names)} workspace(s) in the list, Unlock… left"
    finally:
        try:
            workspaces.switch(scene, "All functions")
        except Exception:  # noqa: BLE001 - the other lines must find the app as it was
            lock.apply(scene, False)


@line("workspace.essentials", "Workspaces round 2: Essentials as the start, Sales, Quick render, Animator, Reviewer, "
      "favourites on top", "0.2.226",
      what="A user who has not chosen starts new projects in Essentials; each task workspace shows exactly its "
           "functions; starred workspaces and the one for new projects sit on top of the list. Your own choice and "
           "stars are put back as they were", order=500)
def workspace_essentials(ctx):
    import bpy

    from ...blender import prefs, workspaces
    from ...core import functions as FN
    from ...core import workspaces as W
    scene = ctx.fresh(MACHINE)
    p = prefs.get()
    kept = (p.default_workspace, p.workspace_stars) if p is not None else None
    env = os.environ.pop(workspaces.ENV_START, None)
    try:
        if p is not None:                       # a user who has not chosen: Essentials (never written to the file)
            p.default_workspace = ""
            _check(workspaces.default_name() == "Essentials", "a user who has not chosen does not start in Essentials")
        _check(W.start_choice("", "0.2.150", since=W.START_SINCE) == W.DEFAULT and W.start_choice("", "") == "",
               "an existing user would not keep All functions (or a new one would not start in Essentials)")
        counts = []
        for key in ("essentials", "sales", "quick", "animator", "reviewer"):
            workspaces.switch(scene, W.NAMES[key])
            shown = workspaces._state(scene)[1]
            _check(set(shown) == set(FN.TASK_WORKSPACES[key]) - set(workspaces.PERSONAL["hide"]),
                   f"{W.NAMES[key]} does not show exactly its functions")
            _check(not workspaces.locked(scene), f"{W.NAMES[key]} locks the project")
            counts.append(f"{W.NAMES[key]} {len(shown)}")
        workspaces.switch(scene, "Essentials")
        _check(not workspaces.panel_hidden(scene, "FRESING_PT_import") and workspaces.panel_hidden(scene, "FRESING_PT_cnc"),
               "Essentials hides 1 Import or shows the CNC machine")
        _check(bpy.types.FRESING_PT_import.poll(bpy.context) and not bpy.types.FRESING_PT_cnc.poll(bpy.context),
               "the side panel does not follow Essentials")
        workspaces.switch(scene, "Sales")
        _check(all(workspaces.panel_hidden(scene, "FRESING_PT_" + n) for n in ("import", "structure"))   # 0321: joints
               and not workspaces.panel_hidden(scene, "FRESING_PT_web3d"), "Sales shows the structure, or no 3D page")
        if p is not None:                       # favourites on top (set and put back here: nothing written)
            p.workspace_stars = W.stars_json(["Reviewer", "Animator"])
            p.default_workspace = "Sales"
            top, rest = workspaces.menu()
            _check([r[0] for r in top] == ["Sales", "Reviewer", "Animator"] and "Animator" not in [r[0] for r in rest],
                   "the starred workspaces are not on top of the list")
        return ", ".join(counts) + " functions"
    finally:
        if p is not None and kept is not None:
            p.default_workspace, p.workspace_stars = kept
        if env is not None:
            os.environ[workspaces.ENV_START] = env
        try:
            workspaces.switch(scene, W.DEFAULT)
        except Exception:  # noqa: BLE001
            pass


@line("workspace.round3", "Workspaces round 3: Welding, Machine builder, Video producer, Houses; Sales moves joints",
      "0.2.242",
      what="Each new workspace shows exactly its functions (Welding: welds and the render options, no motion); in "
           "Sales the crane's boom joint moves by its slider while adding joints stays hidden; the project is never "
           "locked", order=510)
def workspace_round3(ctx):
    import bpy

    from ...blender import joints, ui_motion, workspaces
    from ...core import functions as FN
    from ...core import workspaces as W
    scene = ctx.fresh(CRANE_A)
    jb = _boom_joint(scene)                 # Sales moves the joints a project has: the crane's boom
    counts = []
    try:
        for key in ("welding", "builder", "video", "houses"):
            workspaces.switch(scene, W.NAMES[key])
            shown = workspaces._state(scene)[1]
            _check(set(shown) == set(FN.TASK_WORKSPACES[key]) - set(workspaces.PERSONAL["hide"]),
                   f"{W.NAMES[key]} does not show exactly its functions")
            _check(not workspaces.locked(scene), f"{W.NAMES[key]} locks the project")
            _check(workspaces.icon_of(W.NAMES[key]) == W.ICONS[key], f"{W.NAMES[key]} has no icon of its own")
            counts.append(f"{W.NAMES[key]} {len(shown)}")
        workspaces.switch(scene, "Welding")
        _check(not workspaces.panel_hidden(scene, "FRESING_PT_welds")
               and workspaces.panel_hidden(scene, "FRESING_PT_motion"), "Welding hides Welds or shows 4 Motion")
        workspaces.switch(scene, "Machine builder")
        _check(not workspaces.panel_hidden(scene, "FRESING_PT_cylinders")
               and workspaces.panel_hidden(scene, "FRESING_PT_web3d"), "Machine builder hides Cylinders or shows the 3D page")
        # Sales (owner 24 Nov): the joints move, adding them stays hidden
        workspaces.switch(scene, "Sales")
        _check(not workspaces.panel_hidden(scene, "FRESING_PT_joints") and not ui_motion.can_edit_joints(bpy.context)
               and workspaces.panel_hidden(scene, "FRESING_PT_structure"),
               "Sales does not show moving joints only (or shows the structure)")
        before = _tip(scene).copy()
        joints.set_value(jb, math.radians(20))
        _update()
        moved = (_tip(scene) - before).length
        joints.set_value(jb, 0.0)
        _update()
        _check(moved > 1.0, f"the boom did not move in Sales (tip moved {moved * 1000:.0f} mm)")
        # task 0333: the right-click menu, Make and a colleague's project follow the workspace
        from ...blender import ui_top
        _check("anim" in [o[0] for o in ui_top._outputs(scene)], "Make has no Animation output in Sales")
        scene.fresing.saved_by = "A colleague"
        workspaces.switch(scene, "Video producer")
        _check(workspaces.take_in(scene) and workspaces.name_of(scene) == workspaces.default_name(),
               "a colleague's project did not open in your own workspace")
        _check(bpy.ops.fresing.workspace_theirs() == {"FINISHED"} and workspaces.name_of(scene) == "Video producer",
               "Switch to theirs did not bring back their workspace")
        scene.fresing.saved_by = ""
        return ", ".join(counts) + f" functions; in Sales the boom's tip moved {moved * 1000:.0f} mm at 20°"
    finally:
        try:
            workspaces.switch(scene, W.DEFAULT)
        except Exception:  # noqa: BLE001
            pass


@line("panel.two", "Two panels: the work on the right, the rest on the left; Make's windows; the Learning hub switch",
      "0.2.197",
      what="The right panel starts with Make (one row of six outputs) and the section tabs, the left panel holds Live "
           "preview + Build & play, the update notice, Workspace, the Learning hub, Favourites and What's next; each "
           "output has its own window with a tooltip; on the crane sample the switch goes View -> Show me -> Build it "
           "yourself. (Run without a window: the left panel's width, the windows on screen and scrolling are checked "
           "by the real-app test and on your PC.)", order=2250)
def panel_two(ctx):
    import bpy

    from ... import _all_classes
    from ...blender import lesson, ops_make, panels, ui_left, ui_top
    classes = _all_classes()
    left = [c.__name__ for c in classes if panels.is_left(c)]
    _check(left[:1] == ["FRESING_PT_left_quick"] and left[-1:] == ["FRESING_PT_next"]
           and {"FRESING_PT_workspace", "FRESING_PT_hub", "FRESING_PT_favourites", "FRESING_PT_update"} <= set(left),
           f"the left panel holds {left}")
    right = [c.__name__ for c in classes if getattr(c, "bl_region_type", "") == "UI"
             and getattr(c, "bl_category", "") == "Fresing"]
    _check(right[:3] == ["FRESING_PT_make", "FRESING_PT_tabs", "FRESING_PT_import"],
           f"the right panel starts with {right[:3]}, not Make, the tabs, 1 Import")
    _check(not set(left) & set(right), "a panel is on both sides")
    keys = list(ops_make.outputs())
    _check(len(keys) == 6, f"Make has {len(keys)} outputs, not 6")
    for key in keys:
        props = type("P", (), {"key": key})()
        text = bpy.types.FRESING_OT_make_window.description(bpy.context, props)
        _check(ops_make.title(key) in text and len(text) > 60, f"the output '{key}' has no proper tooltip: {text!r}")
    _check(bpy.ops.fresing.make_window.poll() and bpy.ops.fresing.left_fold.poll(), "Make's windows or the fold refused")
    scene = ctx.fresh(CRANE_A)
    from ...blender import tour
    scene[tour.TAG] = "crane"
    st = ui_left.hub_state(scene)
    _check(st["in_hub"] and st["mode"] == "VIEW" and st["lesson"], f"the crane sample does not show as View: {st}")
    del scene[tour.TAG]
    lesson.start(scene, "crane", "SHOW")
    try:
        _check(ui_left.hub_state(scene)["mode"] == "SHOW", "the crane lesson does not show as Show me")
        _check(bpy.ops.fresing.hub_mode("EXEC_DEFAULT", mode="BUILD") == {"FINISHED"}
               and ui_left.hub_state(scene)["mode"] == "BUILD" and lesson.state()["mode"] == "BUILD",
               "the switch did not go from Show me to Build it yourself")
    finally:
        lesson.stop(forget=True)
    _check(not ui_left.hub_state(scene)["in_hub"], "an own project still counts as a Learning hub project")
    _check(callable(ui_top.draw_make), "Make's drawing is missing")


@line("panel.folds", "Left panel: Live preview and Build & play once, top left; every section keeps its fold", "0.2.204",
      what="Live preview and Build & play are only on the left panel (not in 5 Scene & Render or 6 Animation); "
           "Favourites folds with its arrow like Learning hub, Lesson and Workspace, and every fold (with the left "
           "panel's own and What's next) is written to a small file in the settings folder and read back as after a "
           "restart. (Checked with a file of its own: your own folds are not changed.)", order=2260)
def panel_folds(ctx):
    import inspect

    import bpy

    from ...blender import panels, ui, ui_left, ui_motion
    from ...core import functions as F
    out = inspect.getsource(panels.body_of(ui.FRESING_PT_output))
    anim = inspect.getsource(panels.body_of(ui_motion.FRESING_PT_animation))
    _check("fresing.preview" not in out, "5 Scene & Render still draws Live preview")
    _check("fresing.anim_build" not in anim, "6 Animation still draws Build & play")
    _check(F.FUNCTIONS["animation.build"].panel == "FRESING_PT_left_quick", "Build & play is not listed on the left")
    _check("FRESING_PT_favourites" in panels.LEFT and "FRESING_PT_favourites" not in panels._PLAIN,
           "Favourites has no title row with a fold arrow")
    env = ui_left.STORE_ENV
    old_env = os.environ.get(env)
    os.environ[env] = os.path.join(ctx.work, "left folds", ui_left.STORE)
    names = ("FRESING_PT_favourites", "FRESING_PT_hub", "FRESING_PT_lesson", "FRESING_PT_workspace")
    kept_open = set(panels.OPEN)
    try:
        before = {n: panels.is_open(n) for n in names}
        for n in names:
            _check(bpy.ops.fresing.panel_toggle("EXEC_DEFAULT", name=n) == {"FINISHED"}, f"{n} did not fold")
        want = {n: not before[n] for n in names}
        _check(ui_left.store().get("open") == want, f"the folds were not written: {ui_left.store()}")
        panels.OPEN.clear()                              # as a new start: nothing in memory, only the file
        panels.OPEN.update(panels.DEFAULT_OPEN)
        panels._LEFT_DONE.clear()
        got = {n: panels.is_open(n) for n in names}
        _check(got == want, f"after a restart the folds are {got}, not {want}")
        ui_left.store_set(folded=True, width=260, next_folded=True)
        ui_left._SYNCED.clear()
        _check(ui_left.folded() and ui_left.next_folded(), "the left panel's own fold / What's next not read back")
    finally:
        p = ui_left._prefs()
        if p is not None:
            p.left_folded, p.next_folded = False, False
        ui_left._SYNCED.clear()
        if old_env is None:
            os.environ.pop(env, None)
        else:
            os.environ[env] = old_env
        panels.OPEN.clear()
        panels.OPEN.update(kept_open)
        panels._LEFT_DONE.clear()


@line("panel.app_layout", "Started without the app's layout: the left panel says so, Open Fresing Render, New project",
      "0.2.442",
      what="Blender's own crash box (Restart) starts the app's Blender without its layout. Checks the rule with a made-up "
           "install folder: the app's own Blender without the layout gets the line \"Started without the Fresing Render "
           "layout\", the app's start or another Blender does not; Open Fresing Render's command carries --app-template "
           "fresing_render and the project; New project uses the app's start there; after a crash the app opens again by itself, once per crash "
           "(the rule). Nothing is closed or started.", order=2270)
def panel_app_layout(ctx):
    from ...blender import app_layout as A
    from ...blender import panels
    folder = os.path.join(ctx.work, "app layout", "FresingRender")
    bdir = os.path.join(folder, "blender-5.2.3-windows-x64")
    os.makedirs(bdir, exist_ok=True)
    with open(os.path.join(folder, "installed.txt"), "w", encoding="utf-8") as fh:
        fh.write("test\n")
    own = os.path.join(bdir, "blender.exe")
    other = os.path.join(ctx.work, "app layout", "Blender", "blender.exe")
    A._FOLDER.pop(own, None)
    A._FOLDER.pop(other, None)
    _check(A.missing(own, "", False, True), "the app's own Blender without its layout is not noticed")
    _check(not A.missing(own, A.TEMPLATE, False, True), "a normal start of the app is taken for one without its layout")
    _check(not A.missing(other, "", False, True), "another Blender with the extension gets the line")
    _check(not A.missing(own, "", True, True), "a background run gets the line")
    _check(A.own_template(own, True) and not A.own_template(other, True), "New project's template rule is wrong")
    from ...blender import updates
    cmd = updates.build_restart(own, A.TEMPLATE, "C:\\Projects\\Crane.blend", False)
    _check(cmd[1:] == ["--app-template", "fresing_render", "C:\\Projects\\Crane.blend"],
           f"Open Fresing Render would start {cmd}")
    _check("FRESING_PT_app_layout" in panels.LEFT, "the line is not in the left panel")
    temp, now = os.path.join(ctx.work, "app layout", "temp"), time.time()          # task 0821: after a crash by itself
    os.makedirs(temp, exist_ok=True)
    _check(A.crash_to_use(temp, {}, now) == "", "without a crash file the app would open again by itself")
    with open(os.path.join(temp, "Crane.crash.txt"), "w", encoding="utf-8") as fh:
        fh.write("test\n")
    key = A.crash_to_use(temp, {}, now)
    _check(key, "a crash of a moment ago is not noticed")
    _check(A.crash_to_use(temp, {"crash": key, "at": now - 500}, now) == "", "the same crash would count twice")


@line("panel.side_look", "Side panel look: step bars, function rows, green lines and arrows; one function open at a time",
      "0.2.440",
      what="Task 0481a: on the crane, with 4 Motion and Cylinders open, the side panel's little coloured markers are "
           "found in the picture and painted over (none left), the step bars and rows are drawn, and the time the "
           "look adds to one redraw of the side panel is measured (ms); opening Joints folds Cylinders (Settings > "
           "Side panel: One function open at a time). (Run without a window: the colours and the setting only.)", order=2280)
def panel_side_look(ctx):
    import bpy

    from ...blender import panels, side_look
    from ...core import side_look as L
    lk = side_look.current()
    _check(lk.bar != 0 and lk.row != 0 and lk.bar != lk.row, f"the rows have no shade of their own: {lk}")
    ctx.fresh(CRANE_A)
    kept = set(panels.OPEN)
    one = side_look.one_open()
    try:
        panels.OPEN.clear()
        panels.OPEN.add("FRESING_PT_motion")
        panels.set_open("FRESING_PT_cylinders")
        panels.set_open("FRESING_PT_joints")
        if one:
            _check("FRESING_PT_cylinders" not in panels.OPEN, "opening Joints left Cylinders open (one at a time)")
        panels.set_open("FRESING_PT_cylinders")
        if bpy.app.background or not bpy.context.window_manager.windows:
            return "colours and the setting checked; no window in this run (the look is checked by the real-app test)"
        if not side_look.lines_on():
            return "Settings > Side panel: Lines and shaded rows is off – the plain look is in use"
        win = bpy.context.window_manager.windows[0]
        area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
        region = next((r for r in area.regions if r.type == "UI"), None)
        _check(region is not None and region.width > 50, "the side panel is not shown in the main 3D view")
        side_look.reset()
        side_look.stats(reset=True)
        side_look.probe(True)
        with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
            for _ in range(12):
                region.tag_redraw()                     # an untagged redraw draws nothing (study 0481)
                bpy.ops.wm.redraw_timer(type="DRAW_SWAP", iterations=1)
        st = side_look.stats(reset=True)
        shot = side_look.shot()
        side_look.probe(False)
        _check(not side_look.is_off(), f"the look switched itself off: {side_look._S['off']}")
        _check(st["n"] >= 3 and st["found"] >= 3, f"the look found {st['found']} markers in {st['n']} draws")
        _check(shot is not None, "the look's picture was not read")
        left = L.left_over(shot[1])
        _check(left == 0, f"{left} pixels of the markers are left on the panel")
        ctx.metric("overlay", st["ms"], "ms")
        return f"{st['found']} markers found and painted over, {st['ms']:.1f} ms a redraw"
    finally:
        panels.OPEN.clear()
        panels.OPEN.update(kept)


# Task 0583d: the Learning hub's check was one line of 7.4 min on GitHub (the longest of the PC check). It is six lines
# now – each makes a sixth of the projects and does Go and the number check of their stops; together they make every
# project once and try every stop, as the one line did. Task 0879b: whole sets are dealt out, no longer the row of stops.
TOUR_MAKE_PARTS = 6           # four parts took 50–290 s on a web machine (the sets differ a lot): six
# Task 1022: dealt out by the seconds each set takes (made + its stops' Go; TOUR_SECS below), no longer every sixth: that
# gave 120 to 410 s a part, and one new set moved all those behind it. A set not listed here counts as TOUR_NEW_SECS and
# goes where the least is; it moves no other. Each part prints its sets' seconds (TOUR_SET_SECS in GitHub's log).
TOUR_NEW_SECS = 15.0
TOUR_SECS = {                 # a web machine, 31 Dec 2026, three programs side by side: GitHub takes about 0.7 of it
    "air": 5, "atc": 1, "ball_ends": 4, "basics": 1, "beach_waves": 40, "bg_workshop": 4, "bodies": 13,
    "cable_run": 85, "cablelift": 53, "cables": 6, "cams": 3, "car_parks": 9, "chains": 3, "clash": 5,
    "coolant": 3, "copies": 2, "copy": 3, "crane": 33, "crane_setup": 17, "cutaway": 1, "cylinder": 4,
    "decals": 4, "deck_cranes": 9, "doublearm": 9, "drive": 3, "drive_sea": 20, "drums": 5, "faces": 13,
    "film": 1, "film_shots": 6, "findjoints": 4, "fine_sea": 13, "finishes": 7, "flex_avoid": 13,
    "flex_drawn": 14, "float": 18, "float_hits": 166, "free_way": 3, "from_project": 5, "gantry": 6,
    "ground_cut": 18, "ground_drag": 12, "groundcables": 11, "hoses": 4, "house": 3, "import": 2,
    "into_sea": 18, "lamps": 4, "lay": 18, "lay_film": 11, "leave_out": 3, "libraries": 2, "lifting": 94,
    "lifting_make": 37, "lifting_mixed": 17, "lifting_mixed_beam": 10, "lifting_steel": 7,
    "lifting_two_hooks": 18, "lifting_wrap": 16, "lifting_wrap_across": 6, "lifting_wrap_spreader": 24,
    "linkage": 4, "liquid": 38, "liquid4": 74, "liquid5": 34, "liquid_lab": 23, "looks": 13, "made_chains": 5,
    "maker": 6, "maker_doors": 24, "maker_generate": 7, "maker_presets": 3, "marine": 3, "marks": 2,
    "measure": 1, "mesh": 2, "mill": 6, "moving_cable": 10, "moving_water": 16, "multi_lift": 55,
    "multi_sea": 10, "multi_window": 12, "operator": 8, "outdoor": 12, "outdoor_beach": 12,
    "outdoor_buildings": 5, "painted": 3, "parts": 8, "paste_across": 7, "pattern": 2, "people": 5, "place": 2,
    "platforms": 5, "print_model": 10, "productvideo": 3, "props": 2, "rail_tracks": 8, "rail_works": 7,
    "ready_joints": 3, "ring_lift": 3, "road_interchange": 16, "road_junctions": 10, "road_shapes": 21,
    "road_vehicles": 58, "rotary4": 11, "rotary5": 8, "sea_cable": 12, "second_end": 11, "sequence": 1,
    "sequenceframe": 3, "served": 8, "ship_at_sea": 17, "ship_own_cranes": 4, "shots": 1, "sits_on": 1,
    "slot": 25, "soil": 27, "soil_look": 19, "spool": 6, "stand": 2, "swashplate": 4, "swivel": 5,
    "tensioner": 7, "test_drive": 6, "toolpath": 22, "tools": 2, "tracks": 4, "tracksets": 13, "trackstones": 7,
    "trailers": 100, "transporters": 19, "under_water": 16, "update": 6, "vehicle_drive": 12,
    "vehicle_presets": 20, "vehicle_ride": 7, "vehicle_tyres": 3, "vehicles": 3, "vessel": 98,
    "vessel_work": 14, "wading": 133, "water": 5, "waycover": 4, "waycover2": 4, "weather": 22, "welds": 6,
    "winch": 4, "winch_sea": 43, "workshop_crane": 2, "workshop_garage": 4, "workshop_jibs": 8}


def _tour_make_part(k: int):
    """(stops, sets) of part ``k`` (1 … TOUR_MAKE_PARTS) of the Learning hub's check: whole sets, the longest first into
    the part with the least so far, and all the stops that live in them (sets no stop lives in are dealt out too)."""
    from ...blender import tour
    stops = list(tour.STOPS)
    order = list(dict.fromkeys([st.set for st in stops] + list(tour.SETS)))
    known = sorted((s for s in order if s in TOUR_SECS), key=lambda s: (-TOUR_SECS[s], s))
    load, part = [0.0] * TOUR_MAKE_PARTS, {}
    for s in known + [s for s in order if s not in TOUR_SECS]:
        part[s] = i = load.index(min(load))
        load[i] += TOUR_SECS.get(s, TOUR_NEW_SECS)
    sets = tuple(s for s in order if part[s] == k - 1)
    return [st for s in sets for st in stops if st.set == s], sets


def _tour_make(ctx, k: int):
    import bpy

    from ... import __version__
    from ...blender import tour
    stops, sets = _tour_make_part(k)
    folder = os.path.join(ctx.work, "Test tour")
    t0 = time.time()
    out = tour.build_all(folder, __version__, only=sets)
    ctx.metric("make", time.time() - t0, "s")
    _check(not out["errors"], "; ".join(f"{tour.SETS[s].title}: {v}" for s, v in out["errors"].items()))
    _check(set(out["files"]) == set(sets), f"made {len(out['files'])} of the {len(sets)} projects")
    bad, secs = [], dict(out["seconds"])
    for st in stops:
        from .. import runner
        runner.check_cancel()
        t1 = time.time()
        tour.open_set(folder, __version__, st.set)
        try:
            warnings = tour.apply(st, bpy.context.scene)
            if warnings:
                raise RuntimeError("; ".join(warnings[:2]))
            st.check(bpy.context.scene)
        except Exception as exc:  # noqa: BLE001 - every stop is tried; the failures are listed
            bad.append(f"{st.number}. {st.title}: {exc}")
        secs[st.set] += time.time() - t1
    print("TOUR_SET_SECS " + json.dumps({s: round(v, 1) for s, v in secs.items()}), flush=True)
    _check(not bad, " | ".join(bad[:4]))
    return f"{len(out['files'])} projects and {len(stops)} stops in {time.time() - t0:.0f} s"


_TOUR_MAKE_WHAT = ("Makes the Learning hub's projects of a sixth of the stops (a small project per test model) and does "
                   "Go and the number check of each of those stops, without pictures (the PC check's mode Learning hub "
                   "renders them). The six parts together make every project and try every stop")


@line("tour.make_1", "Learning hub (1 of 6): its projects are made, every stop's Go works", "0.2.47",
      what=_TOUR_MAKE_WHAT, order=2290)
def tour_make_1(ctx):
    return _tour_make(ctx, 1)


@line("tour.make_2", "Learning hub (2 of 6): its projects are made, every stop's Go works", "0.2.47",
      what=_TOUR_MAKE_WHAT, order=2300)
def tour_make_2(ctx):
    return _tour_make(ctx, 2)


@line("tour.make_3", "Learning hub (3 of 6): its projects are made, every stop's Go works", "0.2.47",
      what=_TOUR_MAKE_WHAT, order=2310)
def tour_make_3(ctx):
    return _tour_make(ctx, 3)


@line("tour.make_4", "Learning hub (4 of 6): its projects are made, every stop's Go works", "0.2.47",
      what=_TOUR_MAKE_WHAT, order=2320)
def tour_make_4(ctx):
    return _tour_make(ctx, 4)


@line("tour.make_5", "Learning hub (5 of 6): its projects are made, every stop's Go works", "0.2.47",
      what=_TOUR_MAKE_WHAT, order=2330)
def tour_make_5(ctx):
    return _tour_make(ctx, 5)


@line("tour.make_6", "Learning hub (6 of 6): its projects are made, every stop's Go works", "0.2.47",
      what=_TOUR_MAKE_WHAT, order=2340)
def tour_make_6(ctx):
    return _tour_make(ctx, 6)


@line("tour.go_shows", "Learning hub: Go makes the web 3D file, Find stop no. picks a stop, the tester's Help entry",
      "0.2.370",
      what="Makes the Learning hub's crane only, does Go of the web 3D model stop the way the button does (its file is "
           "saved in the hub's folder and Go says where), picks stop 1 by its number in Find stop no., checks that the "
           "look stops say they turn Live preview on and that Help has Test the app – OK / Problem…", order=2350)
def tour_go_shows(ctx):
    import bpy

    from ... import __version__
    from ...blender import ops_tour, tour, web3d
    folder = os.path.join(ctx.work, "Learning hub é")
    t0 = time.time()
    out = tour.build_all(folder, __version__, only=(tour.HUB_SET,))
    _check(not out["errors"], "; ".join(out["errors"].values()))
    st = tour.find("web3d")
    tour.open_set(folder, __version__, st.set)
    sc = bpy.context.scene
    warnings = tour.apply(st, sc)
    _check(not warnings, "; ".join(warnings[:2]))
    t1 = time.time()
    said = tour.go_make(st, sc)
    ctx.metric("web3d", time.time() - t1, "s")
    path = web3d.settings(sc).last_path
    _check(path and os.path.isfile(bpy.path.abspath(path)), f"Go made no web 3D file ({said})")
    _check(said.startswith("Saved ") and os.path.basename(path) in said, f"Go says {said!r}")
    _check(ops_tour.pick(bpy.context, tour.STOPS[0].id), "Find stop no. could not pick stop 1")
    data = tour.load_results(*tour.tour_of_file(sc))
    _check(data.get("current") == tour.STOPS[0].id, "the picked stop is not the current one")
    live = [s for s in tour.STOPS if s.live]
    _check(len(live) >= 15 and tour.find("materials").live, f"only {len(live)} stops turn Live preview on")
    _check(hasattr(bpy.ops.fresing, "tour_test") and "OK / Problem" in ops_tour.FRESING_OT_tour_test.bl_label,
           "Help has no Test the app – OK / Problem… entry")
    return f"web 3D file in {time.time() - t1:.0f} s, {len(live)} look stops with Live preview, all in {time.time() - t0:.0f} s"


@line("panel.ai_link", "The link for your own AI app: only this PC, only with its code, only what the project allows", "0.2.743",
      what="The link is opened for a moment and a test program asks through it, as an AI app would. Without the right code "
           "it is turned away. At No AI every question is refused, at Text only a picture is refused, and a change waits "
           "on its card and changes nothing. Then the link is closed and nothing listens any more", order=2355)
def panel_ai_link(ctx):
    import tempfile
    import threading

    import bpy

    from ...blender import ai_level, helper_link, workspaces
    from ...blender import review_proposals as P
    from ...core import helper_link as core
    from ...core import helper_tools as H
    scene = ctx.fresh(CRANE_A)
    workspaces.use_all(scene)
    _check(not helper_link.is_open(), "the link is open before this test opened it")
    said, failed = [], []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "ai_link.blend"))
        scene = bpy.context.scene
        was, helper_link.S["folder"] = helper_link.S["folder"], os.path.join(folder, "link")
        try:
            why = helper_link.start()
            _check(not why, why)
            door = helper_link.S["door"]
            door.wait_s = 0.2

            def asked(work):
                """``work`` in a thread, as another program; the link is looked at here, as the app's timer does."""
                def run():
                    try:
                        said.append(work())
                    except Exception as exc:  # noqa: BLE001 - told below
                        failed.append(exc)
                t = threading.Thread(target=run, daemon=True)
                t.start()
                end = time.time() + 30.0
                while t.is_alive() and time.time() < end:
                    door.poll()
                    time.sleep(0.002)
                _check(not failed, f"the test program could not ask: {failed}")
                _check(not t.is_alive(), "no answer from the link within 30 s")
                return said.pop()

            _check(asked(lambda: core.knock(door.port, b'{"hello": "a guess"}\n')) == b"",
                   "a program without the code got an answer")
            client = core.Client(door.folder, "PC check", alive=lambda _pid: True)
            for level, tool, args, want in (
                    (H.NO_AI, "model_summary", {}, "No AI"), (H.TEXT, "view_picture", {}, "Text only"),
                    (H.TEXT, "find_parts", {"words": "boom"}, "BOOM"), (H.TEXT, "hide_parts", {"parts": ["COVER"]}, P.WAITING)):
                ai_level.write(level, True, "2026-12-01")
                t0 = time.perf_counter()
                got = asked(lambda: client.call(tool, args))  # noqa: B023 - asked at once
                if tool == "find_parts":
                    ctx.metric("a question through the link", (time.perf_counter() - t0) * 1000.0, "ms")
                text = " ".join(b.get("text", "") for b in got["content"])
                _check(want in text and len(got["content"]) == 1, f"{tool} at {level}: {text[:200]}")
            _check(len(P.waiting()) == 1 and not any(o.hide_render for o in scene.objects if o.name.startswith("COVER")),
                   "the change did not wait on its card")
            client.close()
            port = door.port
        finally:
            helper_link.stop()
            helper_link.S["folder"] = was
        _check(core.knock(port, b"") is None, "the port is still open after the link was closed")
    return "a stranger turned away, No AI and Text only refused, a change waited on its card, closed again"


@line("panel.addon_guard", "A program that lets others in: the app warns and the Client view stays off", "0.2.613",
      what="With nothing extra on, this app must listen on no network port (else it would warn you for no reason). Then "
           "a port is opened inside the app as a code add-on would: the warning names it, Client view stays off, and "
           "opens again when the port is closed", order=2360)
def panel_addon_guard(ctx):
    import bpy

    from ...blender import addon_guard, lock, workspaces
    from ...core import addon_guard as core
    scene = ctx.fresh(MACHINE)
    before = workspaces.name_of(scene)
    try:
        found = addon_guard.check()
        _check(not found, f"the app already warns, with nothing added by this test: {found}")
        with core.open_port() as sock:
            port = sock.getsockname()[1]
            found = addon_guard.check()
            _check(str(port) in found, f"the port {port} opened by this test was not found ({found or 'nothing'})")
            res = bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", name="Client view")
            _check(res == {"CANCELLED"} and not lock.ON[0], "the Client view opened while a port was open")
        _check(not addon_guard.check() and not addon_guard.line(), "the warning stayed after the port was closed")
        res = bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", name="Client view")
        _check(res == {"FINISHED"} and lock.ON[0], "the Client view did not open with nothing listening")
        return "found the port, the Client view stayed off, opened again without it"
    finally:
        try:
            workspaces.switch(scene, before or "All functions")
        except Exception:  # noqa: BLE001 - the other lines must find the app as it was
            lock.apply(scene, False)
