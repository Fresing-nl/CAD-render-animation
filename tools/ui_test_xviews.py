"""Real-app test, task 0480c: the Exploded views window on the test crane (tests/data/test_crane_a.step).

1. **An old project with an exploded pose opens unchanged** – made by release 0.2.379 with the Poses box's Explode
   (``tests/data/xviews_old_pose_0.2.379.blend``): the parts where the pose put them, no exploded view made by itself. Then everything back to CAD.
2. **The window** – Fresing > Exploded views… opens a window of its own; Blender's orange selection outline is off in
   the main 3D view while it is open.
3. **Explode** – one click: a view in the list, the pieces moved.
4. **A click in the 3D view** – one click on a wheel picks what the app's click picks (the trolley, its sub-assembly)
   as the window's piece; the window stays open.
5. **A simulated drag** – Drag in the view, the mouse moved: at a frame in the middle of the drag ≥ 99 % of the
   piece's visible pixels are tinted towards the highlight colour and the other parts' pixels are unchanged
   (pictures without / with the tint and a mask in flat colours, as ``ui_test_colours.py``), and where the piece lies
   behind another part, that part's pixels do not change (task 0551b: the prototype's tint, drawn with the depth
   test off, fails here). The click keeps the move
   as the piece's row; the piece stands where the row says.
6. **Ctrl+Z** puts the drag back (row and place).
6b. **Task 0600 – the drag never holds the mouse.** Drag in the view pressed IN the function window: the drag runs in
   the main 3D view (a watcher in the window, nothing modal of the drag's own there), the button's row shows the hint
   line, the first move into the view does not jump the piece; "Keep in place" pressed in the window ends the drag
   first (kept, one undo step: Ctrl+Z undoes Keep, then the drag) and works; Esc pressed in the window puts the piece
   back and the window stays open. (b) A press on the piece straight in the 3D view and a drag drags it (release
   keeps, Ctrl+Z puts it back); the same press-drag on empty space drags nothing (box select as before).
7. **Save + reopen** – after a save the view still shows and the project is not "changed"; reopened, the view shows
   again at once (task 0551b); put away, the file holds the CAD places (places are derived); the window opened again:
   every place as before (< 1e-5 m). Closing the window puts the outline back.
8. **A merged sub-assembly** (imported as one object per sub-assembly, 0341) – a click picks it, Explode moves it as a
   whole, the window offers Import settings….

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/xv xvfb-run -a -s "-screen 0 1800x2600x24" blender \\
        -p 0 0 1800 2600 --app-template fresing_render --enable-event-simulate --python tools/ui_test_xviews.py
Pictures and the log go to $UITEST_OUT (default ~/fresing_ui_test_xviews). Use the screen of ci_real_app.py (1800 x 2600):
at 1800 x 1300 the check "tint stays behind" fails (the piece is drawn too small; task 0600 found it on main too).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "xviews",
    "checks": 44,
    "run": "app",
    "about": ('Real app: the Exploded views window (task 0480c) – an old exploded pose opens unchanged; the window '
              'opens with the selection outline off; Explode in one click; one click on a wheel picks its sub-assembly;'
              " a simulated drag tints >= 99 % of the piece's visible pixels mid-drag, the click keeps the move; Ctrl+Z"
              ' / redo; task 0600: Drag in the view pressed in the window runs in the main view, never holds the mouse,'
              ' any window button ends it (kept, one undo step), Esc puts back, press-and-drag on the piece in the '
              'view; Save + reopen = the same places; a merged sub-assembly moves whole (ui_test_xviews.py)'),
}

import importlib
import os
import shutil
import subprocess
import time
import traceback

import bpy
import numpy as np
from mathutils import Vector

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_xviews"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
# task 0551b (review 0551 #8): the old project is made by an older version – release 0.2.379, before exploded views:
# the test crane (Draft) with a pose made by the Poses box's Explode at 0.6 (``states.explode`` on the model's top),
# saved compressed. Projects of older formats go to tests/data/compat/ from the baseline on (empty until then).
OLD = os.path.join(os.path.dirname(MODEL), "xviews_old_pose_0.2.379.blend")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_xviews.log"), "w")
RESULTS = []
S = {}
STEPS = []
KEPT = {}

TINTED = 0.99              # share of the piece's visible pixels that must change towards the highlight colour
REST_MAX = 0.003           # share of the other parts' pixels that may change (edges)
PLACE = 1e-5               # metres


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def mod(name):
    import addon_utils
    pkg = next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)
    return importlib.import_module(pkg + "." + name)


def main_win():
    ops_setup = mod("blender.ops_setup")
    return next(w for w in bpy.context.window_manager.windows if not ops_setup.tab_of(w))


def ui():
    win = main_win()
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def step(fn):
    STEPS.append(fn)
    return fn


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


def xv():
    return mod("blender.xviews")


def st():
    return bpy.context.window_manager.fresing_xv


def grab_view(name):
    win, _area, region = ui()
    path = os.path.join(OUT, name)
    subprocess.run(["import", "-window", "root", "-crop",
                    f"{region.width}x{region.height}+{win.x + region.x}+{win.y + win.height - (region.y + region.height)}",
                    "+repage", path], check=False)
    return path


def grab_all(name):
    path = os.path.join(OUT, name)
    subprocess.run(["import", "-window", "root", path], check=False)
    return path


def pixels(path):
    raw = subprocess.run(["convert", path, "-depth", "8", "rgb:-"], capture_output=True).stdout
    w, h = map(int, subprocess.run(["identify", "-format", "%w %h", path], capture_output=True,
                                   text=True).stdout.split())
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3).astype(np.int16)


def erode(m, n):
    for _ in range(n):
        e = m.copy()
        e[1:, :] &= m[:-1, :]
        e[:-1, :] &= m[1:, :]
        e[:, 1:] &= m[:, :-1]
        e[:, :-1] &= m[:, 1:]
        m = e
    return m


def dilate(m, n):
    return ~erode(~m, n)


def one(name):
    key = mod("blender.build").PROP_NAME
    return sorted((o for o in bpy.context.scene.objects if o.get(key) == name), key=lambda o: o.name)[0]


def places():
    bpy.context.view_layer.update()
    return {o.get("fr_uid"): np.array(o.matrix_world) for o in bpy.context.scene.objects
            if o.get("fr_kind") in ("part", "assembly") and o.get("fr_uid")}


def diff(a, b):
    keys = set(a) & set(b)
    return max((float(np.abs(a[k] - b[k]).max()) for k in keys), default=0.0), len(keys)


def screen_xy(o):
    """Window coordinates of the middle of a part's visible mesh in the main 3D view."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    bpy.context.view_layer.update()
    _w, area, region = ui()
    me = o.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    c = Vector(co.reshape(-1, 3).mean(axis=0).tolist())
    p = location_3d_to_region_2d(region, area.spaces.active.region_3d, o.matrix_world @ c)
    return int(region.x + p.x), int(region.y + p.y)


