"""Real-app test, task 0810: Ctrl+Z and Ctrl+Shift+Z after a model update in a project with milling (crash hunt 0724 F7).

"Milling a slot" → Update model with the same file → add a camera → Ctrl+Z twice → Ctrl+Shift+Z stopped the app: the
milling's live update (a timer after the last undo step) had taken the chip shapes out of their collection and made them
again; the redo kept the collection as it was in memory, pointing at objects it had freed. Tool changes, coolant and a
4th axis did the same once their chips were on. This test makes those Learning hub projects with the app's own builder
in a background Blender, runs the sequence with real Ctrl+Z / Ctrl+Shift+Z keys – one of them while the animation plays
–, checks after every undo that every pointer names a datablock of the project, and at the end that the cut and the chips
show as before.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1200x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_mill_undo.py
ui_test_mill_undo.log goes to $UITEST_OUT (default ~/fresing_ui_test_mill_undo).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "millundo",
    "checks": 28,
    "run": "app",
    "about": ('Real app: crash hunt 0724 F7 – "Milling a slot" three times, tool changes, coolant (while it plays) and '
              'the 4th axis with chips: Update model, a camera, Ctrl+Z x2, Ctrl+Shift+Z x2, Ctrl+Z x3, Ctrl+Shift+Z x3: '
              'no crash, no pointer outside the project, the cut and the chips as before (ui_test_mill_undo.py)'),
}

import os
import subprocess
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_mill_undo"))
TOUR = os.path.join(OUT, "tour")
ROUNDS = 3
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_mill_undo.log"), "w")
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
    for col in list(bpy.data.collections) + [sc.collection for sc in bpy.data.scenes]:
        bad += [f"{col.name}.objects" for ob in col.objects if ob.as_pointer() not in valid]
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


def open_project(path):
    with override():
        bpy.ops.wm.open_mainfile(filepath=path, load_ui=True)


def update_same_file(step):
    """The Update model button with the same file; returns when it has begun."""
    sc = bpy.context.scene
    root = next(o for o in sc.objects if o.get("fr_cache") and not o.parent)
    path = os.path.join(os.path.dirname(mod("blender.tour").__file__), "..", "data", step)
    sc.fresing.last_message = "-"
    with override():
        return bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=path, update_root=root.name,
                                           quality=str(root.get("fr_quality", "normal")))


def updated():
    m = bpy.context.scene.fresing.last_message
    return m != "-" and "eading" not in m and not any(
        "import" in w.bl_idname for w in bpy.context.window.modal_operators)


def drawn(f):
    """(triangles of the milled block, chips shown) at frame ``f``."""
    sc = bpy.context.scene
    sc.frame_set(f)
    return len(sc.fresing.milling.cut_mesh.polygons), mod("blender.chips").runtime(sc).get("count", 0)


def play():
    with override():
        bpy.ops.screen.animation_play()


def sequence(label, path, step, playing=False):
    """The crash hunt's steps on one project: 4 checks."""
    open_project(path)
    yield 2.0
    sc = bpy.context.scene
    ms = sc.fresing.milling
    if ms.chips == "NONE":
        ms.chips = "FEW"
    if not bpy.data.actions:                            # these projects open unbuilt: nothing would be cut
        with override():
            bpy.ops.fresing.anim_build("EXEC_DEFAULT", True)
        yield 0.5
    t0 = time.time()
    while time.time() - t0 < 30 and not (mod("blender.chips").runtime(sc).get("bake") and ms.path_sig):
        yield 0.3
    yield 0.5
    mid = next((f for f in range(sc.frame_start, sc.frame_end + 1, 5) if drawn(f)[1] > 20), sc.frame_end)
    before = drawn(mid)
    sc.frame_set(sc.frame_start)
    yield 0.6
    push()                                              # the step Ctrl+Z comes back to: the chips are in it
    yield 0.2
    if playing:
        play()
        yield 0.8
    log(label, "Update model", update_same_file(step))
    t0 = time.time()
    while time.time() - t0 < 60 and not updated():
        yield 0.3
    yield 1.0
    with override():
        bpy.ops.fresing.camera_add("EXEC_DEFAULT", True)
    yield 1.0
    # these waits are the test: the milling's timer (0.3 s) runs between the undos
    for n, keys in enumerate((((2, False), (2, True)), ((3, False), (3, True)))):
        for count, redo in keys:
            for _ in range(count):
                key("Z", ctrl=True, shift=redo)
                yield 0.5
        why = walk_ok()
        what = f"Ctrl+Z x{n + 2}, Ctrl+Shift+Z x{n + 2}" + (" while it plays" if playing else "")
        check(f"{label}: {what} after Update model: no crash, every pointer in the project", not why, why)
    if playing and bpy.context.screen.is_animation_playing:
        play()
        yield 0.3
    for _ in range(2):
        key("Z", ctrl=True)                             # before the update again
        yield 0.8
    yield 1.0
    why = walk_ok()
    check(f"{label}: before the update again: every pointer in the project", not why, why)
    after = drawn(mid)
    yield 0.2
    check(f"{label}: the cut and the chips show as before (frame {mid})",
          before[0] > 12 and before[1] > 0 and after[0] == before[0] and abs(after[1] - before[1]) <= 0.1 * before[1],
          f"triangles, chips {before} -> {after}")


def steps():
    """The test as a generator: each yield = seconds to let the app run before the next step."""
    key("ESC")                                          # closes the splash screen
    yield 1.0
    log("extension", pkg())
    launcher = os.path.join(os.path.dirname(mod("pccheck").__file__), "launcher.py")
    sets = (("mill", "test_mill.step"), ("tools", "test_mill.step"), ("coolant", "test_mill.step"),
            ("rotary4", "test_4axis.step"))
    procs = []
    for pair in (sets[:2], sets[2:]):                   # two builders side by side
        out = os.path.join(TOUR, pair[0][0])
        tlog = open(os.path.join(OUT, f"tour_build_{pair[0][0]}.log"), "w")
        procs.append(subprocess.Popen(
            [bpy.app.binary_path, "--background", "--python", launcher, "--", "tourbuild", out,
             "only=" + ",".join(s for s, _f in pair)], stdout=tlog, stderr=subprocess.STDOUT,
            env=dict(os.environ, FRESING_NO_WELCOME="1")))
    t0 = time.time()
    while any(p.poll() is None for p in procs) and time.time() - t0 < 300:
        yield 1.0
    import importlib
    tour = mod("blender.tour")
    version = importlib.import_module(pkg()).__version__
    paths = {s: tour.set_path(os.path.join(TOUR, pair[0][0]), version, s)
             for pair in (sets[:2], sets[2:]) for s, _f in pair}
    for s, _f in sets:
        check(f"the Learning hub project {s} is made", os.path.isfile(paths[s]))
    if not all(os.path.isfile(p) for p in paths.values()):
        return
    for k in range(ROUNDS):
        yield from sequence(f"Milling a slot, round {k + 1}", paths["mill"], "test_mill.step")
    yield from sequence("Tool changes", paths["tools"], "test_mill.step")
    yield from sequence("Coolant", paths["coolant"], "test_mill.step", playing=True)
    yield from sequence("4th axis", paths["rotary4"], "test_4axis.step")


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
