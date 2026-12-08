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
import time
from contextlib import contextmanager

import bpy
from bpy.props import BoolProperty, EnumProperty, IntProperty, PointerProperty

from ..core import render_pace as RP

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


def question_rows(secs_of) -> list[tuple[str, str, str]]:
    """(key, text, tooltip) of the question's graphics-card rows; ``secs_of(choice)`` = the time with that choice.
    Only the rows that differ from each other (the standard Full speed has no row of its own)."""
    std = standard()
    rows, seen = [], set()
    for key, label, tip in CHOICES:
        value = choice_value(key)
        sig = json.dumps(value, sort_keys=True)
        if sig in seen:
            continue
        seen.add(sig)
        words = RP.short(value)
        text = label if key == "FULL" or (key == "STANDARD" and words == "Full speed") else f"{label} ({words})"
        rows.append((key, text, tip))
    if len(rows) == 1 and RP.is_full(std):            # nothing chosen yet: offer Quiet only when it means something
        return rows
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
         ("shutdown", "Shut down", "When the whole queue is done the PC shuts down after Windows' own 2-minute notice "
                                   "(Cancel in the render queue stops it). Never forced: a program with unsaved work "
                                   "keeps the PC on"))


def _when_get(self):
    return [w[0] for w in _WHEN].index(standard()["when_done"])


def _when_set(self, value):
    set_standard(when_done=_WHEN[value][0])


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


def ui_values(context=None):
    wm = (context or bpy.context).window_manager
    return getattr(wm, "fresing_render_pace", None)


def draw_settings(layout, context) -> None:
    """Settings > General > Graphics card while rendering (one call in ``ui_settings.draw_general``)."""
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
    from . import ui
    ui.hint(col, context, RP.long_words(std) + ". The render queue and the question before a long render can choose "
            "otherwise for one render; the Time test always runs at full speed")
    if (std["max_temp"] or (std["quiet_on"] and std["quiet_max_temp"])) and not gpu_readable():
        ui.hint(col, context, "This PC's graphics card temperature cannot be read (no NVIDIA card or no nvidia-smi): "
                "the temperature limit does nothing here")
    col.operator("fresing.render_pace_reset", icon="LOOP_BACK")


_GPU_SEEN = {"at": 0.0, "ok": None}


def gpu_readable() -> bool:
    """nvidia-smi answers (asked at most once a minute: the Settings page redraws often)."""
    if _GPU_SEEN["ok"] is None or time.time() - _GPU_SEEN["at"] > 60:
        _GPU_SEEN.update(at=time.time(), ok=RP.read_gpu() is not None)
    return bool(_GPU_SEEN["ok"])


class FRESING_OT_render_pace_reset(bpy.types.Operator):
    """Puts the graphics card's standard back to full speed, no temperature limit, no quiet hours and nothing when the
    queue is done. Jobs already in the queue keep what they were given"""

    bl_idname = "fresing.render_pace_reset"
    bl_label = "Back to full speed"

    def execute(self, context):
        save(dict(RP.DEFAULT_STANDARD))
        return {"FINISHED"}


CLASSES = (FRRenderPace, FRESING_OT_render_pace_reset)


def register() -> None:
    bpy.types.WindowManager.fresing_render_pace = PointerProperty(type=FRRenderPace)


def unregister() -> None:
    try:
        del bpy.types.WindowManager.fresing_render_pace
    except AttributeError:
        pass
