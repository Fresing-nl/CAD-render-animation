"""The graphics card while rendering (task 0567): the app's side of ``core/render_pace.py``.

- **the standard** – per user, kept over a restart in its own small file ``<config>/fresing_render_pace.json`` (an
  extension's preferences are not kept over a restart with the app template on: CLAUDE.md section 8, task 0278);
  ``FRESING_RENDER_PACE_FILE`` moves it (tests, the PC check). Nothing of it is stored in a project;
- the **Settings section** "Graphics card while rendering" (``draw_settings``, one call in ``ui_settings.py``), drawn
  from a property group on the window manager whose properties only get / set the file (nothing stored, no update
  of the scene at a set);
- **the choice for a new queue job** (``for_new_job``): the question before a render picked a row (``chosen``) or
  the standard; a job keeps what it was given (``queue.py`` key ``pace``); a job without one renders at full speed;
- the rows of the question before a render (``CHOICES``, ``choice_value``) and the times they say (``paced``);
- the in-app picture's temperature guard (``too_hot``).
"""

from __future__ import annotations

import json
import os
import threading
import time
from contextlib import contextmanager

import bpy
from bpy.props import BoolProperty, EnumProperty, IntProperty, PointerProperty

from ..core import render_pace as RP
from ..core import server_words

STORE = "fresing_render_pace.json"
STORE_ENV = "FRESING_RENDER_PACE_FILE"
_CACHE = {"path": "", "mtime": None, "value": None}
_CHOSEN = {"key": None}

# the question's rows: key, label, tooltip
CHOICES = (
    ("STANDARD", "My standard", "As set in Settings > General > Graphics card while rendering"),
    ("FULL", "Full speed", "No rests, no temperature limit: the fastest"),
    ("QUIET", "Quiet", "The quiet hours' load and temperature at every hour: slower, cooler, quieter"),
)


def path() -> str:
    env = os.environ.get(STORE_ENV)
    if env:
        return env
    try:
        cfg = bpy.utils.user_resource("CONFIG")
    except Exception:  # noqa: BLE001
        cfg = ""
    return os.path.join(cfg or os.path.expanduser("~"), STORE)


def standard() -> dict:
    """The user's standard (cleaned); the factory standard = full speed, no quiet hours, nothing at the end."""
    p = path()
    try:
        mtime = os.path.getmtime(p)
    except OSError:
        mtime = None
    if _CACHE["path"] == p and _CACHE["mtime"] == mtime and _CACHE["value"] is not None:
        return dict(_CACHE["value"])
    raw = None
    if mtime is not None:
        try:
            with open(p, encoding="utf-8-sig") as fh:
                raw = json.load(fh)
        except (OSError, ValueError):
            raw = None
    value = {k: v for k, v in RP.clean(raw).items() if k in RP.DEFAULT_STANDARD}
    _CACHE.update(path=p, mtime=mtime, value=value)
    return dict(value)


def save(choices: dict) -> None:
    p = path()
    value = {k: v for k, v in RP.clean(choices).items() if k in RP.DEFAULT_STANDARD}
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(value, fh, indent=1)
    os.replace(tmp, p)
    _CACHE.update(path=p, mtime=os.path.getmtime(p), value=value)
    _redraw()


def set_standard(**change) -> None:
    save(dict(standard(), **change))


def _redraw() -> None:
    try:
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                area.tag_redraw()
    except Exception:  # noqa: BLE001
        pass


# ---------------------------------------------------------------------------
# the choice of a render that starts now
# ---------------------------------------------------------------------------

@contextmanager
def chosen(key: str | None):
    """The question's row while its Make starts (``estimate.start``): the job it adds carries that choice."""
    old = _CHOSEN["key"]
    _CHOSEN["key"] = key if key in {c[0] for c in CHOICES} else None
    try:
        yield
    finally:
        _CHOSEN["key"] = old


def chosen_key() -> str | None:
    return _CHOSEN["key"]


