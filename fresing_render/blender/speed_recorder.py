"""1054a. One recorder per application, never attached to a scene or undo step."""
from pathlib import Path
from time import perf_counter

import bpy
from bpy.app.handlers import persistent
from bpy.props import StringProperty

from .. import __version__
from ..core.speed import LIMIT, MOVES, Recorder, archive, summary
from .speed_hooks import Hooks
from .speed_stats import Resources, project

_log = Recorder(perf_counter())
_hooks = _stats = _result = None
_draws = []
_views = {}
_ids = {}
_begin = {}
_second = -1
_next_sample = 0
_display = None


def _number(key):
    if len(_ids) >= 4096:
        return 0
    return _ids.setdefault(key, len(_ids)+1)


def _area_id(receiver):
    if isinstance(receiver, bpy.types.Area):
        return receiver.type + " " + str(_number(receiver.as_pointer()))
    if isinstance(receiver, bpy.types.Region):
        return receiver.type + " region " + str(_number(receiver.as_pointer()))
    a = bpy.context.area
    return "context " + (_area_id(a) if a else "unknown")


def _before():
    _begin[bpy.context.region.as_pointer()] = perf_counter(), sum(_log.work_ms.values())


def _after():
    global _display
    now = perf_counter()
    c = bpy.context
    region, rv, space = c.region, c.region_data, c.space_data
    if not rv or not region or not c.window:
        return
    key = region.as_pointer()
    begin, previous_ms = _begin.pop(key, (now, 0))
    view = _number((c.window.as_pointer(), c.area.as_pointer(), key))
    # Compare locally. No position, rotation or pointer goes into the log.
    state = (tuple(rv.view_rotation), (rv.view_distance, rv.view_camera_zoom, space.lens),
             (tuple(rv.view_location), tuple(rv.view_camera_offset)), space.shading.type)
    old = _views.get(view, state)
    _views[view] = state
    if any(abs(a-b) > 1e-6 for a, b in zip(state[0], old[0])):
        move = "turn"
    elif state[1] != old[1]:
        move = "zoom"
    else:
        move = "move" if state[2] != old[2] else ""
    live = state[3] == "RENDERED"
    cycles = getattr(c.scene, "cycles", None) if live else None
    if _display is None:
        import gpu
        _display = getattr(gpu.platform, "device_type_get", lambda: "GPU")()
    device = cycles.device if cycles and c.scene.render.engine == "CYCLES" else _display
    _log.frame(now, view, 1000*(now-begin), region.width, region.height, move,
               "live" if live else "plain", device, None, live and state != old,
               inside_ms=max(0, sum(_log.work_ms.values()) - previous_ms))


@persistent
def _changed(*args):
    _views.clear()
    _begin.clear()
    _ids.clear()
    _log.changes.append((perf_counter(), "project"))


@persistent
def _undo(*args):
    _views.clear()
    _begin.clear()
    _log.changes.append((perf_counter(), "undo"))


def _header(self, context):
    if _log.started is not None:
        row = self.layout.row(align=True)
        row.operator_context = "INVOKE_DEFAULT"
        row.operator("fresing.speed", text=f"{max(0, _second)} s · Stop", icon="REC").action = "stop"


def _refresh():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == "VIEW_3D":
                for reg in a.regions:
                    if reg.type == "HEADER":
                        reg.tag_redraw()


def _finish(context, recent=False):
    global _result
    now = perf_counter()
    _log.beat(now)
    d = _log.report(now, recent)
    try:
        counts = project(context)
    except (AttributeError, ReferenceError, RuntimeError):
        # A window or dependency graph may be disappearing during auto-stop.
        counts = {}
    d.update(version=__version__, project=counts, summary=summary(d),
             callbacks=bool(_hooks and _hooks.tool is not None),
             live_note="Samples unavailable in Blender RNA. Restarts inferred from changing views.")
    if hasattr(context.scene, "cycles"):
        d["preview_limit"] = context.scene.cycles.preview_samples
    _result = d
    _refresh()


def _tick():
    global _second, _next_sample
    if _stats is None:
        return None
    now = perf_counter()
    _log.beat(now)
    if now >= _next_sample:
        _next_sample = now+1
        _log.resources.append((now, _stats.read(now)))
    if _log.started is not None:
        elapsed = int(now - _log.started)
        if elapsed >= LIMIT and bpy.context.window_manager.windows:
            with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]):
                _finish(bpy.context)
                bpy.ops.fresing.speed("INVOKE_DEFAULT", action="result")
        elif elapsed != _second:
            _second = elapsed
            _refresh()
    return .016


def register():
    global _hooks, _stats, _log, _next_sample
    if bpy.app.background or _draws:
        return
    _log = Recorder(perf_counter())
    _next_sample = 0
    _stats = Resources()
    _hooks = Hooks(_log, _area_id)
    try:
        _hooks.install()
    except (AttributeError, TypeError, RuntimeError, ValueError, KeyError):
        # Other add-ons and debuggers can take the monitoring slots. Keep
        # recording frame times and show the missing callbacks on the page.
        _hooks.remove()
    for f, stage in ((_before, "PRE_VIEW"), (_after, "POST_PIXEL")):
        _draws.append(bpy.types.SpaceView3D.draw_handler_add(f, (), "WINDOW", stage))
    bpy.types.VIEW3D_HT_header.prepend(_header)
    bpy.app.handlers.load_post.append(_changed)
    bpy.app.handlers.undo_post.append(_undo)
    if hasattr(bpy.app.handlers, "exit_pre"):
        bpy.app.handlers.exit_pre.append(_shutdown)
    bpy.app.timers.register(_tick, first_interval=.1, persistent=True)


