"""The app's side of ``ui_test_libraries.py`` (tasks 0506, 0507) – runs inside the real app, step LIBTEST_STEP = 1, 2 or 3.

Task 0507: in step 1 the downloaded prop is kept into Mine (Keep…) and a small .exr is added with + Add my own…; step 2
(offline, Blender's preference file gone) finds both with their asset.json, the photo in the list with the badge
Mine and the Props folder as a Blender local library again; step 3 (after Remove) the kept copy is still there.

Writes ``facts_<step>.json`` into LIBTEST_OUT and prints [UITEST] PASS / FAIL lines; quits Blender at the end.
"""

import json
import os
import subprocess
import time

import bpy

STEP = os.environ.get("LIBTEST_STEP", "1")
URL = os.environ.get("LIBTEST_URL", "")
BAD = os.environ.get("LIBTEST_BAD", "")
OUT = os.environ.get("LIBTEST_OUT", "/tmp")
NAME = "Supplier test library"
FACTS = {"step": STEP, "done": False}
T0 = time.time()


def check(name, ok, detail=""):
    print(("[UITEST] PASS " if ok else "[UITEST] FAIL ") + name + (f" ({detail})" if detail and not ok else ""),
          flush=True)


def mods():
    import importlib
    pkg = next(m for m in __import__("sys").modules if m.startswith("bl_ext.") and m.endswith(".fresing_render"))
    libs = importlib.import_module(pkg + ".blender.libraries")
    ops = importlib.import_module(pkg + ".blender.ops_libraries")
    settings = importlib.import_module(pkg + ".blender.ui_settings")
    return libs, ops, settings


def entry():
    for lb in bpy.context.preferences.filepaths.asset_libraries:
        if lb.use_remote_url and lb.remote_url == URL:
            return lb
    return None


# ------------------------------------------------------------------------------------------------ steps


def s_start():
    if not hasattr(bpy.ops.fresing, "library_add"):
        return False                                     # the template switches the extension on after the start
    libs, ops, settings = mods()
    FACTS["essentials_at_start"] = bool(bpy.context.preferences.asset_libraries.use_online_essentials)
    FACTS["online"] = bool(bpy.app.online_access)
    FACTS["cachedir"] = bpy.app.cachedir
    state = libs.state()
    FACTS["state_at_start"] = state
    if STEP == "1":
        check("online access is on", bpy.app.online_access)
        check("Online Essentials off", not libs.essentials_on())
        check("the app recorded it once (fresing_libraries.json)", "essentials_off" in state, state)
    else:
        check("online access is off", not bpy.app.online_access)
        check("Online Essentials not switched off again (once per user)",
              libs.essentials_on() == FACTS["essentials_at_start"] and "essentials_off" in state, state)
    check("Settings > Assets draws", "assets" in settings.draw_all(bpy.context))
    return True


def s_bad():
    libs, ops, _ = mods()
    ops.reset()
    r = bpy.ops.fresing.library_add("EXEC_DEFAULT", True, name="Nothing there", url=BAD)
    check("+ Add a library… checks a wrong address in a helper thread", r == {"FINISHED"} and
          ops.STATE["state"] == "checking", (r, ops.STATE))
    ops.wait(20)
    check("a wrong address: a plain line, nothing added",
          ops.STATE["ok"] is False and "no asset library" in ops.STATE["text"] and not libs.state()["libraries"],
          ops.STATE["text"])
    return True


def s_add():
    libs, ops, _ = mods()
    ops.reset()
    bpy.ops.fresing.library_add("EXEC_DEFAULT", True, name=NAME, url=URL)
    ops.wait(20)
    st = libs.state()
    check("the test library is added", ops.STATE["ok"] is True and [x["url"] for x in st["libraries"]] == [URL],
          (ops.STATE, st))
    check("the check read its 4 assets", "4 assets" in ops.STATE["text"], ops.STATE["text"])
    lb = entry()
    check("Blender has it as a REMOTE library, import PACK", lb is not None and lb.import_method == "PACK" and
          lb.enabled, lb and (lb.name, lb.import_method))
    FACTS["entry_path"] = lb.path if lb else ""
    FACTS["t_add"] = time.time()
    return True


