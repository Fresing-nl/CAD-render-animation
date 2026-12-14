"""The app's look (task 0549b): Dark · Fresing Light · Follow Windows (``core/modes.py`` has the tables).

* ``apply(mode)`` – the mode's theme table (only the fields that differ are set), then 0477a's app colour on top
  (``app_colour.apply(force=True)``: Blender's accent, Make's icons, the Fr mark, the lesson highlight), then one redraw
  of every window. The user's choice is ``prefs.look_mode`` – per user, kept in the app's settings file like every
  setting (``settings_store``), never in a project; a project, Ctrl+Z and a model update never change the look.
* **At every start:** Blender starts from its default (Dark) theme while the app template is on, so ``register`` puts
  the choice on before the app colour is painted (``__init__`` calls it just before ``app_colour.register``), and once
  more from a timer after the first load – the app template's own start handlers have run then (0536b's pattern,
  ``units_choice._after_load``). "Load Factory Preferences" puts it on again too.
* **Follow Windows** (pick 4): Windows' ``AppsUseLightTheme`` is read at the start and then every 10 s by a
  ``bpy.app.timers`` timer that exists only while Follow Windows is picked; a read error keeps the look in use, never a
  traceback. Outside Windows there is nothing to read: Follow Windows is Dark (every test and the PC check run in Dark).
* The plain Blender of the same install: Blender writes the theme into that install's own preferences on quit, as
  0477a's app colour already does (pick 9: accepted, named in the guide).
"""

from __future__ import annotations

import sys
import time

import bpy
from bpy.app.handlers import persistent

from ..core import modes as M

_S: dict = {"shown": None, "ms": 0.0, "read_ms": 0.0, "windows": None, "set": 0, "busy": False}


def _prefs():
    try:
        from . import prefs
        return prefs.get()
    except Exception:  # noqa: BLE001 - while Blender starts or quits
        return None


def choice(p=None) -> str:
    """The user's choice: DARK, FRESING_LIGHT or FOLLOW (Dark without settings)."""
    p = p or _prefs()
    v = getattr(p, "look_mode", M.DARK_KEY) if p is not None else M.DARK_KEY
    return v if v in M.TITLES else M.DARK_KEY


def shown() -> str:
    """The mode on screen now (DARK or FRESING_LIGHT)."""
    return _S["shown"] or M.DARK_KEY


# ---------------------------------------------------------------------------
# Windows' own setting
# ---------------------------------------------------------------------------

def _read_registry():
    """The DWORD ``AppsUseLightTheme`` of the user's Personalize key (raises ``FileNotFoundError`` when it is not
    there, ``OSError`` on any other failure)."""
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, M.REG_KEY, 0, winreg.KEY_READ) as key:
        value, _kind = winreg.QueryValueEx(key, M.REG_VALUE)
    return value


def windows_mode() -> str | None:
    """The mode Windows asks for (DARK / FRESING_LIGHT), None when the read failed. Not Windows: Dark, nothing read."""
    if sys.platform != "win32":
        _S["windows"] = M.DARK_KEY
        return M.DARK_KEY
    t0 = time.perf_counter()
    got = M.windows_light(_read_registry)
    _S["read_ms"] = (time.perf_counter() - t0) * 1000
    _S["windows"] = got
    return got


def wanted(p=None) -> str:
    """The mode to show for the user's choice (Follow Windows reads Windows)."""
    c = choice(p)
    return M.resolved(c, windows_mode() if c == M.FOLLOW_KEY else None, shown())


# ---------------------------------------------------------------------------
# putting a mode on
# ---------------------------------------------------------------------------

def _owner(path: str):
    obj = bpy.context.preferences.themes[0]
    for part in path.split("."):
        obj = getattr(obj, part)
    return obj


def read_now() -> dict:
    """The current values of every field a mode sets (path → value as the tables hold it)."""
    out = {}
    for path in M.FIELDS:
        head, fld = path.rsplit(".", 1)
        try:
            v = getattr(_owner(head), fld)
        except Exception:  # noqa: BLE001 - another Blender: left out
            continue
        out[path] = tuple(round(x, 4) for x in v) if hasattr(v, "__len__") and not isinstance(v, str) else v
    return out


def set_table(mode: str) -> int:
    """Set the fields of ``mode`` that differ from the theme in use; the number set."""
    n = 0
    for path, value in M.changes(read_now(), mode).items():
        head, fld = path.rsplit(".", 1)
        try:
            owner = _owner(head)
            old = getattr(owner, fld)
            if isinstance(value, tuple) and len(value) < len(old):      # keep an alpha the table does not hold
                value = (*value, *tuple(old)[len(value):])
            setattr(owner, fld, value)
            n += 1
        except Exception as exc:  # noqa: BLE001 - one field of another Blender: the rest still goes on
            print(f"Fresing Render: theme field {path} not set:", exc)
    return n


