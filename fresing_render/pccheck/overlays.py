"""1054d. Two throwaway windows, the same orbit and one drawing switch at a time."""
from contextlib import contextmanager
from dataclasses import replace
from functools import partial
import os
import sys
import time

from . import core
from .core import Line as line

WINDOWS = ((1920, 1080), (3840, 2040))
VIEWS = ((1134, 893), (3050, 1820))
SWITCHES = {
    "all overlays": ("show_overlays",),
    "outline": ("show_outline_selected",),
    "grid and axes": ("show_floor", "show_axis_x", "show_axis_y", "show_axis_z", "show_ortho_grid"),
    "origins": ("show_object_origins", "show_object_origins_all"),
    "relationship lines": ("show_relationship_lines",),
    "extras": ("show_extras",),
    "text": ("show_text",),
    "statistics": ("show_stats",),
}
_CHILD = "FRESING_OVERLAY_CHECK"
_called = set()
_skip = set()


def lines(registered):
    """Reuse the Stress import without adding a run to Stress history or timing the whole suite."""
    actions = {"stress.model": make, "stress.import_normal": load}
    setup = [replace(ln, modes=("overlays",), fn=actions[ln.id]) for ln in registered if ln.id in actions]
    setup[1] = replace(setup[1], title="Import the test machine", what="Read the STEP file once at Normal detail",
                       shows="The time to prepare the views", not_shown="A second import from the cache")
    for size, window in zip(("small", "large"), WINDOWS):
        setup.append(line("overlays." + size, "Turning the view · " + size + " window", "next", ("overlays",),
                               partial(check, window), requires=("stress.import_normal",),
                               what="Turn the same way with one switch changed each time, then with half the parts",
                               shows="Milliseconds saved per picture, largest first. A negative number means slower.",
                               not_shown="Screen refresh and Live preview", expected=50))
    return setup


def make(ctx):
    from . import stress
    ctx.stress_step = os.path.join(ctx.work, "stress_topside.step")
    info = stress.make_model(ctx.stress_step, timeout=min(220, ctx.overlay_deadline - time.monotonic()))
    ctx.metric("parts", info["placed"])


def load(ctx):
    """Bound the STEP reader as well as the two windows. Build from its cache once."""
    from ..blender import ops_import
    from ..importer.runner import ImportJob
    from . import runner
    job = ImportJob(ctx.stress_step, "normal", ops_import.cache_root())
    if not job.cached:
        job.start()
        try:
            while not job.poll():
                runner.check_cancel()
                if time.monotonic() > ctx.overlay_deadline - 60:
                    raise RuntimeError("The STEP reader ran out of time")
                time.sleep(.2)
        finally:
            if not job.done:
                job.cancel()
        if job.error or not job.cached:
            raise RuntimeError(job.error or "Incomplete test model")
    ctx.fresh(ctx.stress_step, quality="normal")


def check(window, ctx):
    import bpy
    from . import stress
    exe = stress.orbit_program()
    if not exe:
        raise core.Skipped("Blender as a Python module has no window")
    blend = os.path.join(ctx.work, "Overlays.blend")
    if not os.path.isfile(blend):
        ctx.scene_of("stress.import_normal")
        bpy.ops.wm.save_as_mainfile(filepath=blend, copy=True)
    answer = os.path.join(ctx.work, ctx.result.id + ".json")
    cmd = stress.orbit_command(exe, blend, answer, 9)
    cmd[4:6] = map(str, window)
    env = stress.orbit_env()
    env[_CHILD] = "1"
    env["FRESING_VIEW_INDEX"] = str(WINDOWS.index(window))
    remaining = ctx.overlay_deadline - time.monotonic()
    if remaining < 5:
        raise RuntimeError("The ten minutes ran out before the window opened")
    # Reserve most of what is left for the larger view, which draws five times as many pixels.
    budget = min(remaining * .4, 180) if window == WINDOWS[0] else remaining
    ans = stress.run_orbit_child(cmd, answer, answer + ".log", timeout=budget, env=env)
    if ans.get("error"):
        raise RuntimeError(ans["error"])
    for key in ("view", "renderer", "backend"):
        ctx.metric(key, "x".join(map(str, ans[key])) if key == "view" else ans[key])
    for case in ans["cases"]:
        prefix = str(case["objects"]) + " parts · "
        ctx.metric(prefix + "pictures per turn", case["pictures"])
        ctx.metric(prefix + "as opened", case["normal"], "ms")
        ctx.metric(prefix + "repeat", case["repeat"], "ms")
        if "selected" in case:
            ctx.metric(prefix + "selection size", case["selected"])
        if "recorder" in case:
            ctx.metric(prefix + "recorder, drawing code", case["recorder"], "ms/picture")
        for label, saved in sorted(case["saved"].items(), key=lambda pair: -pair[1]):
            ctx.metric(prefix + label, saved, "ms saved")
    return "Each row changes one thing. Compare the saving with the difference between the two unchanged turns."


