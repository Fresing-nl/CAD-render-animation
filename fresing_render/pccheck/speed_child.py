"""1054a. Windowed PC check. The parent stays on its own model, even in Stress."""
import importlib
import json
import os
import sys
import time
import traceback
from types import SimpleNamespace

import bpy
from mathutils import Quaternion


def module(path):
    root = next(n for n, m in tuple(sys.modules.items()) if n.split(".")[-1] == "fresing_render"
                and hasattr(m, "_all_classes"))
    return importlib.import_module(root + "." + path)


def draw(view, whole=False):
    # A window swap clears the current area. Re-enter for every operation.
    with bpy.context.temp_override(**view):
        if whole:
            for region in view["area"].regions:
                region.tag_redraw()
        else:
            view["region"].tag_redraw()
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP" if whole else "DRAW", iterations=1)


def measure(view):
    recorder = module("blender.speed_recorder")
    hover, panels = module("blender.hover"), module("blender.panels")
    header = module("blender.ui_header")
    c = bpy.context
    area, region = view["area"], view["region"]
    rv = area.spaces.active.region_3d
    area.spaces.active.shading.type = "SOLID"
    for _ in range(2):
        with c.temp_override(**view):
            header.show_panel(area)
        draw(view, True)
    log = recorder._log
    log.start(time.perf_counter())
    for i in range(4):
        rv.view_rotation = rv.view_rotation @ Quaternion((0, 0, 1), .05)
        draw(view)
        log.beat(time.perf_counter())
    for i in range(4):
        rv.view_distance *= .95
        draw(view)
        log.beat(time.perf_counter())
    sections = list(module("core.places").SECTIONS)[:5]
    ui = next(r for r in area.regions if r.type == "UI")
    c.window_manager.fresing_tab = "ALL"
    start = time.perf_counter()
    opened = 0
    for section in sections:
        panels.fold_sections()
        panels.open_to(section)
        ui.tag_redraw()
        with c.temp_override(**view):
            bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
        opened += int(panels.is_open(section))
        log.beat(time.perf_counter())
    end = time.perf_counter()
    with c.temp_override(**view):
        for i in range(10):
            hover.move(c, SimpleNamespace(mouse_x=region.x+region.width//2+i, mouse_y=region.y+region.height//2))
        hover_ms = (time.perf_counter()-end)*100
        hover.end(None, c)
        recorder._finish(c)
    data = recorder._result
    s = data["summary"]
    return dict(turn=s["fps"].get("turn", 0), zoom=s["fps"].get("zoom", 0), panels=opened,
                hover=round(hover_ms, 3), pictures=len(data["frames"]),
                **{"five panels": round(1000*(end-start), 2), "longest wait": max((w[1] for w in s["worst"]), default=0),
                   "view triangles": data["project"]["view_triangles"]})


def run():
    importer = module("blender.ops_import")
    job = importer.ImportJob(module("pccheck.checks").MACHINE, "draft", importer.cache_root())
    if not job.cached:
        job.start()
        while not job.poll():
            time.sleep(.1)
        if job.error:
            raise RuntimeError("The test machine did not import")
    w, a, r = max(((w, a, r) for w in bpy.context.window_manager.windows for a in w.screen.areas
                   if a.type == "VIEW_3D" for r in a.regions if r.type == "WINDOW"),
                  key=lambda entry: entry[2].width * entry[2].height)
    view = dict(window=w, area=a, region=r)
    with bpy.context.temp_override(**view):
        c = bpy.context
        module("blender.workspaces").use_all(c.scene)
        importer.finish_import(c, job.cache_dir)
        c.region_data.view_perspective = "PERSP"
    machine = measure(view)
    with bpy.context.temp_override(**view):
        module("blender.maker_terrain").make(c.scene, width=1000, depth=1000, step=2)
        c.view_layer.update()
        c.region_data.view_distance = 850
    place = measure(view)
    return dict(width=w.width, height=w.height, machine=machine, place=place)


def tick():
    out = sys.argv[sys.argv.index("--")+1]
    try:
        result = run()
    except Exception as exc:
        traceback.print_exc()
        result = {"error": f"Speed recorder check failed: {exc}"}
    with open(out + ".part", "w", encoding="utf-8") as f:
        json.dump(result, f)
    os.replace(out + ".part", out)
    bpy.app.timers.register(quit_soon, first_interval=.2)


def quit_soon():
    bpy.ops.wm.quit_blender()


if __name__ == "__main__":
    bpy.app.timers.register(tick, first_interval=2)