def apply(mode: str | None = None, colours: bool = True) -> str:
    """Put ``mode`` on (None: the user's choice): the theme table, the app colour on top, one redraw. Returns the mode
    shown. Takes ~2–3 ms plus the redraw (measured in the task's report)."""
    if _S["busy"]:
        return shown()
    _S["busy"] = True
    try:
        mode = mode if mode in M.TABLES else wanted()
        t0 = time.perf_counter()
        _S["set"] = set_table(mode)
        _S["shown"] = mode
        if colours:
            try:
                from . import app_colour
                app_colour.apply(force=True)            # 0549a: Make's icons, the Fr mark, the shades for the new ground
            except Exception as exc:  # noqa: BLE001
                print("Fresing Render: the app colour was not put on the new look:", exc)
        else:
            try:
                from . import ui_colours
                ui_colours.changed()
            except Exception:  # noqa: BLE001
                pass
        _S["ms"] = (time.perf_counter() - t0) * 1000
        _redraw()
        return mode
    finally:
        _S["busy"] = False


def _redraw() -> None:
    try:
        for w in bpy.context.window_manager.windows:
            for a in w.screen.areas:
                a.tag_redraw()
    except Exception:  # noqa: BLE001
        pass
    try:
        from . import ui_topbar
        ui_topbar._redraw()                 # the top bar keeps its last drawing (the Fr mark's kind follows the ground)
    except Exception:  # noqa: BLE001
        pass


# ---------------------------------------------------------------------------
# Follow Windows: a look every 10 s, only while picked
# ---------------------------------------------------------------------------

def _tick():
    try:
        if _prefs() is None:
            return M.FOLLOW_SECONDS             # settings out of reach for a moment: look again later, keep the timer
        if choice() != M.FOLLOW_KEY:
            return None                         # another mode was picked: the timer ends
        want = M.resolved(M.FOLLOW_KEY, windows_mode(), shown())
        if want != shown():
            apply(want)
    except Exception as exc:  # noqa: BLE001 - never a traceback from a timer
        print("Fresing Render: Follow Windows could not look:", exc)
    return M.FOLLOW_SECONDS


TIMERS = bpy.app.timers                    # tests put a stand-in here


def _background() -> bool:
    return bool(bpy.app.background)


def timer_on() -> bool:
    return TIMERS.is_registered(_tick)


def follow_timer() -> None:
    """The timer exists exactly while Follow Windows is picked (never in a background run)."""
    want = choice() == M.FOLLOW_KEY and not _background()
    if want and not timer_on():
        TIMERS.register(_tick, first_interval=M.FOLLOW_SECONDS, persistent=True)
    elif not want and timer_on():
        TIMERS.unregister(_tick)


def on_change(p, _context=None) -> None:
    """The update callback of ``prefs.look_mode``."""
    try:
        from . import app_colour
        if app_colour._S["quiet"]:              # settings_store.load puts many values in at once: register applies
            return
    except Exception:  # noqa: BLE001
        pass
    apply(wanted(p))
    follow_timer()


def use(key: str) -> str:
    """Pick a choice (the menu, the tab, scripts): the setting, which applies it."""
    p = _prefs()
    if p is None or key not in M.TITLES:
        return shown()
    if p.look_mode != key:
        p.look_mode = key
    else:
        apply(wanted(p))
        follow_timer()
    return shown()


def now_words() -> str:
    """"now: Light" / "now: Dark" beside Follow Windows."""
    return "now: Light" if shown() == M.LIGHT_KEY else "now: Dark"


def menu_text() -> str:
    c = choice()
    return "Look: " + M.TITLES[c] + (f" ({now_words()})" if c == M.FOLLOW_KEY else "")


# ---------------------------------------------------------------------------
# the menu and its operator
# ---------------------------------------------------------------------------

MENU = "TOPBAR_MT_fresing_look"


class FRESING_OT_look_use(bpy.types.Operator):
    """Puts the app's look on: Dark, Fresing Light or Follow Windows. Kept for you over a restart, never in a project;
    Ctrl+Z does not change it back"""

    bl_idname = "fresing.look_use"
    bl_label = "Use this look"
    bl_options = {"INTERNAL"}
    fr_client_view = "only the user's own look changes (theme + settings file); nothing in the project (task 0549b)"

    key: bpy.props.EnumProperty(items=[(k, t, d) for k, t, d in M.CHOICES], options={"HIDDEN"})

    @classmethod
    def description(cls, _context, props):
        k = getattr(props, "key", "")
        for key, title, tip in M.CHOICES:
            if key == k:
                return f"{title}: {tip}. Kept for you over a restart, never in a project"
        return cls.__doc__

    def execute(self, context):
        use(self.key)
        return {"FINISHED"}


