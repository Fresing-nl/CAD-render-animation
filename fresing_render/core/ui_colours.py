"""One place for the app's own colours (task 0549a, study 0549 – PROTOTYPE of prep 0549a) – no Blender.

Every colour Fresing draws itself – Make's icons, the Fr mark, the app colour's shades, the two own boxes (the Learning
hub's progress card, the Place lock popups), the Set-up window's tick, the lesson's dim sheet, 3D-view texts and lines –
asks this module, with the **ground** it sits on: the greys of the theme in use, read by ``blender/ui_colours.py``.

* ``Ground`` – the theme's greys the app's drawings sit on (side panel, buttons, menus, the top bar, the 3D view) and
  their texts. ``DARK`` = Blender 5.2.3's default theme, ``LIGHT`` = Blender Light (both measured, study 0549's
  ``theme_values.json``). ``Ground.light`` / ``view_light``: which way a shade has to go.
* ``shades(c, ground)`` – 0477a's shades of one colour (``core/colours.Shades``), the ``line`` and ``icon`` shades
  worked out against the ground: lighter on a dark ground (EXACTLY ``colours.shades(c)`` on ``DARK``), darker on a
  light one (same hue, until it reads).
* ``pick(ground, dark, light)`` – the rule every drawing follows: on a dark ground it keeps the value it has today
  (``dark``), on a light one it takes ``light`` (a value, or a function of the ground). **So nothing changes in Dark,
  by construction**, and a light mode is one more ground, not a change in every drawing.
* ``Palette`` / ``palette(ground, app, highlight)`` – everything a drawing asks for, worked out once per ground and
  colour (``blender/ui_colours.palette()`` keeps it until the theme or a colour changes).

Colours are "#RRGGBB" strings; ``colours.floats`` / ``colours.rgb`` give 0 … 1 / 0 … 255. ``colours.MARKERS`` stay pure
colours (they never depend on the mode); every shade here is nudged off them (``colours.safe``).
"""

from __future__ import annotations

import colorsys
from dataclasses import dataclass, field

from . import colours as C


# ---------------------------------------------------------------------------
# the ground: the theme's greys
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Ground:
    panel: str = "#303030"          # regions.sidebars.back – the side panel, Settings, the function windows
    text: str = "#E6E6E6"           # wcol_regular.text – text on the panel and on buttons
    button: str = "#545454"         # wcol_tool.inner – a button (Make's icons sit on it)
    menu: str = "#181818"           # wcol_menu_back.inner – menus and popups: the own boxes take it
    menu_edge: str = "#242424"      # wcol_menu_back.outline
    menu_text: str = "#DDDDDD"      # wcol_menu_item.text
    topbar: str = "#181818"         # topbar.space.header – the Fr mark sits on it
    view3d: str = "#3D3D3D"         # view_3d.space.gradients.high_gradient – the 3D view's ground (top of its gradient)
    timeline: str = "#303030"       # dopesheet_editor.space.back – the time line (Build's step bars, anim_bars.py)

    @property
    def light(self) -> bool:
        """The side panel is light: shades go darker, own boxes take the menu colours. The theme says so itself: its
        text is darker than its panel (a mid grey is decided by the text the theme's maker put on it)."""
        return C.luminance(self.text) < C.luminance(self.panel)

    @property
    def view_light(self) -> bool:
        """The 3D view is light enough that white text without a backing no longer reads (< 4.5 : 1)."""
        return C.contrast("#FFFFFF", self.view3d) < 4.5

    @property
    def topbar_light(self) -> bool:
        return C.contrast("#FFFFFF", self.topbar) < 3.0

    @property
    def row(self) -> str:
        """0481a's darker function row on this ground (``core/side_look.look``'s rule: 10 counts darker)."""
        from . import side_look
        return C.hexc(side_look.look(C.rgb(self.panel)).row_colour)

    def key(self) -> tuple:
        return tuple(getattr(self, f) for f in FIELDS)


