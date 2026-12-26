"""The app's looks (task 0549b, study 0549 – owner's picks 7 Dec 2026, all ★) – no Blender.

A **mode** is a table of Blender theme fields (path under ``preferences.themes[0]`` → value): what the app sets so the
whole window looks one way. Three are built in:

* ``DARK`` – Blender's default theme (the standard: a new user starts here, as before).
* ``BLENDER_LIGHT`` – Blender's own "Blender Light" preset.
* ``FRESING_LIGHT`` – Blender Light + **black text** + the side panel **#C4C4C4** (pick 3): the text group moves to black
  by one lightness step, the panel group to #C4C4C4 by another (study 0549's ``modes_proto.py``; only the texts that are
  dark in Light move, a white text on a dark strip stays white).

Every table holds the same fields (``FIELDS``: what Blender Light changes against Dark, plus Fresing Light's own), so
switching to any mode puts every field the other modes touched back. The values come from the real Blender
(``core/modes_themes.py``, written by ``tools/make_modes_table.py``). The app colour (0477a) is painted on top
afterwards (``blender/modes.apply``), the accent fields are not the mode's.

The user's choice (``CHOICES``): Dark, Fresing Light, or Follow Windows – which is Fresing Light while Windows' apps
are light (``windows_light``), else Dark. Plain data, so 0549c's own modes can be one more table.
"""

from __future__ import annotations

import colorsys

from . import colours as C
from . import modes_themes as T
from . import ui_colours as U

DARK_KEY = "DARK"
LIGHT_KEY = "FRESING_LIGHT"
FOLLOW_KEY = "FOLLOW"

# (key, title, tooltip) – the user's choices, in the order the Look tab and the menu show them
CHOICES = (
    (DARK_KEY, "Dark", "Dark panels with light text – the standard, as Blender looks"),
    (LIGHT_KEY, "Fresing Light", "Light panels with black text – Blender Light with a lighter side panel"),
    (FOLLOW_KEY, "Follow Windows", "Light while Windows' apps are light, dark while they are dark (Windows Settings > "
                                   "Personalisation > Colours). The app looks again every 10 seconds"),
)
TITLES = {k: t for k, t, _d in CHOICES}

FRESING_TEXT = "#000000"            # pick 3: black text
FRESING_PANEL = "#C4C4C4"           # pick 3: the side panel
TEXT_ENDS = ("text", "title", "panel_text", "panel_title", "header_text", "header_text_hi")
TEXT_ANCHOR = "user_interface.wcol_regular.text"
PANEL_FIELDS = ("regions.sidebars.back", "regions.sidebars.tab_back", "user_interface.panel_back",
                "user_interface.panel_header")
PANEL_ANCHOR = "regions.sidebars.back"

# Windows' own setting (study 0549, "Follow Windows"): 1 = light apps, 0 = dark; missing on older Windows 10 → Dark
REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
REG_VALUE = "AppsUseLightTheme"
FOLLOW_SECONDS = 10.0               # pick 4: a look every 10 s, only while Follow Windows is picked


# ---------------------------------------------------------------------------
# colours as table values
# ---------------------------------------------------------------------------

def _is_colour(v) -> bool:
    return isinstance(v, tuple) and len(v) in (3, 4) and all(isinstance(x, float) for x in v)


def hex_of(v) -> str:
    """A table colour as "#RRGGBB" (alpha left out)."""
    return C.hexc([round(x * 255) for x in v[:3]])


def _lightness(c) -> float:
    return colorsys.rgb_to_hls(*(x / 255 for x in C.rgb(c)))[1]


def _shift(v: tuple, dl: float) -> tuple:
    """A table colour with its lightness (HLS) moved by ``dl``, hue and alpha kept."""
    h, l, s = colorsys.rgb_to_hls(*v[:3])
    r, g, b = colorsys.hls_to_rgb(h, max(0.0, min(1.0, l + dl)), s)
    return tuple(round(x, 4) for x in (r, g, b)) + tuple(v[3:])


def _with(v: tuple, hex_: str) -> tuple:
    return tuple(round(x, 4) for x in C.floats(hex_)) + tuple(v[3:])


# ---------------------------------------------------------------------------
# the tables
# ---------------------------------------------------------------------------

def _is_text(path: str) -> bool:
    return path.rsplit(".", 1)[-1] in TEXT_ENDS


def _on_light_ground(path: str, light: dict) -> bool:
    """Task 0709: an editor's own text is moved to black only where it is drawn on a light ground – a dark text on the
    editor's still dark back (the Video editor's) is left as Blender Light has it. Any other field: as before."""
    pre, _, fld = path.rpartition(".")
    if not pre.endswith(".space"):
        return True
    ground = pre + (".header" if fld.startswith("header") else ".back")
    return ground not in light or _lightness(hex_of(light[ground])) >= 0.5