def s_wait_listing():
    libs, _, _ = mods()
    lst = libs.listing_of(libs.state()["libraries"][0])
    # the index comes before its pages: a listing without assets is one Blender is still fetching (task 0791)
    if (lst is None or not lst.assets) and time.time() - FACTS["t_add"] < 40:
        return False
    check("Blender fetched the listing; the app's own reader lists 4 assets", lst is not None and len(lst.assets) == 4,
          lst and len(lst.assets))
    if lst:
        pallet = next((x for x in lst.assets if x.kind == "prop"), None)
        check("the listing's licence, author, kind, size and pass-on without a download",
              pallet is not None and pallet.licence == "CC0-1.0" and pallet.size_m and abs(pallet.size_m[0] - 1.2) < 0.01
              and pallet.pass_on == "yes" and "Fresing" in pallet.author, pallet)
        check("the library's own name is read", lst.name == "Fresing test library", lst.name)
        row = libs.rows()[0]
        check("the row says \"4 assets, listing of <date>\"", row["text"].startswith("4 assets, listing of"), row)
    return True


def _mod(name):
    import importlib
    libs, _, _ = mods()
    return importlib.import_module(libs.__name__.rsplit(".", 1)[0] + "." + name)


def s_keep():
    libs, _, _ = mods()
    core = _mod("ops_library_keep").core
    lib = libs.state()["libraries"][0]
    lst = libs.listing_of(lib)
    a = next((x for x in libs.assets_on_pc(lib) if core.kind_of(x)), None)
    check("a downloaded asset of a kind with a folder", a is not None, FACTS.get("on_pc"))
    if a is None:
        return True
    r = bpy.ops.fresing.library_keep("EXEC_DEFAULT", True, library=NAME, asset=a.name)
    folder = _mod("locations").first_path(core.FOLDER_OF[core.kind_of(a)])
    item = os.path.join(folder, core.item_name(a.name))
    side = core.read_sidecar(item)
    check("Keep… copies it into Mine with its asset.json (source, licence, author)",
          r == {"FINISHED"} and side is not None and side["source"] == "address" and side["licence"] == "CC0-1.0"
          and side["source_url"] == URL and os.path.isfile(os.path.join(item, a.file.split("/")[-1])),
          (r, item, side))
    check("the kept copy is the same as online", core.newer_online(side, lst) == "same", side)
    FACTS["kept"] = item
    return True


def _exr(path):
    img = bpy.data.images.new("own photo", 16, 8, float_buffer=True)
    img.filepath_raw = path
    img.file_format = "OPEN_EXR"
    img.save()
    bpy.data.images.remove(img)


def s_add_own():
    core = _mod("ops_library_keep").core
    src = os.path.join(OUT, "own é", "my yard.exr")
    os.makedirs(os.path.dirname(src), exist_ok=True)
    _exr(src)
    r = bpy.ops.fresing.library_add_own("EXEC_DEFAULT", True, filepath=src, where="mine")
    hdri = _mod("locations").first_path("backgrounds")
    item = os.path.join(hdri, "my yard")
    side = core.read_sidecar(item)
    check("+ Add my own… puts the photo into Mine's 360° photos with asset.json (own)",
          r == {"FINISHED"} and side is not None and side["source"] == "own" and side["kind"] == "hdri", (r, item))
    rows = _mod("ops_main")._library_hdris()
    check("it shows in the photo list at once, badge Mine", any(lb == "my yard  ·  Mine" for _p, lb in rows), rows)
    s = bpy.context.scene.fresing
    s.background = "HDRI"
    s.hdri_path = os.path.join(item, "my yard.exr")
    _mod("world").apply(bpy.context.scene, s)
    img = next((i for i in bpy.data.images if i.filepath and "my yard" in i.filepath), None)
    st = core.read_stamp(img) if img else None
    check("the photo's picture in the project carries fr_lib", st is not None and st["source"] == "own", st)
    names = [e.name for e in bpy.context.preferences.filepaths.asset_libraries]
    check("Environments and Props are Blender local asset libraries",
          "Fresing Mine Props" in names and "Fresing Mine Environments" in names, names)
    FACTS["own"] = item
    return True


