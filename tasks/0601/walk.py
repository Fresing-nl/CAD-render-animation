"""Study 0601, "Do" item 1 – today as a new user: the same 30–45 s animation on three test sets with today's app,
every user action counted (the way tasks/0480b/walk.py does).

    BLENDER_USER_RESOURCES=<settings folder> FRESING_NO_WELCOME=1 FRESING_WORKSPACE_START="All functions" \
        WALK=crane WALK_OUT=<folder> xvfb-run -a -s "-screen 0 1600x2700x24" blender -p 0 0 1600 2700 \
        --app-template fresing_render --enable-event-simulate --python tasks/0601/walk.py

Env: WALK=crane|mill|lead (one per run), WALK_OUT (folder, default /tmp/walk0601).

The story of every walk: the machine moves, a sub-assembly comes apart (an exploded view), the camera moves, and it
goes back together.
    crane   two poses saved by the user, played with Go to pose steps; an exploded view of a sub-assembly made in the
            Exploded views window, played with Explode to view steps out and back (the hold = a typed Start); a
            Camera step Move to a second saved camera; Back to CAD
    mill    two poses of X / Y / Z pose to pose; an exploded view of one sub-assembly with one piece placed by hand;
            the hold made by dragging the step's bar on the time line; a Camera step Orbit for the whole film
    lead    (the crane) one lead motion from two poses, added with the + on its row of Lead motions; the ready-made
            "Explode · hold · back" (Make one now); the lead motion back; the ready-made "Turn around"

Every user action is one ledger row: where, what, kind (click / type / pick / view / drag), stage (import / make =
making the thing / animate = putting it in the animation and timing it / build) and thing (pose, xview, lead,
camera, hold, cad, film). A row is done the way its button does it (the operator the button calls, or the property
the field sets); where an operator's window is not opened for real the row's "how" says which function was called
instead. A drop-down or search list = 2 "pick" rows (open, choose); a text box or a number = 1 "type" row with the
characters typed (``chars``, for the time estimate). Scrolling and moving the mouse are not rows.

The walks run as generators: every ``yield`` hands the app a moment (a window that opens, a redraw) before the next
action. The result is ledger_<walk>.json: rows, notes (where a new user gets lost), and what was built (seconds,
frames, Build seconds, a few samples of the built film that show the story plays).
"""
import json
import math
import os
import subprocess
import time
import traceback

import bpy
from mathutils import Vector

WALK = os.environ.get("WALK", "crane")
OUT = os.environ.get("WALK_OUT", "/tmp/walk0601")
SHOWN0 = os.environ.get("WALK_SHOWN0", "0") == "1"      # 1: Shown dragged to 0 % before the window is closed (the
#                                                         default leaves the view shown – Build puts the parts back)
os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "..", "fresing_render", "data")
MODEL = {"crane": "test_crane_a.step", "mill": "test_gantry.step", "lead": "test_crane_a.step"}[WALK]
LOG = open(os.path.join(OUT, f"walk_{WALK}.log"), "w")
ROWS, NOTES, RESULT, VISITED = [], [], {}, []
STAGE = {"stage": "import", "thing": "model"}


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[WALK]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def pkg():
    import addon_utils
    return next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))


def mod(name):
    import importlib
    return importlib.import_module(pkg() + "." + name)


def win():
    return bpy.context.window_manager.windows[0]


def view3d():
    w = win()
    area = next(a for a in w.screen.areas if a.type == "VIEW_3D")
    return w, area


def override():
    w, area = view3d()
    region = next(r for r in area.regions if r.type == "WINDOW")
    return bpy.context.temp_override(window=w, screen=w.screen, area=area, region=region, scene=w.scene)


def stage(name, thing):
    STAGE["stage"], STAGE["thing"] = name, thing


def row(where, what, kind="click", n=1, chars=0, how=""):
    """One user action (n of them: a drop-down = open + choose is 2 rows)."""
    place = where.split(" > ")[0]
    if place not in VISITED:
        VISITED.append(place)
    for _ in range(n):
        r = {"walk": WALK, "where": where, "what": what, "kind": kind, **STAGE}
        if chars:
            r["chars"] = chars
        if how:
            r["how"] = how
        ROWS.append(r)
    log(f"#{len(ROWS):3d} [{kind}] ({STAGE['stage']}/{STAGE['thing']}) {where} :: {what}")


def note(key, text):
    NOTES.append({"key": key, "text": text})
    log("NOTE", key, text)


def ob(name):
    return next(o for o in bpy.context.scene.objects if o.get("fr_name") == name)


def select(o):
    for x in bpy.context.selected_objects:
        x.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def anim():
    s = bpy.context.scene.fresing
    return s.animations[s.animations_index]


