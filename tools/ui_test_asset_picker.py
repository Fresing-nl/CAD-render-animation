"""Real-app test, the asset picker (task 0508): the Assets window (0273's Materials window, grown) opens on each of its
four tabs – Environments, 360° photos, Props, Materials – as ONE window and its page draws on each; a prop from a local
test library (Mine > Props, with its asset.json) is used at its real size, stamped ``fr_lib``, and Ctrl+Z takes it
back; a prop drawn in millimetres is named "1000 × too big" and made 1:1 only on the click; a 360° photo of Mine is
used twice and packed into the project once; offline, an item of a library by address that is not on this PC is
refused with a plain line and no dialog or extra window opens (no Blender Asset Browser); the strips start with the
last used; Close; Blender's preferences put back.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1920x1080x24" blender --app-template fresing_render \\
        --enable-event-simulate -p 0 0 1920 1080 --python tools/ui_test_asset_picker.py
Screenshots and ui_test_asset_picker.log go to $UITEST_OUT (default ~/fresing_ui_test_asset_picker).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "assetpicker",
    "checks": 52,
    "run": "app",
    "about": ('Real app: the asset picker (task 0508) – the Assets window opens on Environments, 360° photos, Props and'
              ' Materials as one window and draws on each tab; a Mine prop used at its real size with fr_lib, Ctrl+Z / '
              'redo; a prop in mm named "1000 × too big" and made 1:1 only on the click; a 360° photo used twice is '
              'packed once; offline, a library item not on this PC is refused with a plain line, no dialog, no extra '
              'window, no Asset Browser; the strips start with the last used; Close; preferences put back '
              '(ui_test_asset_picker.py)'),
}

import json
import os
import shutil
import subprocess
import tempfile
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_asset_picker"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_asset_picker.log"), "w")
RESULTS = []
TMP = tempfile.mkdtemp(prefix="fr_assets é ")
PROPS = os.path.join(TMP, "Props")
PHOTOS = os.path.join(TMP, "HDRI")
LIB_NAME = "Supplier test library"
LIB_URL = "https://supplier.example/fresing-test/"
S = {}
DRAWN = []                       # (tab, ok, seconds) of every draw of the window's page


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail != "" else ""))


def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def mod(name):
    import importlib
    return importlib.import_module(pkg() + ("." + name if name else ""))


def main_win():
    sm = mod("blender.ops_setup")
    return next(w for w in bpy.context.window_manager.windows if not sm.tab_of(w))


def view():
    win = main_win()
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override(region_type="WINDOW"):
    win, area, region = view()
    if region_type != "WINDOW":
        region = next((r for r in area.regions if r.type == region_type), region)
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def shot(name):
    path = os.path.join(OUT, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    return path


def redraw():
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            area.tag_redraw()


def mat_wins():
    return mod("blender.ops_material_picker").materials_windows()


def state():
    return bpy.context.window_manager.fresing_matpick


def n_windows():
    return len(bpy.context.window_manager.windows)


def asset_browsers():
    """Areas of Blender's own Asset Browser in any window (the picker must never open one)."""
    out = []
    for win in bpy.context.window_manager.windows:
        for a in win.screen.areas:
            if a.type == "FILE_BROWSER" and getattr(a, "ui_type", "") == "ASSETS":
                out.append(a)
    return out


def lib_names():
    return sorted((lb.name, lb.use_remote_url) for lb in bpy.context.preferences.filepaths.asset_libraries)


def placed(key):
    """The library prop's instance empty placed from ``key`` (looked up by name each time: undo replaces data)."""
    AU = mod("blender.asset_use")
    return [o for o in bpy.context.scene.objects if o.get("fr_prop") == AU.LIB_PROP and o.get(AU.KEY) == key]


def item_of(kind, path):
    return next((i for i in mod("blender.libraries").items(kind) if i.file == path), None)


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