def choice_value(key: str | None) -> dict:
    """The limits a row of the question gives a job."""
    if key == "FULL":
        return RP.job_value({})
    if key == "QUIET":
        return RP.quiet_always(standard())
    return RP.job_value(standard())


def for_new_job() -> dict:
    """What a job added now carries: the question's row, else the standard."""
    return choice_value(_CHOSEN["key"])


def when_done_standard() -> str:
    return standard()["when_done"]


def paced(seconds: float | None, choice: dict | None, start: float | None = None, cpu: float = 0.0) -> float | None:
    """A render time with the rests of ``choice`` (``cpu`` s of it are set-up / encoding: no rests)."""
    if seconds is None or choice is None or RP.is_full(choice):
        return seconds
    cpu = min(max(0.0, cpu), seconds)
    return RP.wall_seconds(seconds - cpu, cpu, time.time() if start is None else start, choice)


def question_rows(what: str) -> list[tuple[str, str, str]]:
    """(key, words, tooltip) of the question's graphics-card rows for a Make (``what``): the standard first, then
    the choices that differ from it. A picture is one frame (no rests): none. The queue: each job keeps its own, a row
    gives every job that starts the same."""
    if what == "PICTURE":
        return []
    rows, seen = [], set()
    for key, label, tip in CHOICES:
        value = choice_value(key)
        sig = json.dumps(value, sort_keys=True)
        if sig in seen:
            continue
        seen.add(sig)
        words = RP.short(value)
        rows.append((key, words if key != "STANDARD" or what != "QUEUE" else "as each job is set", tip))
    return rows


# ---------------------------------------------------------------------------
# the in-app picture: the temperature guard before its start
# ---------------------------------------------------------------------------

def too_hot(choice: dict | None = None, gpu=None) -> tuple[float, int] | None:
    """(°C now, max °C) when the card is at or above this hour's max, else None (no max, no card, cool enough)."""
    c = RP.clean(choice if choice is not None else standard())
    max_t = RP.limits_at(c, time.time())[1]
    if not max_t:
        return None
    read = (gpu or RP.read_gpu)()
    if not read or read.get("temp") is None:
        return None
    return (read["temp"], max_t) if read["temp"] >= max_t else None


_WAIT = {"make": None, "max": 0, "since": 0.0}


def ask_hot(context, make, hot: tuple[float, int]) -> None:
    """The card is too hot for a new picture: wait (it starts by itself once 3 °C cooler), start anyway, cancel."""
    import uuid
    from . import estimate
    temp, max_t = hot
    token = uuid.uuid4().hex[:8]
    estimate._PENDING.clear()
    estimate._PENDING[token] = make

    def draw(menu, _context):
        layout = menu.layout
        layout.operator_context = "EXEC_DEFAULT"
        layout.operator("fresing.render_when_cool", icon="TIME",
                        text=f"Wait – it starts by itself at {max_t - RP.COOL_BY:.0f} °C").token = token
        layout.operator("fresing.make_estimate_start", text="Start now anyway", icon="PLAY").token = token
        layout.separator()
        layout.operator("fresing.make_estimate_cancel", text="Cancel", icon="CANCEL")

    context.window_manager.popup_menu(draw, title=f"The graphics card is at {temp:.0f} °C (your max: {max_t} °C)",
                                      icon="ERROR")


def _note(text: str) -> None:
    try:
        from . import ops_main
        ops_main.render_note(bpy.context.scene, text)
        _redraw()
    except Exception:  # noqa: BLE001
        pass


def _wait_tick():
    make = _WAIT["make"]
    if make is None:
        return None
    fresh, read = card(RP.GPU_READ_EVERY + 5)
    if not fresh:                            # nvidia-smi runs in a helper thread: look again in a moment
        return 1.0
    temp = read.get("temp") if read else None
    if temp is not None and temp > _WAIT["max"] - RP.COOL_BY:
        _note(RP.cooling_words(temp, _WAIT["max"]).capitalize() + " – the picture starts by itself")
        return RP.GPU_READ_EVERY
    _WAIT["make"] = None
    _note("")
    from . import estimate
    try:
        wm = bpy.context.window_manager
        win = wm.windows[0]
        area = next((a for a in win.screen.areas if a.type == "VIEW_3D"), win.screen.areas[0])
        region = next((r for r in area.regions if r.type == "WINDOW"), area.regions[0])
        with bpy.context.temp_override(window=win, area=area, region=region):
            estimate.start(make)
    except Exception as exc:  # noqa: BLE001 - say it, never an error from a timer
        _note(f"The picture did not start after the wait: {exc}")
    return None