def last():
    a = anim()
    return a.blocks[a.blocks_index]


def tab(n, why=""):
    """A click on a section tab (All · 1 … 7) of the side panel."""
    row("section tabs", f"{n}" + (f" ({why})" if why else ""))
    bpy.context.window_manager.fresing_tab = str(n)


def typed(where, what, text):
    row(where, f"{what}: type {text}", "type", chars=len(str(text)))


def pick(where, what):
    row(where, what, "pick", n=2)


def add_step(kind, label):
    row("6 Animation > Steps", f"+ (Add step) -> {label}", n=2)
    with override():
        res = bpy.ops.fresing.block_add(kind=kind)
    assert res == {"FINISHED"}, res
    return last()


def lasts(b, seconds):
    typed("6 Animation > step", "Lasts", f"{seconds:g}")
    b.duration = float(seconds)


def joint_value(j, shown, value):
    """4 Motion > Joints: the joint's row clicked in the list, its Angle / Distance typed."""
    s = bpy.context.scene.fresing
    i = list(s.joints).index(j)
    if s.joints_index != i:
        row("4 Motion > Joints", f"click the joint '{j.name}' in the list")
        s.joints_index = i
    typed("4 Motion > Joints", "Angle" if j.kind == "ROTATE" else "Distance", shown)
    mod("blender.joints").set_value(j, value)
    return j.name


def save_pose(name):
    """+ of the Poses list opens the Save pose window (a name, Save)."""
    row("4 Motion > Poses & exploded views", "+ (save pose: opens the Save pose window)")
    typed("Save pose window", "Name", name)
    row("Save pose window", "Save", how="fresing.pose_save called with the name (EXEC: what the window's Save runs); "
                                        "the window itself was not opened")
    with override():
        res = bpy.ops.fresing.pose_save(name=name)
    assert res == {"FINISHED"}, res


def back_to_cad_button():
    row("4 Motion", "Everything back to CAD position")
    with override():
        res = bpy.ops.fresing.pose_reset()
    assert res == {"FINISHED"}, res


def open_xv_window():
    """4 Motion > Poses & exploded views > Exploded views… – the real window."""
    row("4 Motion > Poses & exploded views", "Exploded views… (opens its window)")
    try:
        with override():
            res = bpy.ops.fresing.xv_window("INVOKE_DEFAULT")
        RESULT["xv_window"] = str(res)
    except Exception as exc:  # noqa: BLE001
        RESULT["xv_window"] = f"error: {exc}"
    log("xv_window", RESULT["xv_window"])


def xv_explode():
    row("Exploded views window", "Explode (no view yet: makes one of the whole model)")
    with override():
        res = bpy.ops.fresing.xv_explode()
    assert res == {"FINISHED"}, res


def xv_click(name):
    """A click on a part in the 3D view while the window is open: the window's row is about it."""
    xv = mod("blender.xviews")
    o = ob(name)
    row("3D view", f"click {name}", "view", how="the object selected + xviews.clicked() – the function the click's "
                                               "selection ends in")
    select(o)
    xv.clicked(bpy.context.scene, o)
    st = bpy.context.window_manager.fresing_xv
    cur = xv.model(bpy.context.scene).by_uid.get(st.current)
    log("clicked", name, "-> current", xv.name_of(cur) if cur is not None else None)
    return cur


def xv_level(name):
    """The window's Level row: one button per level the click can mean (the sub-assemblies it sits in, the part)."""
    xv, ui_xv = mod("blender.xviews"), mod("blender.ui_xviews")
    sc = bpy.context.scene
    st = bpy.context.window_manager.fresing_xv
    mdl = xv.model(sc)
    lv = ui_xv.levels(sc, st.clicked or st.current, mdl)
    names = [xv.name_of(o) for o in lv]
    log("levels", names)
    o = next(o for o in lv if xv.name_of(o) == name)
    row("Exploded views window", f"Level row: {name} (of {' > '.join(names)})")
    with override():
        res = bpy.ops.fresing.xv_level(uid=xv.uid_of(o))
    assert res == {"FINISHED"}, res
    return names


def xv_use_clicked():
    row("Exploded views window", "Use clicked (this view explodes only that sub-assembly)")
    with override():
        res = bpy.ops.fresing.xv_use_clicked()
    assert res == {"FINISHED"}, res
    xv = mod("blender.xviews")
    v = xv.active_view(bpy.context.scene)
    tgt = xv.model(bpy.context.scene).target(bpy.context.scene, v)
    try:
        pieces = len(xv.plan(bpy.context.scene, v))
    except Exception as exc:  # noqa: BLE001
        pieces = f"? ({exc})"
    RESULT["xview"] = {"name": v.name, "kind": v.kind, "explodes": xv.name_of(tgt) if tgt is not None else "whole",
                       "pieces": pieces}
    log("view", RESULT["xview"])
    return v