def _fresing_light() -> dict:
    """Blender Light + black text + the side panel #C4C4C4 – every field changed, as the full table's values."""
    light = dict(T.LIGHT)
    out = {}
    text_step = _lightness(FRESING_TEXT) - _lightness(hex_of(light[TEXT_ANCHOR]))
    panel_step = _lightness(FRESING_PANEL) - _lightness(hex_of(light[PANEL_ANCHOR]))
    for path, v in light.items():
        if _is_colour(v) and _is_text(path) and _lightness(hex_of(v)) < 0.5 and _on_light_ground(path, light):
            out[path] = _shift(v, text_step)
    # task 0709: a header text that stays light on a light header (Blender Light leaves the node editor's, the top bar's
    # and every "highlight" text) is made black
    for path, v in light.items():
        if path.endswith(".space.header"):
            pre = path[:-len("header")]
            if _lightness(hex_of(v)) >= 0.5:
                for fld in ("header_text", "header_text_hi"):
                    cur = out.get(pre + fld, light.get(pre + fld))
                    if cur is not None and _lightness(hex_of(cur)) >= 0.5:
                        out[pre + fld] = _with(cur, FRESING_TEXT)
    for path in PANEL_FIELDS:
        out[path] = _shift(light[path], panel_step)
    out[TEXT_ANCHOR] = _with(light[TEXT_ANCHOR], FRESING_TEXT)
    out[PANEL_ANCHOR] = _with(light[PANEL_ANCHOR], FRESING_PANEL)
    return out


# 0477a's app colour owns these (``blender/app_colour.FIELDS`` + ``EXTRA_FIELDS``; a test keeps the two lists equal):
# a mode never sets them, the app colour is painted on top of every mode
ACCENT = frozenset("user_interface." + w + "." + f for w, f in (
    ("wcol_regular", "inner_sel"), ("wcol_tool", "inner_sel"), ("wcol_toolbar_item", "inner_sel"),
    ("wcol_radio", "inner_sel"), ("wcol_option", "inner_sel"), ("wcol_toggle", "inner_sel"),
    ("wcol_num", "item"), ("wcol_numslider", "item"), ("wcol_menu", "inner_sel"), ("wcol_menu_back", "inner_sel"),
    ("wcol_pie_menu", "inner_sel"), ("wcol_tooltip", "inner_sel"), ("wcol_menu_item", "inner_sel"),
    ("wcol_progress", "inner_sel"), ("wcol_progress", "item"), ("wcol_list_item", "inner_sel"),
    ("wcol_box", "outline"))) | {"user_interface.panel_active", "common.anim.playhead", "file_browser.selected_file",
                                 "properties.match", "preferences.match"}

_OWN = _fresing_light()
FIELDS = tuple(sorted((set(T.DARK) | set(_OWN)) - ACCENT))
DARK = {k: T.DARK[k] for k in FIELDS}
BLENDER_LIGHT = {k: T.LIGHT[k] for k in FIELDS}
FRESING_LIGHT = {**BLENDER_LIGHT, **{k: v for k, v in _OWN.items() if k in FIELDS}}
TABLES = {DARK_KEY: DARK, "BLENDER_LIGHT": BLENDER_LIGHT, LIGHT_KEY: FRESING_LIGHT}


def table(mode: str) -> dict:
    """The table of a mode key (an unknown key: Dark)."""
    return TABLES.get(mode, DARK)


def ground(mode: str) -> U.Ground:
    """0549a's ``Ground`` of a mode – what ``ui_colours.read`` will find once the mode is applied."""
    t = table(mode)
    vals = {}
    for name, (path, fld) in U.FIELDS.items():
        v = t.get(f"{path}.{fld}")
        vals[name] = hex_of(v) if v is not None else getattr(U.DARK, name)
    return U.Ground(**vals)


# ---------------------------------------------------------------------------
# the choice
# ---------------------------------------------------------------------------

def windows_light(read) -> str | None:
    """The mode Windows asks for. ``read()`` gives the DWORD ``AppsUseLightTheme``: 1 → Fresing Light, 0 → Dark; no such
    value (``FileNotFoundError``: an older Windows 10) → Dark, as the owner picked; a value that is not a number or any
    other error → None (keep the mode in use)."""
    try:
        v = read()
    except FileNotFoundError:
        return DARK_KEY
    except Exception:  # noqa: BLE001 - a read that failed: keep what is shown
        return None
    if isinstance(v, bool) or not isinstance(v, int):
        return None                         # not a DWORD (a damaged value): keep the look in use
    return LIGHT_KEY if v != 0 else DARK_KEY


def resolved(choice: str, windows: str | None = None, current: str = DARK_KEY) -> str:
    """The mode to show for the user's choice: Follow Windows takes ``windows`` (``windows_light``'s answer; None = keep
    ``current``)."""
    if choice == FOLLOW_KEY:
        return windows if windows in (DARK_KEY, LIGHT_KEY) else (current if current in TABLES else DARK_KEY)
    return choice if choice in (DARK_KEY, LIGHT_KEY) else DARK_KEY


def changes(now: dict, mode: str, eps: float = 1e-3) -> dict:
    """The fields of ``mode`` whose value differs from ``now`` (path → value): only these are set."""
    out = {}
    for path, want in table(mode).items():
        have = now.get(path)
        if have is None:
            out[path] = want
        elif _is_colour(want):
            if len(have) < len(want) or any(abs(a - b) > eps for a, b in zip(have, want)):
                out[path] = want
        elif isinstance(want, float):
            if abs(float(have) - want) > eps:
                out[path] = want
        elif have != want:
            out[path] = want
    return out


def notes(c, g: U.Ground) -> list:
    """Grey lines under the app colour, true on the ground in use (``colours.notes`` speaks of the dark panel)."""
    if not g.light:
        return C.notes(c)
    out = []
    s = U.shades(c, g)
    if C.contrast(c, g.panel) < 3.0:
        out.append(f"Light on the light panel: arrows and lines use a darker shade ({s.line})")
    if C.luminance(c) > 0.6:
        out.append(f"Light: buttons use a darker shade ({s.fill}) so their white text reads")
    out += [n for n in C.notes(c) if n.startswith("With ")]
    return out
