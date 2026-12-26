"""Task 0779: the review in the real app – the crane, the gantry and the 25k ship, in Blender Dark and Blender Light, and
the guide's two pictures. Invented / test models only.

    BLENDER_USER_RESOURCES=~/fr_user FRESING_WORKSPACE_START="All functions" P779_OUT=<folder> \
    P779_MODEL=crane | gantry | <ship.step> xvfb-run -a -s "-screen 0 1920x1200x24" \
        blender -p 0 0 1920 1200 --app-template fresing_render --python tasks/0779/shots0779.py
"""
import json
import os
import subprocess
import sys
import time
import traceback

import bpy

OUT = os.environ["P779_OUT"]
MODEL = os.environ.get("P779_MODEL", "crane")
NAME = "ship" if MODEL.endswith(".step") else MODEL
os.makedirs(OUT, exist_ok=True)
PRESETS = os.path.join(bpy.utils.resource_path("LOCAL"), "scripts", "presets", "interface_theme")
PKG = "bl_ext.user_default.fresing_render"


def mod(name):
    import importlib
    return importlib.import_module(PKG + "." + name)


def log(*a):
    print("[P779]", *a, flush=True)


def theme(name):
    bpy.ops.script.execute_preset(filepath=os.path.join(PRESETS, f"Blender_{name}.xml"),
                                  menu_idname="USERPREF_MT_interface_theme_presets")
    mod("blender.app_colour").apply()


def view():
    return mod("blender.ui_review").view_of()


def shot(name):
    subprocess.run(["import", "-window", "root", os.path.join(OUT, f"{NAME}_{name}.png")], check=False)
    log("shot", name)


def over(fn, **kw):
    win, area, region = view()
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
        return fn(**kw)


def build():
    tour = mod("blender.tour")
    if NAME == "ship":
        scene = tour._fresh((MODEL,), OUT)
        with open(MODEL[:-5] + ".joints.json", encoding="utf-8") as fh:
            sheet = json.load(fh)
        log("joints", mod("pccheck.stress").make_joints(scene, sheet))
    else:
        ts = tour.SETS[MODEL]
        scene = tour._fresh(ts.models, OUT)
        ts.build(tour.Build(scene, OUT, "0779"))
        mod("blender.animation").clear_keys(scene)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, NAME + ".blend"))
    return 2.0


def panel():
    P = mod("blender.panels")
    P.open_to("FRESING_PT_review")
    P.open_to("FRESING_PT_joints")
    P.redraw()
    M = mod("blender.review_marks")
    t0 = time.perf_counter()
    M.refresh(bpy.context.scene)
    log("refresh ms", round((time.perf_counter() - t0) * 1000, 1), "motions", len(M.S["rows"]),
        [r["name"] for r in M.S["rows"]])
    return 1.0


def card(name=None, k=0):
    def fn():
        M = mod("blender.review_marks")
        rows = M.S["rows"]
        r = next((r for r in rows if r["name"] == name), rows[min(k, len(rows) - 1)])
        t0 = time.perf_counter()
        over(bpy.ops.fresing.review_go, key=r["key"])
        log("card ms", round((time.perf_counter() - t0) * 1000, 1), r["name"])
        over(lambda: (bpy.ops.object.select_all(action="DESELECT")))
        for o in bpy.context.scene.objects:                       # the machine only, not the cameras round it
            if o.type == "MESH" and o.get("fr_uid") and o.visible_get():
                o.select_set(True)
        smooth, view_p = bpy.context.preferences.view.smooth_view, bpy.context.preferences.view
        view_p.smooth_view = 0
        over(bpy.ops.view3d.view_selected)
        view_p.smooth_view = smooth
        over(bpy.ops.object.select_all, action="DESELECT")
        return 2.0
    return fn


def mark():
    M = mod("blender.review_marks")
    log(over(bpy.ops.fresing.review_mark), M.S["said"])
    return 1.5


def moves():
    M = mod("blender.review_marks")
    for r in M.S["rows"]:
        over(bpy.ops.fresing.review_go, key=r["key"])
        why = M.start_move(bpy.context.scene)
        if why:
            log("no move", r["name"], why)
            continue
        mv, ts = M.S["move"], []
        for i in range(6):
            t0 = time.perf_counter()
            mv.at_time((i + 0.5) / 6 * M.SECONDS)
            bpy.context.view_layer.update()
            ts.append((time.perf_counter() - t0) * 1000)
        M.stop_move()
        log("test move", r["kind"], r["name"], "ms a step", round(sorted(ts)[3], 1))
    return 1.0


def trying():
    M = mod("blender.review_marks")
    f = next((c for c in M.S["card"]["fields"] if c["field"] in ("rot_max", "lin_max")), None)
    if f is not None:
        log(over(bpy.ops.fresing.review_card_try, field=f["id"], text="20" if f["field"] == "rot_max" else "300"),
            M.S["said"])
    return 1.5


def reset():
    over(bpy.ops.fresing.review_card_end, keep=False)
    return 1.0


def t(name):
    def fn():
        theme(name)
        return 1.5
    return fn


def s(name):
    def fn():
        shot(name)
        return 0.3
    return fn


def finish():
    d = mod("blender.ui_review").DRAWN
    log("draw error:", d["error"] or "none")
    bpy.ops.wm.quit_blender()


FIRST = {"crane": "Boom"}.get(NAME)
STEPS = [lambda: 1.0, build, panel, card(FIRST), s("card_dark"), mark, s("next_dark"), card(FIRST), trying, s("try_dark"),
         t("Light"), s("try_light"), reset, card(FIRST), s("card_light"), t("Dark"), moves, finish]
N = [0]


def run():
    if N[0] >= len(STEPS):
        return None
    try:
        r = STEPS[N[0]]()
    except Exception:                                                                    # noqa: BLE001
        log("ERROR", traceback.format_exc())
        r = 0.5
    N[0] += 1
    return r


bpy.app.timers.register(run, first_interval=3.0, persistent=True)
sys.stdout.flush()
