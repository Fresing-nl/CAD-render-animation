"""Real-app test, "Use the new Fresing looks" (task 0359).

A project made with the built-in looks (a group with the marine look, a plain group, the Product studio light, a camera),
then 0354's made-up test pack put beside it: Fresing > Use the new Fresing looks… opens a function window with the list
of what changes and – from a background Blender working on a copy – two small Draft pictures, now and with the new
looks; Cancel (Esc over the window) changes nothing; opened again, Return (its OK) makes a backup and changes the
project; Ctrl+Z gives the old looks back in one step. The Client view refuses it. Guide picture when GUIDE_OUT is set.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        -p 0 0 1800 1200 --python tools/ui_test_use_new_looks.py
Screenshots and ui_test_use_new_looks.log go to $UITEST_OUT (default ~/fresing_ui_test_use_new_looks).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "uselooks",
    "checks": 21,
    "run": "app",
    "about": ('Real app: Use the new Fresing looks (task 0359) – a project made with the built-in looks, the test pack '
              "put beside it: the window's list and its two Draft pictures from a background Blender on a copy, Esc = "
              'Cancel changes nothing, Return = OK makes a backup and changes the group and the world, Ctrl+Z gives the'
              ' old looks back, not in the Client view (ui_test_use_new_looks.py)'),
}

import os
import subprocess
import sys
import tempfile
import time
import traceback

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import form_shots  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_use_new_looks"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_use_new_looks.log"), "w")
RESULTS = []
S = {}
TMP = tempfile.mkdtemp(prefix="fr_looks é ")
OP = "fresing.assets_use_new"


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
    return importlib.import_module(pkg() + ("." + name if name else ""))


def fw():
    return mod("blender.form_window")


def main_win():
    sm = mod("blender.ops_setup")
    return next(w for w in bpy.context.window_manager.windows if not sm.tab_of(w))


def view():
    win = main_win()
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def invoke():
    with override():
        return bpy.ops.fresing.assets_use_new("INVOKE_DEFAULT")


def shot(name):
    path = os.path.join(OUT, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    return path


def redraw():
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            area.tag_redraw()


def wins():
    return fw().windows(OP)


def hull():
    m = mod("blender.materials")
    return bpy.data.materials.get(m.material_name("Hull"))


def uses_pack(mat):
    return any(getattr(getattr(n, "node_tree", None), "name", "") == "FRP paint_marine_growth"
               for n in mat.node_tree.nodes)


def looks():
    """What the change touches: the Hull material's node groups, the world's pictures, the project's source."""
    sc = bpy.context.scene
    world = sorted(n.image.name for n in sc.world.node_tree.nodes if getattr(n, "image", None) is not None)
    groups = sorted(getattr(getattr(n, "node_tree", None), "name", "") for n in hull().node_tree.nodes)
    return (tuple(groups), tuple(world), sc.fresing.assets_source, sc.fresing.assets_version,
            len(bpy.data.materials), len(bpy.data.node_groups), len(bpy.data.images))


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


def wait_until(name, cond, seconds=30.0):
    def fn():
        if "t_wait" not in S:
            S["t_wait"] = time.time()
        try:
            ok = cond()
        except Exception:  # noqa: BLE001
            ok = False
        if ok or time.time() - S["t_wait"] > seconds:
            check(name, ok, f"{time.time() - S.pop('t_wait'):.1f} s")
            return 0.3
        redraw()
        return "again"
    fn.__name__ = "wait_" + name[:30].replace(" ", "_")
    STEPS.append(fn)


