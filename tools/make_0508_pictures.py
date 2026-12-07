"""Pictures of task 0508's asset picker for the owner's OK (the brief's "Pictures for the owner's OK before the claim").

    ~/venv/bin/python tools/make_0508_pictures.py --blender <blender> --wheels <linux wheels dir> [--out tasks/0508]

Installs the extension and the app template into a settings folder of its own (``ci_real_app.install``; or copies the
one named by BLENDER_USER_RESOURCES when it holds an install) and starts the real app twice under xvfb at 2560 x 1440:

1. (Blender offline – the app's own "online" stands in as on, so the window looks as on a PC with internet) the
   Fresing assets test pack (``pccheck/assets_test_pack.py``, as the PC check's ``assets.*`` lines make it), a library
   by address "Supplier" in Blender's cache (``core.libraries.sample_listing``: a prop on this PC, a prop not on this PC,
   a material; small WebP thumbnails), a Mine prop (the test pallet with its asset.json) and a Mine 360° photo; the
   test crane imported. The Assets window made about 1700 x 1000. Pictures 01–06.
2. an offline start (online access off, no stand-in): the Props tab with the Supplier prop that is not on this PC –
   picture 07.

Every picture is the whole screen (2560 px wide) plus ``<name>_crop.png``: a 1:1 piece (about 1200 x 800) of the part
that matters. PNGs are stripped and compressed (ImageMagick). Picture 06 needs the strips in ``ui.py``
(``ui_asset_picker.draw_strip``); without them it is skipped with a line in the log.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
W, H = 2560, 1440
WIN = (1700, 1000)                    # the Assets window, px at UI scale 1
LIB_NAME = "Supplier"
LIB_URL = "https://supplier.example/fresing-library/"
STEP = os.environ.get("PIC0508_STEP", "")


# =================================================================================================== the driver


def _driver(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--blender", required=True)
    ap.add_argument("--wheels", required=True)
    ap.add_argument("--out", default=os.path.join(ROOT, "tasks", "0508"))
    ap.add_argument("--timeout-min", type=float, default=6)
    a = ap.parse_args(argv)
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    work = tempfile.mkdtemp(prefix="fr_0508_pictures_")
    user = os.path.join(work, "user")
    have = os.environ.get("BLENDER_USER_RESOURCES", "")
    t0 = time.time()
    if have and os.path.isdir(os.path.join(have, "extensions")):
        shutil.copytree(have, user, symlinks=True)
    else:
        sys.path.insert(0, HERE)
        import ci_real_app
        ci_real_app.install(os.path.abspath(a.blender), os.path.abspath(a.wheels), user, work)
    print(f"== installed in {time.time() - t0:.0f} s", flush=True)
    env = dict(os.environ, BLENDER_USER_RESOURCES=user, PIC0508_OUT=out, PIC0508_WORK=work,
               XDG_CACHE_HOME=os.path.join(work, "cache"), HOME=os.path.join(work, "home"), PYTHONUNBUFFERED="1",
               FRESING_NO_WELCOME="1", FRESING_NO_USAGE="1", FRESING_WORKSPACE_START="All functions",
               FRESING_ASSETS=os.path.join(work, "pack", "Fresing Assets"))
    os.makedirs(env["HOME"], exist_ok=True)
    ok = True
    for step in ("1", "2"):
        log = os.path.join(work, f"blender_{step}.log")
        cmd = ["xvfb-run", "-a", "-s", f"-screen 0 {W}x{H}x24", os.path.abspath(a.blender), "--app-template",
               "fresing_render", "--offline-mode", "--enable-event-simulate", "-p", "0", "0", str(W), str(H),
               "--python-exit-code", "1", "--python", os.path.abspath(__file__)]
        t1 = time.time()
        with open(log, "w", encoding="utf-8") as fh:
            try:
                code = subprocess.call(cmd, env=dict(env, PIC0508_STEP=step), stdout=fh, stderr=subprocess.STDOUT,
                                       timeout=a.timeout_min * 60)
            except subprocess.TimeoutExpired:
                code = None
        text = open(log, encoding="utf-8", errors="replace").read()
        for line in text.splitlines():
            if line.startswith("[PIC]"):
                print(line, flush=True)
        if "Traceback (most recent call last)" in text:
            i = text.index("Traceback (most recent call last)")
            print(text[i:i + 2000], flush=True)
        done = "[PIC] DONE" in text
        ok = ok and done
        print(f"== start {step}: exit {code}, {'done' if done else 'NOT done'} in {time.time() - t1:.0f} s "
              f"(log {log})", flush=True)
    print(f"== pictures in {out} ({time.time() - t0:.0f} s in all)", flush=True)
    if ok:
        shutil.rmtree(work, ignore_errors=True)
    return 0 if ok else 1


# =================================================================================================== inside the app


def _app():
    import bpy

    OUT = os.environ["PIC0508_OUT"]
    WORK = os.environ["PIC0508_WORK"]
    MINE = os.path.join(WORK, "mine")
    PROPS = os.path.join(MINE, "Props")
    PHOTOS = os.path.join(MINE, "HDRI")
    S = {}
    STEPS = []

    def log(*a):
        print("[PIC]", " ".join(str(x) for x in a), flush=True)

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

    def override():
        win, area, region = view()
        return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)

    def redraw():
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                area.tag_redraw()

    def mat_wins():
        return mod("blender.ops_material_picker").materials_windows()

    def state():
        return bpy.context.window_manager.fresing_matpick

    def run(*args):
        subprocess.run(list(args), check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def save_png(src, dst, crop=None):
        cmd = ["convert", src]
        if crop:
            cmd += ["-crop", "{}x{}+{}+{}".format(*crop), "+repage"]
        run(*cmd, "-strip", "-define", "png:compression-level=9", dst)

    def shot(name, crop=None):
        """The whole screen as ``name``.png and, when ``crop`` = (w, h, x, y) from the top left, ``name``_crop.png."""
        raw = os.path.join(WORK, name + "_raw.png")
        run("import", "-window", "root", raw)
        save_png(raw, os.path.join(OUT, name + ".png"))
        if crop:
            save_png(raw, os.path.join(OUT, name + "_crop.png"), crop)
        log("picture", name, "crop" if crop else "", crop or "")

    def win_crop(side="right", w=1200, h=800):
        """A 1:1 piece of the Assets window: its top ``h`` px, the ``side`` (left / right) ``w`` px."""
        win = mat_wins()[0]
        top = H - win.y - win.height
        w, h = min(w, win.width), min(h, win.height)
        x = win.x if side == "left" else win.x + win.width - w
        return w, h, max(0, x), max(0, top)

    def gradient(path, a, b, size=256):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        run("convert", "-size", f"{size}x{size}", f"gradient:{a}-{b}", "-strip", path)

    def blend(path, name, size):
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

    def exr(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        img = bpy.data.images.new("fr picture photo", 64, 32, float_buffer=True)
        px = []
        for j in range(32):
            sky = j / 31.0
            px += [0.35 + 0.4 * sky, 0.45 + 0.4 * sky, 0.55 + 0.45 * sky, 1.0] * 64
        img.pixels.foreach_set(px)
        img.filepath_raw = path
        img.file_format = "OPEN_EXR"
        img.save()
        bpy.data.images.remove(img)

    def step(fn):
        STEPS.append(fn)
        return fn

    def wait(name, cond, seconds=30.0):
        def fn():
            S.setdefault("t_wait", time.time())
            try:
                ok = cond()
            except Exception:  # noqa: BLE001
                ok = False
            if ok or time.time() - S["t_wait"] > seconds:
                log(("ok: " if ok else "NOT: ") + name, f"{time.time() - S.pop('t_wait'):.1f} s")
                return 0.3
            redraw()
            return "again"
        STEPS.append(fn)

    # ------------------------------------------------------------------------------------------ both starts

    @step
    def s_start():
        if pkg() is None and S.setdefault("t_on", 0) < 40:
            S["t_on"] += 1
            return "again"
        win, area, _r = view()
        win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)     # the splash swallows keys
        win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
        log("start", STEP, "online access:", bpy.app.online_access)
        return 0.5

    @step
    def s_pack():
        from importlib import import_module
        folder = os.environ["FRESING_ASSETS"]
        if STEP == "1":
            tp = import_module(pkg() + ".pccheck.assets_test_pack")
            shutil.rmtree(folder, ignore_errors=True)
            tp.make(folder, "1.0.0")
        assets = mod("blender.assets")
        assets.forget()
        p = mod("blender.prefs").get()
        if p is not None and hasattr(p, "assets_use"):
            p.assets_use = True
        reg = assets.registry()
        log("test pack:", reg.version if reg.pack is not None else "NOT FOUND")
        # the test pack's environment / prop pictures are flat stand-in squares: show the app's own drawings instead
        # (the owner's OK round – with a real pack its own picture wins, as before)
        src = mod("blender.asset_sources")
        was = src._pack_picture
        src._pack_picture = lambda r, fid: "" if fid.split(":")[0] in ("environment", "prop") else was(r, fid)
        src.forget()
        return 0.3

    @step
    def s_import():
        data = os.path.join(os.path.dirname(mod("").__file__), "data", "test_crane_a.step")
        with override():
            bpy.ops.fresing.import_step("EXEC_DEFAULT", filepath=data, quality="draft")
        return 1.0

    wait("the test crane is imported", lambda: len(bpy.context.scene.fresing.groups) >= 3, 120)

    @step
    def s_settle_import():
        S.setdefault("n", 0)
        S["n"] += 1
        if S["n"] < 15:
            return "again"                                # a few seconds for the import's last steps
        try:
            with override():
                bpy.ops.view3d.view_all()                 # the crane in the view behind the window
        except Exception:  # noqa: BLE001
            pass
        return 0.5

    if STEP == "1":
        @step
        def s_library():
            libs = mod("blender.libraries")
            LB = mod("core.libraries")
            # Mine: the test pallet with its asset.json and a picture, a 360° photo with its asset.json and a picture
            pallet = blend(os.path.join(PROPS, "Test pallet", "test_pallet.blend"), "Test pallet", (1.2, 0.8, 0.144))
            LB.write_sidecar(os.path.dirname(pallet), LB.sidecar("Test pallet", "prop", "own", licence="own",
                                                                 pass_on=True, size_m=(1.2, 0.8, 0.144)))
            gradient(os.path.join(os.path.dirname(pallet), "preview.png"), "#c8a46e", "#7a5a32")
            photo = os.path.join(PHOTOS, "Yard photo", "yard.exr")
            exr(photo)
            LB.write_sidecar(os.path.dirname(photo), LB.sidecar("Yard photo", "hdri", "own", licence="own",
                                                                pass_on=True))
            gradient(os.path.join(os.path.dirname(photo), "preview.png"), "#a9c8ec", "#5d6f80")
            loc = mod("blender.locations")
            loc.add_mine("props", PROPS)
            loc.add_mine("backgrounds", PHOTOS)
            loc.wait_reach()
            # a library by address in Blender's cache: a prop on this PC, one not on this PC, a material
            with override():
                libs.add(LIB_NAME, LIB_URL)
            folder = libs.folder_of(libs.library(LIB_NAME))
            crate = blend(os.path.join(folder, "prop_crate.blend"), "Supplier crate", (1.2, 1.0, 0.9))
            body = open(crate, "rb").read()
            assets = [
                {"name": "Supplier crate", "id_type": "OBJECT", "file": "prop_crate.blend", "kind": "prop",
                 "size": [1.2, 1.0, 0.9], "pass_on": True, "licence": "CC0-1.0", "author": "Supplier (test)",
                 "description": "A wooden shipping crate"},
                {"name": "Supplier pallet", "id_type": "OBJECT", "file": "prop_pallet.blend", "kind": "prop",
                 "size": [1.2, 0.8, 0.144], "pass_on": True, "licence": "CC0-1.0", "author": "Supplier (test)",
                 "description": "A Euro pallet, loaded"},
                {"name": "Supplier blue paint", "id_type": "MATERIAL", "file": "material_paint.blend",
                 "kind": "material", "licence": "CC0-1.0", "author": "Supplier (test)"},
            ]
            LB.sample_listing(folder, name=LIB_NAME, assets=assets, files={"prop_crate.blend": body})
            for stem, a, b in (("prop_crate", "#b98a52", "#5e3f1f"), ("prop_pallet", "#d8c08e", "#6b5531"),
                               ("material_paint", "#4f86c6", "#173a66")):
                gradient(os.path.join(folder, stem + "_thumbnails", "x.webp"), a, b)
            libs._CACHE.clear()
            mod("blender.ops_asset_picker").SEEN.clear()
            mod("blender.asset_sources").refresh_local(force=True, wait=True)
            items = {i.name: i for k in ("prop", "hdri") for i in libs.items(k)}
            S["k_supplier"] = items["Supplier pallet"].key
            S["k_pallet"] = items["Test pallet"].key
            S["k_photo"] = items["Yard photo"].key
            log("items:", sorted(items))
            # the window as on a PC with internet (Blender itself runs offline here: nothing leaves the machine)
            AS = mod("blender.asset_sources")
            AS.online = lambda: True
            return 0.3
    else:
        @step
        def s_keys():
            libs = mod("blender.libraries")
            mod("blender.asset_sources").refresh_local(force=True, wait=True)
            items = {i.name: i for k in ("prop", "hdri") for i in libs.items(k)}
            S["k_supplier"] = items["Supplier pallet"].key
            log("offline start: items", sorted(items))
            return 0.3

    @step
    def s_open():
        mod("blender.ops_make")._kept()["sizes"]["materials"] = list(WIN)    # the window about 1700 x 1000
        s = bpy.context.scene.fresing
        s.groups_index = min(1, len(s.groups) - 1)
        tab = "MATERIALS" if STEP == "1" else "PROPS"
        with override():
            bpy.ops.fresing.materials("EXEC_DEFAULT", True, tab=tab)
        return 0.5

    wait("the Assets window opens", lambda: len(mat_wins()) == 1, 20)

    @step
    def s_settle():
        ok, _other = mod("blender.ops_settings").shows_only_the_page(mat_wins()[0])
        if not ok and S.setdefault("tries", 0) < 40:
            S["tries"] += 1
            return "again"
        w = mat_wins()[0]
        log("window", w.width, "x", w.height, "at", w.x, w.y)
        AP = mod("blender.asset_pictures")              # Fresing's own pictures: made in timer steps – all of them now
        UA = mod("blender.ui_asset_picker")
        for kind in ("environment", "prop"):
            for it in UA.all_items(kind):
                if it.builtin and it.code:
                    AP.image(kind, it.code, wait=True)
        log("asset pictures made:", sorted(AP.times()), {k: round(v, 2) for k, v in AP.times().items()})
        redraw()
        return 2.0

    def tab_shot(name, tab, key, side, seconds=1.5):
        def go():
            with override():
                bpy.ops.fresing.materials("EXEC_DEFAULT", True, tab=tab)
            if key is not None:
                state().asset_picked = S[key] if key in S else key
            redraw()
            return seconds
        STEPS.append(go)

        def take():
            shot(name, win_crop(side))
            return 0.3
        STEPS.append(take)

    if STEP == "1":
        tab_shot("01_materials", "MATERIALS", None, "right", 3.0)
        tab_shot("02_environments", "ENVIRONMENTS", "fresing:environment:FACTORY", "right")
        tab_shot("03_photos", "PHOTOS", "k_photo", "right")
        tab_shot("04_props", "PROPS", "k_supplier", "right")
        tab_shot("05_props_mine", "PROPS", "k_pallet", "right")

        @step
        def s_strips():
            with override():
                bpy.ops.fresing.asset_use("EXEC_DEFAULT", True, key=S["k_pallet"])
                bpy.ops.fresing.asset_use_photo("EXEC_DEFAULT", True, key=S["k_photo"])
                bpy.ops.fresing.materials_close("EXEC_DEFAULT", True)
            import inspect
            S["strips"] = "draw_strip" in inspect.getsource(mod("blender.ui"))
            P = mod("blender.panels")
            P.show_only(("FRESING_PT_scene", "FRESING_PT_props"))
            redraw()
            return 2.0

        @step
        def s_strips_shot():
            if not S["strips"]:
                log("SKIP 06_strips: ui.py does not draw the strips yet (ui_asset_picker.draw_strip)")
                return 0.3
            win, area, _r = view()
            ui = next(r for r in area.regions if r.type == "UI")
            top = H - (ui.y + ui.height)
            h = min(1100, ui.height)
            shot("06_strips", (ui.width, h, ui.x, max(0, top)))
            return 0.3
    else:
        tab_shot("07_offline", "PROPS", "k_supplier", "right", 2.0)

    @step
    def s_end():
        log("DONE")
        bpy.ops.wm.quit_blender()
        return None

    i = [0]

    def driver():
        if i[0] >= len(STEPS):
            return None
        fn = STEPS[i[0]]
        try:
            r = fn()
        except Exception:  # noqa: BLE001
            log("ERROR in", fn.__name__, traceback.format_exc())
            r = 0.5
        if r == "again":
            return 0.2
        i[0] += 1
        return r

    bpy.app.timers.register(driver, first_interval=3.0, persistent=True)


if STEP:
    _app()
elif __name__ == "__main__":
    sys.exit(_driver())