# the theme field each ground colour is read from (``blender/ui_colours.read``)
FIELDS = {
    "panel": ("regions.sidebars", "back"),
    "text": ("user_interface.wcol_regular", "text"),
    "button": ("user_interface.wcol_tool", "inner"),
    "menu": ("user_interface.wcol_menu_back", "inner"),
    "menu_edge": ("user_interface.wcol_menu_back", "outline"),
    "menu_text": ("user_interface.wcol_menu_item", "text"),
    "topbar": ("topbar.space", "header"),
    "view3d": ("view_3d.space.gradients", "high_gradient"),
    "timeline": ("dopesheet_editor.space", "back"),
}

DARK = Ground()                     # Blender 5.2.3's default theme (study 0549, theme_values.json "dark")
LIGHT = Ground(panel="#B3B3B3", text="#1A1A1A", button="#DBDBDB", menu="#C0C0C0", menu_edge="#A6A6A6",
               menu_text="#1A1A1A", topbar="#999999", view3d="#646464", timeline="#6B6B6B")   # Blender Light
MID = Ground(panel="#727272", text="#1A1A1A", button="#989898", menu="#6C6C6C", menu_edge="#656565",
             menu_text="#1A1A1A", topbar="#595959", view3d="#4A4A4A", timeline="#4E4E4E")   # 0549's poor mid grey
LIGHT_VIEW = Ground(view3d="#D6D6D6")                                     # an own mode with a light 3D view (M3)

TEXT_NEED = 4.5                     # WCAG AA: text
LINE_NEED = 3.0                     # WCAG AA: lines, icons, large text


def pick(ground: Ground, dark, light):
    """The value a drawing uses: ``dark`` (today's) on a dark ground, ``light`` (a value, or a function of the ground)
    on a light one."""
    if not ground.light:
        return dark
    return light(ground) if callable(light) else light


# ---------------------------------------------------------------------------
# shades of one colour on a ground
# ---------------------------------------------------------------------------

def darker_until(c, against, need: float) -> str:
    """``c`` with its lightness (HLS) lowered until it reads against ``against`` (>= ``need``) – keeps the hue; nudged
    off the markers before it is measured."""
    r, g, b = (v / 255 for v in C.rgb(c))
    hh, ll, ss = colorsys.rgb_to_hls(r, g, b)
    out = C.safe(c)
    while ll > 0.02:
        out = C.safe(C.hexc([v * 255 for v in colorsys.hls_to_rgb(hh, ll, ss)]))
        if min(C.contrast(out, a) for a in _many(against)) >= need:
            return out
        ll -= 0.01
    return out


def lighter_until(c, against, need: float, start: float = 0.0) -> str:
    """``c`` mixed with white until it reads against ``against`` (core/colours' rule, any number of grounds)."""
    t = start
    out = C.safe(C.mix(c, C.WHITE, t))
    while t < 0.9 and min(C.contrast(out, a) for a in _many(against)) < need:
        t += 0.02
        out = C.safe(C.mix(c, C.WHITE, t))
    return out


def _many(against) -> tuple:
    return (against,) if isinstance(against, str) else tuple(against)


def shades(c, ground: Ground = DARK) -> C.Shades:
    """0477a's shades of ``c`` on ``ground``. On a dark ground the very numbers of ``colours.shades(c)`` (its rule with
    the ground's own row and panel – ``DARK``'s are ``colours.ROW_DARK`` / ``PANEL``); on a light one ``line`` and
    ``icon`` are made darker until they read (``line`` >= 3 : 1 on the panel and on its darker rows, ``icon`` >= 3 : 1
    on a button)."""
    h = C.hexc(C.rgb(c))
    if not ground.light:
        if ground == DARK:
            return C.shades(h)
        row = ground.row
        return C.Shades(
            base=C.safe(h), fill=C.shades(h).fill,
            line=C.safe(lighter_until(h, row, 6.0, start=0.4 if C.contrast(h, row) < 6.0 else 0.0)),
            rider=C.safe(C.mix(h, C.WHITE, 0.45)),
            icon=C.safe(lighter_until(h, ground.panel, 4.5, start=0.25)))
    dark = C.shades(h)
    return C.Shades(
        base=dark.base, fill=dark.fill,             # 3D highlights and Blender's accent: white text on it, any mode
        line=darker_until(h, (ground.panel, ground.row), LINE_NEED),
        rider=dark.rider,                           # a 3D shade: the 3D view, not the panel
        icon=darker_until(h, ground.button, LINE_NEED))