def waiting_for_cool() -> bool:
    return _WAIT["make"] is not None


class FRESING_OT_render_when_cool(bpy.types.Operator):
    """Waits until the graphics card is 3 °C below your max temperature, then renders the picture by itself. Cancel
    under Render image stops the wait"""

    bl_idname = "fresing.render_when_cool"
    fr_try_gate = "renders the model as it stands"  # task 0777
    fr_client_view = "the graphics card's pace – the PC's, never the model (task 0567)"
    bl_label = "Wait until the card is cooler"
    bl_options = {"INTERNAL"}

    token: bpy.props.StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        from . import estimate
        make = estimate.pending(self.token)
        if make is None:
            self.report({"WARNING"}, "This question is out of date: click the button again")
            return {"CANCELLED"}
        hot = too_hot()
        _WAIT.update(make=make, max=hot[1] if hot else RP.limits_at(standard(), time.time())[1], since=time.time())
        if not bpy.app.timers.is_registered(_wait_tick):
            bpy.app.timers.register(_wait_tick, first_interval=0.1)
        return {"FINISHED"}


class FRESING_OT_render_wait_cancel(bpy.types.Operator):
    """Stops waiting for the graphics card to cool: the picture is not rendered"""

    bl_idname = "fresing.render_wait_cancel"
    fr_client_view = "the graphics card's pace – the PC's, never the model (task 0567)"
    bl_label = "Cancel the wait"

    def execute(self, context):
        _WAIT["make"] = None
        _note("")
        return {"FINISHED"}


# ---------------------------------------------------------------------------
# the Settings section
# ---------------------------------------------------------------------------

def _getter(key):
    def get(self):
        return standard()[key]
    return get


def _setter(key):
    def set_(self, value):
        if standard()[key] != value:
            set_standard(**{key: value})
    return set_


def _temp_get(key):
    def get(self):
        return standard()[key] or 80
    return get


def _temp_on_get(key):
    def get(self):
        return bool(standard()[key])
    return get


def _temp_on_set(key):
    def set_(self, value):
        now = standard()[key]
        if bool(now) != bool(value):
            set_standard(**{key: 80 if value else 0})
    return set_


def _clock_get(key, part):
    def get(self):
        h, m = standard()[key].split(":")
        return int(h) if part == "h" else int(m)
    return get


def _clock_set(key, part):
    def set_(self, value):
        h, m = (int(x) for x in standard()[key].split(":"))
        if part == "h":
            h = max(0, min(23, int(value)))
        else:
            m = max(0, min(59, int(value)))
        set_standard(**{key: f"{h:02d}:{m:02d}"})
    return set_


_WHEN = (("nothing", "Nothing", "The PC stays on when the queue is done"),
         ("sleep", "Sleep", "When the whole queue is done the PC goes to sleep after a 2-minute warning that Cancel in "
                            "the render queue stops"),
         ("shutdown", "Shut down", "When the whole queue is done the PC shuts down after a 2-minute warning "
                                   "(Cancel in the render queue stops it). A Fresing Render window with unsaved work "
                                   "or a long job running keeps the PC on, and so does a failed job"))


def _when_get(self):
    return [w[0] for w in _WHEN].index(standard()["when_done"])


def _when_set(self, value):
    set_standard(when_done=_WHEN[value][0])


def _queue_when_get(self):
    from . import queue
    try:
        return [w[0] for w in _WHEN].index(queue.when_done())
    except ValueError:
        return 0