@step
def s_start():
    check("the extension is on", pkg() is not None)
    win, area, _r = view()
    win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)     # the splash swallows keys
    win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
    ap, assets = mod("core.assets_pack"), mod("blender.assets")
    S["none"] = os.path.join(TMP, "no pack")
    os.makedirs(S["none"])
    os.environ[ap.ENV] = S["none"]                  # the project is made with no pack on the PC
    assets.forget()
    sc = bpy.context.scene
    s = sc.fresing
    materials, world = mod("blender.materials"), mod("blender.world")
    for i, (name, mid, col) in enumerate((("Hull", "paint_marine_growth", "RAL 3000"), ("Deck", "paint_satin", "RAL 7035"))):
        g = s.groups.add()
        g.name, g.material, g.color, g.wear = name, mid, col, 0.25
        me = bpy.data.meshes.new(name)
        x = 1.0 * i
        me.from_pydata([(x - .4, -.4, 0), (x + .4, -.4, 0), (x + .4, .4, 0), (x - .4, .4, 0), (x, 0, .8)], [],
                       [(0, 1, 2, 3), (0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])
        me.materials.append(materials.group_material(g))
        ob = bpy.data.objects.new(name, me)
        sc.collection.objects.link(ob)
    s.lighting = "PRODUCT"
    world.apply(sc, s)
    from mathutils import Vector
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    cam.location = Vector((0.6, -3.0, 1.8))
    cam.rotation_euler = (Vector((0.6, 0, 0.3)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam
    S["path"] = os.path.join(TMP, "code project.blend")
    with override():
        bpy.ops.wm.save_as_mainfile(filepath=S["path"])
    check("a project made with no pack uses the built-in looks", assets.source(sc) == "code")
    tp = mod("pccheck.assets_test_pack")
    S["pack"] = os.path.join(TMP, "pack", ap.FOLDER)
    tp.make(S["pack"], "1.0.0")
    os.environ[ap.ENV] = S["pack"]                  # now a pack is on this PC
    assets.forget()
    S["before"] = looks()
    with override():
        bpy.ops.ed.undo_push(message="The project as the user left it")   # (made by this script: no step of its own)
    return 0.5


@step
def s_nothing_by_itself():
    assets, ops_assets = mod("blender.assets"), mod("blender.ops_assets")
    check("the pack being there changed no look", looks() == S["before"])
    check("3 Looks offers it in one line", ops_assets.offered(bpy.context.scene) == mod("core.assets_use").HINT)
    check("it is offered", ops_assets.why_not(bpy.context) == "", ops_assets.why_not(bpy.context))
    r = invoke()
    check("Fresing > Use the new Fresing looks… opens", r == {"FINISHED"}, str(r))
    del assets
    return 0.5


wait_until("the window opens", lambda: form_shots.ready_one(wins()))
wait_until("the two pictures come from the background Blender",
           lambda: mod("blender.ops_assets").PICTURES["state"] in ("done", "failed"), 120)


@step
def s_window():
    ops_assets = mod("blender.ops_assets")
    p = ops_assets.PICTURES
    check("the two pictures are there", p["state"] == "done" and p["now"] and p["after"],
          f"{p['state']} {p.get('text')} {p.get('result')}")
    res = p.get("result") or {}
    log(f"pictures: {p.get('seconds')} s in all, the background Blender {res.get('seconds')} s "
        f"(opened {res.get('t_open')} s, first picture at {res.get('t_now')} s)")
    rows = fw()._FORMS.get(OP, {}).get("extra", {}).get("rows") or []
    check("the list names the groups and the world", [r.text for r in rows] ==       # task 0360: Deck's paint too
          ["Groups (2): Hull, Deck", "World (1): Light product studio"], str([r.text for r in rows]))
    check("nothing changed while the window is open", looks() == S["before"])
    redraw()
    return 1.0


@step
def s_shot():
    path = shot("01_window")
    win = wins()[0]
    out = os.environ.get("GUIDE_OUT")
    form_shots.crop(path, win, os.path.join(out, "use_new_looks.png") if out else os.path.join(OUT, "use_new_looks.png"))
    form_shots.key(win, "ESC")                       # Cancel
    return 1.0


wait_until("Cancel closes the window", lambda: not wins(), 8)


@step
def s_cancelled():
    ops_assets = mod("blender.ops_assets")
    check("Cancel changed nothing", looks() == S["before"], f"{looks()} != {S['before']}")
    check("… and the copy and its pictures are gone", not ops_assets.PICTURES["folder"]
          or not os.path.isdir(ops_assets.PICTURES["folder"]))
    invoke()
    return 0.5


wait_until("opened again", lambda: form_shots.ready_one(wins()))


@step
def s_ok():
    S["t_ok"] = time.time()
    form_shots.key(wins()[0], "RET")                 # Return over the window = OK
    return 1.0


wait_until("OK closes the window", lambda: not wins(), 20)


@step
def s_done():
    ops_assets, assets = mod("blender.ops_assets"), mod("blender.assets")
    last = ops_assets.LAST
    check("OK saved a backup first", bool(last.get("backup")) and os.path.isfile(last["backup"]), str(last))
    check("OK changed the group and the world", uses_pack(hull()) and looks()[1] == ("FRP light PRODUCT",),
          str(looks()))
    check("the project now uses the pack", assets.source(bpy.context.scene) == "pack")
    log(f"the change itself: {last.get('seconds')} s")
    S["after"] = looks()
    with override():
        bpy.ops.ed.undo()
    return 1.0


@step
def s_undone():
    check("Ctrl+Z gives the old looks back in one step", looks() == S["before"], f"{looks()} != {S['before']}")
    lock = mod("blender.lock")
    check("the Client view does not offer it", not lock.allowed(OP))
    return 0.3


@step
def s_finish():
    os.environ.pop(mod("core.assets_pack").ENV, None)
    mod("blender.assets").forget()
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


_i = [0]


def driver():
    if _i[0] >= len(STEPS):
        return None
    fn = STEPS[_i[0]]
    try:
        r = fn()
    except Exception:  # noqa: BLE001
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "again":
        return 0.2
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