@contextmanager
def switched(space, name):
    """Already off in the app? Measure the reverse and say so, never charge it to the original view."""
    obj, keys = (space, ("show_gizmo",)) if name == "handles" else (space.overlay, SWITCHES[name])
    original = {k: getattr(obj, k) for k in keys if hasattr(obj, k)}
    if not original:
        raise RuntimeError("No switch for " + name)
    on = not any(original.values())
    try:
        for key in original:
            setattr(obj, key, on)
        yield name + (" on" if on else " off")
    finally:
        for key, value in original.items():
            setattr(obj, key, value)


def listen():
    """Only inside the disposable child. Catch actual 3D registrations, including late ones.
    Blender holds the original function, so changing a module variable after registration would do nothing.
    """
    import bpy
    view = bpy.types.SpaceView3D
    add = view.draw_handler_add
    root = __package__.rsplit(".", 1)[0] + ".blender."

    def install(fn, args, region, stage):
        module = getattr(fn, "__module__", "")
        if region != "WINDOW" or not module.startswith(root) or module.endswith(".speed_recorder"):
            return add(fn, args, region, stage)
        label = module[len(root):] + "." + fn.__name__

        def draw(*values):
            _called.add(label)
            if label not in _skip:
                return fn(*values)
        return add(draw, args, region, stage)

    view.draw_handler_add = staticmethod(install)


def fit(view):
    """Match the view itself, allowing for different panel widths and Windows scaling.
    Blender rounds the dividers and can refuse to move one. Always report the actual pixels.
    """
    import bpy
    w, area, region = view
    width, height = VIEWS[int(os.environ["FRESING_VIEW_INDEX"])]
    with bpy.context.temp_override(window=w, area=area, region=region):
        move = bpy.ops.screen.area_move
        if not move.poll():
            return
        if abs(width - region.width) > 4:
            move(x=area.x + area.width, y=area.y + area.height // 2, delta=width - region.width)
        if abs(height - region.height) > 4:
            move(x=area.x + area.width // 2, y=area.y, delta=region.height - height)


def cases(view, turn):
    """Keep the original framing and rotation. No changes survive the child process."""
    import bpy
    space = view[1].spaces.active
    recorder = sys.modules.get(__package__.rsplit(".", 1)[0] + ".blender.speed_recorder")
    log = getattr(recorder, "_log", None)

    def cost():
        return sum(ms for key, ms in log.work_ms.items() if key.startswith("drawing "))

    pictures = 9

    def measure():
        turn(1)  # discard switch setup and shader compilation
        return turn(pictures)

    def one(count):
        nonlocal pictures
        _called.clear()
        warm = turn(1)
        if count == len(parts):  # use the same angles on the two object counts
            pictures = 3 if warm > 250 else 9
        if log is not None:
            start = cost()
        normal = turn(pictures)
        result = dict(objects=count, normal=normal, pictures=pictures)
        if log is not None:
            result["recorder"] = round((cost() - start) / pictures, 3)
        callbacks = sorted(_called)
        if not callbacks:
            raise RuntimeError("No Fresing drawing functions ran in the test window")
        changed = {}
        for name in (*SWITCHES, "handles"):
            with switched(space, name) as label:
                changed[label] = measure()
        # A project made in the background can still have Blender's factory
        # overlays. Compare the app template as a group as well.
        defaults = ("show_relationship_lines", "show_bones", "show_motion_paths")
        old = {key: getattr(space.overlay, key) for key in defaults}
        try:
            for key in defaults:
                setattr(space.overlay, key, False)
            changed["app defaults"] = measure()
        finally:
            for key, value in old.items():
                setattr(space.overlay, key, value)
        for name in ["all Fresing", *callbacks]:
            _skip.update(callbacks if name == "all Fresing" else [name])
            try:
                changed[name + " off"] = measure()
            finally:
                _skip.clear()
        result["repeat"] = measure()
        baseline = (normal + result["repeat"]) / 2
        result["saved"] = {k: round(baseline - v, 2) for k, v in changed.items()}
        return result

    parts = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.visible_get()]
    if len(parts) < 2:
        raise RuntimeError("The view has too few visible parts")
    result = [one(len(parts))]
    # The saved project can have nothing selected. Exercise the outline and
    # origin passes on the same 300 selected objects in both sizes as well.
    changed = [(o, i < 300) for i, o in enumerate(parts) if o.select_get() != (i < 300)]
    for ob, selected_state in changed:
        ob.select_set(selected_state)
    bpy.context.view_layer.update()
    selected = measure()
    for name in ("outline", "origins"):
        with switched(space, name) as label:
            result[0]["saved"]["selection · " + label] = round(selected - measure(), 2)
    result[0]["selected"] = sum(o.select_get() for o in parts)
    for ob, selected_state in changed:
        ob.select_set(not selected_state)
    for ob in parts[::2]:
        ob.hide_set(True)
    bpy.context.view_layer.update()
    result.append(one(sum(ob.visible_get() for ob in parts)))
    return result