def _queue_when_set(self, value):
    from . import queue
    try:
        queue.set_when_done(_WHEN[value][0])
    except Exception as exc:  # noqa: BLE001 - the queue's file is busy: say so, change nothing
        print("Fresing Render: when the queue is done could not be set:", exc)
    _redraw()


class FRRenderPace(bpy.types.PropertyGroup):
    """The standard of Settings > General > Graphics card while rendering: every value reads and writes the user's
    own file (``fresing_render_pace.json``), nothing is stored in a project."""

    load: IntProperty(
        name="Load", subtype="PERCENTAGE", min=RP.LOAD_MIN, max=RP.LOAD_MAX, get=_getter("load"), set=_setter("load"),
        description="How much of the time the graphics card renders. After each frame it rests: 50 % = it rests as "
                    "long as the frame took. 100 % = no rests, the fastest")
    temp_on: BoolProperty(
        name="Max temperature", get=_temp_on_get("max_temp"), set=_temp_on_set("max_temp"),
        description="Wait before the next frame while the graphics card is this hot, until it is 3 °C cooler. Needs "
                    "an NVIDIA card (its temperature is read with nvidia-smi, nothing is changed on the card)")
    max_temp: IntProperty(
        name="°C", min=RP.TEMP_MIN, max=RP.TEMP_MAX, get=_temp_get("max_temp"), set=_setter("max_temp"),
        description="The highest temperature the graphics card may reach while rendering (70 – 85 °C)")
    quiet_on: BoolProperty(
        name="Quiet hours", get=_getter("quiet_on"), set=_setter("quiet_on"),
        description="Between these hours the render uses its own, gentler load and temperature – for rendering over "
                    "night. The limits switch by themselves at the hours' start and end, also in the middle of a film")
    quiet_start_h: IntProperty(name="From", min=0, max=23, get=_clock_get("quiet_start", "h"),
                               set=_clock_set("quiet_start", "h"),
                               description="The hour the quiet hours begin (22 = 22:00; past midnight is fine)")
    quiet_start_m: IntProperty(name=":", min=0, max=59, get=_clock_get("quiet_start", "m"),
                               set=_clock_set("quiet_start", "m"), description="The minute the quiet hours begin")
    quiet_end_h: IntProperty(name="To", min=0, max=23, get=_clock_get("quiet_end", "h"),
                             set=_clock_set("quiet_end", "h"),
                             description="The hour the quiet hours end (7 = 07:00 the next morning)")
    quiet_end_m: IntProperty(name=":", min=0, max=59, get=_clock_get("quiet_end", "m"),
                             set=_clock_set("quiet_end", "m"), description="The minute the quiet hours end")
    quiet_load: IntProperty(
        name="Load", subtype="PERCENTAGE", min=RP.LOAD_MIN, max=RP.LOAD_MAX, get=_getter("quiet_load"),
        set=_setter("quiet_load"),
        description="How much of the time the graphics card renders in the quiet hours (60 % = it rests 2 s after a "
                    "frame of 3 s): quieter and cooler, slower")
    quiet_temp_on: BoolProperty(
        name="Max temperature", get=_temp_on_get("quiet_max_temp"), set=_temp_on_set("quiet_max_temp"),
        description="In the quiet hours: wait before the next frame while the graphics card is this hot, until it is "
                    "3 °C cooler (NVIDIA cards)")
    quiet_max_temp: IntProperty(
        name="°C", min=RP.TEMP_MIN, max=RP.TEMP_MAX, get=_temp_get("quiet_max_temp"), set=_setter("quiet_max_temp"),
        description="The highest temperature in the quiet hours (70 – 85 °C)")
    when_done: EnumProperty(
        name="When the queue is done", items=_WHEN, get=_when_get, set=_when_set,
        description="What the PC does when the whole render queue is done. The render queue can change it for one "
                    "queue")
    queue_when_done: EnumProperty(
        name="When done", items=_WHEN, get=_queue_when_get, set=_queue_when_set,
        description="What the PC does when this render queue is done – only after Start queue's whole queue: not "
                    "after Stop or a failed job, not after Render animation or a Time test started by itself. Sleep "
                    "and Shut down come with a 2-minute warning that Cancel here stops; unsaved work in a Fresing "
                    "Render window keeps the PC on. Used once: the next queue starts from your standard in Settings")


