"""Real-app test, task 0682: Ctrl+Z and Ctrl+Shift+Z after the live hose and cable update (crash hunt 0670 C3, C4).

0670 found two ways to stop the app on today's Learning hub: Shape the route (4 Motion > Hoses) → two clicks on parts →
Ctrl+Z (3 / 3 crashes), and the crane set-up's Save → Ctrl+Z → Ctrl+Shift+Z (2 crashes + 1 hang of 3). Both times the
hoses' or cables' live update had given its shapes object a NEW mesh after the last undo step; the undo kept the object
as it was in memory, pointing at a mesh it had freed. Since 0682 the shapes meshes are rewritten in place and nothing is
written while an undo loads. This test makes the two Learning hub projects ("Hoses and a cable", "Set up a crane from a
STEP") with the app's own builder in a background Blender, then runs 0670's two sequences three times each, with real
Ctrl+Z / Ctrl+Shift+Z keys, and checks after every undo that every object's data, parent, material and modifier object
is a datablock of the project. Finally a hose still follows its end live.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1200x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_live_undo.py
ui_test_live_undo.log goes to $UITEST_OUT (default ~/fresing_ui_test_live_undo).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "liveundo",
    "checks": 21,
    "run": "app",
    "about": ('Real app: crash hunt 0670 C3 / C4 three times each – Shape the route, two clicks, Ctrl+Z, Ctrl+Shift+Z, '
              'Esc, Ctrl+Z x3, Ctrl+Shift+Z x3 on "Hoses and a cable"; the crane set-up\'s Save, Ctrl+Z, Ctrl+Shift+Z, '
              'Ctrl+Z x2, Ctrl+Shift+Z x2 on "Set up a crane from a STEP": no crash, no pointer outside the project, the '
              'hoses still follow (ui_test_live_undo.py)'),
}

import os
import subprocess
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_live_undo"))
TOUR = os.path.join(OUT, "tour")
ROUNDS = 3
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_live_undo.log"), "w")
RESULTS = []


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def mod(name):
    import importlib
    return importlib.import_module(pkg() + "." + name)


def main_view():
    win = bpy.context.window_manager.windows[0]
    areas = [a for a in win.screen.areas if a.type == "VIEW_3D"]
    if not areas:
        return win, None, None
    area = max(areas, key=lambda a: a.width * a.height)
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = main_view()
    if area is None:
        return bpy.context.temp_override(window=win, screen=win.screen)
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region)


def key(type_, ctrl=False, shift=False):
    """A key as the user presses it, with the mouse over the 3D view (Ctrl+Z = Blender's own undo key)."""
    win, area, region = main_view()
    x, y = (region.x + region.width // 2, region.y + region.height // 2) if region else (400, 400)
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    if ctrl:
        win.event_simulate(type="LEFT_CTRL", value="PRESS", x=x, y=y)
    if shift:
        win.event_simulate(type="LEFT_SHIFT", value="PRESS", x=x, y=y, ctrl=ctrl)
    win.event_simulate(type=type_, value="PRESS", x=x, y=y, ctrl=ctrl, shift=shift)
    win.event_simulate(type=type_, value="RELEASE", x=x, y=y, ctrl=ctrl, shift=shift)
    if shift:
        win.event_simulate(type="LEFT_SHIFT", value="RELEASE", x=x, y=y, ctrl=ctrl)
    if ctrl:
        win.event_simulate(type="LEFT_CTRL", value="RELEASE", x=x, y=y)


def click_part(n):
    """A left click on the middle of the n-th visible part (by name) as seen in the 3D view (0670's click)."""
    from bpy_extras import view3d_utils
    from mathutils import Vector
    win, area, region = main_view()
    if region is None:
        return "no view"
    rv3d = area.spaces.active.region_3d
    parts = sorted((o for o in bpy.context.scene.objects if o.type == "MESH" and o.get("fr_name") and o.visible_get()),
                   key=lambda o: o.name)
    for k in range(len(parts)):
        ob = parts[(n + k) % len(parts)]
        c = sum((ob.matrix_world @ Vector(b) for b in ob.bound_box), Vector()) / 8
        p = view3d_utils.location_3d_to_region_2d(region, rv3d, c)
        if p is None or not (5 < p.x < region.width - 5 and 5 < p.y < region.height - 5):
            continue
        x, y = int(region.x + p.x), int(region.y + p.y)
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
        win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
        win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)
        return ob.get("fr_name")
    return "no part on screen"


def select_a_part():
    vl = bpy.context.view_layer
    if vl.objects.active and vl.objects.active.select_get():
        return
    for ob in bpy.context.scene.objects:
        if ob.type == "MESH" and ob.get("fr_name") and ob.visible_get():
            try:
                ob.select_set(True)
                vl.objects.active = ob
                return
            except RuntimeError:
                continue


def push():
    """A user's click on a part: selected, one undo step (0670's "push")."""
    select_a_part()
    with override():
        bpy.ops.ed.undo_push(message="Select (test)")


def dangling() -> list:
    """Pointers of objects that name no datablock of the project (read as numbers only, never followed): what an
    undo that freed a mesh under an object leaves (0670's "diag")."""
    valid = set()
    for attr in ("objects", "meshes", "materials", "node_groups", "collections", "actions", "cameras", "lights",
                 "curves", "images", "worlds", "scenes", "texts"):
        valid.update(i.as_pointer() for i in getattr(bpy.data, attr))
    bad = []
    for ob in bpy.data.objects:
        for what, idb in (("data", ob.data), ("parent", ob.parent)):
            if idb is not None and idb.as_pointer() not in valid:
                bad.append(f"{ob.name}.{what}")
        for i, sl in enumerate(ob.material_slots):
            if sl.material is not None and sl.material.as_pointer() not in valid:
                bad.append(f"{ob.name}.slot{i}")
        for m in ob.modifiers:
            if m.type == "NODES" and m.node_group is not None and m.node_group.as_pointer() not in valid:
                bad.append(f"{ob.name}.{m.name}.tree")
    return bad


def walk_ok() -> str:
    """Every ID pointer followed (bpy.data.user_map) and the window drawn: '' or what went wrong."""
    bad = dangling()
    if bad:
        return "outside the project: " + ", ".join(bad[:6])
    bpy.data.user_map()
    with override():
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
    return ""


def shapes_points():
    """The hoses' one-moment shapes (points) as a tuple, or None."""
    sh = mod("blender.flex")._shapes(bpy.context.scene)
    if sh is None or sh.data is None:
        return None
    me = sh.data
    co = [0.0] * (3 * len(me.vertices))
    me.vertices.foreach_get("co", co)
    return tuple(round(v, 6) for v in co)


def open_project(path):
    with override():
        bpy.ops.wm.open_mainfile(filepath=path, load_ui=True)


def steps():
    """The test as a generator: each yield = seconds to let the app run before the next step."""
    key("ESC")                                          # closes the splash screen
    yield 1.0
    log("extension", pkg())
    launcher = os.path.join(os.path.dirname(mod("pccheck").__file__), "launcher.py")
    tlog = open(os.path.join(OUT, "tour_build.log"), "w")
    proc = subprocess.Popen([bpy.app.binary_path, "--background", "--python", launcher, "--", "tourbuild", TOUR,
                             "only=hoses,crane_setup"], stdout=tlog, stderr=subprocess.STDOUT,
                            env=dict(os.environ, FRESING_NO_WELCOME="1"))
    t0 = time.time()
    while proc.poll() is None and time.time() - t0 < 400:
        yield 1.0
    tlog.close()
    tour = mod("blender.tour")
    import importlib
    version = importlib.import_module(pkg()).__version__
    hoses = tour.set_path(TOUR, version, "hoses")
    crane = tour.set_path(TOUR, version, "crane_setup")
    check("the two Learning hub projects are made", proc.returncode == 0 and os.path.isfile(hoses)
          and os.path.isfile(crane), f"exit {proc.returncode}")
    if not (os.path.isfile(hoses) and os.path.isfile(crane)):
        return

    # C3: Shape the route → two clicks → Ctrl+Z → Ctrl+Shift+Z → Esc ×2 → Ctrl+Z ×3 → Ctrl+Shift+Z ×3
    for k in range(ROUNDS):
        open_project(hoses)
        yield 1.5
        push()
        yield 0.1
        select_a_part()
        with override():
            res = bpy.ops.fresing.flex_route("INVOKE_DEFAULT", True)
        log(f"round {k + 1}: Shape the route", res)
        yield 1.0
        log("click", click_part(0))
        yield 0.6
        log("click", click_part(1))
        yield 0.6
        key("Z", ctrl=True)
        yield 0.8
        why = walk_ok()
        check(f"hoses, round {k + 1}: Ctrl+Z after Shape the route + two clicks: no crash, every pointer in the "
              "project", not why, why)
        key("Z", ctrl=True, shift=True)
        yield 0.5
        key("ESC")
        yield 0.5
        key("ESC")
        yield 0.5
        for _ in range(3):
            key("Z", ctrl=True)
            yield 0.5
        for _ in range(3):
            key("Z", ctrl=True, shift=True)
            yield 0.5
        why = walk_ok()
        check(f"hoses, round {k + 1}: Ctrl+Z x3, Ctrl+Shift+Z x3: no crash, every pointer in the project", not why, why)
        flex = mod("blender.flex")
        check(f"hoses, round {k + 1}: no undo is left 'loading'", not flex.undoing())
        sh = flex._shapes(bpy.context.scene)
        check(f"hoses, round {k + 1}: the shapes object has its mesh", sh is not None and sh.data is not None
              and sh.data.name in bpy.data.meshes)

    # the hoses still follow their ends live after all that
    sc = bpy.context.scene
    joints = mod("blender.joints")
    j = joints.find(sc, "Luff") or (sc.fresing.joints[0] if len(sc.fresing.joints) else None)
    before = shapes_points()
    if j is not None:
        joints.set_value(j, float(joints.get_value(j)) + 0.15)
        bpy.context.view_layer.update()
    yield 1.0
    check("a hose still follows its end live after the undos", j is not None and before is not None
          and shapes_points() not in (None, before), "no joint" if j is None else "")

    # C4: the crane set-up's Save → Ctrl+Z → Ctrl+Shift+Z → Ctrl+Z ×2 → Ctrl+Shift+Z ×2
    for k in range(ROUNDS):
        open_project(crane)
        yield 1.5
        push()
        yield 0.1
        select_a_part()
        with override():
            try:
                res = bpy.ops.fresing.crane_save("EXEC_DEFAULT", True)
            except RuntimeError as exc:
                res = str(exc).strip().splitlines()[-1][:200]
        log(f"round {k + 1}: crane Save", res)
        yield 1.0
        key("Z", ctrl=True)
        yield 0.8
        why = walk_ok()
        check(f"crane, round {k + 1}: Ctrl+Z after Save: no crash, every pointer in the project", not why, why)
        key("Z", ctrl=True, shift=True)
        yield 0.8
        for _ in range(2):
            key("Z", ctrl=True)
            yield 0.5
        for _ in range(2):
            key("Z", ctrl=True, shift=True)
            yield 0.5
        why = walk_ok()
        check(f"crane, round {k + 1}: Ctrl+Shift+Z, Ctrl+Z x2, Ctrl+Shift+Z x2: no crash, every pointer in the "
              "project", not why, why)
    check("Blender is still running", True)


_gen = steps()


def driver():
    try:
        return next(_gen)
    except StopIteration:
        pass
    except Exception:
        log("ERROR in steps", traceback.format_exc())
        check("steps", False, "exception")
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
