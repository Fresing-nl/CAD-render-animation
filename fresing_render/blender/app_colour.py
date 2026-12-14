"""The app colour and the highlight colour (task 0477a, study 0477; owner's picks 4 Dec 2026).

The user picks them in Fresing Settings > Colours (``ui_settings.draw_colours``); they are settings of
``prefs.FRESING_AP_prefs`` – ``app_colour``, ``highlight_same`` (default on: the highlight is the app colour) and the
highlight colour of its own, which keeps its old name ``lesson_colour`` (an older settings file's lesson colour stays
the user's) – so they are kept per user in the app's settings file (``settings_store``), never in a project.

* **The app colour** is Blender's accent – the main button of a section, ticked boxes, the picked list row, menus and
  their hover, sliders, the section tabs, the timeline's playhead … – held in 21 of Blender's theme fields (``FIELDS``:
  the 17 of study 0477's prototype + the 4 of other editors). ``apply`` sets them all (0.12 ms) at every start and at
  every change. Blender starts from its default theme at every start while the app template is on, so there is nothing
  to put back; on quit it writes the changed theme into the install's own plain Blender's preferences (study 0477:
  named in the guide). Never in a background run. ``EXTRA_FIELDS``: the side-panel look's build (0481a) puts its own
  theme fields here – the theme is set in this one place.
* **Make's icons** get the colour's ``icon`` shade (``make_icons.remake``, once per change).
* **The highlight colour** (``highlight()``: the joint display, the lesson highlight, a row's parts later): the app
  colour, or the user's own (``lesson_colour``). ``apply`` hands it to the lesson highlight (``highlight.set_colour``).
  ``moved``: the one-time move of an existing user's own lesson colour (``settings_store.load``) – it becomes their
  highlight colour (``highlight_same`` off).
* **A company colour:** a set-up file's ``settings`` may give ``app_colour`` / ``highlight_colour`` ("#RRGGBB" or
  [r, g, b] 0 … 1; ``highlight_colour`` is stored as ``lesson_colour``), installed like any setting
  (``locations.apply_settings``); "Back to …" (``back``) returns to it, else to Fresing Green.
"""

from __future__ import annotations

import contextlib

import bpy

from ..core import colours as C

# Blender 5.2.3: every theme field that holds the accent #4772B3 (study 0477, theme_probe.py "list")
UI_FIELDS = (
    ("wcol_regular", "inner_sel"), ("wcol_tool", "inner_sel"), ("wcol_toolbar_item", "inner_sel"),
    ("wcol_radio", "inner_sel"), ("wcol_option", "inner_sel"), ("wcol_toggle", "inner_sel"),
    ("wcol_num", "item"), ("wcol_numslider", "item"), ("wcol_menu", "inner_sel"), ("wcol_menu_back", "inner_sel"),
    ("wcol_pie_menu", "inner_sel"), ("wcol_tooltip", "inner_sel"), ("wcol_menu_item", "inner_sel"),
    ("wcol_progress", "inner_sel"), ("wcol_progress", "item"), ("wcol_list_item", "inner_sel"),
)
FIELDS = (tuple(("user_interface." + w, f) for w, f in UI_FIELDS)
          + (("user_interface", "panel_active"), ("common.anim", "playhead"), ("file_browser", "selected_file"),
             ("properties", "match"), ("preferences", "match")))
# (path under the theme, field, shade name of ``Shades`` or a function (shades) -> (r, g, b))


def _side_frame(shades_):
    from . import side_look
    return side_look.frame_field(shades_)


EXTRA_FIELDS: list = [("user_interface.wcol_box", "outline", _side_frame)]   # task 0481a: the open function's frame

_S: dict = {"quiet": 0, "applied": None, "busy": False, "ms": 0.0}


def _prefs():
    try:
        from . import prefs
        return prefs.get()
    except Exception:  # noqa: BLE001 - while Blender starts or quits
        return None


def _hex(v) -> str:
    return C.hexc(C.rgb(tuple(v)[:3]))


# ---------------------------------------------------------------------------
# the colours in use
# ---------------------------------------------------------------------------

def app(p=None) -> str:
    """The app colour in use, "#RRGGBB" (Fresing Green without settings)."""
    p = p or _prefs()
    return _hex(p.app_colour) if p is not None and hasattr(p, "app_colour") else C.DEFAULT


def highlight_hex(p=None) -> str:
    p = p or _prefs()
    if p is None or not hasattr(p, "highlight_same"):
        return C.DEFAULT
    return app(p) if p.highlight_same else _hex(p.lesson_colour)


