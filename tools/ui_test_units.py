"""Real-app test, units (task 0536b): Fresing > Units ▸ Imperial – the scene's own fields in inches, the texts
in inches, the project not marked changed; Ctrl+Z / Ctrl+Shift+Z after a switch keep the user's inches (the undo step
holds the old millimetres); Settings > Units opens on its tab and draws (a picture: no label cut off); a kind changed
reads "(changed)", Save as…, Save, rename; the app started again in the same settings folder with the app template
(this script with FR_UNITS_CHILD set) has the same units, presets and inches; Metric back, the own preset deleted:
the units file is gone (a new user's start). Task 0536c: a made-up company set-up file (in a temporary folder) added –
its preset "US site" in the menu with the badge, picked, kept over a restart; the set-up removed: the units stay as
"US site (kept)"; then Metric again and the kept preset deleted. Guide pictures when GUIDE_OUT is set.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1920x1080x24" blender --app-template fresing_render --enable-event-simulate \\
        -p 0 0 1920 1080 --python tools/ui_test_units.py
Screenshots and ui_test_units.log go to $UITEST_OUT (default ~/fresing_ui_test_units).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "units",
    "checks": 31,
    "run": "app",
    "about": ("Real app: units – Fresing > Units ▸ Imperial sets the scene's fields to inches without marking the "
              "project changed, undo / redo keep the inches, Settings > Units draws, (changed) / Save as… / Save / "
              "rename, kept over a restart with the app template, Metric back removes the file; task 0536c: a company "
              "set-up file's preset listed with its badge, picked, kept over a restart, the set-up removed keeps the "
              "units as \"(kept)\" (ui_test_units.py)"),
}

import json
import os
import subprocess
import tempfile
import time
import traceback

import bpy

CHILD = os.environ.get("FR_UNITS_CHILD", "")
OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_units"))
os.makedirs(OUT, exist_ok=True)
RESULTS = []
S = {}
LOG = None if CHILD else open(os.path.join(OUT, "ui_test_units.log"), "w", encoding="utf-8")


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    if LOG:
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


def main_win():
    sm = mod("blender.ops_setup")
    return next(w for w in bpy.context.window_manager.windows if not sm.tab_of(w))


def override():
    win = main_win()
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    region = next(r for r in area.regions if r.type == "WINDOW")
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def shot(name):
    path = os.path.join(OUT, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    return path


def redraw():
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            area.tag_redraw()


def esc():
    win = main_win()
    win.event_simulate(type="ESC", value="PRESS")
    win.event_simulate(type="ESC", value="RELEASE")


def units_of(scene):
    us = scene.unit_settings
    return f"{us.system} {us.length_unit}"


# ---------------------------------------------------------------------------
# the restarted app (FR_UNITS_CHILD = the file to write what it started with)
# ---------------------------------------------------------------------------

def child_look():
    S["n"] = S.get("n", 0) + 1
    if pkg() is None and S["n"] < 40:
        return 0.5
    data = {"template": bpy.context.preferences.app_template}
    try:
        UC = mod("blender.units_choice")
        st = UC.store()
        data.update(label=st.label(), mine=[p.name for p in st.mine], decimal=st.decimal, badge=st.badge(),
                    org=[o.preset.name for o in st.org],
                    scene=units_of(bpy.context.scene), size=mod("core.units").show(0.0135, "size"),
                    path=UC.path(), notes=list(st.notes))
    except Exception as exc:  # noqa: BLE001
        data["error"] = repr(exc)
    with open(CHILD, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    bpy.ops.wm.quit_blender()
    return None


# ---------------------------------------------------------------------------
# the steps
# ---------------------------------------------------------------------------

STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    esc()                                               # the splash
    check("the extension is on", pkg() is not None)
    UC = mod("blender.units_choice")
    S["path"] = UC.path()
    check("a new user is Metric and has no units file", UC.store().label() == "Metric" and not os.path.exists(S["path"]),
          f"{UC.store().label()}, {S['path']}")
    check("the start project is in millimetres", units_of(bpy.context.scene) == "METRIC MILLIMETERS",
          units_of(bpy.context.scene))
    return 1.0


@step
def s_menu_shot():
    with override():
        bpy.ops.wm.call_menu(name="TOPBAR_MT_fresing_units")
    return 1.0


@step
def s_menu_shot_take():
    shot("01_units_menu")
    esc()
    return 0.5


@step
def s_imperial():
    sc = bpy.context.scene
    with override():
        bpy.ops.mesh.primitive_cube_add(size=0.1)
        bpy.ops.ed.undo_push(message="cube")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(tempfile.mkdtemp(prefix="fr units é "), "units.blend"))
    return 1.0


@step
def s_imperial_switch():
    sc = bpy.context.scene
    check("the saved project is not marked changed", not bpy.data.is_dirty)
    with override():
        r = bpy.ops.fresing.units_use("EXEC_DEFAULT", True, name="Imperial")
    check("Fresing > Units > Imperial runs", r == {"FINISHED"}, str(r))
    check("Imperial: Blender's own fields in inches", units_of(sc) == "IMPERIAL INCHES", units_of(sc))
    size = mod("core.units").show(0.0135, "size")
    check("Imperial: the app's texts in inches", size == "0.531 in", size)
    check("a switch does not mark the project changed", not bpy.data.is_dirty)
    check("the menu line says Imperial", mod("blender.ui_units").menu_text() == "Units: Imperial",
          mod("blender.ui_units").menu_text())
    check("the units file is written", os.path.exists(S["path"]))
    return 0.5


@step
def s_undo():
    with override():
        bpy.ops.ed.undo()
    sc = bpy.context.scene
    check("Ctrl+Z after a switch takes the cube back", not any(o.name.startswith("Cube") for o in sc.objects))
    check("Ctrl+Z keeps the user's inches", units_of(sc) == "IMPERIAL INCHES", units_of(sc))
    with override():
        bpy.ops.ed.redo()
    sc = bpy.context.scene
    check("Ctrl+Shift+Z brings the cube back and keeps the inches",
          any(o.name.startswith("Cube") for o in sc.objects) and units_of(sc) == "IMPERIAL INCHES", units_of(sc))
    return 0.5


@step
def s_settings():
    with override():
        bpy.ops.fresing.settings("INVOKE_DEFAULT", tab="units")
    return 2.0


@step
def s_settings_check():
    wins = mod("blender.ops_settings").settings_windows()
    check("Per kind… opens Fresing Settings", bool(wins))
    p = mod("blender.prefs").get()
    check("it opens on the tab Units", p is not None and p.settings_tab == "units", getattr(p, "settings_tab", None))
    redraw()
    return 1.0


@step
def s_changed():
    shot("02_settings_units_imperial")
    w = bpy.context.window_manager.fresing_units
    w.unit_distance = "m"
    UC = mod("blender.units_choice")
    check("a changed kind reads (changed)", UC.store().label() == "Imperial (changed)", UC.store().label())
    redraw()
    return 1.5


@step
def s_changed_kinds_shot():
    shot("02b_settings_units_changed")              # the kinds' fold is open while the set is "(changed)"
    UC = mod("blender.units_choice")
    w = bpy.context.window_manager.fresing_units
    with override():
        r = bpy.ops.fresing.units_save_as("EXEC_DEFAULT", True, name="Offshore")
    check("Save as… keeps an own preset and uses it", r == {"FINISHED"} and UC.store().label() == "Offshore",
          UC.store().label())
    w.decimal = "COMMA"
    w.unit_mass = "t"
    with override():
        r = bpy.ops.fresing.units_save("EXEC_DEFAULT", True)
    check("Save puts a change into the own preset", r == {"FINISHED"} and UC.store().label() == "Offshore",
          UC.store().label())
    with override():
        r = bpy.ops.fresing.units_rename("EXEC_DEFAULT", True, name="Offshore", new_name="Survey")
    check("an own preset is renamed", r == {"FINISHED"} and UC.store().label() == "Survey", UC.store().label())
    redraw()
    return 1.5


@step
def s_changed_shot():
    shot("03_settings_units_own")
    return 0.3


@step
def s_restart():
    out = os.path.join(tempfile.mkdtemp(prefix="fr units "), "child.json")
    env = dict(os.environ, FR_UNITS_CHILD=out, UITEST_OUT=os.path.join(OUT, "restart"))
    t = time.time()
    try:
        subprocess.run([bpy.app.binary_path, "--app-template", "fresing_render", "--enable-event-simulate",
                        "-p", "0", "0", "1280", "900", "--python", os.path.abspath(__file__)], env=env, timeout=240,
                       check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        log("the restarted app did not finish in 240 s")
    try:
        got = json.load(open(out, encoding="utf-8"))
    except (OSError, ValueError):
        got = {}
    log(f"restarted app ({time.time() - t:.0f} s):", got)
    check("the restarted app runs with the app template", got.get("template") == "fresing_render", got.get("template"))
    check("after a restart: the same units and presets", got.get("label") == "Survey" and got.get("mine") == ["Survey"]
          and got.get("decimal") == ",", str(got))
    check("after a restart: Blender's fields in inches, texts in inches with a comma",
          got.get("scene") == "IMPERIAL INCHES" and got.get("size") == "0,531 in", str(got))
    check("after a restart: no note about the units file", got.get("notes") == [], str(got.get("notes")))
    return 0.3


@step
def s_back():
    """Metric back and the preset deleted: a new user's start (no file) – the next test in this folder starts so."""
    UC = mod("blender.units_choice")
    with override():
        bpy.ops.fresing.units_use("EXEC_DEFAULT", True, name="Metric")
        bpy.ops.fresing.units_delete("EXEC_DEFAULT", True, name="Survey")
    bpy.context.window_manager.fresing_units.decimal = "FOLLOW"
    check("Metric back: millimetres", units_of(bpy.context.scene) == "METRIC MILLIMETERS", units_of(bpy.context.scene))
    check("Metric, no presets: the units file is gone", not os.path.exists(UC.path()))
    return 0.3