def frame_on(objs, scale=1.0, rot=(1.13, 0.0, 0.70)):
    from mathutils import Euler
    bpy.context.view_layer.update()
    pts = []
    for o in objs:
        if o.type == "MESH":
            m = np.array(o.matrix_world)
            pts.append(np.array([c[:] for c in o.bound_box]) @ m[:3, :3].T + m[:3, 3])
    p = np.concatenate(pts)
    lo, hi = p.min(axis=0), p.max(axis=0)
    rv = ui()[1].spaces.active.region_3d
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler(rot).to_quaternion()
    rv.view_location = Vector(((lo + hi) / 2).tolist())
    rv.view_distance = float(np.linalg.norm(hi - lo)) * 1.25 * scale


def model_meshes():
    return [o for o in bpy.context.scene.objects if o.type == "MESH" and o.get("fr_kind") == "part"]


def event(t, v, x, y, **kw):
    main_win().event_simulate(type=t, value=v, x=x, y=y, **kw)


# ---------------------------------------------------------------------------
# 1 – start, an old project with an exploded pose
# ---------------------------------------------------------------------------

@step
def s_esc_press():
    event("ESC", "PRESS", 700, 500)
    return 0.3


@step
def s_esc_release():
    event("ESC", "RELEASE", 700, 500)
    return 0.5


@step
def s_start():
    sysp = bpy.context.preferences.system
    KEPT.update(overlap=sysp.use_region_overlap, scale=bpy.context.preferences.view.ui_scale, aa=sysp.viewport_aa)
    sysp.use_region_overlap = False
    bpy.context.preferences.view.ui_scale = 1.0
    sysp.viewport_aa = "OFF"
    mod("blender.workspaces").use_all(bpy.context.scene)
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    return 1.0


@step
def s_imported():
    if bpy.context.scene.fresing.model_count == 0:
        return "wait"
    S["cad"] = places()
    S["old_path"] = os.path.join(OUT, "old_pose.blend")       # (a copy: the test saves over what it opened)
    shutil.copyfile(OLD, S["old_path"])
    return 0.5


@step
def s_open_old():
    with override():
        bpy.ops.wm.open_mainfile(filepath=S["old_path"], load_ui=False)   # (its own screens: another window)
    return 1.5


@step
def s_old_opened():
    sc = bpy.context.scene
    opened = places()
    mod("blender.states").apply_pose(sc, "Exploded")
    d, n = diff(places(), opened)
    apart, _n = diff(opened, S["cad"])
    check("an old project with an exploded pose (made by 0.2.379) opens unchanged (its parts where the pose put them)",
          d < PLACE and n > 10 and apart > 0.05, f"{d:.2e} m over {n} pieces, {apart:.2f} m apart")
    check("…and no exploded view is made by itself", len(sc.fresing.exploded_views) == 0
          and "Exploded" in sc.fresing.poses, f"{len(sc.fresing.exploded_views)} views")
    mod("blender.states").reset_pose(sc)
    d, n = diff(places(), S["cad"])
    check("back to CAD (Poses > reset)", d < PLACE, f"{d:.2e} m")
    S["now_path"] = os.path.join(OUT, "old_pose_saved_now.blend")     # saved in this version and opened with its
    with override():                                                  # screens: the main window as the app makes it
        bpy.ops.wm.save_as_mainfile(filepath=S["now_path"])
        bpy.ops.wm.open_mainfile(filepath=S["now_path"])
    return 1.5


@step
def s_old_settled():
    _w, area, _r = ui()
    sp = area.spaces.active
    sp.show_region_ui = False
    ov = sp.overlay
    ov.show_floor = ov.show_axis_x = ov.show_axis_y = ov.show_text = ov.show_cursor = False
    sp.shading.type = "SOLID"
    S["outline_was"] = ov.show_outline_selected = True
    frame_on(model_meshes(), 1.45)
    redraw()
    return 0.5


# ---------------------------------------------------------------------------
# 2, 3 – the window, Explode
# ---------------------------------------------------------------------------

@step
def s_open_window():
    S["n_win"] = len(bpy.context.window_manager.windows)
    S["t_open"] = time.time()
    with override():
        r = bpy.ops.fresing.xv_window("INVOKE_DEFAULT")
    log("open window", r)
    return 0.5


@step
def s_window_open():
    fw = mod("blender.form_window")
    if not fw.is_open("fresing.xv_window"):
        return "wait"
    check("Fresing > Exploded views… opens a window of its own",
          len(bpy.context.window_manager.windows) == S["n_win"] + 1, f"{time.time() - S['t_open']:.1f} s")
    check("…and Blender's orange selection outline is off in the main 3D view while it is open",
          not ui()[1].spaces.active.overlay.show_outline_selected)
    t = time.perf_counter()
    with override():
        r = bpy.ops.fresing.xv_explode("EXEC_DEFAULT", True)
    S["explode_s"] = time.perf_counter() - t
    sc = bpy.context.scene
    S["exploded"] = places()
    d, _n = diff(S["exploded"], S["cad"])
    pieces = xv().STATS.get("show_pieces", 0)
    check("Explode in one click: a view in the list, the pieces moved",
          r == {"FINISHED"} and len(sc.fresing.exploded_views) == 1 and pieces >= 10 and d > 0.05,
          f"{pieces} pieces, {S['explode_s'] * 1000:.0f} ms, furthest {d:.2f} m")
    log("METRIC explode_ms", round(S["explode_s"] * 1000, 1))
    tro = one("TROLLEY.ASM")
    frame_on(xv()._piece_objects(tro, xv().model(sc)), 4.0, rot=(1.05, 0.0, 0.55))
    redraw()
    grab_all("01_exploded.png")
    return 0.8