def shades(p=None) -> C.Shades:
    """The app colour's shades on the ground in use (task 0549a: ``ui_colours`` – in Dark exactly ``C.shades``)."""
    try:
        from . import ui_colours
        if p is None:                       # the colour in use: the kept palette's (worked out once per change)
            return ui_colours.palette().app
        from ..core import ui_colours as U
        return U.shades(app(p), ui_colours.ground())
    except Exception:  # noqa: BLE001 - no theme (a background run): the dark ground's
        return C.shades(app(p))


def highlight(p=None) -> tuple:
    """((r, g, b) base, (r, g, b) rider) of the highlight colour, 0 … 1 screen values: the joint display, 0476's build."""
    s = C.shades(highlight_hex(p))
    return C.floats(s.base), C.floats(s.rider)


# ---------------------------------------------------------------------------
# setting it
# ---------------------------------------------------------------------------

@contextlib.contextmanager
def quiet():
    """No ``apply`` from the settings' update callbacks inside (``settings_store.load`` puts in many at once)."""
    _S["quiet"] += 1
    try:
        yield
    finally:
        _S["quiet"] -= 1


def _theme_owner(path: str):
    obj = bpy.context.preferences.themes[0]
    for part in path.split("."):
        obj = getattr(obj, part)
    return obj


def set_theme(shades_: C.Shades) -> float:
    """Blender's accent in the ``fill`` shade (alpha kept); EXTRA_FIELDS as they ask. Returns the time it took, ms.
    Never in a background run (no window, and a queue's Blender must not touch the user's theme)."""
    if bpy.app.background:
        return 0.0
    import time
    t0 = time.perf_counter()
    fill = C.floats(shades_.fill)
    rows = [(path, field, fill) for path, field in FIELDS]
    for path, field, shade in EXTRA_FIELDS:
        rows.append((path, field, shade(shades_) if callable(shade) else shades_.floats(shade)))
    for path, field, rgb in rows:
        try:
            owner = _theme_owner(path)
            old = tuple(getattr(owner, field))
            new = (*rgb[:3], *old[3:])
            if any(abs(a - b) > 1e-4 for a, b in zip(old, new)):
                setattr(owner, field, new)
        except (AttributeError, TypeError, ValueError) as exc:
            print(f"Fresing Render: theme field {path}.{field} not set:", exc)
    _S["ms"] = (time.perf_counter() - t0) * 1000
    return _S["ms"]


def theme_colour(path: str = "user_interface.wcol_list_item", field: str = "inner_sel") -> str:
    """A theme field as "#RRGGBB" (tests, the PC check)."""
    return _hex(getattr(_theme_owner(path), field))


def apply(p=None, force: bool = False) -> bool:
    """Put the colours to work: Blender's accent, the lesson highlight's colour, Make's icons, a redraw. True when
    something changed."""
    p = p or _prefs()
    if p is None or not hasattr(p, "app_colour") or _S["busy"]:
        return False
    _S["busy"] = True
    try:
        from . import ui_colours
        a, h = app(p), highlight_hex(p)
        key = (a, h, ui_colours.ground())               # task 0549a: a new ground (a mode switch) applies again too
        if key == _S["applied"] and not force:
            return False
        _S["applied"] = key
        ui_colours.changed()
        pal = ui_colours.palette()
        s = pal.app
        set_theme(s)
        try:
            from . import make_icons
            if not bpy.app.background:
                make_icons.remake(C.rgb(s.icon), pal.ink)
        except Exception as exc:  # noqa: BLE001 - the icons keep their colour
            print("Fresing Render: Make's icons not made again:", exc)
        try:
            from . import highlight
            highlight.set_colour(C.shades(h).base)  # the lesson highlight (a lesson that runs takes it at once)
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: the lesson highlight's colour not set:", exc)
        _redraw()
        return True
    finally:
        _S["busy"] = False


def _redraw() -> None:
    try:
        for w in bpy.context.window_manager.windows:
            for a in w.screen.areas:
                a.tag_redraw()
    except Exception:  # noqa: BLE001
        pass


def on_change(p, _context=None) -> None:
    """The update callback of ``app_colour``, ``highlight_same`` and ``lesson_colour``."""
    if not _S["quiet"]:
        apply(p)


def moved(p, names_in_file, version: int) -> bool:
    """The one-time move (``settings_store.load``): a settings file of version 1 (before task 0477a) that holds a lesson
    colour of its own (not Fresing Green) makes it the highlight colour – ``highlight_same`` off – so the user keeps
    the colour they chose. The file is written as version 2 after it, so the move never runs again."""
    if version >= 2 or "lesson_colour" not in set(names_in_file) or C.same(_hex(p.lesson_colour), C.DEFAULT):
        return False
    with quiet():
        p.highlight_same = False
    return True


# ---------------------------------------------------------------------------
# presets, the company's colour, back
# ---------------------------------------------------------------------------