class TOPBAR_MT_fresing_look(bpy.types.Menu):
    bl_label = "Look"
    bl_idname = MENU

    def draw(self, context):
        layout = self.layout
        now = choice()
        for key, title, _tip in M.CHOICES:
            text = title + (f"  ({now_words()})" if key == M.FOLLOW_KEY and now == key else "")
            layout.operator("fresing.look_use", text=text,
                            icon="RADIOBUT_ON" if now == key else "RADIOBUT_OFF").key = key
        layout.separator()
        layout.operator("fresing.settings", text="Settings > Look…", icon="PREFERENCES").tab = "colours"


def draw_menu_line(layout) -> None:
    """The one line ``ui_topbar.TOPBAR_MT_fresing.draw`` calls."""
    layout.menu(MENU, text=menu_text(), icon="COLOR")


def draw_row(layout, context) -> None:
    """Settings > Look: the three choices in a row (Follow Windows says what it shows now)."""
    now = choice()
    row = layout.row(align=True)
    for key, title, _tip in M.CHOICES:
        row.operator("fresing.look_use", text=title, depress=now == key).key = key
    line = layout.row()
    line.active = False
    if now == M.FOLLOW_KEY:
        line.label(text=f"Follow Windows – {now_words()}. The app looks again every 10 seconds")
    else:
        line.label(text="In use: " + M.TITLES[now])


CLASSES = (FRESING_OT_look_use, TOPBAR_MT_fresing_look)


# ---------------------------------------------------------------------------
# the start
# ---------------------------------------------------------------------------

def _later():
    try:
        apply(wanted())
        follow_timer()
    except Exception as exc:  # noqa: BLE001 - never a traceback at a start
        print("Fresing Render: the look was not put on:", exc)
    return None


@persistent
def _after_load(_dummy=None):
    # the app template's own start handlers run after load_post: put the look on once every handler has run
    if not bpy.app.background and not bpy.app.timers.is_registered(_later):
        bpy.app.timers.register(_later, first_interval=0.0)


def HANDLERS():
    h = bpy.app.handlers
    return ((h.load_post, _after_load), (h.load_factory_startup_post, _after_load),
            (h.load_factory_preferences_post, _after_load))


def register() -> None:
    """At the start, after the settings file was read and before ``app_colour.register`` paints the app colour."""
    _S.update(shown=None)
    for lst, fn in HANDLERS():
        if fn not in lst:
            lst.append(fn)
    if bpy.app.background:
        return
    try:
        apply(wanted(), colours=False)
        follow_timer()
    except Exception as exc:  # noqa: BLE001 - never stop the start over a look
        print("Fresing Render: the look was not put on:", exc)


def unregister() -> None:
    for lst, fn in HANDLERS():
        if fn in lst:
            lst.remove(fn)
    if TIMERS.is_registered(_tick):
        TIMERS.unregister(_tick)
    if bpy.app.timers.is_registered(_later):
        bpy.app.timers.unregister(_later)


# ---------------------------------------------------------------------------------------------------------------------
# Task 0585f: the look's preference (task 0549b) and Settings > Look > Look (order 10).
# ---------------------------------------------------------------------------------------------------------------------

from bpy.props import EnumProperty  # noqa: E402

from ..core.settings_pages import Section  # noqa: E402

PREFS = {
    "look_mode": EnumProperty(
        name="Look", default="DARK", update=on_change,
        items=[("DARK", "Dark", "Dark panels with light text – the standard, as Blender looks"),
               ("FRESING_LIGHT", "Fresing Light", "Light panels with black text – Blender Light with a lighter side "
                                                  "panel"),
               ("FOLLOW", "Follow Windows", "Light while Windows' apps are light, dark while they are dark; the app "
                                            "looks again every 10 seconds")],
        description="How the app looks: Dark, Fresing Light, or Follow Windows' own light / dark setting. Fresing "
                    "Settings > Look or Fresing > Look. Kept for you, never in a project"),
}


def draw_settings(layout, context, p) -> None:
    """Settings > Look's first section: Dark · Fresing Light · Follow Windows."""
    from . import ui
    col = layout.column()
    col.label(text="Look", icon="SHADING_SOLID")               # task 0549b: Dark · Fresing Light · Follow Windows
    draw_row(col, context)
    ui.hint(col, context, "Kept for you, never in a project. The plain Blender of this install keeps the look you "
                          "had last when it starts next")


SETTINGS_SECTIONS = (Section("colours", "look", 10, draw_settings),)