def xv_shown(pct):
    row("Exploded views window", f"Shown: drag the slider to {pct} %", "drag")
    bpy.context.window_manager.fresing_xv.shown = pct


def close_xv_window():
    row("Exploded views window", "close the window (its ×)")
    fw = mod("blender.form_window")
    RESULT["xv_window_open"] = bool(fw.is_open("fresing.xv_window"))
    if RESULT["xv_window_open"]:
        fw.close("fresing.xv_window")


def add_camera(view, label):
    row("5 Scene & Render > Camera", f"Add a camera: {label}")
    with override():
        res = bpy.ops.fresing.camera_add(view=view)
    assert res == {"FINISHED"}, res
    return bpy.context.scene.camera


def build():
    stage("build", "film")
    row("left panel", "Build & play")
    t = time.perf_counter()
    with override():
        res = bpy.ops.fresing.anim_build()
    RESULT["build"] = str(res)
    RESULT["build_s"] = round(time.perf_counter() - t, 2)
    a = anim()
    an = mod("blender.animation")
    sc = bpy.context.scene
    RESULT["seconds"] = round(an.length_seconds(a), 2)
    RESULT["frames"] = sc.frame_end - sc.frame_start + 1
    RESULT["fps"] = a.fps
    RESULT["message"] = sc.fresing.last_message
    RESULT["steps"] = [{"label": an.block_label(b), "kind": b.kind, "start": round(b.start, 2),
                        "duration": round(b.duration, 2), "starts": b.start_rule, "lasts": b.length_rule}
                       for b in a.blocks]
    log("built", {k: RESULT[k] for k in ("build", "build_s", "seconds", "frames", "message")})
    for st in RESULT["steps"]:
        log("  step", st)


def samples(parts, times):
    """The built film at a few moments: every joint's value, where the parts and the camera are (the story plays)."""
    sc = bpy.context.scene
    joints = mod("blender.joints")
    fps = int(anim().fps)
    out = []
    for t in times:
        f = sc.frame_start + round(t * fps)
        sc.frame_set(min(f, sc.frame_end))
        bpy.context.view_layer.update()
        one = {"t": t, "frame": sc.frame_current,
               "joints": {j.name: round(joints.get_value(j), 4) for j in sc.fresing.joints}}
        for p in parts:
            one[p] = [round(x, 4) for x in ob(p).matrix_world.translation]
        cam = sc.camera
        one["camera"] = (cam.name, [round(x, 3) for x in cam.matrix_world.translation]) if cam is not None else None
        out.append(one)
        log("  sample", one)
    RESULT["samples"] = out
    sc.frame_set(sc.frame_start)


def timeline_shot():
    """The time line with the steps' bars (small: the area is ~100 px high)."""
    w = win()
    area = next((a for a in w.screen.areas if a.type == "DOPESHEET_EDITOR"), None)
    if area is None:
        return
    for _ in range(4):
        for a in w.screen.areas:
            a.tag_redraw()
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
        time.sleep(0.05)
    p = os.path.join(OUT, f"timeline_{WALK}.png")
    geo = f"{area.width}x{area.height}+{area.x}+{w.height - (area.y + area.height)}"
    subprocess.run(["import", "-window", "root", "-crop", geo, "+repage", p], check=False)
    log("shot", p, geo)


def tree_log():
    sc = bpy.context.scene
    s = sc.fresing
    log("joints", [(j.name, j.kind) for j in s.joints], "poses", [p.name for p in s.poses],
        "shots", [x.name for x in s.shots], "cameras", [o.name for o in sc.objects if o.type == "CAMERA"],
        "active shot", s.active_shot)


# ---------------------------------------------------------------------------
# the walks
# ---------------------------------------------------------------------------