def company() -> dict:
    """{"app_colour": (r, g, b), "highlight_colour": …, "name": badge} of the last installed set-up that gives a colour
    (company, then department: the later one wins, as their settings do). Empty: none."""
    out: dict = {}
    try:
        from . import locations
        for s, _base, _content in locations.setups():
            got = {"app_colour": C.company(s.settings, "app_colour"),
                   "highlight_colour": C.company(s.settings, "highlight_colour")
                   or C.company(s.settings, "lesson_colour")}
            if any(v is not None for v in got.values()):
                out = {k: v for k, v in got.items() if v is not None}
                out["name"] = s.badge
    except Exception:  # noqa: BLE001 - no set-ups: Fresing Green
        return {}
    return out


def back_title() -> str:
    c = company()
    return f"Back to {c['name']}'s colour" if c.get("app_colour") or c.get("highlight_colour") else "Back to Fresing Green"


def back(p=None) -> None:
    """The company's colours (from its set-up), else Fresing Green with the highlight in the app colour."""
    p = p or _prefs()
    if p is None:
        return
    c = company()
    with quiet():
        p.app_colour = c.get("app_colour") or C.floats(C.DEFAULT)
        if c.get("highlight_colour"):
            p.highlight_same = False
            p.lesson_colour = c["highlight_colour"]
        else:
            p.highlight_same = True
            p.lesson_colour = C.floats(C.DEFAULT)
    apply(p)


def is_back(p=None) -> bool:
    """Already the colours ``back`` would give."""
    p = p or _prefs()
    if p is None:
        return True
    c = company()
    want_app = C.hexc(C.rgb(c["app_colour"])) if c.get("app_colour") else C.DEFAULT
    if not C.same(app(p), want_app):
        return False
    if c.get("highlight_colour"):
        return (not p.highlight_same) and C.same(_hex(p.lesson_colour), c["highlight_colour"])
    return bool(p.highlight_same)


def set_preset(which: str, key: str, p=None) -> None:
    """``which`` "app" or "highlight"; ``key`` a preset key of ``colours.PRESETS``."""
    p = p or _prefs()
    if p is None or key not in C.BY_KEY:
        return
    rgb = C.floats(C.BY_KEY[key][1])
    if which == "app":
        with quiet():
            p.app_colour = rgb
    else:
        with quiet():
            p.highlight_same = False
            p.lesson_colour = rgb
    apply(p)


# ---------------------------------------------------------------------------
# operators
# ---------------------------------------------------------------------------

class FRESING_OT_colour_preset(bpy.types.Operator):
    """Uses this colour. The app colour: menus, the main buttons, ticked boxes, the picked list row and the section
    tabs. The highlight colour: a joint's parts in the view and the lesson highlight"""

    bl_idname = "fresing.colour_preset"
    bl_label = "Use this colour"
    bl_options = {"INTERNAL"}

    which: bpy.props.EnumProperty(items=[("app", "App colour", ""), ("highlight", "Highlight colour", "")],
                                  options={"HIDDEN"})
    key: bpy.props.StringProperty(options={"HIDDEN"})

    @classmethod
    def description(cls, _context, props):
        k = getattr(props, "key", "")
        if k in C.BY_KEY:
            title, h, tip = C.BY_KEY[k]
            what = ("menus, the main buttons, ticked boxes, the picked list row and the section tabs"
                    if props.which == "app" else "a joint's parts in the view and the lesson highlight")
            return f"{title} ({h}) for {what}. {tip}"
        return cls.__doc__

    def execute(self, context):
        set_preset(self.which, self.key)
        return {"FINISHED"}


class FRESING_OT_colours_back(bpy.types.Operator):
    """Puts the app colour and the highlight colour back to Fresing Green (or to your company's colours when its set-up
    file gives them), with the highlight in the app colour"""

    bl_idname = "fresing.colours_back"
    bl_label = "Back to Fresing Green"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        back()
        return {"FINISHED"}


CLASSES = (FRESING_OT_colour_preset, FRESING_OT_colours_back)


def register() -> None:
    """At the start, after the settings file was read: the colours to work (the theme, the icons)."""
    _S["applied"] = None
    try:
        apply(force=True)
    except Exception as exc:  # noqa: BLE001 - never stop the start over a colour
        print("Fresing Render: app colour not set:", exc)


def unregister() -> None:
    try:
        from . import ui_settings
        ui_settings.free_swatches()
    except Exception:  # noqa: BLE001
        pass


# ---------------------------------------------------------------------------------------------------------------------
# Task 0585f: the colours' preferences (task 0477a) and Settings > Look > App colour (20), Highlight colour (30) and Back to … (70).
# ---------------------------------------------------------------------------------------------------------------------