# ---------------------------------------------------------------------------
# 4 – one click in the 3D view
# ---------------------------------------------------------------------------

@step
def s_click_move():
    S["xy"] = screen_xy(one("WHEEL"))
    log("wheel at", S["xy"])
    event("MOUSEMOVE", "NOTHING", *S["xy"])
    return 0.4


@step
def s_click_press():
    event("LEFTMOUSE", "PRESS", *S["xy"])
    return 0.1


@step
def s_click_release():
    event("LEFTMOUSE", "RELEASE", *S["xy"])
    return 0.8


@step
def s_clicked():
    sc = bpy.context.scene
    tro, uid = one("TROLLEY.ASM"), None
    uid = tro.get("fr_uid")
    check("one click on a wheel picks its sub-assembly (the app's click) as the window's piece",
          st().current == uid and "WHEEL" in (xv().name_of(xv().model(sc).by_uid.get(st().clicked)) or ""),
          f"current {st().current!r}, clicked {st().clicked!r}")
    check("…and the window stays open", mod("blender.form_window").is_open("fresing.xv_window")
          and len(bpy.context.window_manager.windows) == S["n_win"] + 1)
    S["explode_off"] = Vector(xv().current_offset(sc) or (0, 0, 0))
    return 0.3


# ---------------------------------------------------------------------------
# 5 – the drag, the tint at a frame in the middle of it
# ---------------------------------------------------------------------------

@step
def s_drag_start():
    xv().STATS["drag_steps"] = []
    with override():
        r = bpy.ops.fresing.xv_drag("INVOKE_DEFAULT")
    log("drag", r)
    S["drag_i"] = 0
    return 0.2


@step
def s_drag_moves():
    x, y = S["xy"]
    i = S["drag_i"]
    if i < 14:
        S["drag_i"] = i + 1
        event("MOUSEMOVE", "NOTHING", x + 3 * (i + 1), y + 2 * (i + 1))
        _i[0] -= 1
        return 0.06
    S["mid"] = places()
    tro = one("TROLLEY.ASM")
    S["mid_moved"] = float(np.abs(S["mid"][tro["fr_uid"]] - S["exploded"][tro["fr_uid"]]).max())
    check("the drag moves the piece while the mouse moves", S["mid_moved"] > 0.01, f"{S['mid_moved']:.3f} m")
    S["jobs"] = ["on", "off", "mask", "under_on", "under_off", "under_mask", "under_alone"]
    redraw()
    return 1.2


def _mask(on):
    sp = ui()[1].spaces.active
    sc = bpy.context.scene
    if on:
        S["shade"] = (sp.shading.light, sp.shading.color_type, sp.overlay.show_overlays)
        sp.shading.light, sp.shading.color_type, sp.overlay.show_overlays = "FLAT", "OBJECT", False
        piece = {o.name for o in xv()._piece_objects(one("TROLLEY.ASM"), xv().model(sc))}
        S["colour"] = {}
        for o in sc.objects:
            if o.type == "MESH":
                S["colour"][o.name] = tuple(o.color)
                o.color = (1, 0, 0, 1) if o.name in piece else (0, 0, 1, 1)
    else:
        sp.shading.light, sp.shading.color_type, sp.overlay.show_overlays = S["shade"]
        for n, c in S["colour"].items():
            sc.objects[n].color = c


def _alone(on):
    """Task 0551b (review 0551 #8): the piece alone in flat red, every other part hidden – where it lies behind
    another part. The study's prototype drew its tint with the depth test off, over the parts in front of the piece."""
    sc = bpy.context.scene
    if on:
        _mask(True)
        piece = {o.name for o in xv()._piece_objects(one("TROLLEY.ASM"), xv().model(sc))}
        S["hid"] = [o.name for o in sc.objects if o.type == "MESH" and o.name not in piece and o.visible_get()]
        for n in S["hid"]:
            sc.objects[n].hide_set(True)
    else:
        for n in S.pop("hid", []):
            sc.objects[n].hide_set(False)
        _mask(False)


def _under(on):
    """Task 0551b: the view from below, looking up at the dragged trolley through its boom (the boom in front of it)."""
    rv = ui()[1].spaces.active.region_3d
    if on:
        S["view_was"] = (rv.view_rotation.copy(), rv.view_location.copy(), rv.view_distance)
        tro = one("TROLLEY.ASM")
        bpy.context.view_layer.update()
        objs = [o for o in xv()._piece_objects(tro, xv().model(bpy.context.scene)) if o.type == "MESH"]
        p = np.concatenate([np.array([c[:] for c in o.bound_box]) @ np.array(o.matrix_world)[:3, :3].T
                            + np.array(o.matrix_world)[:3, 3] for o in objs])
        c = Vector(((p.min(axis=0) + p.max(axis=0)) / 2).tolist())
        d = Vector((0.25, -0.35, -1.0)).normalized()          # the eye below the boom, a little to the side
        rv.view_perspective = "PERSP"
        rv.view_rotation = (-d).to_track_quat("-Z", "Y")
        rv.view_location = c
        rv.view_distance = 3.0
    else:
        rv.view_rotation, rv.view_location, rv.view_distance = S.pop("view_was")


@step
def s_tint():
    if not S["jobs"]:
        return 0.1
    job = S["jobs"][0]
    if job.startswith("under_") and "view_was" not in S:
        _under(True)
    job = job.removeprefix("under_")
    if job == "off":
        S["cur"] = st().current
        st().current = ""                         # the overlay draws nothing: the plain picture
    elif job == "mask":
        _mask(True)
    elif job == "alone":
        S["cur"] = st().current
        st().current = ""                         # (no tint over the mask)
        _alone(True)
    redraw()
    return 1.0