# ---------------------------------------------------------------------------
# task 0536c: a company's set-up file with a unit preset
# ---------------------------------------------------------------------------

@step
def s_org_add():
    L = mod("core.locations")
    U = mod("core.units")
    loc = mod("blender.locations")
    UC = mod("blender.units_choice")
    site = U.IMPERIAL.copy(name="US site", level="company", units=dict(U.IMPERIAL.units, force="kip"))
    f = os.path.join(tempfile.mkdtemp(prefix="fr units org é "), "Units test.frsetup")
    L.write_setup(f, L.Setup(id="fr-units-test", name="Units test", level="company",
                             units={"presets": [site], "standard": "US site", "decimal": ","}))
    S["setup"] = loc.install(f, "copy").id
    st = UC.store()
    check("a set-up file's unit preset is listed with its badge",
          [(o.preset.name, o.badge) for o in st.org] == [("US site", "Company")], str([o.key for o in st.org]))
    with override():
        r = bpy.ops.fresing.units_use("EXEC_DEFAULT", True, name=mod("core.units_store").org_key(S["setup"],
                                                                                                "US site"))
    check("the company's preset is picked: inches with its comma",
          r == {"FINISHED"} and st.label() == "US site" and mod("core.units").show(0.0135, "size") == "0,531 in"
          and units_of(bpy.context.scene) == "IMPERIAL INCHES", f"{st.label()} {units_of(bpy.context.scene)}")
    check("its Save is refused (read-only), Copy to mine is offered",
          not bpy.ops.fresing.units_save.poll() and mod("blender.ui_units").menu_text() == "Units: US site",
          mod("blender.ui_units").menu_text())
    with override():
        bpy.ops.wm.call_menu(name="TOPBAR_MT_fresing_units")
    return 1.0