def walk_crane():
    sc = bpy.context.scene
    s = sc.fresing
    lesson = mod("blender.lesson")
    # given (not counted, as 0480b): what the crane lesson has made up to its animation – light look, the boom's and
    # the trolley's joints, a camera (High), the saved scene "Hero view"
    lesson.run(sc, "crane", until=6)
    tree_log()
    boom = next(j for j in s.joints if j.kind == "ROTATE")
    trolley = next(j for j in s.joints if j.kind == "SLIDE")
    boom_name, trolley_name = boom.name, trolley.name

    # --- two poses -------------------------------------------------------------------------------------------
    stage("make", "pose")
    tab(4, "open 4 Motion")
    row("4 Motion > Joints", "open the fold Joints")
    joint_value(s.joints[boom_name], "35", math.radians(35))
    row("4 Motion > Poses & exploded views", "open the fold Poses & exploded views")
    save_pose("Lifted")
    joint_value(s.joints[trolley_name], "1200", 1.2)
    save_pose("Reached")
    note("pose_needs_joints", "A pose is made in two folds of 4 Motion: the values are typed in Joints (one joint "
         "row clicked at a time), the pose is saved in Poses & exploded views below it. With the Joints fold open the "
         "Poses list is a scroll away; nothing in Joints says 'now save this as a pose'.")
    back_to_cad_button()
    note("pose_back_to_cad", "After saving the second pose the machine stays in it. Nothing says that the film "
         "starts from its Start scene and not from what is on screen: the user presses Everything back to CAD "
         "position (top of 4 Motion) to be safe.")
    yield

    # --- an exploded view of the trolley -----------------------------------------------------------------------
    stage("make", "xview")
    open_xv_window()
    yield 1.5
    xv_explode()
    yield
    cur = xv_click("WHEEL")
    xv_use_clicked()
    note("xview_sub_two_steps", "An exploded view of ONE sub-assembly cannot be asked for directly: Explode first "
         "makes a view of the whole model, then a part is clicked in the 3D view and Use clicked (a small button on "
         "the right of the 'Explodes:' line) narrows the view to its sub-assembly.")
    yield
    if SHOWN0:
        xv_shown(0)
    note("xview_shown_stays", "Closing the Exploded views window leaves the view shown: the trolley stays apart in "
         "the 3D view and no line of the window says what that means for the film. Measured here: Build & play puts "
         "the parts back by itself (frame 1 has the wheel at its CAD place), so dragging Shown to 0 % first is not "
         "needed – it is not counted – but until the first Build the screen shows a machine that is not the film's "
         "start.")
    yield
    close_xv_window()
    yield 0.8
    RESULT["wheel_after_window"] = [round(x, 4) for x in ob("WHEEL").matrix_world.translation]

    # --- a second camera ---------------------------------------------------------------------------------------
    stage("make", "camera")
    tab(5, "open 5 Scene & Render")
    row("5 Scene & Render > Camera", "open the fold Camera")
    cam2 = add_camera("FRONT", "Front")
    cam2_name = cam2.name
    log("camera 2", cam2_name, "active", sc.camera.name)
    yield

    # --- the animation -------------------------------------------------------------------------------------------
    stage("animate", "film")
    tab(6, "open 6 Animation")
    row("6 Animation", "+ (new animation)")
    with override():
        bpy.ops.fresing.anim_add()
    a = anim()
    log("animation", a.name, "start scene", a.start_shot, "tail", a.tail, "fps", a.fps)
    RESULT["start_scene"] = a.start_shot

    stage("animate", "pose")
    b = add_step("POSE", "Go to pose")
    if b.pose != "Lifted":
        note("pose_step_default", f"A new Go to pose step comes with the pose selected in 4 Motion's list ('{b.pose}', "
             "the one saved last), not the first one the story needs: the Pose search list is opened and 'Lifted' "
             "picked.")
        pick("6 Animation > step", "Pose: open the search list, pick Lifted")
        b.pose = "Lifted"
    lasts(b, 6)
    b = add_step("POSE", "Go to pose")
    if b.pose != "Reached":
        pick("6 Animation > step", "Pose: open the search list, pick Reached")
        b.pose = "Reached"
    lasts(b, 6)
    note("pose_to_pose_fields", "Pose to pose is two Go to pose steps one after the other: the first goes from the "
         "Start scene's pose to 'Lifted', the second from wherever the machine is to 'Reached'. A step has no 'From' "
         "– where it starts is whatever the steps before it left, and the step's box does not say what that is.")

    stage("animate", "camera")
    b = add_step("CAMERA", "Camera")
    row("6 Animation > step", "mode Move")
    b.camera_mode = "MOVE"
    RESULT["camera_step_to"] = b.camera.name if b.camera is not None else None
    if b.camera is None or b.camera.name != cam2_name:
        pick("6 Animation > step", f"To camera: open the list, pick {cam2_name}")
        b.camera = sc.objects[cam2_name]
    pick("6 Animation > step", "Starts: open the list, pick With above")
    b.start_rule = "WITH"
    pick("6 Animation > step", "Lasts: open the list, pick As above")
    b.length_rule = "SAME"
    note("camera_move_from", "A Camera step 'Move' has only 'To camera'. It comes with the ACTIVE camera (the one "
         "added last) already filled in; it flies there from the Start scene's camera. Which camera the film starts "
         "with is set three rows higher (Start scene) – the step does not name it.")

    stage("animate", "xview")
    b = add_step("XVIEW", "Explode to view")
    RESULT["xview_step_view"] = b.xview
    lasts(b, 5)
    b = add_step("XVIEW", "Explode to view")
    typed("6 Animation > step", "From", "100")
    b.xview_from = 100.0
    typed("6 Animation > step", "To", "0")
    b.xview_to = 0.0
    lasts(b, 5)
    stage("animate", "hold")
    prev_end = a.blocks[len(a.blocks) - 2].start + a.blocks[len(a.blocks) - 2].duration
    pick("6 Animation > step", "Starts: open the list, pick At a time")
    b = last()
    b.start_rule = "AT"
    typed("6 Animation > step", "Start", f"{prev_end + 3:g}")
    b.start = prev_end + 3.0
    note("hold_by_sum", f"A hold has no step of its own: the user reads the end of the step above off its list row "
         f"('{prev_end - 5:g}–{prev_end:g} s'), adds 3 in the head and types {prev_end + 3:g} as the next step's "
         "Start after switching its Starts to 'At a time'. Every later change of an earlier step's length leaves "
         "this typed Start where it was (the hold shrinks or the steps overlap).")

    stage("animate", "cad")
    b = add_step("CAD", "Back to CAD")
    lasts(b, 6)
    yield

    build()
    samples(["TROLLEY", "WHEEL"], [0.0, 6.0, 12.0, 17.0, 19.0, 25.0, 31.0])
    cams = {tuple(x["camera"][1]) for x in RESULT["samples"]}
    RESULT["first_build"] = {"camera_places": len(cams), "camera": RESULT["samples"][0]["camera"],
                             "start_scene": a.start_shot, "build_s": RESULT["build_s"]}
    if len(cams) == 1:
        # the film was built and played – and the camera stood still
        stage("animate", "camera")
        note("camera_does_not_move", "First Build & play: the camera did not move (the same place at all 7 samples). "
             "The new animation's Start scene was empty ('As the model is now'), so the film starts with the active "
             "camera – the one added last, which is also what the Camera step's 'To camera' was filled with: it "
             "flies from Front to Front. No line says so; Build reports no warning. Fix: Start scene > Hero view "
             "(its camera is the first one), Build & play again.")
        pick("6 Animation", "Start scene: open the list, pick Hero view")
        anim().start_shot = "Hero view"
        build()
        samples(["TROLLEY", "WHEEL"], [0.0, 6.0, 12.0, 17.0, 19.0, 25.0, 31.0])
        RESULT["camera_places_after_fix"] = len({tuple(x["camera"][1]) for x in RESULT["samples"]})
    yield
    timeline_shot()