@step
def s_tint_grab():
    name = S["jobs"].pop(0)
    grab_view(f"view_mid_drag_{name}.png")
    job = name.removeprefix("under_")
    if name == "on":
        full = grab_all("02_mid_drag.png")
        _guide_pictures(full)
    if job == "off":
        st().current = S["cur"]
    if job == "mask":
        _mask(False)
    if job == "alone":
        _alone(False)
        st().current = S["cur"]
    if name.startswith("under_") and not any(j.startswith("under_") for j in S["jobs"]):
        _under(False)
    if S["jobs"]:
        _i[0] -= 2
    redraw()
    return 0.6


def _guide_pictures(full):
    """GUIDE_OUT set: the guide's two pictures from the mid-drag screen – the window's page and the dragged trolley."""
    out = os.environ.get("GUIDE_OUT")
    fw = mod("blender.form_window").windows("fresing.xv_window")
    log("function window", [(w.x, w.y, w.width, w.height) for w in fw], "main", (main_win().x, main_win().y,
                                                                              main_win().width, main_win().height))
    if not out or not fw:
        return
    os.makedirs(out, exist_ok=True)
    w, mw = fw[0], main_win()
    top = mw.y + mw.height - (w.y + w.height)
    subprocess.run(["convert", full, "-crop", f"{w.width}x{min(w.height, 600)}+{w.x}+{top}", "+repage",
                    os.path.join(out, "xviews_window.png")], check=False)
    x, y = S["xy"]
    cx, cy = x + 30, mw.height - y - 10
    subprocess.run(["convert", full, "-crop", f"760x400+{max(0, cx - 380)}+{max(0, cy - 230)}", "+repage",
                    os.path.join(out, "xviews_drag.png")], check=False)


def _judge():
    m = pixels(os.path.join(OUT, "view_mid_drag_mask.png"))
    off = pixels(os.path.join(OUT, "view_mid_drag_off.png"))
    on = pixels(os.path.join(OUT, "view_mid_drag_on.png"))
    piece = erode((m[:, :, 0] > 200) & (m[:, :, 1] < 60) & (m[:, :, 2] < 60), 2)
    rest = erode((m[:, :, 2] > 200) & (m[:, :, 0] < 60) & (m[:, :, 1] < 60), 2)
    line = dilate((on[:, :, 0] > 200) & (on[:, :, 1] > 150) & (on[:, :, 2] < 90), 3)   # the yellow axis line
    piece, rest = piece & ~line, rest & ~line
    d = np.abs(on - off).sum(axis=2)
    tinted = float((d[piece] > 8).mean()) if piece.any() else 0.0
    changed = float((d[rest] > 8).mean()) if rest.any() else 1.0
    toward = 0.0
    if piece.any():
        h = np.array(mod("core.colours").rgb(mod("blender.app_colour").highlight_hex()), np.float64)
        toward = float((np.abs(on[piece] - h).sum(axis=1) < np.abs(off[piece] - h).sum(axis=1)).mean())
    log(f"METRIC tint_mid_drag {tinted:.4f} toward {toward:.4f} rest {changed:.4f} "
        f"({int(piece.sum())} piece px, {int(rest.sum())} other px)")
    check("mid-drag: the piece's visible pixels are tinted whole", tinted >= TINTED and toward >= TINTED
          and piece.sum() > 500, f"{tinted:.4f} changed, {toward:.4f} towards the highlight of {int(piece.sum())} px")
    check("mid-drag: the parts it does not move are unchanged", changed <= REST_MAX,
          f"{changed:.4f} of {int(rest.sum())} px")
    # task 0551b (review 0551 #8): where the piece lies BEHIND another part, that part's pixels stay as they are –
    # the study's prototype drew its tint with the depth test off, over the parts in front (fails here)
    a = pixels(os.path.join(OUT, "view_mid_drag_under_alone.png"))       # (seen from below, through the boom)
    m2 = pixels(os.path.join(OUT, "view_mid_drag_under_mask.png"))
    d2 = np.abs(pixels(os.path.join(OUT, "view_mid_drag_under_on.png"))
                - pixels(os.path.join(OUT, "view_mid_drag_under_off.png"))).sum(axis=2)
    rest2 = erode((m2[:, :, 2] > 200) & (m2[:, :, 0] < 60) & (m2[:, :, 1] < 60), 2)
    behind = erode((a[:, :, 0] > 200) & (a[:, :, 1] < 60) & (a[:, :, 2] < 60), 2) & rest2
    over = float((d2[behind] > 8).mean()) if behind.any() else 1.0
    log(f"METRIC tint_behind {over:.4f} ({int(behind.sum())} px of other parts in front of the piece)")
    check("mid-drag: the tint stays behind the parts in front of the piece", behind.sum() >= 200 and over <= REST_MAX,
          f"{over:.4f} of {int(behind.sum())} px changed")


@step
def s_drag_end():
    try:
        _judge()
    except Exception:
        check("mid-drag: judged", False, traceback.format_exc()[-300:])
    x, y = S["xy"]
    event("MOUSEMOVE", "NOTHING", x + 50, y + 33)
    return 0.3


@step
def s_drag_release_press():
    x, y = S["xy"]
    event("LEFTMOUSE", "PRESS", x + 50, y + 33)
    return 0.1


@step
def s_drag_release():
    x, y = S["xy"]
    event("LEFTMOUSE", "RELEASE", x + 50, y + 33)
    return 0.8