@step
def s_org_shot():
    shot("04_units_menu_company")
    esc()
    return 0.5


@step
def s_org_restart():
    out = os.path.join(tempfile.mkdtemp(prefix="fr units "), "child.json")
    env = dict(os.environ, FR_UNITS_CHILD=out, UITEST_OUT=os.path.join(OUT, "restart_org"))
    try:
        subprocess.run([bpy.app.binary_path, "--app-template", "fresing_render", "--enable-event-simulate",
                        "-p", "0", "0", "1280", "900", "--python", os.path.abspath(__file__)], env=env, timeout=240,
                       check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        log("the restarted app did not finish in 240 s")
    try:
        got = json.load(open(out, encoding="utf-8"))
    except (OSError, ValueError):
        got = {}
    log("restarted app (company preset):", got)
    check("after a restart: the company's preset in use, with its badge",
          got.get("label") == "US site" and got.get("badge") == "Company" and got.get("org") == ["US site"]
          and got.get("size") == "0,531 in", str(got))
    return 0.3


@step
def s_org_remove():
    loc = mod("blender.locations")
    UC = mod("blender.units_choice")
    with override():
        r = bpy.ops.fresing.loc_setup_remove("EXEC_DEFAULT", True, sid=S["setup"])
    st = UC.store()
    check("the set-up removed: the units stay, kept as \"US site (kept)\"",
          r == {"FINISHED"} and loc.setup_of(S["setup"]) is None and st.label() == "US site (kept)"
          and units_of(bpy.context.scene) == "IMPERIAL INCHES", f"{r} {st.label()}")
    with override():
        bpy.ops.fresing.units_use("EXEC_DEFAULT", True, name="Metric")
        bpy.ops.fresing.units_delete("EXEC_DEFAULT", True, name="US site (kept)")
    check("Metric again, the kept preset deleted: no units file", not os.path.exists(UC.path())
          and units_of(bpy.context.scene) == "METRIC MILLIMETERS", units_of(bpy.context.scene))
    return 0.3


@step
def s_finish():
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
    _i[0] += 1
    return r


if CHILD:
    bpy.app.timers.register(child_look, first_interval=4.0, persistent=True)
else:
    bpy.app.timers.register(driver, first_interval=4.0, persistent=True)