def ui_values(context=None):
    wm = (context or bpy.context).window_manager
    return getattr(wm, "fresing_render_pace", None)


def draw_settings(layout, context) -> None:
    """Settings > General > Graphics card while rendering (its section, order 60: ``SETTINGS_SECTIONS`` below)."""
    v = ui_values(context)
    col = layout.column()
    col.label(text="Graphics card while rendering", icon="MEMORY")
    if v is None:
        col.label(text="(not there – is the extension switched on?)")
        return
    std = standard()
    row = col.row(align=True)
    row.prop(v, "load", slider=True)
    row = col.row(align=True)
    row.prop(v, "temp_on")
    sub = row.row(align=True)
    sub.active = v.temp_on
    sub.prop(v, "max_temp")
    col.prop(v, "quiet_on")
    box = col.box()
    box.active = v.quiet_on
    row = box.row(align=True)
    row.prop(v, "quiet_start_h")
    row.prop(v, "quiet_start_m")
    row.separator()
    row.prop(v, "quiet_end_h")
    row.prop(v, "quiet_end_m")
    box.prop(v, "quiet_load", slider=True)
    row = box.row(align=True)
    row.prop(v, "quiet_temp_on")
    sub = row.row(align=True)
    sub.active = v.quiet_temp_on
    sub.prop(v, "quiet_max_temp")
    col.prop(v, "when_done")
    from . import server_link, ui
    if server_link.is_set_up():                # task 0878b
        ui.hint(col, context, server_words.NO_SLEEP)
    ui.hint(col, context, RP.long_words(std) + ". The render queue and the question before a long render can choose "
            "otherwise for one render; the Time test always runs at full speed")
    if (std["max_temp"] or (std["quiet_on"] and std["quiet_max_temp"])) and not gpu_readable():
        ui.hint(col, context, "This PC's graphics card temperature cannot be read (no NVIDIA card or no nvidia-smi): "
                "the temperature limit does nothing here")
    col.operator("fresing.render_pace_reset", icon="LOOP_BACK")


_CARD = {"at": 0.0, "value": None, "busy": False}


def card(max_age: float) -> tuple[bool, dict | None]:
    """The card's last reading and whether it is at most ``max_age`` seconds old. An older one starts a new read in
    a helper thread: nvidia-smi takes 0.1–0.5 s (up to its 10 s time-out on a hung driver), never on the UI's
    thread."""
    fresh = _CARD["at"] and time.time() - _CARD["at"] <= max_age
    if not fresh and not _CARD["busy"]:
        _CARD["busy"] = True

        def read():
            try:
                _CARD["value"] = RP.read_gpu()
            finally:
                _CARD["at"] = time.time()
                _CARD["busy"] = False
        threading.Thread(target=read, name="fresing-nvidia-smi", daemon=True).start()
    return bool(fresh), _CARD["value"]


def gpu_readable() -> bool:
    """nvidia-smi answers (read at most once a minute, in a helper thread; until the first answer: yes)."""
    _, value = card(60.0)
    return value is not None or not _CARD["at"]


class FRESING_OT_render_pace_reset(bpy.types.Operator):
    """Puts the graphics card's standard back to full speed, no temperature limit, no quiet hours and nothing when the
    queue is done. Jobs already in the queue keep what they were given"""

    bl_idname = "fresing.render_pace_reset"
    fr_client_view = "the graphics card's pace – the PC's, never the model (task 0567)"
    bl_label = "Back to full speed"

    def execute(self, context):
        save(dict(RP.DEFAULT_STANDARD))
        return {"FINISHED"}


# ---------------------------------------------------------------------------
# the render queue: each job's value, when the queue is done
# ---------------------------------------------------------------------------