@step
def s_dragged():
    sc = bpy.context.scene
    tro = one("TROLLEY.ASM")
    v = xv().active_view(sc)
    r = xv().row_of(v, tro["fr_uid"])
    steps = xv().STATS.get("drag_steps", [])
    if steps:
        log("METRIC drag_step_ms_median", round(1000 * sorted(steps)[len(steps) // 2], 3), "steps", len(steps))
    log("METRIC release_ms", round(1000 * xv().STATS.get("release_s", 0.0), 3))
    ok = r is not None and (Vector(r.offset) - S["explode_off"]).length > 0.01
    S["row"] = tuple(r.offset) if r is not None else None
    bpy.context.view_layer.update()
    want = xv().world_at(tro, Vector(r.offset), 1.0) if r is not None else None
    d = float(np.abs(np.array(tro.matrix_world) - np.array(want)).max()) if want is not None else 1.0
    check("the click ends the drag and keeps the move as the piece's row; the piece stands there", ok and d < PLACE,
          f"row {S['row']}, place off by {d:.2e} m")
    S["dragged"] = places()
    grab_all("03_dragged.png")
    win, _area, region = ui()
    S["mid_xy"] = (region.x + region.width // 2, region.y + region.height // 2)
    event("MOUSEMOVE", "NOTHING", *S["mid_xy"])
    return 0.3


# ---------------------------------------------------------------------------
# 6 – Ctrl+Z
# ---------------------------------------------------------------------------

@step
def s_undo_press():
    event("Z", "PRESS", *S["mid_xy"], ctrl=True)
    return 0.1


@step
def s_undo_release():
    event("Z", "RELEASE", *S["mid_xy"], ctrl=True)
    return 1.0


@step
def s_undone():
    sc = bpy.context.scene
    tro = one("TROLLEY.ASM")
    v = xv().active_view(sc)
    r = xv().row_of(v, tro["fr_uid"]) if v is not None else None
    d, n = diff(places(), S["exploded"])
    check("Ctrl+Z puts the drag back: no row, every piece where Explode put it",
          v is not None and r is None and d < PLACE, f"row {tuple(r.offset) if r else None}, {d:.2e} m over {n}")
    with override():
        bpy.ops.ed.redo()
    return 1.0


@step
def s_redone():
    sc = bpy.context.scene
    r = xv().row_of(xv().active_view(sc), one("TROLLEY.ASM")["fr_uid"])
    d, _n = diff(places(), S["dragged"])
    check("…and redo brings it again", r is not None and d < PLACE, f"{d:.2e} m")
    X = xv()
    by = X.model(sc).by_uid
    ours = sum(1 for u in X._S["touched"] if by.get(u) is not None and X._ours(by[u], u))
    log("after redo: touched", len(X._S["touched"]), "ours", ours, "put", len(X._S["put"]))
    return 0.3


# ---------------------------------------------------------------------------
# 6b – task 0600: Drag in the view pressed IN the function window (no override: the cross-window path)
# ---------------------------------------------------------------------------

def fw_win():
    return mod("blender.form_window").windows("fresing.xv_window")[0]


def fw_page():
    import form_shots
    return form_shots.page(fw_win())


def grab_fw(name):
    """The function window's page (its toolbar region) as a picture."""
    w, mw = fw_win(), main_win()
    _a, r = fw_page()
    top = mw.y + mw.height - (w.y + r.y + r.height)
    path = os.path.join(OUT, name)
    subprocess.run(["import", "-window", "root", "-crop", f"{r.width}x{r.height}+{w.x + r.x}+{top}", "+repage", path],
                   check=False)
    return path


def fw_event(t, v, x, y, **kw):
    fw_win().event_simulate(type=t, value=v, x=x, y=y, **kw)


def modal_ops(win):
    out = []
    for op in win.modal_operators:
        try:
            out.append(op.bl_idname.lower())
        except (AttributeError, ReferenceError):
            pass
    return out


def tro_place():
    bpy.context.view_layer.update()
    return np.array(one("TROLLEY.ASM").matrix_world)


@step
def s_fw_shot_plain():
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    _a, r = fw_page()
    S["fw_tx"], S["fw_ty"] = r.x + r.width // 2, r.y + 40     # the page's empty bottom: no button there
    redraw()
    return 0.6


@step
def s_fw_shot_line():
    grab_fw("fw_page_plain.png")
    X = mod("blender.ops_xviews")
    S["dragging_was"] = X.dragging
    X.dragging = lambda: True                    # the row as it reads while a drag runs (to find the button's row)
    redraw()
    return 0.6


@step
def s_fw_find():
    grab_fw("fw_page_line.png")
    X = mod("blender.ops_xviews")
    X.dragging = S.pop("dragging_was")
    redraw()
    a, b = pixels(os.path.join(OUT, "fw_page_plain.png")), pixels(os.path.join(OUT, "fw_page_line.png"))
    rows = np.where(np.abs(a - b).sum(axis=2).max(axis=1) > 40)[0]
    _a, r = fw_page()
    if not len(rows):
        check("the Drag in the view button is found in the window", False)
        S["fw_btn"] = None
        return 0.3
    lo, hi = int(rows.min()), int(rows.max())
    S["fw_rows"] = (lo, hi)
    S["fw_btn"] = (r.x + r.width // 2, r.y + r.height - (lo + hi) // 2)
    S["fw_keep"] = (r.x + r.width * 3 // 4, r.y + r.height - (hi + 49))     # the row Reset this part · Keep in place
    #                                                     (two rows under the drag's, at UI scale 1)
    log("drag button rows", lo, hi, "event point", S["fw_btn"], "keep", S["fw_keep"])
    fw_event("MOUSEMOVE", "NOTHING", S["fw_tx"], S["fw_ty"])     # (the first click into a region only focuses it)
    fw_event("LEFTMOUSE", "PRESS", S["fw_tx"], S["fw_ty"])
    fw_event("LEFTMOUSE", "RELEASE", S["fw_tx"], S["fw_ty"])
    return 0.4


def _press_drag_button():
    S["fw_off0"] = Vector(xv().current_offset(bpy.context.scene) or (0, 0, 0))
    S["fw_before"] = tro_place()
    S["fw_view_before"] = places()
    fw_event("MOUSEMOVE", "NOTHING", S["fw_tx"], S["fw_ty"])      # (keys went to the main window since: the first
    fw_event("LEFTMOUSE", "PRESS", S["fw_tx"], S["fw_ty"])         # click into the window only focuses it)
    fw_event("LEFTMOUSE", "RELEASE", S["fw_tx"], S["fw_ty"])
    fw_event("MOUSEMOVE", "NOTHING", *S["fw_btn"])
    fw_event("LEFTMOUSE", "PRESS", *S["fw_btn"])
    fw_event("LEFTMOUSE", "RELEASE", *S["fw_btn"])


@step
def s_fw_press():
    if not S.get("fw_btn"):
        return 0.1
    xv().STATS["drag_steps"] = []
    _press_drag_button()
    return 0.6


@step
def s_fw_pressed():
    if not S.get("fw_btn"):
        return 0.1
    X = mod("blender.ops_xviews")
    check("task 0600: Drag in the view pressed in the window starts the drag in the main 3D view",
          X.dragging() and "fresing_ot_xv_drag" in modal_ops(main_win()), f"main: {modal_ops(main_win())}")
    check("…the window is watched (a press there ends the drag), nothing else runs there",
          modal_ops(fw_win()) == ["fresing_ot_xv_drag_watch"], f"window: {modal_ops(fw_win())}")
    redraw()
    return 0.5


@step
def s_fw_line_shot():
    if not S.get("fw_btn"):
        return 0.1
    grab_fw("fw_page_dragging.png")
    lo, hi = S["fw_rows"]
    a = pixels(os.path.join(OUT, "fw_page_dragging.png"))[lo:hi + 1]
    b = pixels(os.path.join(OUT, "fw_page_line.png"))[lo:hi + 1]
    same = float((np.abs(a - b).sum(axis=2) <= 24).mean())
    check("…and the window's row says what to do (Move to the 3D view and drag · click: keep · Esc / right-click: "
          "put back)", same >= 0.98, f"{same:.3f} of the row as expected")
    S["fw_p0"] = screen_xy(one("WHEEL"))
    event("MOUSEMOVE", "NOTHING", *S["fw_p0"])          # the mouse comes into the main 3D view
    return 0.4


@step
def s_fw_first_move():
    if not S.get("fw_btn"):
        return 0.1
    d = float(np.abs(tro_place() - S["fw_before"]).max())
    check("…the drag counts from where the mouse first moves in the 3D view (no jump)", d < PLACE, f"{d:.2e} m")
    x, y = S["fw_p0"]
    for i in range(1, 11):
        event("MOUSEMOVE", "NOTHING", x + 3 * i, y + 2 * i)
    return 0.6


@step
def s_fw_moved():
    if not S.get("fw_btn"):
        return 0.1
    d = float(np.abs(tro_place() - S["fw_before"]).max())
    S["fw_drawn"] = tro_place()
    check("…the mouse in the main 3D view moves the piece", d > 0.01, f"{d:.3f} m")
    fw_event("MOUSEMOVE", "NOTHING", *S["fw_keep"])        # back to the window: another of its buttons
    fw_event("LEFTMOUSE", "PRESS", *S["fw_keep"])
    fw_event("LEFTMOUSE", "RELEASE", *S["fw_keep"])
    S["t_wait"] = time.time()
    return 0.6


@step
def s_fw_kept():
    if not S.get("fw_btn"):
        return 0.1
    X = mod("blender.ops_xviews")
    left = modal_ops(main_win()) + modal_ops(fw_win())
    if (X.dragging() or left) and time.time() - S["t_wait"] < 5:
        return "wait"
    sc = bpy.context.scene
    r = xv().row_of(xv().active_view(sc), one("TROLLEY.ASM")["fr_uid"])
    moved = (Vector(r.offset) - S["fw_off0"]).length if r is not None else 0.0   # (Keep in place itself puts the
    check("…a press on another button of the window ends the drag first and keeps it (its row stores the move; "
          "Ctrl+Z below shows the place)", not X.dragging() and moved > 0.01, f"{moved:.3f} m")   # piece home)
    check("…and that button does its own thing (Keep in place)", r is not None and r.keep)
    check("…no handler, tint or drag state left", not left and xv()._S["drag"] is None, f"left {left}")
    check("…and the window stays open", mod("blender.form_window").is_open("fresing.xv_window"))
    S["mid_xy"] = (ui()[2].x + ui()[2].width // 2, ui()[2].y + ui()[2].height // 2)
    event("MOUSEMOVE", "NOTHING", *S["mid_xy"])
    return 0.3


@step
def s_fw_undo1():
    event("Z", "PRESS", *S["mid_xy"], ctrl=True)
    event("Z", "RELEASE", *S["mid_xy"], ctrl=True)
    return 1.0


@step
def s_fw_undo1_check():
    if not S.get("fw_btn"):
        return 0.1
    sc = bpy.context.scene
    r = xv().row_of(xv().active_view(sc), one("TROLLEY.ASM")["fr_uid"])
    d = float(np.abs(tro_place() - S["fw_drawn"]).max())
    check("…Ctrl+Z takes Keep in place back first (the drag's own undo step came before it)",
          r is not None and not r.keep and d < PLACE, f"keep {r.keep if r else None}, {d:.2e} m")
    event("Z", "PRESS", *S["mid_xy"], ctrl=True)
    event("Z", "RELEASE", *S["mid_xy"], ctrl=True)
    return 1.0


@step
def s_fw_undo2_check():
    if not S.get("fw_btn"):
        return 0.1
    d, n = diff(places(), S["fw_view_before"])
    check("…and Ctrl+Z again takes the drag back (one undo step)", d < PLACE, f"{d:.2e} m over {n}")
    _press_drag_button()                                 # Esc in the window puts it back
    return 0.6


@step
def s_esc_moves():
    if not S.get("fw_btn"):
        return 0.1
    x, y = S["fw_p0"] = screen_xy(one("WHEEL"))
    event("MOUSEMOVE", "NOTHING", x, y)
    for i in range(1, 9):
        event("MOUSEMOVE", "NOTHING", x + 3 * i, y + 2 * i)
    return 0.5


@step
def s_esc_in_window():
    if not S.get("fw_btn"):
        return 0.1
    d = float(np.abs(tro_place() - S["fw_before"]).max())
    check("Drag in the view again from the window: the piece moves", d > 0.01, f"{d:.3f} m")
    fw_event("MOUSEMOVE", "NOTHING", S["fw_tx"], S["fw_ty"])
    fw_event("ESC", "PRESS", S["fw_tx"], S["fw_ty"])
    fw_event("ESC", "RELEASE", S["fw_tx"], S["fw_ty"])
    S["t_wait"] = time.time()
    return 0.6


@step
def s_esc_back():
    if not S.get("fw_btn"):
        return 0.1
    X = mod("blender.ops_xviews")
    left = modal_ops(main_win()) + modal_ops(fw_win())
    if (X.dragging() or left) and time.time() - S["t_wait"] < 5:
        return "wait"
    d, n = diff(places(), S["fw_view_before"])
    check("Esc over the window puts the piece back (and leaves the window open)",
          d < PLACE and not X.dragging() and not left
          and mod("blender.form_window").is_open("fresing.xv_window"), f"{d:.2e} m over {n}, left {left}")
    _w, _a, region = ui()                               # (a click on empty space: the main window had lost
    S["empty_xy"] = (region.x + 30, region.y + 30)      # the keys to the window – the first click only focuses it)
    event("MOUSEMOVE", "NOTHING", *S["empty_xy"])
    event("LEFTMOUSE", "PRESS", *S["empty_xy"])
    event("LEFTMOUSE", "RELEASE", *S["empty_xy"])
    return 0.5


@step
def s_here_move():
    S["here_xy"] = screen_xy(one("WHEEL"))
    S["here_before"] = places()
    # Blender gives a CLICK_DRAG the modifiers of the last KEY press (simulated mouse presses do not refresh them): the
    # Ctrl+Z above would make this drag a Ctrl+drag. A plain Esc tap in the main view clears that, as a real hand does.
    event("ESC", "PRESS", *S["here_xy"])
    event("ESC", "RELEASE", *S["here_xy"])
    event("MOUSEMOVE", "NOTHING", *S["here_xy"])
    return 0.4


@step
def s_here_press():
    xv().STATS["drag_here"] = "no press-and-drag reached it"
    win, area, region = ui()
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
        tool = win.workspace.tools.from_space_view3d_mode("OBJECT", create=False)
    log("press-and-drag at", S["here_xy"], "piece", st().current, "tool", tool.idname if tool else None,
        "keys", mod("blender.ops_xviews").keys())
    event("LEFTMOUSE", "PRESS", *S["here_xy"])
    return 0.1


@step
def s_here_drag():
    x, y = S["here_xy"]
    for i in range(1, 13):
        event("MOUSEMOVE", "NOTHING", x + 3 * i, y + 2 * i)
    return 0.6


@step
def s_here_mid():
    X = mod("blender.ops_xviews")
    d = float(np.abs(tro_place() - S["here_before"][one("TROLLEY.ASM")["fr_uid"]]).max())
    check("task 0600 (b): a press on the piece in the 3D view and a drag drags it straight away (no button)",
          X.dragging() and d > 0.01, f"dragging {X.dragging()}, {d:.3f} m, {xv().STATS.get('drag_here')}")
    S["here_drawn"] = tro_place()
    x, y = S["here_xy"]
    event("LEFTMOUSE", "RELEASE", x + 36, y + 24)
    S["t_wait"] = time.time()
    return 0.6


@step
def s_here_released():
    X = mod("blender.ops_xviews")
    if X.dragging() and time.time() - S["t_wait"] < 5:
        return "wait"
    sc = bpy.context.scene
    r = xv().row_of(xv().active_view(sc), one("TROLLEY.ASM")["fr_uid"])
    d = float(np.abs(tro_place() - S["here_drawn"]).max())
    check("…releasing the mouse keeps it as the piece's row", not X.dragging() and r is not None and d < PLACE,
          f"{d:.2e} m")
    event("MOUSEMOVE", "NOTHING", *S["mid_xy"])
    event("Z", "PRESS", *S["mid_xy"], ctrl=True)
    event("Z", "RELEASE", *S["mid_xy"], ctrl=True)
    return 1.0


@step
def s_here_undone():
    d, n = diff(places(), S["here_before"])
    check("…Ctrl+Z takes it back (one undo step)", d < PLACE, f"{d:.2e} m over {n}")
    event("MOUSEMOVE", "NOTHING", *S["empty_xy"])          # a press-and-drag on empty space: Blender's own (a box)
    event("LEFTMOUSE", "PRESS", *S["empty_xy"])
    return 0.2


@step
def s_empty_drag():
    x, y = S["empty_xy"]
    for i in range(1, 8):
        event("MOUSEMOVE", "NOTHING", x + 8 * i, y + 6 * i)
    event("LEFTMOUSE", "RELEASE", x + 56, y + 42)
    return 0.6


@step
def s_empty_dragged():
    X = mod("blender.ops_xviews")
    d, _n = diff(places(), S["here_before"])
    check("…a press-and-drag on empty space drags nothing (Blender's own box select)", not X.dragging() and d < PLACE,
          f"{d:.2e} m")
    S["dragged"] = places()                              # (what the save below must keep)
    return 0.3


# ---------------------------------------------------------------------------
# 7 – save, reopen
# ---------------------------------------------------------------------------

@step
def s_save():
    S["path"] = os.path.join(OUT, "exploded_views.blend")
    with override():
        bpy.ops.wm.save_as_mainfile(filepath=S["path"])
    return 0.6


@step
def s_saved():
    d, _n = diff(places(), S["dragged"])
    check("after a save the view still shows (the pieces where they were)", d < PLACE, f"{d:.2e} m")
    check("…and the project does not count as changed", not bpy.data.is_dirty)
    with override():
        bpy.ops.wm.open_mainfile(filepath=S["path"])
    return 1.5


@step
def s_reopened():
    sc = bpy.context.scene
    d, n = diff(places(), S["dragged"])
    check("reopened: the view shown at save shows again at once (0550 row 2: no assembled crane until the window "
          "opens)", d < PLACE and xv().shown_now(sc), f"{d:.2e} m over {n}; {xv().STATS.get('load')}")
    xv().reset(sc)                              # put away: what the file itself holds
    d, n = diff(places(), S["cad"])
    check("the file holds the CAD places (an exploded view's places are worked out, not saved)", d < PLACE,
          f"{d:.2e} m over {n}")
    check("…and its view and the moved row", len(sc.fresing.exploded_views) == 1
          and xv().row_of(xv().active_view(sc), one("TROLLEY.ASM")["fr_uid"]) is not None)
    ui()[1].spaces.active.overlay.show_outline_selected = True     # (the screens this test's session saved come
    with override():                                                # back with it off: on, so its put-back shows)
        bpy.ops.fresing.xv_window("INVOKE_DEFAULT")
    return 1.0


@step
def s_reopened_window():
    if not mod("blender.form_window").is_open("fresing.xv_window"):
        return "wait"
    d, n = diff(places(), S["dragged"])
    check("reopened, the window shows the view again: every place as before", d < PLACE, f"{d:.2e} m over {n}")
    mod("blender.form_window").close("fresing.xv_window")
    return 1.0


@step
def s_closed():
    if mod("blender.form_window").is_open("fresing.xv_window"):
        return "wait"
    check("closing the window puts Blender's selection outline back",
          ui()[1].spaces.active.overlay.show_outline_selected)
    d, _n = diff(places(), S["dragged"])
    check("…and the view stays shown (a picture can be made)", d < PLACE, f"{d:.2e} m")
    return 0.5


# ---------------------------------------------------------------------------
# 8 – a merged sub-assembly
# ---------------------------------------------------------------------------

@step
def s_new_project():
    with override():
        bpy.ops.wm.read_homefile(app_template="fresing_render")
    return 1.5


@step
def s_import_merged():
    mod("blender.workspaces").use_all(bpy.context.scene)
    IS = mod("blender.import_settings")
    path = os.path.abspath(MODEL)
    data = IS.defaults()
    data.update({"picked": [], "paint_look_changed": False, "merge": True, "merge_level": 1})
    data["leave"] = IS.leave_of(data)
    IS.PENDING[IS.path_key(path)] = data
    with override():
        bpy.ops.fresing.import_step(filepath=path, quality="draft")
    return 1.0


@step
def s_merged_imported():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0:
        return "wait"
    merged = [o for o in sc.objects if o.get("fr_merged")]
    S["merged"] = merged[0].name if merged else ""
    check("the crane imported with one object per sub-assembly", bool(merged), f"{len(merged)} merged")
    if not merged:
        return 0.1
    _w, area, _r = ui()
    area.spaces.active.show_region_ui = False
    frame_on(model_meshes(), 1.45)
    with override():
        bpy.ops.fresing.xv_window("INVOKE_DEFAULT")
    return 1.0


@step
def s_merged_explode():
    if not S.get("merged"):
        return 0.1
    if not mod("blender.form_window").is_open("fresing.xv_window"):
        return "wait"
    with override():
        bpy.ops.fresing.xv_explode("EXEC_DEFAULT", True)
    sc = bpy.context.scene
    o = sc.objects[S["merged"]]
    S["merged_before"] = np.array(o.matrix_world)
    S["xy"] = screen_xy(o)
    event("MOUSEMOVE", "NOTHING", *S["xy"])
    return 0.4


@step
def s_merged_press():
    if S.get("merged"):
        event("LEFTMOUSE", "PRESS", *S["xy"])
    return 0.1


@step
def s_merged_release():
    if S.get("merged"):
        event("LEFTMOUSE", "RELEASE", *S["xy"])
    return 0.8


@step
def s_merged_clicked():
    if not S.get("merged"):
        return 0.1
    sc = bpy.context.scene
    o = sc.objects[S["merged"]]
    check("a click on a merged sub-assembly picks it (it is one object)", st().current == o.get("fr_uid"),
          f"current {st().current!r}")
    before = np.array(o.matrix_world)
    with override():
        st().z_mm = st().z_mm + 120.0                 # the window's Z mm field
    bpy.context.view_layer.update()
    after = np.array(o.matrix_world)
    moved = after[:3, 3] - before[:3, 3]
    check("…and moves as a whole (its own place, turn kept)", abs(moved[2] - 0.12) < 1e-4
          and np.abs(after[:3, :3] - before[:3, :3]).max() < 1e-6, f"moved {moved.round(4)}")
    S["merged_after"] = after
    redraw()
    grab_all("04_merged.png")
    win, _area, region = ui()
    S["mid_xy"] = (region.x + region.width // 2, region.y + region.height // 2)
    event("MOUSEMOVE", "NOTHING", *S["mid_xy"])
    return 0.6


@step
def s_mm_undo_press():
    if S.get("merged"):
        event("Z", "PRESS", *S["mid_xy"], ctrl=True)
    return 0.1


@step
def s_mm_undo_release():
    if S.get("merged"):
        event("Z", "RELEASE", *S["mid_xy"], ctrl=True)
    return 1.0


@step
def s_mm_undone():
    if not S.get("merged"):
        return 0.1
    bpy.context.view_layer.update()
    o = bpy.context.scene.objects[S["merged"]]
    d = float(np.abs(np.array(o.matrix_world) - S["merged_before"]).max())
    check("Ctrl+Z puts back a distance typed in the window's mm field", d < PLACE, f"{d:.2e} m")
    return 0.3


@step
def s_finish():
    try:
        mod("blender.form_window").close("fresing.xv_window")
    except Exception:  # noqa: BLE001
        pass
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    if KEPT:
        sysp = bpy.context.preferences.system
        sysp.use_region_overlap = KEPT["overlap"]
        bpy.context.preferences.view.ui_scale = KEPT["scale"]
        sysp.viewport_aa = KEPT["aa"]
    bpy.ops.wm.quit_blender()
    return None


_i = [0]
_w = [0.0]


def driver():
    if _i[0] >= len(STEPS):
        return None
    fn = STEPS[_i[0]]
    try:
        r = fn()
    except Exception:
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "wait":
        if not _w[0]:
            _w[0] = time.time()
        if time.time() - _w[0] > 120:
            check(fn.__name__ + " timeout", False)
            _i[0] += 1
            _w[0] = 0.0
        return 1.0
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
