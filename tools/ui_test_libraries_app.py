"""The app's side of ``ui_test_libraries.py`` (task 0506) – runs inside the real app, step LIBTEST_STEP = 1, 2 or 3.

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
    if lst is None and time.time() - FACTS["t_add"] < 40:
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


PLAN = {"1": [s_start, s_bad, s_add, s_wait_listing, s_browser, s_pick, s_download, s_wait_download,
              s_guide_open, s_guide_scroll, s_guide_shot],
        "2": [s_start, s_offline],
        "3": [s_start, s_after_remove]}[STEP]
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