def walk_mill():
    sc = bpy.context.scene
    s = sc.fresing
    joints = mod("blender.joints")
    # given (not counted, as 0480b): the three axes' slide joints from 4 Motion
    for name, asm, d in (("Y", "Y.ASM", (0, 1, 0)), ("X", "X.ASM", (1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1))):
        o = ob(asm)
        joints.create(sc, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
    tree_log()
    log("limits", [(j.name, j.use_limits, joints.limits(j) if j.use_limits else None) for j in s.joints])

    # --- two poses of the axes -----------------------------------------------------------------------------------
    stage("make", "pose")
    tab(4, "open 4 Motion")
    row("4 Motion > Joints", "open the fold Joints")
    joint_value(s.joints["X"], "-100", -0.10)
    joint_value(s.joints["Y"], "-80", -0.08)
    row("4 Motion > Poses & exploded views", "open the fold Poses & exploded views")
    save_pose("Left front")
    joint_value(s.joints["X"], "100", 0.10)
    joint_value(s.joints["Y"], "80", 0.08)
    joint_value(s.joints["Z"], "-20", -0.02)
    save_pose("Right back")
    back_to_cad_button()
    RESULT["poses"] = {p.name: {v.joint: round(v.value, 4) for v in p.joints} for p in s.poses}
    yield

    # --- an exploded view of the Z unit, one piece placed by hand ---------------------------------------------------
    stage("make", "xview")
    open_xv_window()
    yield 1.5
    xv_explode()
    yield
    cur = xv_click("SPINDLE")
    xv = mod("blender.xviews")
    RESULT["click_picks"] = xv.name_of(cur) if cur is not None else None
    names = xv_level("Z.ASM")
    note("xview_click_level", f"A click on the spindle picks '{RESULT['click_picks']}' – the top sub-assembly it sits "
         f"in (2 Structure's pick setting), here the whole gantry: Use clicked would explode that. The Z unit is one "
         f"of {len(names)} buttons of the Level row ({' > '.join(names)}), names cut at 16 characters; the row "
         "appears only after a click and only when there is more than one level.")
    xv_use_clicked()
    yield
    xv_click("SERVO MOTOR Z")
    xv_level("SERVO MOTOR Z")
    st = bpy.context.window_manager.fresing_xv
    cur = xv.model(sc).by_uid.get(st.current)
    typed("Exploded views window", "Z mm (the clicked piece's place)", "150")
    try:
        st.z_mm = 150.0
        RESULT["hand_move"] = {"piece": mod("blender.xviews").name_of(cur) if cur is not None else None,
                               "mm": [round(st.x_mm, 1), round(st.y_mm, 1), round(st.z_mm, 1)]}
    except Exception as exc:  # noqa: BLE001
        RESULT["hand_move"] = f"error: {exc}"
    log("hand move", RESULT["hand_move"])
    yield
    if SHOWN0:
        xv_shown(0)
    yield
    close_xv_window()
    yield 0.8
    RESULT["spindle_after_window"] = [round(x, 4) for x in ob("SPINDLE").matrix_world.translation]

    # --- a camera (the plain import has none) -----------------------------------------------------------------------
    stage("make", "camera")
    tab(5, "open 5 Scene & Render")
    row("5 Scene & Render > Camera", "open the fold Camera")
    add_camera("ISO", "Isometric")
    yield

    # --- the animation ------------------------------------------------------------------------------------------------
    stage("animate", "film")
    tab(6, "open 6 Animation")
    row("6 Animation", "+ (new animation)")
    with override():
        bpy.ops.fresing.anim_add()
    a = anim()
    stage("animate", "pose")
    b = add_step("POSE", "Go to pose")
    if b.pose != "Left front":
        pick("6 Animation > step", "Pose: open the search list, pick Left front")
        b.pose = "Left front"
    lasts(b, 6)
    b = add_step("POSE", "Go to pose")
    if b.pose != "Right back":
        pick("6 Animation > step", "Pose: open the search list, pick Right back")
        b.pose = "Right back"
    lasts(b, 6)
    stage("animate", "xview")
    b = add_step("XVIEW", "Explode to view")
    lasts(b, 5)
    b = add_step("XVIEW", "Explode to view")
    typed("6 Animation > step", "From", "100")
    b.xview_from = 100.0
    typed("6 Animation > step", "To", "0")
    b.xview_to = 0.0
    lasts(b, 5)
    stage("animate", "cad")
    b = add_step("CAD", "Back to CAD")
    lasts(b, 6)
    # the hold, on the time line: the bar of the second Explode step dragged 3 s to the right
    stage("animate", "hold")
    bars, core = mod("blender.ops_anim_bars"), mod("core.anim_bars")
    i = len(a.blocks) - 2
    before = [(round(x.start, 2), x.start_rule) for x in a.blocks]
    row("time line", "drag the bar of the second 'Explode to view' step 3 s to the right (the hold)", "drag",
        how="ops_anim_bars.Drag(...).to(dx).finish() – the logic of fresing.anim_bar_drag without the mouse")
    d = bars.Drag(sc, a, i, core.BODY, 50.0)
    d.to(150.0)
    msg = d.finish(build=False)
    after = [(round(x.start, 2), x.start_rule) for x in a.blocks]
    RESULT["bar_drag"] = {"message": msg[0], "before": before, "after": after}
    log("bar drag", RESULT["bar_drag"])
    note("bar_drag_rule", "Dragging a bar on the time line makes the hold without a typed number, and the step "
         f"under it ('Back to CAD', Starts After above) follows. The dragged step is switched to 'At a time' "
         f"(message: \"{msg[0]}\"): from then on it no longer follows the steps before it.")
    # the camera: once round a quarter, for the whole film
    stage("animate", "camera")
    b = add_step("CAMERA", "Camera")
    row("6 Animation > step", "mode Orbit")
    b.camera_mode = "ORBIT"
    typed("6 Animation > step", "Turn", "90")
    b.orbit_angle = math.radians(90)
    pick("6 Animation > step", "Starts: open the list, pick At a time")
    b.start_rule = "AT"
    typed("6 Animation > step", "Start", "0")
    b.start = 0.0
    pick("6 Animation > step", "Lasts: open the list, pick To the end")
    b.length_rule = "WHOLE"
    note("camera_whole_film", "A camera move that should run under the whole film is added last (the + always adds "
         "at the end, 'After above') and then needs three settings: Starts 'At a time', Start 0, Lasts 'To the end'. "
         "Nothing offers 'for the whole animation' in one pick.")
    yield
    build()
    samples(["SPINDLE", "SERVO MOTOR Z"], [0.0, 6.0, 12.0, 17.0, 19.0, 25.0, 31.0])
    yield
    timeline_shot()


def walk_lead():
    sc = bpy.context.scene
    s = sc.fresing
    lesson = mod("blender.lesson")
    lead = mod("blender.lead_motions")
    lesson.run(sc, "crane", until=6)      # given, as walk_crane
    tree_log()
    boom = next(j for j in s.joints if j.kind == "ROTATE").name
    trolley = next(j for j in s.joints if j.kind == "SLIDE").name

    # --- two poses: where the function starts and where it ends ------------------------------------------------------
    stage("make", "pose")
    tab(4, "open 4 Motion")
    row("4 Motion > Poses & exploded views", "open the fold Poses & exploded views")
    save_pose("Down")
    row("4 Motion > Joints", "open the fold Joints")
    joint_value(s.joints[boom], "35", math.radians(35))
    joint_value(s.joints[trolley], "1200", 1.2)
    save_pose("Up and out")
    yield

    # --- the lead motion from the two poses ----------------------------------------------------------------------------
    stage("make", "lead")
    row("top bar", "Lead motions ▾ (opens the drop-down)")
    row("top bar > Lead motions", "Make one… (a new lead motion; opens the editor window)",
        how="fresing.lead_make_one EXEC (the new lead motion); the editor window was not opened, its fields were set "
            "as properties")
    with override():
        res = bpy.ops.fresing.lead_make_one()
    assert res == {"FINISHED"}, res
    lm = lead.active(sc)
    RESULT["lead_new"] = {"name": lm.name, "seconds": lm.seconds, "pose_a": s.lead_pose_a, "pose_b": s.lead_pose_b,
                          "lead_motions": [x.name for x in s.lead_motions]}
    log("lead new", RESULT["lead_new"])
    if lm.name != "Lead motion":
        note("lead_first_name", f"The project's first lead motion is named '{lm.name}' (the list holds "
             f"{len(s.lead_motions)}): the new row is added before the free name is worked out, so its own default "
             "name 'Lead motion' counts as taken.")
    if s.lead_pose_a != "Down":
        pick("Lead motions window", "From two poses > Start: open the search list, pick Down")
        s.lead_pose_a = "Down"
    if s.lead_pose_b != "Up and out":
        pick("Lead motions window", "From two poses > End: open the search list, pick Up and out")
        s.lead_pose_b = "Up and out"
    row("Lead motions window", "Use these poses")
    with override():
        res = bpy.ops.fresing.lead_from_poses()
    assert res == {"FINISHED"}, res
    typed("Lead motions window", "Seconds for ▶", "7")
    lm = lead.active(sc)
    lm.seconds = 7.0
    lm_name = lm.name
    RESULT["lead"] = {"name": lm_name, "rows": [(r.joint, round(r.v0, 4), round(r.v1, 4), r.start, r.end)
                                                for r in lm.rows], "position": lm.position}
    log("lead", RESULT["lead"])
    row("Lead motions window", "close the window (its ×)")
    note("lead_from_poses_path", "A lead motion from two poses is made in three places: the poses in 4 Motion (two "
         "folds), the lead motion in a window reached from the top bar (Lead motions ▾ > Make one…), and there the "
         "two poses are picked again by name from two search lists before Use these poses.")
    yield

    # --- into the animation -----------------------------------------------------------------------------------------
    stage("animate", "lead")
    row("top bar", "Lead motions ▾ (opens the drop-down)")
    row("top bar > Lead motions", f"+ on the row of '{lm_name}' (Add to animation)")
    n_anims = len(s.animations)
    with override():
        res = bpy.ops.fresing.lead_add_step(index=0)
    assert res == {"FINISHED"}, res
    a = anim()
    b = last()
    RESULT["lead_step"] = {"new_animation": len(s.animations) > n_anims, "animation": a.name, "start": b.start,
                           "duration": b.duration, "starts": b.start_rule, "from": b.lead_from, "to": b.lead_to,
                           "use_from": b.lead_use_from, "start_scene": a.start_shot}
    log("lead step", RESULT["lead_step"])
    note("lead_plus_silent", "The + on a lead motion's row adds its step at the end of the animation picked in "
         "6 Animation (or makes a new animation) and closes nothing: the drop-down stays, the side panel may show "
         "another section – the only sign is one line in the status bar ('Added … at 0.0 s: Build & play shows it'). "
         f"Its step starts '{'At a time' if b.start_rule == 'AT' else b.start_rule}' (a typed time), not 'After "
         "above' like a step from 6 Animation's own +.")
    tab(6, "open 6 Animation")

    stage("animate", "xview")
    row("6 Animation > Steps", "+ (Add step) -> Ready-made: Explode · hold · back -> Make one now (by assembly "
        "level)", n=2)
    with override():
        res = bpy.ops.fresing.anim_ready(preset="EXPLODE", view=mod("blender.ops_anim_presets").MAKE_NEW)
    assert res == {"FINISHED"}, res
    RESULT["ready_explode"] = dict(mod("blender.ops_anim_presets").STATS)
    RESULT["ready_explode"]["seconds"] = round(RESULT["ready_explode"].get("seconds", 0.0), 3)
    log("ready explode", RESULT["ready_explode"], [(x.kind, x.start, x.duration, x.start_rule) for x in a.blocks])

    stage("animate", "lead")
    row("top bar", "Lead motions ▾ (opens the drop-down)")
    row("top bar > Lead motions", f"+ on the row of '{lm_name}' again (the way back)")
    with override():
        res = bpy.ops.fresing.lead_add_step(index=0)
    assert res == {"FINISHED"}, res
    b = last()
    if b.lead_use_from:
        row("6 Animation > step", "untick From where it is")
        b.lead_use_from = False
    typed("6 Animation > step", "From", "100")
    b.lead_from = 100.0
    typed("6 Animation > step", "To", "0")
    b.lead_to = 0.0
    note("lead_back_by_hand", "The + on a lead motion's row always adds 0 → 100 %. For the way back the user "
         "presses + again and types From 100 and To 0 in the step (or uses Show every function, which adds out and "
         "back for EVERY lead motion). The step's From is a typed number even though the step before left the "
         "machine exactly there.")

    stage("animate", "camera")
    row("6 Animation > Steps", "+ (Add step) -> Ready-made: Turn around", n=2)
    with override():
        res = bpy.ops.fresing.anim_ready(preset="TURN")
    RESULT["ready_turn"] = str(res)
    log("ready turn", res, sc.camera.name if sc.camera else None)
    yield
    build()
    samples(["TROLLEY", "BOOM"], [0.0, 7.0, 10.0, 12.0, 15.0, 22.0, 26.0, 30.0])
    yield
    timeline_shot()


# ---------------------------------------------------------------------------
# the driver
# ---------------------------------------------------------------------------

def main():
    try:
        w = win()
        w.event_simulate(type="ESC", value="PRESS", x=700, y=1300)
        w.event_simulate(type="ESC", value="RELEASE", x=700, y=1300)
        bpy.context.preferences.system.use_region_overlap = False
        mod("blender.workspaces").use_all(bpy.context.scene)
        import importlib
        RESULT["app_version"] = importlib.import_module(pkg()).__version__
    except Exception:
        log(traceback.format_exc())
    bpy.app.timers.register(start_import, first_interval=1.0)


def start_import():
    """A step of its own: an Esc sent in the same step reaches the import's modal handler and cancels it."""
    try:
        row("1 Import", "Import STEP…, pick the file, Import", "pick", n=3)
        with override():
            res = bpy.ops.fresing.import_step(filepath=os.path.join(DATA, MODEL), quality="draft")
        log("import", res)
        bpy.app.timers.register(wait_import, first_interval=1.0)
    except Exception:
        log(traceback.format_exc())
        finish()


_W = {"n": 0, "gen": None}


def wait_import():
    if bpy.context.scene.fresing.model_count == 0:
        _W["n"] += 1
        if _W["n"] % 10 == 1:
            log("waiting:", bpy.context.scene.fresing.last_message)
        if _W["n"] > 600:
            RESULT["error"] = "import never finished"
            finish()
            return None
        return 0.5
    _W["gen"] = {"crane": walk_crane, "mill": walk_mill, "lead": walk_lead}[WALK]()
    return pump()


def pump():
    try:
        wait = next(_W["gen"])
        bpy.app.timers.register(pump, first_interval=float(wait or 0.4))
        return None
    except StopIteration:
        pass
    except Exception:
        log(traceback.format_exc())
        RESULT["error"] = traceback.format_exc().splitlines()[-1]
    finish()
    return None


def finish():
    kinds = {k: sum(1 for r in ROWS if r["kind"] == k) for k in ("click", "type", "pick", "view", "drag")}
    by = {}
    for r in ROWS:
        key = f"{r['stage']}/{r['thing']}"
        d = by.setdefault(key, {"actions": 0, "typed": 0})
        d["actions"] += 1
        d["typed"] += r["kind"] == "type"
    with open(os.path.join(OUT, f"ledger_{WALK}.json"), "w") as fh:
        json.dump({"walk": WALK, "model": MODEL, "rows": ROWS, "notes": NOTES, "result": RESULT,
                   "actions": len(ROWS), "kinds": kinds, "by_stage_thing": by, "visited": VISITED},
                  fh, indent=1, default=str)
    log("done", len(ROWS), "actions", kinds)
    log("by", by)
    log("visited", VISITED)
    bpy.ops.wm.quit_blender()


bpy.app.timers.register(main, first_interval=2.0)