from bpy.props import BoolProperty, FloatVectorProperty  # noqa: E402

from ..core.settings_pages import Section  # noqa: E402

PREFS = {
    "app_colour": FloatVectorProperty(
        name="App colour", subtype="COLOR_GAMMA", size=3, min=0.0, max=1.0, default=(0.278, 0.608, 0.161),
        update=on_change,
        description="The app's colour: menus, the main button of each section, ticked boxes, the picked list row, the "
                    "section tabs and Make's icons. Click to pick any colour; the app works out a darker shade for "
                    "buttons with white text and a lighter one for lines on the dark panel"),
    "highlight_same": BoolProperty(
        name="Highlight in the app colour", default=True, update=on_change,
        description="On: a joint's parts in the view and the lesson highlight show in the app colour. Off: pick a "
                    "highlight colour of its own below – e.g. one that stands out from your models' paint"),
    "lesson_colour": FloatVectorProperty(
        name="Highlight colour", subtype="COLOR_GAMMA", size=3, min=0.0, max=1.0, default=(0.278, 0.608, 0.161),
        update=on_change,
        description="The highlight colour when it is not the app colour: a joint's parts in the view and the lesson "
                    "highlight. Click to pick any colour (task 0477a: Fresing Settings > Look; it keeps its old "
                    "name, so an older settings file keeps your lesson colour)"),
}


def _presets(layout, which: str, now_hex: str, active: bool = True) -> None:
    from . import ui_settings
    flow = layout.grid_flow(row_major=True, columns=4, even_columns=True, align=True)
    for key, title, h, _tip in C.PRESETS:
        sid = ui_settings.swatch(h)
        on = active and C.same(now_hex, h)
        kw = {"icon_value": sid} if sid else {"icon": "COLOR"}
        op = flow.operator("fresing.colour_preset", text=title, depress=on, **kw)
        op.which, op.key = which, key


def _lines(layout, context, hex_: str) -> None:
    from ..core import modes as M
    from . import ui, ui_colours
    for w in C.warnings(hex_):
        ui.wrap(layout, context, w, icon="ERROR", alert=True)
    for n in M.notes(hex_, ui_colours.ground()):            # task 0549b: true on the look in use
        ui.hint(layout, context, n)


def draw_app_colour(layout, context, p) -> None:
    """Task 0477a (owner's picks 4 Dec 2026): the app colour – four presets + an own colour, the shades in use."""
    from . import ui, ui_colours
    from .ui_settings import swatch
    a = app(p)
    s = ui_colours.palette().app                               # task 0549b: the shades on the look in use
    col = layout.column()
    col.label(text="App colour", icon="COLOR")
    ui.hint(col, context, "Menus, the main button of each section, ticked boxes, the picked list row, the section tabs "
                          "and Make's icons")
    _presets(col, "app", a)
    row = col.row(align=True)
    row.label(text="Own colour")
    row.prop(p, "app_colour", text="")
    line = col.row(align=True)
    line.active = False
    line.label(text=f"In use: {C.title_of(a)}")
    line.label(text=f"buttons {s.fill}", icon_value=swatch(s.fill) or 0)
    line.label(text=f"lines {s.line}", icon_value=swatch(s.line) or 0)
    _lines(col, context, a)


def draw_highlight(layout, context, p) -> None:
    """The highlight colour: the app colour, or one of its own."""
    from . import ui
    from .ui_settings import swatch
    col = layout.column()
    col.label(text="Highlight colour", icon="LIGHT")
    ui.hint(col, context, "A joint's parts in the view and the lesson highlight")
    col.prop(p, "highlight_same")
    if not p.highlight_same:
        h = highlight_hex(p)
        _presets(col, "highlight", h)
        row = col.row(align=True)
        row.label(text="Own colour")
        row.prop(p, "lesson_colour", text="")
        line = col.row()
        line.active = False
        line.label(text=f"In use: {C.title_of(h)}", icon_value=swatch(h) or 0)
        _lines(col, context, h)


def draw_back(layout, context, p) -> None:
    """Back to Fresing Green / the company's colour, and what keeps its colour."""
    from . import ui
    from .ui_settings import MEANING_LINE
    col = layout.column()
    row = col.row()
    row.enabled = not is_back(p)
    row.operator("fresing.colours_back", text=back_title(), icon="LOOP_BACK")
    ui.hint(col, context, MEANING_LINE)
    ui.hint(col, context, "Your colours are kept for you, never in a project: renders, videos and the web 3D page "
                          "use the brand kit's colours")


SETTINGS_SECTIONS = (
    Section("colours", "app_colour", 20, draw_app_colour),
    Section("colours", "highlight", 30, draw_highlight),
    Section("colours", "back", 70, draw_back),
)