class FRESING_OT_queue_pace(bpy.types.Operator):
    """Changes how the graphics card works for the selected waiting job: your standard from Settings, full speed, or
    the quiet hours' gentler limits at every hour. A job that is rendering keeps what it started with"""

    bl_idname = "fresing.queue_pace"
    fr_client_view = "the graphics card's pace – the PC's, never the model (task 0567)"
    bl_label = "Graphics card for this job"

    key: EnumProperty(name="Graphics card", items=[(k, label, tip) for k, label, tip in CHOICES])

    @classmethod
    def poll(cls, context):
        from . import queue
        s = context.scene.fresing
        if not 0 <= s.queue_index < len(s.queue):
            return False
        job = s.queue[s.queue_index]
        return job.status in ("WAITING", "STOPPED", "FAILED") and queue.may_change(context.scene, job)

    def execute(self, context):
        from . import queue
        s = context.scene.fresing
        job = s.queue[s.queue_index]
        try:
            n = queue.set_pace(context.scene, {job.job_id}, choice_value(self.key))
        except Exception as exc:  # noqa: BLE001 - the queue's file is busy
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        if not n:
            self.report({"WARNING"}, "Only a waiting job can be changed")
            return {"CANCELLED"}
        _redraw()
        return {"FINISHED"}


class FRESING_OT_queue_end_cancel(bpy.types.Operator):
    """Stops the sleep or shut-down that the render queue started when it was done: the PC stays on"""

    bl_idname = "fresing.queue_end_cancel"
    fr_client_view = "the graphics card's pace – the PC's, never the model (task 0567)"
    bl_label = "Cancel"

    def execute(self, context):
        from . import queue
        if not queue.cancel_ending(context.scene):
            self.report({"INFO"}, "Nothing to cancel")
            return {"CANCELLED"}
        queue.set_when_done("nothing")
        self.report({"INFO"}, "The PC stays on")
        _redraw()
        return {"FINISHED"}


def draw_queue_job(box, context, scene, job) -> None:
    """The selected job's line in 7 Render queue: "Graphics card: 70 % · quiet 22:00–07:00" + Change."""
    from . import queue, ui, ui_server
    if ui_server.cards_are_the_servers(scene, job):                 # task 0878b
        box.label(text="Graphics cards: the server's", icon="MEMORY")
        return
    pace = queue.job_pace(job)
    text = f"{device_label()}: {RP.short(pace)}"
    if job.status in ("WAITING", "STOPPED", "FAILED") and queue.may_change(scene, job):
        # task 0703 (0663 row 13): the words on a row of their own wrap, Change beside a short title – never cut
        words = RP.short(pace)
        short = len(text) <= ui._chars_per_line(context, 12) * 0.75  # fits beside Change (6.6 px a char is safe)
        row = box.split(factor=0.7 if short else 0.5, align=True)
        row.label(text=text if short else f"{device_label()}:", icon="MEMORY")
        row.operator_menu_enum("fresing.queue_pace", "key", text="Change")
        if not short:
            ui.wrap(box, context, words, inset=12)
    else:
        ui.wrap(box, context, text, icon="MEMORY", inset=12)
    if pace is None and job.status in ("WAITING", "STOPPED", "FAILED"):
        ui.hint(box, context, "Added before the graphics card's limits came in: full speed")


def renders_on() -> str:
    """Task 0703 (0663 row 13): "GPU" / "CPU" – what this PC renders on – or "" when not known yet. This app's own
    last render first, then Cycles' devices when they were read in this start, then what the renderer noted in the PC
    queue. Never reads the devices itself (a panel's draw must not)."""
    from . import queue, render
    plan = render.LAST.get("plan")
    if plan is not None:
        return "GPU" if plan.gpu else "CPU"
    devices = render.known_devices()
    if devices is not None:
        from ..core import gpu_choice as GC
        from . import gpu_choice as gs
        return "GPU" if GC.render_plan(devices, gs.render_choice()).gpu else "CPU"
    if queue.pc_mode():
        try:
            return queue.qs.view(queue.store_path()).get("renders_on") or ""
        except Exception:  # noqa: BLE001
            return ""
    return ""


