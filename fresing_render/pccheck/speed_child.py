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


def draw(view, log):
    """Wait for POST_PIXEL in the requested region without nesting Blender's draw loop."""
    start = time.perf_counter()
    region = view["region"]
    region.tag_redraw()
    while not log.frames or log.frames[-1][0] < start:
        if time.perf_counter() - start > 15:
            raise RuntimeError("The test view did not draw")
        yield .001


def measure(view):
    recorder = module("blender.speed_recorder")
    hover, panels = module("blender.hover"), module("blender.panels")
    header = module("blender.ui_header")
    c = bpy.context
    area, region = view["area"], view["region"]
    rv = area.spaces.active.region_3d
    area.spaces.active.shading.type = "SOLID"
    log = recorder._log
    with c.temp_override(**view):
        header.show_panel(area)
    yield from draw(view, log)
    yield from draw(view, log)
    log.start(time.perf_counter())
    for i in range(4):
        rv.view_rotation = rv.view_rotation @ Quaternion((0, 0, 1), .05)
        yield from draw(view, log)
    for i in range(4):
        rv.view_distance *= .95
        yield from draw(view, log)
    titles = module("core.places").SECTIONS
    ui = next(r for r in area.regions if r.type == "UI")
    c.window_manager.fresing_tab = "ALL"
    opened = 0
    seen = set()
    work = log.work

    def observe(label, *args):
        seen.add(label)
        work(label, *args)

    # A changed fold flag alone proves nothing about what was drawn.
    log.work = observe
    start = time.perf_counter()
    try:
        # Keep thumbnail and environment preview jobs out of this repeatable run.
        for suffix in ("import", "structure", "motion", "animation", "queue"):
            section = "FRESING_PT_" + suffix
            panels.fold_sections()
            panels.open_to(section)
            seen.clear()
            ui.tag_redraw()
            begin = time.perf_counter()
            while "panel " + titles[section] not in seen:
                if time.perf_counter() - begin > 15:
                    raise RuntimeError("Panel did not draw: " + titles[section])
                yield .001
            opened += int(panels.is_open(section))
    finally:
        del log.work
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
    machine = yield from measure(view)
    module("blender.panels").fold_sections()
    yield .1
    while bpy.app.is_job_running("RENDER_PREVIEW") or bpy.app.is_job_running("RENDER"):
        yield .1
    with bpy.context.temp_override(**view):
        module("blender.maker_terrain").make(c.scene, width=1000, depth=1000, step=2)
        c.view_layer.update()
        c.region_data.view_distance = 850
    place = yield from measure(view)
    module("blender.panels").fold_sections()
    return dict(width=w.width, height=w.height, machine=machine, place=place)


def tick():
    out = sys.argv[sys.argv.index("--")+1]
    try:
        return next(steps)
    except StopIteration as done:
        result = done.value
    except Exception as exc:
        traceback.print_exc()
        result = {"error": f"Speed recorder check failed: {exc}"}
    try:
        with open(out + ".part", "w", encoding="utf-8") as f:
            json.dump(result, f)
        os.replace(out + ".part", out)
    finally:
        bpy.app.timers.register(quit_soon, first_interval=.2)


def quit_soon():
    # The app can still be rendering thumbnails on a worker.
    # Return to the event loop so Blender can finish them before teardown.
    if bpy.app.is_job_running("RENDER_PREVIEW") or bpy.app.is_job_running("RENDER"):
        return .25
    # Release the Python monitoring callbacks before Blender frees the scene.
    module("blender.speed_recorder").unregister()
    try:
        bpy.ops.wm.quit_blender()
    except RuntimeError:
        return .25
    return None


if __name__ == "__main__":
    steps = run()
    bpy.app.timers.register(tick, first_interval=2)