def _kept_after(prev_step):
    core = _mod("ops_library_keep").core
    prev = json.load(open(os.path.join(OUT, f"facts_{prev_step}.json"), encoding="utf-8"))
    return core, prev.get("kept", ""), prev.get("own", "")


def s_kept_offline():
    core, kept, own = _kept_after("1")
    check("after a restart offline the kept asset is still there with its asset.json",
          bool(kept) and core.read_sidecar(kept) is not None, kept)
    rows = _mod("ops_main")._library_hdris()
    check("… and the own photo is in the list, badge Mine", any(lb == "my yard  ·  Mine" for _p, lb in rows), rows)
    names = [e.name for e in bpy.context.preferences.filepaths.asset_libraries]
    check("Blender's preference file was gone, yet Props is a local library again", "Fresing Mine Props" in names,
          names)
    FACTS["kept"], FACTS["own"] = kept, own
    return True


def s_kept_after_remove():
    core, kept, own = _kept_after("2")
    check("removing the library deleted nothing of the kept copy",
          bool(kept) and core.read_sidecar(kept) is not None and own and os.path.isdir(own), (kept, own))
    return True


def _browser():
    win = bpy.context.window_manager.windows[0]
    area = max(win.screen.areas, key=lambda a: a.width * a.height)
    return win, area


def s_browser():
    win, area = _browser()
    FACTS["area_was"] = area.ui_type
    area.ui_type = "ASSETS"
    return True


def s_pick():
    win, area = _browser()
    sp = area.spaces.active
    if sp.params is None:
        return False
    try:
        sp.params.asset_library_reference = entry().name
    except TypeError:
        return time.time() - T0 > 60
    return True


def s_download():
    win, area = _browser()
    reg = next(r for r in area.regions if r.type == "WINDOW")
    with bpy.context.temp_override(window=win, area=area, region=reg):
        bpy.ops.file.select_all(action="SELECT")
        sel = list(bpy.context.selected_assets or [])
        if not sel and time.time() - T0 < 90:
            return False
        r = bpy.ops.asset.assets_download()
    FACTS["download"] = [str(r), len(sel)]
    FACTS["t_dl"] = time.time()
    return True


def s_wait_download():
    libs, _, _ = mods()
    have = libs.assets_on_pc(libs.state()["libraries"][0])
    if not have and time.time() - FACTS["t_dl"] < 40:
        return False
    check("an asset is downloaded and the app's reader sees it on this PC", len(have) >= 1, FACTS.get("download"))
    FACTS["on_pc"] = [a.name for a in have]
    win, area = _browser()
    area.ui_type = FACTS.get("area_was") or "VIEW_3D"
    return True


GUIDE = os.environ.get("GUIDE_OUT", "")          # set: a guide picture of the box (docs/img/settings_libraries.png)


def _main():
    win = bpy.context.window_manager.windows[0]
    area = max(win.screen.areas, key=lambda a: a.width * a.height)
    reg = next(r for r in area.regions if r.type == "WINDOW")
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=reg)


def _page():
    libs, _, _ = mods()
    import importlib
    ops = importlib.import_module(libs.__name__.rsplit(".", 1)[0] + ".ops_settings")
    wins = ops.settings_windows()
    if not wins:
        return None, None, None
    area = ops.settings_area(wins[0])
    return wins[0], area, next(r for r in area.regions if r.type == "TOOLS")


def s_guide_open():
    if not GUIDE:
        return True
    with _main():
        bpy.ops.fresing.settings("INVOKE_DEFAULT", tab="assets")
    FACTS["t_open"] = time.time()
    return True


def s_guide_scroll():
    if not GUIDE:
        return True
    win, area, reg = _page()
    if win is None:
        return time.time() - FACTS["t_open"] > 20
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=reg):
        for _ in range(60):
            bpy.ops.view2d.scroll_down(deltay=40)
    area.tag_redraw()
    FACTS["t_scroll"] = time.time()
    return True


