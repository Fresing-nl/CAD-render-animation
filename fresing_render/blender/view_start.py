"""The 3D view at the start (task 0519, user tests P4 and P10).

* **Zoom where the mouse points** (P10): Blender's own "Zoom to Mouse Position" (Preferences > Navigation) is switched
  on once per settings folder – at the first start of a new user and once after the update for everyone else – and
  saved with Blender's preferences. Remembered in the start file (``core/start.py`` ``view.zoom``), so a user who
  switches it off again keeps it off. The switch in Fresing Settings comes with task 0525.
* **Text size on a big screen** (P4): on a screen over ``core.WIDE_SCREEN`` px wide the side panel's text is small at
  100 % (~11 px at 2560 x 1440). The first-start set-up asks for it on its first page (``draw_choice``); a user who had
  the app before is asked once in a small window of its own (``fresing.text_size``) – only when he never changed
  Blender's Resolution Scale, and only at a start that shows nothing else (What's new first). 100 / 125 / 150 % set
  Blender's Resolution Scale at once: the side panel beside the question is the preview.

Nothing of this happens in a background run, with ``FRESING_NO_WELCOME`` or with simulated events (real-app tests set
``FRESING_WELCOME_TEST``), as for the welcome.
"""

from __future__ import annotations

import json
import os

import bpy
from bpy.props import EnumProperty

from ..core import start as core

ENV_WIDTH = "FRESING_SCREEN_WIDTH"        # tests: the screen's width in px instead of the main window's
SIZES = [(f"{int(round(v * 100))}", f"{int(round(v * 100))} %", f"Blender's Resolution Scale {v:g}: text and buttons "
          f"{int(round(v * 100))} % as large") for v in core.TEXT_SIZES]
_RUN = {"asked": False, "marked": False, "applied": False}

# Task 0557 (0550 F3 row 4): Blender 5.2.3 does not keep Resolution Scale over a restart while the app template is on
# (CLAUDE.md section 8, task 0278), so the text size lives in its own small file beside ``fresing_layout.json``:
# ``<config>/fresing_text_size.json`` = {"scale": 1.25}. ``apply_kept`` puts it into the preferences at the start.
STORE = "fresing_text_size.json"
STORE_ENV = "FRESING_TEXT_SIZE_STORE"      # tests: another file (also in a background Blender)


def store_path() -> str:
    return os.environ.get(STORE_ENV) or os.path.join(bpy.utils.user_resource("CONFIG"), STORE)


def _usable() -> bool:
    return bool(os.environ.get(STORE_ENV)) or not bpy.app.background


def kept():
    """The text size the user chose (a number like 1.25), or None when none was kept or the file is broken."""
    if not _usable():
        return None
    try:
        with open(store_path(), encoding="utf-8") as fh:
            v = json.load(fh).get("scale")
    except (OSError, ValueError, AttributeError):
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0.5 <= v <= 3.0:
        return None
    return float(v)


def keep(scale: float) -> None:
    """Write the text size (a temporary file first, so a crash never leaves half a file)."""
    if not _usable():
        return
    path = store_path()
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"scale": round(float(scale), 3)}, fh)
        os.replace(tmp, path)
    except OSError as exc:
        print("Fresing Render: the text size was not kept:", exc)


def apply_kept(force: bool = False) -> bool:
    """At the start (before the first window is drawn) and once per session: Resolution Scale from the file. True when
    it changed. A user who later changes Blender's own Resolution Scale keeps that until the next start."""
    if _RUN["applied"] and not force:
        return False
    _RUN["applied"] = True
    scale = kept()
    if scale is None or abs(ui_scale() - scale) < 1e-4:
        return False
    return set_text_size(scale, save=False)


def screen_width() -> int:
    """The screen's width in px as the app sees it: the widest of its windows (on the first start Blender's window
    fills the screen). ``FRESING_SCREEN_WIDTH`` for tests."""
    try:
        return int(os.environ[ENV_WIDTH])
    except (KeyError, ValueError):
        pass
    wm = getattr(bpy.context, "window_manager", None)
    try:
        return max((w.width for w in wm.windows), default=0) if wm is not None else 0
    except (AttributeError, ReferenceError):
        return 0


def wide() -> bool:
    return screen_width() > core.WIDE_SCREEN


def ui_scale() -> float:
    try:
        return float(bpy.context.preferences.view.ui_scale)
    except AttributeError:
        return 1.0


def set_text_size(scale: float, save: bool = True) -> bool:
    """Blender's Resolution Scale (text and buttons everywhere) to ``scale``; kept in the app's own file (task 0557)
    and, with ``save``, in Blender's preferences too."""
    v = bpy.context.preferences.view
    try:
        if abs(v.ui_scale - scale) > 1e-4:
            v.ui_scale = scale
    except (AttributeError, TypeError, ValueError) as exc:
        print("Fresing Render: the text size was not set:", exc)
        return False
    if save:
        keep(scale)
        from . import first_setup
        first_setup.save_prefs()
    return True


def current_size() -> str:
    """The size button that matches Blender's Resolution Scale now ('' when none does)."""
    s = ui_scale()
    return next((k for k, _t, _d in SIZES if abs(int(k) / 100 - s) < 1e-3), "")