def _blend(path, name, size):
    """A small .blend holding one box object ``size`` big (Blender units), its corner at the origin."""
    me = bpy.data.meshes.new(name)
    x, y, z = size
    me.from_pydata([(0, 0, 0), (x, 0, 0), (x, y, 0), (0, y, 0), (0, 0, z), (x, 0, z), (x, y, z), (0, y, z)], [],
                   [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    ob = bpy.data.objects.new(name, me)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.data.libraries.write(path, {ob}, path_remap="NONE")
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return path


def _exr(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img = bpy.data.images.new("fr test photo", 16, 8, float_buffer=True)
    img.pixels.foreach_set([0.6, 0.7, 0.9, 1.0] * (16 * 8))
    img.filepath_raw = path
    img.file_format = "OPEN_EXR"
    img.save()
    bpy.data.images.remove(img)
    return path


class _Rec:
    """Stands in for an operator: keeps what it reports (the plain line the user would read)."""

    def __init__(self):
        self.reports = []

    def report(self, kind, text):
        self.reports.append((sorted(kind)[0], text))


# ------------------------------------------------------------------------------------------------ set-up


@step
def s_start():
    if pkg() is None and S.setdefault("t_on", 0) < 30:      # the template switches the extension on after the start
        S["t_on"] += 1
        return "again"
    check("the extension is on", pkg() is not None)
    win, area, _r = view()
    win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)     # the splash swallows keys
    win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
    return 1.0


@step
def s_import():
    data = os.path.join(os.path.dirname(mod("").__file__), "data", "test_crane_a.step")
    with override():
        r = bpy.ops.fresing.import_step("EXEC_DEFAULT", filepath=data, quality="draft")
    log("import:", r)
    return 1.0


wait_until("the test crane is imported", lambda: len(bpy.context.scene.fresing.groups) >= 3, 120)


@step
def s_snapshot():
    """Blender's preferences as the app leaves them after its start (0507 adds the Mine Environments / Props folders as
    local asset libraries from a timer: done here, before the snapshot) – the last step puts them back to this."""
    libs = mod("blender.libraries")
    with override():
        libs.sync_local()
    prefs = bpy.context.preferences
    S["libs_before"] = lib_names()
    S["remote_flag"] = bool(prefs.experimental.use_remote_asset_libraries)
    S["essentials"] = bool(prefs.asset_libraries.use_online_essentials)
    S["online_at_start"] = bool(bpy.app.online_access)
    log("online access at the start:", S["online_at_start"], "– asset libraries:", S["libs_before"])
    # the user's libraries file (last used, libraries by address) in a file of the test's own, as it is now – the
    # tests after this one in the same settings folder keep a clean list
    LB = mod("core.libraries")
    data = libs.state()
    os.environ[libs.ENV] = os.path.join(TMP, LB.FILE_NAME)
    LB.write(os.environ[libs.ENV], data)
    return 0.3


@step
def s_files():
    LB = mod("core.libraries")
    S["pallet"] = _blend(os.path.join(PROPS, "Test pallet", "test_pallet.blend"), "Test pallet", (1.2, 0.8, 0.144))
    LB.write_sidecar(os.path.dirname(S["pallet"]), LB.sidecar("Test pallet", "prop", "own", licence="own",
                                                              pass_on=True, size_m=(1.2, 0.8, 0.144)))
    S["mm"] = _blend(os.path.join(PROPS, "Pallet mm", "pallet_mm.blend"), "Pallet mm", (1200.0, 800.0, 144.0))
    S["photo"] = _exr(os.path.join(PHOTOS, "Yard photo", "yard.exr"))
    LB.write_sidecar(os.path.dirname(S["photo"]), LB.sidecar("Yard photo", "hdri", "own", licence="own",
                                                             pass_on=True))
    loc = mod("blender.locations")
    ok = loc.add_mine("props", PROPS) and loc.add_mine("backgrounds", PHOTOS)
    loc.wait_reach()
    mod("blender.asset_sources").refresh_local(force=True, wait=True)
    a, b, c = item_of("prop", S["pallet"]), item_of("prop", S["mm"]), item_of("hdri", S["photo"])
    check("the test folders are Mine folders and their items are listed (2 props, 1 photo)",
          ok and a is not None and b is not None and c is not None, (ok, bool(a), bool(b), bool(c)))
    if a is not None:
        check("the test pallet: Mine, licence own, may travel, its real size from asset.json",
              a.source == "mine" and a.badge == "own" and a.may_travel == "yes" and a.on_pc
              and tuple(round(v, 3) for v in (a.size_m or ())) == (1.2, 0.8, 0.144),
              (a.source, a.badge, a.may_travel, a.size_m))
    S["k_pallet"] = a.key if a else ""
    S["k_mm"] = b.key if b else ""
    S["k_photo"] = c.key if c else ""
    # every draw of the page is counted per tab (an error in the draw shows here as a draw that did not end)
    UI = mod("blender.ui_material_picker")
    S["draw_window"] = orig = UI.draw_window

    def counted(layout, context):
        t0 = time.perf_counter()
        tab = getattr(getattr(context.window_manager, "fresing_matpick", None), "tab", "?")
        try:
            orig(layout, context)
        except Exception:
            DRAWN.append((tab, False, time.perf_counter() - t0))
            raise
        DRAWN.append((tab, True, time.perf_counter() - t0))
    UI.draw_window = counted
    return 0.3


# ------------------------------------------------------------------------------------------------ the window, 4 tabs


@step
def s_open():
    UI = mod("blender.ui_material_picker")
    UI.FIRST_DRAW.clear()
    S["wins_before"] = n_windows()
    S["t_open"] = time.time()
    with override():
        r = bpy.ops.fresing.materials("EXEC_DEFAULT", True, tab="ENVIRONMENTS")
    check("the Environments button starts the Assets window", r == {"FINISHED"}, r)
    return 0.3


wait_until("the Assets window opens", lambda: len(mat_wins()) == 1, 20)


@step
def s_settle():
    w = mat_wins()[0]
    ok, other = mod("blender.ops_settings").shows_only_the_page(w)
    if not ok and S.setdefault("tries", 0) < 40:
        S["tries"] += 1
        return "again"
    check("the window shows only its page: no tab, no 3D view, no header", ok, other)
    first = mod("blender.ui_material_picker").FIRST_DRAW
    S["open_s"] = first[0] - S["t_open"] if first else -1.0
    check("its page is drawn (the open time)", bool(first) and S["open_s"] < 15.0,
          f"{S['open_s']:.2f} s after the click" if first else "never drawn")
    log(f"open time: {S['open_s']:.2f} s")
    check("it opens on the tab the button names: Environments", state().tab == "ENVIRONMENTS", state().tab)
    return 0.3


TAB_PICK = {"ENVIRONMENTS": lambda: "fresing:environment:FACTORY", "PHOTOS": lambda: S["k_photo"],
            "PROPS": lambda: S["k_pallet"], "MATERIALS": lambda: ""}


def tab_steps(tab):
    def go():
        S["mark"] = len(DRAWN)
        st = state()
        with override():
            r = bpy.ops.fresing.materials("EXEC_DEFAULT", True, tab=tab)
        if tab != "MATERIALS":
            st.asset_picked = TAB_PICK[tab]()        # the details on the right are drawn too
        check(f"{tab.title()}: the button brings the same window on its tab", r == {"FINISHED"}
              and len(mat_wins()) == 1 and st.tab == tab, (r, len(mat_wins()), st.tab))
        redraw()
        return 0.3
    go.__name__ = "s_tab_" + tab.lower()
    STEPS.append(go)
    wait_until(f"{tab.title()}: the page draws on that tab without an error",
               lambda: any(t == tab and ok for t, ok, _s in DRAWN[S["mark"]:])
               and not any(not ok for _t, ok, _s in DRAWN[S["mark"]:]), 15)

    def seen():
        if tab != "MATERIALS":
            UA = mod("blender.ui_asset_picker")
            keys = [i.key for i in UA.visible(bpy.context, state())]
            want = TAB_PICK[tab]()
            check(f"{tab.title()}: the grid lists the expected item", want in keys, f"{len(keys)} items")
        else:
            n = len(mod("blender.ui_material_picker").visible(bpy.context))
            check("Materials: today's material list (0273's window) is there", n >= 100, n)
        if tab == "PROPS":
            S["shot_props"] = shot("10_props_tab")
        return 0.3
    seen.__name__ = "s_seen_" + tab.lower()
    STEPS.append(seen)


for _t in ("PHOTOS", "PROPS", "MATERIALS", "ENVIRONMENTS"):
    tab_steps(_t)


@step
def s_one_window():
    check("four tabs, still one window (main + Assets)", len(mat_wins()) == 1
          and n_windows() == S["wins_before"] + 1, (len(mat_wins()), n_windows()))
    asset = sorted(s for t, ok, s in DRAWN if ok and t != "MATERIALS")
    med = asset[len(asset) // 2] * 1000 if asset else -1
    check("the asset tabs draw quickly (median under 50 ms)", 0 <= med < 50, f"{med:.1f} ms over {len(asset)} draws")
    bad = [t for t, ok, _s in DRAWN if not ok]
    check("no draw of the page failed", not bad, bad[:4])
    return 0.3


# ------------------------------------------------------------------------------------------------ Use a prop


@step
def s_use_prop():
    with override():
        bpy.ops.ed.undo_push(message="before the test prop")
        r = bpy.ops.fresing.asset_use("EXEC_DEFAULT", True, key=S["k_pallet"])
    check("Use: the test pallet goes into the scene", r == {"FINISHED"}, r)
    return 0.5


@step
def s_prop_checks():
    LB = mod("core.libraries")
    AU = mod("blender.asset_use")
    obs = placed(S["k_pallet"])
    ob = obs[0] if obs else None
    check("one instance of it in FR Props (fr_prop = LIBRARY)", len(obs) == 1 and ob.instance_type == "COLLECTION"
          and any(c.name == "FR Props" for c in ob.users_collection), len(obs))
    if ob is None:
        return 0.3
    size = list(ob.instance_collection.get("fr_size", ()))
    check("at its real size: scale 1, its box 1.2 × 0.8 × 0.144 m", tuple(ob.scale) == (1.0, 1.0, 1.0)
          and len(size) == 3 and all(abs(a - b) < 1e-4 for a, b in zip(size, (1.2, 0.8, 0.144))),
          (tuple(ob.scale), size))
    st_ob, st_col = LB.read_stamp(ob), LB.read_stamp(ob.instance_collection.objects[0])
    check("it carries the fr_lib stamp (source own, licence own)", st_ob is not None and st_ob["source"] == "own"
          and st_col is not None and st_col["licence"] == "own", (st_ob, st_col))
    check("no size line for a pallet of a pallet's size", AU.LAST["scale"] is None, AU.LAST["scale"])
    UA = mod("blender.ui_asset_picker")
    UA.forget_used()
    strip = [i.key for i in UA.strip_items("prop")]
    check("the props strip starts with it (last used)", strip[:1] == [S["k_pallet"]], strip)
    used = json.load(open(os.environ[mod("blender.libraries").ENV], encoding="utf-8")).get("last_used", {})
    check("last used is kept in the user's libraries file, not in the project",
          (used.get("prop") or [""])[0] == S["k_pallet"] and not any("last_used" in k for k in bpy.context.scene.keys()),
          used.get("prop"))
    with override():
        bpy.ops.ed.undo()
    return 0.5


@step
def s_prop_undo():
    check("Ctrl+Z takes the prop away again", not placed(S["k_pallet"]), len(placed(S["k_pallet"])))
    with override():
        bpy.ops.ed.redo()
    return 0.5


@step
def s_prop_redo():
    check("redo puts it back", len(placed(S["k_pallet"])) == 1, len(placed(S["k_pallet"])))
    return 0.3


@step
def s_use_mm():
    with override():
        r = bpy.ops.fresing.asset_use("EXEC_DEFAULT", True, key=S["k_mm"])
    AU = mod("blender.asset_use")
    sc = AU.LAST["scale"] or {}
    check("a pallet drawn in mm: used, and the line says \"1000 × too big\"", r == {"FINISHED"}
          and sc.get("factor") == 1000.0 and "1000 × too big" in sc.get("text", ""), (r, sc))
    obs = placed(S["k_mm"])
    S["mm_name"] = obs[0].name if obs else ""
    check("it is NOT scaled by itself", len(obs) == 1 and tuple(obs[0].scale) == (1.0, 1.0, 1.0),
          tuple(obs[0].scale) if obs else None)
    S["shot_scale"] = shot("20_scale_line")
    with override():
        r = bpy.ops.fresing.asset_true_size("EXEC_DEFAULT", True)
    obs = placed(S["k_mm"])
    check("Make it 1:1 scales it to 0.001 and the line goes", r == {"FINISHED"} and len(obs) == 1
          and all(abs(v - 0.001) < 1e-7 for v in obs[0].scale) and AU.LAST["scale"] is None,
          (r, tuple(obs[0].scale) if obs else None))
    UA = mod("blender.ui_asset_picker")
    UA.forget_used()
    strip = [i.key for i in UA.strip_items("prop")]
    check("the props strip: the last used first", strip[:2] == [S["k_mm"], S["k_pallet"]], strip)
    return 0.3


# ------------------------------------------------------------------------------------------------ a 360° photo


def _photo_images():
    return [i for i in bpy.data.images if os.path.normpath(bpy.path.abspath(i.filepath)) == os.path.normpath(S["photo"])]


@step
def s_photo():
    with override():
        r = bpy.ops.fresing.asset_use_photo("EXEC_DEFAULT", True, key=S["k_photo"])
    s = bpy.context.scene.fresing
    check("Use a 360° photo: background 360° photo with the file", r == {"FINISHED"} and s.background == "HDRI"
          and os.path.normpath(s.hdri_path) == os.path.normpath(S["photo"]), (r, s.background, s.hdri_path))
    imgs = _photo_images()
    LB = mod("core.libraries")
    check("its picture is packed into the project and stamped fr_lib", len(imgs) == 1
          and imgs[0].packed_file is not None and (LB.read_stamp(imgs[0]) or {}).get("source") == "own",
          [(i.name, i.packed_file is not None) for i in imgs])
    with override():
        r2 = bpy.ops.fresing.asset_use_photo("EXEC_DEFAULT", True, key=S["k_photo"])
    check("used twice: still ONE picture for it", r2 == {"FINISHED"} and len(_photo_images()) == 1,
          len(_photo_images()))
    UA = mod("blender.ui_asset_picker")
    UA.forget_used()
    strip = [i.key for i in UA.strip_items("environment")]
    check("the Background strip: the built-ins first, then the photo just used",
          strip[:3] == ["fresing:environment:FACTORY", "fresing:environment:SEA", "fresing:environment:QUAY"]
          and S["k_photo"] in strip[3:], strip)
    return 0.3


@step
def s_strips_draw():
    UA = mod("blender.ui_asset_picker")
    US = mod("blender.ui_settings")
    ok = True
    try:
        with override("UI"):
            for kind in ("environment", "prop"):
                UA.draw_strip(US._Any(), bpy.context, kind)
    except Exception:  # noqa: BLE001
        log(traceback.format_exc())
        ok = False
    check("the strips draw (Background & surroundings, Props for scale)", ok)
    return 0.3


# ------------------------------------------------------------------------------------------------ offline


@step
def s_offline_setup():
    libs = mod("blender.libraries")
    LB = mod("core.libraries")
    AS = mod("blender.asset_sources")
    with override():
        libs.add(LIB_NAME, LIB_URL)
    lib = libs.library(LIB_NAME)
    S["lib_folder"] = folder = libs.folder_of(lib)
    LB.sample_listing(folder, name=LIB_NAME)           # the listing Blender keeps in its cache; nothing downloaded
    libs._CACHE.clear()
    mod("blender.ops_asset_picker").SEEN.clear()
    S["patched"] = None
    if bpy.app.online_access:                          # the app as on an offline PC (Blender's online access off)
        S["patched"] = AS.online
        AS.online = lambda: False
    it = next((i for i in libs.items("prop") if i.source == "address"), None)
    check("a library by address lists its pallet, not on this PC (⤓)", it is not None and not it.on_pc,
          (it.name, it.on_pc) if it else None)
    S["k_addr"] = it.key if it else ""
    S["wins_off"] = n_windows()
    st = state()
    with override():
        bpy.ops.fresing.materials("EXEC_DEFAULT", True, tab="PROPS")
    st.asset_picked = S["k_addr"]
    S["mark"] = len(DRAWN)
    redraw()
    return 0.3


wait_until("offline: the Props tab draws the item with \"Needs the internet\"",
           lambda: any(t == "PROPS" and ok for t, ok, _s in DRAWN[S["mark"]:]), 15)


@step
def s_offline_use():
    with override():
        r = bpy.ops.fresing.asset_use("EXEC_DEFAULT", True, key=S["k_addr"])
    check("offline: Use of an item not on this PC is refused", r == {"CANCELLED"}, r)
    rec = _Rec()
    item = mod("blender.ops_asset_picker").find_item(S["k_addr"])
    r2 = mod("blender.ops_asset_picker").run_use(bpy.context, rec, item) if item else None
    text = rec.reports[0][1] if rec.reports else ""
    check("with a plain line (not on this PC, offline)", r2 == {"CANCELLED"} and "offline" in text
          and "Traceback" not in text, text)
    with override():
        bpy.ops.fresing.asset_pick("EXEC_DEFAULT", True, key=S["k_addr"])
        r3 = bpy.ops.fresing.asset_pick("EXEC_DEFAULT", True, key=S["k_addr"])
    check("a double click on it is refused too", r3 == {"CANCELLED"}, r3)
    check("nothing was downloaded or started", mod("blender.libraries").downloading(S["k_addr"]) is None
          and not placed(S["k_addr"]))
    S["shot_offline"] = shot("30_offline")
    return 1.5


@step
def s_offline_windows():
    check("offline: no dialog or extra window opened (main + Assets only)",
          n_windows() == S["wins_off"] and len(mat_wins()) == 1, (S["wins_off"], n_windows()))
    check("nothing of Blender's Asset Browser opened", not asset_browsers(), len(asset_browsers()))
    return 0.3


# ------------------------------------------------------------------------------------------------ close, put back


@step
def s_close():
    with override():
        bpy.ops.fresing.materials_close("EXEC_DEFAULT", True)
    return 1.0


wait_until("Close closes the window", lambda: not mat_wins(), 10)


@step
def s_put_back():
    libs = mod("blender.libraries")
    AS = mod("blender.asset_sources")
    if S.get("patched") is not None:
        AS.online = S["patched"]
    with override():
        try:
            libs.remove(LIB_NAME)
        except Exception:  # noqa: BLE001
            log("remove library:", traceback.format_exc())
        for i, lb in reversed(list(enumerate(bpy.context.preferences.filepaths.asset_libraries))):
            if lb.path and os.path.normpath(bpy.path.abspath(lb.path)).startswith(os.path.normpath(TMP)):
                bpy.ops.preferences.asset_library_remove(index=i)
    folder = S.get("lib_folder", "")
    if folder and "remote-assets" in folder and os.path.isdir(folder):
        shutil.rmtree(folder, ignore_errors=True)
    prefs = bpy.context.preferences
    S.setdefault("remote_flag", bool(prefs.experimental.use_remote_asset_libraries))
    S.setdefault("essentials", bool(prefs.asset_libraries.use_online_essentials))
    S.setdefault("libs_before", [])
    if bool(prefs.experimental.use_remote_asset_libraries) != S["remote_flag"]:
        prefs.experimental.use_remote_asset_libraries = S["remote_flag"]
    if bool(prefs.asset_libraries.use_online_essentials) != S["essentials"]:
        prefs.asset_libraries.use_online_essentials = S["essentials"]
    loc = mod("blender.locations")
    for kind, path in (("props", PROPS), ("backgrounds", PHOTOS)):
        for i, f in enumerate(loc.mine_list(kind)):
            if f["path"] == path:
                loc.remove_mine(kind, i)
                break
    AS.forget()
    UI = mod("blender.ui_material_picker")
    if S.get("draw_window") is not None:
        UI.draw_window = S["draw_window"]
    os.environ.pop(libs.ENV, None)
    check("Blender's preferences are put back (asset libraries, remote-library switch, Online Essentials)",
          lib_names() == S["libs_before"] and bool(prefs.experimental.use_remote_asset_libraries) == S["remote_flag"]
          and bool(prefs.asset_libraries.use_online_essentials) == S["essentials"],
          (lib_names(), S["libs_before"]))
    return 0.3


@step
def s_finish():
    shutil.rmtree(TMP, ignore_errors=True)
    failed = [r for r in RESULTS if not r[1]]
    log(f"open time of the Assets window: {S.get('open_s', -1):.2f} s")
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