def sheet(ground: Ground, dark: tuple, where: str = "view3d") -> tuple:
    """A sheet that FADES what is under it (part_show's "Rest faded", RGBA 0 … 1): ``dark`` (today's) on a ground as
    dark as Blender's dark one; on a lighter ground the ground's own grey with ``dark``'s alpha – a fade, never a
    darkening (Blender Light's 3D view is #646464: a #3B3D40 sheet would darken it)."""
    g = getattr(ground, where)
    if C.luminance(g) <= C.luminance(getattr(DARK, where)) * 1.15:
        return dark
    return (*C.floats(g), dark[3])


def on_ground_text(ground: Ground, dark: tuple, where: str = "timeline") -> tuple:
    """Text / handles drawn straight on a ground without a backing (anim_bars' names and hint, RGBA 0 … 1): ``dark``
    while it reads (>= 4.5 : 1), else the theme's text colour of that kind of ground with ``dark``'s alpha."""
    g = getattr(ground, where)
    if C.contrast(C.hexc(C.rgb(dark[:3])), g) >= TEXT_NEED:
        return dark
    t = max(("#000000", "#FFFFFF"), key=lambda x: C.contrast(x, g))
    return (*C.floats(t), dark[3])


# ---------------------------------------------------------------------------
# meaning colours used as TEXT or an icon on a light panel (study 0549 contrast.md: same hue, >= 3 : 1 on #B3B3B3)
# ---------------------------------------------------------------------------

def meaning(name: str, ground: Ground = DARK) -> str:
    """A meaning colour (``colours.MEANING``) for a text or icon on the panel: itself on a dark ground, darkened (same
    hue) until it reads on a light one. On parts in the 3D view meaning colours never change."""
    c = C.MEANING[name]
    return pick(ground, c, lambda g: darker_until(c, g.panel, LINE_NEED))


# ---------------------------------------------------------------------------
# the palette: everything a drawing asks for
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Box:
    """An own box drawn with gpu + blf (hub_progress.py, place_popups.py): RGBA 0 … 1."""
    bg: tuple
    edge: tuple
    text: tuple
    grey: tuple
    btn: tuple
    btn_hover: tuple


def _rgba(c, a: float = 1.0) -> tuple:
    return (*C.floats(c), a)


def box(ground: Ground, dark: Box, alpha: float = 0.97) -> Box:
    """An own box: ``dark`` (the drawing's own constants) on a dark ground; on a light one the theme's menu colours –
    a box that looks like Blender's own popups, its grey text still >= 4.5 : 1."""
    if not ground.light:
        return dark
    bg = ground.menu
    text = ground.menu_text
    if C.contrast(text, bg) < TEXT_NEED:            # a poor own mode: black or white, whichever reads
        text = max(("#000000", "#FFFFFF"), key=lambda t: C.contrast(t, bg))
    grey = C.mix(text, bg, 0.45)
    for t in (0.35, 0.25, 0.15, 0.0):               # the grey only as far from the text as it still reads
        if C.contrast(grey, bg) >= TEXT_NEED:
            break
        grey = C.mix(text, bg, t)
    btn = ground.button
    return Box(bg=_rgba(bg, alpha), edge=_rgba(ground.menu_edge), text=_rgba(text), grey=_rgba(grey),
               btn=_rgba(btn), btn_hover=_rgba(C.mix(btn, "#FFFFFF", 0.35)))


INK_DARK = (225, 225, 225, 255)          # core/make_icons.INK today: Blender's icon grey on the dark theme
UNDER = (0.05, 0.05, 0.05, 0.85)         # hover.py's dark under-line (DARK there) – 3D texts on a light 3D view
TICK_DARK = (0.36, 0.74, 0.22)           # ui_setup.GREEN today
DIM_DARK = (0.102, 0.125, 0.153)         # highlight.CHARCOAL today: what dims
DIM_LIGHT = (0.95, 0.95, 0.95)           # on a light panel a light veil dims (a dark one reads as a curtain)