def _mark(**kw) -> None:
    from . import welcome
    state = welcome.load()
    state.setdefault("view", core.fresh_view()).update(kw)
    welcome.save(state)


def zoom_once() -> bool:
    """P10: Zoom to Mouse Position on, once per settings folder. True when it was switched on now."""
    from . import welcome
    if welcome.suppressed() or welcome.load().get("view", {}).get("zoom"):
        return False
    _mark(zoom=True)
    inputs = bpy.context.preferences.inputs
    try:
        if not inputs.use_zoom_to_mouse:
            inputs.use_zoom_to_mouse = True
            from . import first_setup
            first_setup.save_prefs()
            return True
    except AttributeError as exc:
        print("Fresing Render: Zoom to Mouse Position not set:", exc)
    return False


def asked_in_setup() -> bool:
    """The set-up's first page shows the question (a wide screen, not asked before); the start file remembers it."""
    if not wide():
        return False
    if not _RUN["marked"]:                  # (drawn at every redraw: the file is read and written once)
        _RUN["marked"] = True
        from . import welcome
        if not welcome.load().get("view", {}).get("text_size"):
            _mark(text_size=True)
    return True


def ask_once(shows: str) -> bool:
    """P4 for a user who had the app before: the window once, at a start that shows nothing else. True when it
    will open."""
    from . import welcome
    if _RUN["asked"] or shows or welcome.suppressed():
        return False
    st = welcome.load()
    if not st.get("last_run") or not core.text_size_asked(st, screen_width(), ui_scale(), new_user=False):
        return False
    _RUN["asked"] = True
    _mark(text_size=True)
    bpy.app.timers.register(_open_later, first_interval=1.0)
    return True


def _open_later():
    from . import editors, ops_setup, welcome
    if editors.busy() or ops_setup.busy():
        return 0.5
    kw = welcome._window_override()
    if kw is None:
        return None
    try:
        with bpy.context.temp_override(**kw):
            bpy.ops.fresing.text_size("INVOKE_DEFAULT")
    except Exception as exc:  # noqa: BLE001 - never break the start of the app
        print("Fresing Render: the text-size question did not open:", exc)
    return None


def draw_choice(layout, context, later: bool = True) -> None:
    """The three sizes as buttons (the one in use pressed) and what they do; ``later``: the line saying where to
    change it again (the set-up's; Settings itself is that place)."""
    from . import ui
    row = layout.row(align=True)
    row.scale_y = 1.3
    now = current_size()
    for key, title, _d in SIZES:
        row.operator("fresing.text_size_pick", text=title, depress=key == now).size = key
    ui.hint(layout, context, "The Fresing panel changes at once: look at it and pick what reads well."
            + (" Change it later in Fresing > Settings > General > Text size." if later else " Kept for the next start."))


class FRESING_OT_text_size_pick(bpy.types.Operator):
    """Sets the size of text and buttons everywhere in the app (Blender's Resolution Scale). The side panel changes
    at once, so you see how it reads"""

    bl_idname = "fresing.text_size_pick"
    fr_client_view = "the view and the text size (task 0519)"
    bl_label = "Text size"
    bl_options = {"INTERNAL"}

    size: EnumProperty(name="Text size", items=SIZES, default="100", options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, props):
        return dict((k, d) for k, _t, d in SIZES).get(getattr(props, "size", ""), cls.__doc__) + \
            ". The side panel changes at once"

    def execute(self, context):
        if not set_text_size(int(self.size) / 100):
            return {"CANCELLED"}
        from . import ops_setup
        ops_setup.redraw_all()
        return {"FINISHED"}


class FRESING_OT_text_size(bpy.types.Operator):
    """Asks for the size of text and buttons on a big screen: 100, 125 or 150 %. The side panel changes at once, so
    you see how it reads. Fresing > Settings > General > Text size changes it later"""

    bl_idname = "fresing.text_size"
    fr_client_view = "the view and the text size (task 0519)"
    fr_form = "window"
    bl_label = "Text size"
    bl_options = {"INTERNAL"}

    def invoke(self, context, event):
        from . import form_window
        return form_window.open(self, context, width=420, height=250, title="Text size on a big screen",
                                confirm=None, icon="FONT_DATA")

    def draw(self, context):
        from . import ui
        layout = self.layout
        ui.wrap(layout, context, f"Your screen is {screen_width()} px wide: the text may be small. Pick a size:")
        draw_choice(layout, context)

    def execute(self, context):
        return {"FINISHED"}


CLASSES = (FRESING_OT_text_size_pick, FRESING_OT_text_size)


# ---------------------------------------------------------------------------------------------------------------------
# Task 0585f: Settings > General > Text size, declared here (order 20).
# ---------------------------------------------------------------------------------------------------------------------

from ..core.settings_pages import Section  # noqa: E402


def draw_settings(layout, context, p) -> None:
    """Task 0557: Settings > General > Text size – the set-up's three buttons, kept over a restart."""
    col = layout.column()
    col.label(text="Text size", icon="FONT_DATA")
    draw_choice(col, context, later=False)


SETTINGS_SECTIONS = (Section("general", "text_size", 20, draw_settings),)