@persistent
def _shutdown(*args):
    """Stop monitoring before Python starts freeing the app's callbacks."""
    global _stats, _hooks
    if _hooks:
        _hooks.remove()
        _hooks = None
    if _stats:
        _stats.close()
        _stats = None


def unregister():
    global _result
    _shutdown()
    if _shutdown in getattr(bpy.app.handlers, "exit_pre", ()):
        bpy.app.handlers.exit_pre.remove(_shutdown)
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)
    if _draws:
        bpy.types.VIEW3D_HT_header.remove(_header)
    while _draws:
        bpy.types.SpaceView3D.draw_handler_remove(_draws.pop(), "WINDOW")
    for group, fn in ((bpy.app.handlers.load_post, _changed), (bpy.app.handlers.undo_post, _undo)):
        if fn in group:
            group.remove(fn)
    _result = None
    _views.clear()
    _begin.clear()
    _ids.clear()


class FRESING_OT_speed(bpy.types.Operator):
    """Time the view and slow clicks. Start a recording or look back 30 seconds. Only you can save or send it"""

    bl_idname = "fresing.speed"
    bl_label = "Record what is slow…"
    fr_client_view = "Reads timings only, never changes the project"
    fr_form = "popup"  # dismiss on starting so the user can work
    action: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, default="menu")

    @classmethod
    def description(cls, context, properties):
        return {
            "start": "Time the next five minutes at most. Click Stop in the view when you have seen the delay",
            "stop": "Stop recording and show the longest waits. Save them only if you choose to",
            "recent": "Show the last 30 seconds from memory. You can save the timings on the next page",
            "result": "Open the last result again to read or save it",
        }.get(properties.action, cls.__doc__)

    def invoke(self, context, event):
        global _second, _next_sample
        if self.action == "start":
            _next_sample = 0
            _log.start(perf_counter())
            _second = 0
            _refresh()
            return {"FINISHED"}
        if self.action in ("stop", "recent"):
            _finish(context, self.action == "recent")
            self.action = "result"
        return context.window_manager.invoke_popup(self, width=490)

    def draw(self, context):
        layout = self.layout
        layout.operator_context = "INVOKE_DEFAULT"
        if self.action == "result" and _result:
            s = _result["summary"]
            layout.label(text=f"Recording · {_result['seconds']:.1f} s", icon="TIME")
            for move, fps in s["fps"].items():
                layout.label(text=f"{MOVES[move]} the view · {fps:g} pictures a second")
            if not _result["callbacks"]:
                layout.label(text="Callback timing unavailable.", icon="INFO")
            if _result["at_capacity"]:
                layout.label(text="History full. Some older details may be missing.", icon="INFO")
            if s["worst"]:
                _, ms, title, _ = s["worst"][0]
                layout.label(text=f"Longest wait · {ms/1000:.2f} s · {title}")
                layout.label(text="Start   " + s["line"] + "   End")
                box = layout.box()
                for at, ms, title, _ in s["worst"]:
                    box.label(text=f"At {at/1000:.1f} s     {ms:.0f} ms     {title}")
            else:
                layout.label(text="No waits over 50 ms.")
            layout.operator("fresing.speed_save", icon="FILE_TICK")
        elif _log.started is not None:
            layout.operator(self.bl_idname, text="Stop", icon="REC").action = "stop"
        else:
            layout.label(text="Work as usual, then press Stop in the view within five minutes.")
            layout.operator(self.bl_idname, text="Start", icon="REC").action = "start"
            layout.operator(self.bl_idname, text="The last 30 seconds were slow", icon="TIME").action = "recent"
            if _result:
                layout.operator(self.bl_idname, text="Last recording", icon="FILE").action = "result"

    def execute(self, context):
        return {"FINISHED"}


class FRESING_OT_speed_save(bpy.types.Operator):
    """Choose where to save one zip of timings. Open speed.json to read it. Nothing is sent"""

    bl_idname = "fresing.speed_save"
    bl_label = "Save for Fresing…"
    fr_client_view = "Writes anonymous timings to a new zip only"
    filepath: StringProperty(subtype="FILE_PATH", options={"SKIP_SAVE"}, description="New zip for these timings")

    def invoke(self, context, event):
        self.capture = _result
        self.filepath = "Fresing speed.zip"
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        capture = getattr(self, "capture", _result)
        if not capture:
            return {"CANCELLED"}
        path = Path(bpy.path.ensure_ext(self.filepath, ".zip"))
        try:
            blob = archive(capture)
            with path.open("xb") as f:
                f.write(blob)
        except FileExistsError:
            self.report({"ERROR"}, "Pick a new name. That file already exists")
            return {"CANCELLED"}
        except (ValueError, OSError):
            self.report({"ERROR"}, "Could not save this recording. Try another folder or a shorter recording")
            return {"CANCELLED"}
        self.report({"INFO"}, "Saved locally. Nothing was sent")
        return {"FINISHED"}


CLASSES = (FRESING_OT_speed, FRESING_OT_speed_save)