def device_label() -> str:
    """The job box's word for what its limits are for: "Graphics card", or "Processor" on a PC without one."""
    return "Processor" if renders_on() == "CPU" else "Graphics card"


def draw_queue_end(layout, context, scene) -> None:
    """7 Render queue: When done (nothing / sleep / shut down) and, while it counts down, Cancel."""
    from . import queue, ui
    end = queue.ending(scene)
    if end:
        box = layout.box()
        box.alert = True
        clock = time.strftime("%H:%M", time.localtime(end.get("at", time.time())))
        row = box.row(align=True)
        row.label(text=f"{RP.when_done_words(end['what']).capitalize()} at {clock}", icon="QUIT")
        row.operator("fresing.queue_end_cancel", icon="CANCEL")
        return
    v = ui_values(context)
    if v is None or not scene.fresing.queue:
        return
    split = layout.split(factor=0.36, align=True)       # task 0703 (0663 row 13): "When done" whole, not "When do…"
    split.label(text="When done")
    split.prop(v, "queue_when_done", text="")
    if v.queue_when_done != "nothing":
        from . import server_link              # task 0878b
        ui.hint(layout, context, server_words.NO_SLEEP if server_link.is_on() else END_HINT)
    kept = queue.kept_on(scene)                # task 0703: the last end kept the PC on – say why, once
    if kept:
        ui.hint(layout, context, f"The PC stayed on: {kept}")


END_HINT = ("After Start queue's whole queue, with a 2-minute warning that Cancel here stops. Unsaved work in a "
            "Fresing Render window keeps the PC on")


class FRESING_OT_make_estimate_start_paced(bpy.types.Operator):
    """Starts it with this choice for the graphics card (only this render; your standard stays as it is in
    Settings). The time beside it counts the rests"""

    bl_idname = "fresing.make_estimate_start_paced"
    bl_label = "Start"
    bl_options = {"UNDO", "INTERNAL"}

    token: bpy.props.StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    key: EnumProperty(name="Graphics card", items=[(k, label, tip) for k, label, tip in CHOICES],
                      options={"SKIP_SAVE"})

    def execute(self, context):
        from . import estimate, queue
        make = estimate.pending(self.token)
        if make is None:
            self.report({"WARNING"}, "This question is out of date: click the button again")
            return {"CANCELLED"}
        if make.what == "QUEUE":                   # every job this start renders gets the choice
            ids = {j.job_id for j in queue.pending(context.scene)}
            try:
                queue.set_pace(context.scene, ids, choice_value(self.key))
            except Exception as exc:  # noqa: BLE001 - the queue's file is busy
                self.report({"WARNING"}, str(exc))
                return {"CANCELLED"}
        with chosen(self.key):
            estimate.start(make)
        return {"FINISHED"}


CLASSES = (FRRenderPace, FRESING_OT_render_pace_reset, FRESING_OT_queue_pace, FRESING_OT_queue_end_cancel,
           FRESING_OT_make_estimate_start_paced, FRESING_OT_render_when_cool, FRESING_OT_render_wait_cancel)


def register() -> None:
    bpy.types.WindowManager.fresing_render_pace = PointerProperty(type=FRRenderPace)


def unregister() -> None:
    try:
        del bpy.types.WindowManager.fresing_render_pace
    except AttributeError:
        pass


# ---------------------------------------------------------------------------------------------------------------------
# Task 0585f: Settings > General > Graphics card while rendering, declared here (order 60).
# ---------------------------------------------------------------------------------------------------------------------

from ..core.settings_pages import Section  # noqa: E402


def _settings_section(layout, context, p) -> None:
    draw_settings(layout, context)                  # task 0567: load, max °C, quiet hours, when the queue is done


SETTINGS_SECTIONS = (Section("general", "render_pace", 60, _settings_section),)