@dataclass(frozen=True)
class Palette:
    ground: Ground
    app: C.Shades                        # the app colour's shades on this ground
    highlight: C.Shades                  # the highlight colour's
    ink: tuple                           # Make's icons: every non-coloured part, RGBA 0 … 255
    mark: str                            # the Fr mark's picture: "reversed" (white, dark top bar) or "colour"
    tick: tuple                          # the Set-up window's done tick, RGB 0 … 1
    dim: tuple                           # the lesson's dim sheet, RGB 0 … 1 (its alpha stays the drawing's)
    under: tuple | None                  # a dark under-line / box behind 3D texts and lines, None = not needed
    meaning: dict = field(default_factory=dict)   # name -> colour for texts / icons on the panel

    def box(self, dark: Box, alpha: float = 0.97) -> Box:
        return box(self.ground, dark, alpha)


def palette(ground: Ground = DARK, app: str = C.DEFAULT, highlight: str | None = None) -> Palette:
    """Every colour a Fresing drawing asks for, on ``ground``, for the app colour ``app`` and the highlight colour
    (``app`` when None)."""
    a = shades(app, ground)
    h = shades(highlight or app, ground)
    ink = pick(ground, INK_DARK, lambda g: (*C.rgb(darker_until(g.text, g.button, 7.0)), 255))
    return Palette(
        ground=ground, app=a, highlight=h, ink=ink,
        mark="colour" if ground.topbar_light else "reversed",
        tick=pick(ground, TICK_DARK, lambda g: C.floats(shades(C.DEFAULT, g).line)),
        dim=pick(ground, DIM_DARK, DIM_LIGHT),
        under=UNDER if ground.view_light else None,
        meaning={n: meaning(n, ground) for n in C.MEANING})


# ---------------------------------------------------------------------------
# the check: does a palette read on its ground? (the tests, M3's check later)
# ---------------------------------------------------------------------------

def problems(p: Palette) -> list:
    """Plain lines for every colour of ``p`` that does not read on its ground (empty = fine)."""
    g = p.ground
    out = []

    def need(what, a, b, n):
        r = C.contrast(a, b)
        if r < n:
            out.append(f"{what}: {r:.1f} : 1 (needs {n:g})")

    need("app colour line on the panel", p.app.line, g.panel, LINE_NEED)
    need("app colour line on a darker row", p.app.line, g.row, LINE_NEED)
    if g.light:
        need("Make's icon detail on a button", p.app.icon, g.button, LINE_NEED)
    else:                                       # today's rule (0477a): the detail against the panel
        need("Make's icon detail on the panel", p.app.icon, g.panel, TEXT_NEED)
    need("Make's icon ink on a button", C.hexc(p.ink[:3]), g.button, TEXT_NEED)
    need("white text on the app colour's button", "#FFFFFF", p.app.fill, TEXT_NEED)
    b = p.box(Box(bg=(0.12, 0.12, 0.13, 0.96), edge=(0.30, 0.30, 0.32, 1.0), text=(0.92, 0.92, 0.92, 1.0),
                  grey=(0.68, 0.68, 0.70, 1.0), btn=(0.30, 0.30, 0.33, 1.0), btn_hover=(0.38, 0.38, 0.43, 1.0)))
    need("own box text", C.hexc(C.rgb(b.text)), C.hexc(C.rgb(b.bg)), TEXT_NEED)
    need("own box grey text", C.hexc(C.rgb(b.grey)), C.hexc(C.rgb(b.bg)), TEXT_NEED)
    need("Set-up tick on the panel", C.hexc(C.rgb(p.tick)), g.panel, LINE_NEED)
    if g.light:
        for name, c in p.meaning.items():
            need(f"{name} as text on the panel", c, g.panel, LINE_NEED)
    if p.under is None:
        need("white 3D text on the 3D view", "#FFFFFF", g.view3d, TEXT_NEED)
    return out