def s_guide_shot():
    if not GUIDE:
        return True
    if time.time() - FACTS["t_scroll"] < 2.0:
        return False                                     # drawn after the scroll
    win, area, reg = _page()
    root = os.path.join(OUT, "root.png")
    subprocess.run(["import", "-window", "root", root], check=False)
    h = int(subprocess.run(["identify", "-format", "%h", root], capture_output=True, text=True).stdout or 0)
    dst = os.path.join(GUIDE, "settings_libraries.png")
    top = h - (win.y + reg.y + reg.height)
    cut = 174                                            # the page's bottom: the box Libraries by address
    subprocess.run(["convert", root, "-crop", f"{reg.width}x{cut}+{win.x + reg.x}+{top + reg.height - cut}",
                    "+repage", dst], check=False)
    check("the guide picture of the box is made", os.path.isfile(dst), dst)
    with _main():
        bpy.ops.fresing.settings_close("EXEC_DEFAULT")
    return True


def s_offline():
    libs, ops, settings = mods()
    st = libs.state()
    lib = st["libraries"][0] if st["libraries"] else None
    lb = entry()
    check("Blender's preference file was gone, yet the library is back as a REMOTE library (from the app's file)",
          lb is not None and lb.import_method == "PACK", [x.name for x in bpy.context.preferences.filepaths.asset_libraries])
    lst = libs.listing_of(lib) if lib else None
    have = libs.assets_on_pc(lib) if lib else []
    check("offline, the app's reader lists the library", lst is not None and len(lst.assets) == 4, lst)
    check("offline, the downloaded asset is on this PC", len(have) >= 1, have)
    row = libs.rows()[0] if lib else {}
    check("the row says \"offline – N on this PC\"", row.get("text") == f"offline – {len(have)} on this PC", row)
    check("no Asset Browser (and so no \"Internet Access Required\" dialog)",
          not any(a.ui_type == "ASSETS" for w in bpy.context.window_manager.windows for a in w.screen.areas))
    check("Settings > Assets draws offline", "assets" in settings.draw_all(bpy.context))
    FACTS["folder"] = libs.folder_of(lib) if lib else ""
    r = bpy.ops.fresing.library_remove("EXEC_DEFAULT", True, name=NAME)
    check("Remove takes it off the list and out of Blender", r == {"FINISHED"} and not libs.state()["libraries"] and
          entry() is None, (r, libs.state()))
    bpy.ops.wm.save_userpref()
    return True


def s_after_remove():
    libs, _, _ = mods()
    check("after a restart the library stays removed", not libs.state()["libraries"] and entry() is None)
    prev = json.load(open(os.path.join(OUT, "facts_2.json"), encoding="utf-8"))
    folder = prev.get("folder", "")
    blends = [f for f in os.listdir(folder) if f.endswith(".blend")] if folder and os.path.isdir(folder) else []
    check("its download stays in Blender's cache", bool(blends), folder)
    return True


PLAN = {"1": [s_start, s_bad, s_add, s_wait_listing, s_browser, s_pick, s_download, s_wait_download, s_keep,
              s_add_own, s_guide_open, s_guide_scroll, s_guide_shot],
        "2": [s_start, s_kept_offline, s_offline],
        "3": [s_start, s_after_remove, s_kept_after_remove]}[STEP]
I = {"i": 0}


def tick():
    if time.time() - T0 > 240:
        check("finished in time", False, f"stuck at {PLAN[I['i']].__name__}")
        return finish()
    try:
        if PLAN[I["i"]]():
            I["i"] += 1
    except Exception as exc:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        check(f"step {PLAN[I['i']].__name__}", False, exc)
        return finish()
    if I["i"] >= len(PLAN):
        FACTS["done"] = True
        return finish()
    return 0.5


def finish():
    FACTS["seconds"] = round(time.time() - T0, 1)
    with open(os.path.join(OUT, f"facts_{STEP}.json"), "w", encoding="utf-8") as fh:
        json.dump(FACTS, fh, indent=1, default=str)
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(tick, first_interval=2.0)
