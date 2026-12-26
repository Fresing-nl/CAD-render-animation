"""The app colour and the highlight colour (task 0477a, study 0477) – no Blender.

The user picks ONE app colour (Fresing Settings > Colours; Fresing Green by default) and a highlight colour (the app
colour unless the user picks another). Everything the app draws in them is worked out here from that one colour:

* ``shades(c)`` → ``Shades``: ``base`` (the colour itself: the 3D highlights), ``fill`` (Blender's accent: the main
  button, ticked boxes, the picked list row, menus – white text on it reads, >= 4.5 : 1), ``line`` (arrows and lines
  drawn on the dark side panel, >= 6 : 1 against its darker rows), ``rider`` (the lighter 3D shade: a stack's riders),
  ``icon`` (the one coloured detail of Make's icons). So any colour reads: the contrast check is built in.
* ``safe(c)`` nudges a shade off the marker colours the side-panel overlays look for in the pixels (the lesson
  highlight's markers, its greyed-marker test, and the side-panel look's three): a user colour equal to a marker
  made the lesson point at 5 wrong buttons in the study. Every shade from ``shades`` is already safe.
* ``warnings(c)`` (a red line: the colour looks like a colour that MEANS something – clash red, warning amber …) and
  ``notes(c)`` (grey lines: dark on the panel, colour-blind closeness to clash red / warning amber).

Colours are "#RRGGBB" strings or (r, g, b) tuples 0 … 1 (screen values, as Blender's COLOR_GAMMA properties hold them).
Meaning colours (clash red, warnings, the picking magenta, the joint's yellow arrow) never follow the user's colour.
"""

from __future__ import annotations

import colorsys
from dataclasses import dataclass

# ---------------------------------------------------------------------------
# the presets (owner's pick 4 Dec 2026: green + blue + violet + Blender's blue, plus an own colour)
# ---------------------------------------------------------------------------

PRESETS = (   # key, title, colour, tooltip
    ("green", "Fresing Green", "#479B29", "Fresing's own colour: the website, the logo, the lessons"),
    ("blue", "Blue", "#3D8BEB", "Colour-blind safe: stays apart from clash red and warning amber also for red-green "
                               "colour blindness (Fresing Green comes near them)"),
    ("violet", "Violet", "#8E6FD1", "Apart from green, red, amber and the picking magenta, also when colour-blind"),
    ("blender", "Blender blue", "#4772B3", "Blender's own blue: the buttons and menus as plain Blender has them"),
)
DEFAULT = "#479B29"
BY_KEY = {k: (t, h, tip) for k, t, h, tip in PRESETS}

# Blender 5.2.3's dark theme (measured, tasks 0244 + 0477): the greys the colours sit on
PANEL = "#303030"           # the side panel's ground
ROW_DARK = "#262626"        # the side-panel look's darker function row (0244 / 0481)
WHITE = "#FFFFFF"

# colours that MEAN something and stay as they are
MEANING = {
    "clash red": "#FF1408",             # blender/clash.py
    "warning amber": "#FAA826",         # lifting AMBER
    "error red": "#E63836",             # lifting RED
    "Blender's selection orange": "#ED5700",
    "picking magenta": "#FF1ACC",       # blender/hover.py COLOUR
    "measuring blue": "#1AC7FF",        # blender/measure.py
    "joint arrow yellow": "#FFC71A",    # blender/joint_show.py ARROW
}
# marker colours the overlays look for in the side panel's pixels (highlight.MARKS + the side-panel look's six,
# core/side_look.MARKS)
MARKERS = {
    "lesson button": (255, 0, 255), "lesson field": (255, 255, 0), "lesson header": (0, 255, 255),
    "lesson top": (0, 0, 255), "lesson end": (0, 255, 0),
    "side step": (255, 0, 128), "side function": (0, 128, 255), "side fold": (128, 255, 0),
    "side function with sub-functions": (128, 0, 255), "side closed fold": (255, 128, 0),   # task 0481a
    "side fold end": (0, 255, 128),
}
GREY_RATIO = 0.2            # greyed-like when the upper channels' gap is below this share of their lead (6 : 40 = 0.15)
MARK_TOL = 8                # highlight.NEAR keeps the top 5 bits of each channel: within 7 counts as the marker
MEANING_DE = 25             # closer than this (CIE76) to a meaning colour: a red line on the Colours page
CVD_DE = 22                 # closer than this to clash red / warning amber when colour-blind: a grey note


# ---------------------------------------------------------------------------
# colour values
# ---------------------------------------------------------------------------

def rgb(c) -> tuple:
    """(r, g, b) 0 … 255 of "#RRGGBB" or of (r, g, b) 0 … 1."""
    if isinstance(c, str):
        h = c.strip().lstrip("#")
        if len(h) != 6:
            raise ValueError(f"colour {c!r}: write it as #RRGGBB")
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    t = tuple(c)[:3]
    if len(t) != 3:
        raise ValueError(f"colour {c!r}: three values 0 … 1")
    return tuple(max(0, min(255, round(float(v) * 255))) for v in t)


def hexc(c) -> str:
    """"#RRGGBB" of (r, g, b) 0 … 255 or of a "#rrggbb" string."""
    if isinstance(c, str):
        c = rgb(c)
    return "#" + "".join(f"{max(0, min(255, round(v))):02X}" for v in tuple(c)[:3])


def floats(c) -> tuple:
    """(r, g, b) 0 … 1 (screen values) – what Blender's COLOR_GAMMA properties and the theme hold."""
    return tuple(v / 255.0 for v in rgb(c))


def same(a, b) -> bool:
    return rgb(a) == rgb(b)


def _lin(v: float) -> float:
    v /= 255.0
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def luminance(c) -> float:
    r, g, b = rgb(c)
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast(a, b) -> float:
    """WCAG 2 contrast ratio of two colours (1 … 21)."""
    x, y = sorted((luminance(a), luminance(b)))
    return (y + 0.05) / (x + 0.05)


def mix(a, b, t: float) -> str:
    ra, rb = rgb(a), rgb(b)
    return hexc([ra[i] + (rb[i] - ra[i]) * t for i in range(3)])


def _lab(c):
    r, g, b = (_lin(v) for v in rgb(c))
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))


def delta_e(a, b) -> float:
    """CIE76 colour distance: below ~10 two colours are easily taken for each other at a glance."""
    la, lb = _lab(a), _lab(b)
    return sum((la[i] - lb[i]) ** 2 for i in range(3)) ** 0.5


# Machado, Oliveira, Fernandes 2009, severity 1.0 (applied to linear RGB)
_CVD = {
    "deuteranopia": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),
    "protanopia": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
}
CVD_WORDS = {"deuteranopia": "red-green colour blindness (deuteranopia)",
             "protanopia": "red-green colour blindness (protanopia)"}


def cvd(c, kind: str) -> str:
    """The colour as a person with ``kind`` colour blindness sees it."""
    lin = [_lin(v) for v in rgb(c)]
    out = []
    for row in _CVD[kind]:
        v = max(0.0, min(1.0, sum(row[i] * lin[i] for i in range(3))))
        out.append(255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055))
    return hexc(out)


# ---------------------------------------------------------------------------
# markers
# ---------------------------------------------------------------------------

def near_marker(c):
    """The name of the marker colour ``c`` would be taken for, or None."""
    v = rgb(c)
    for name, m in MARKERS.items():
        if max(abs(v[i] - m[i]) for i in range(3)) <= MARK_TOL:
            return name
    return None


def greyed_like(c):
    """The lesson highlight also looks for a GREYED button's marker (``highlight.find_marks``): two channels within 6
    of each other and 40 above the third. A colour like that would be taken for it (a teal like #1E9C9F) – and so
    would the pixels where a colour blends into the grey panel or white text (anti-aliased edges, real-app test of
    task 0477a): mixing with any grey scales the two upper channels' gap and their lead over the third alike, so a
    colour is greyed-like when that gap is less than ``GREY_RATIO`` of the lead (6 : 40, with room for rounding)."""
    v = rgb(c)
    for name, m in MARKERS.items():
        if not name.startswith("lesson") or m.count(255) != 2:
            continue
        hi = [i for i in range(3) if m[i] == 255]
        lo = m.index(0)
        lead = min(v[hi[0]], v[hi[1]]) - v[lo]
        if lead >= 40 and abs(v[hi[0]] - v[hi[1]]) <= max(6, GREY_RATIO * lead):
            return name + " (greyed)"
    return None


def safe(c) -> str:
    """``c`` nudged off every marker colour – a few counts of one channel, not seen by the user; off a greyed marker
    by pulling the two upper channels apart (the lower one down) until no blend with grey can look like one."""
    v = list(rgb(c))
    for _ in range(32):
        if near_marker(hexc(v)):
            i = min(range(3), key=lambda k: abs(v[k] - 128))   # the channel furthest from 0 / 255 moves least visibly
            v[i] = v[i] - (MARK_TOL + 2) if v[i] > 128 else v[i] + MARK_TOL + 2
        elif greyed_like(hexc(v)):
            m = sorted(range(3), key=lambda k: v[k])            # the lower of the two upper channels down
            v[m[1]] = max(0, v[m[1]] - 8)
        else:
            break
    return hexc(v)


def is_safe(c) -> bool:
    return not (near_marker(c) or greyed_like(c))


# ---------------------------------------------------------------------------
# one colour -> the shades
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Shades:
    base: str       # the colour itself: the 3D highlights (joint shown, lesson glow, a row's parts)
    fill: str       # Blender's accent: white text on it reads (>= 4.5 : 1), darkened from base when needed
    line: str       # arrows and lines on the dark panel: >= 6 : 1 against the darker rows, lightened when needed
    rider: str      # the lighter 3D shade (a stack's riders)
    icon: str       # the one coloured detail of Make's icons

    def floats(self, name: str) -> tuple:
        return floats(getattr(self, name))


def _lighter(c, against, need: float, start: float = 0.0) -> str:
    """Mixed with white until it reads against ``against`` – nudged off the markers before it is measured."""
    t = start
    out = safe(mix(c, WHITE, t))
    while t < 0.9 and contrast(out, against) < need:
        t += 0.02
        out = safe(mix(c, WHITE, t))
    return out


def _darker(c, need: float) -> str:
    """Lower the lightness (HLS) until white text reads – nudged off the markers before it is measured; keeps the
    hue."""
    r, g, b = (v / 255 for v in rgb(c))
    hh, ll, ss = colorsys.rgb_to_hls(r, g, b)
    out = safe(c)
    while ll > 0.05:
        out = safe(hexc([v * 255 for v in colorsys.hls_to_rgb(hh, ll, ss)]))
        if contrast(out, WHITE) >= need:
            return out
        ll -= 0.01
    return out


def shades(c) -> Shades:
    """Every shade of one colour, each nudged off the marker colours."""
    h = hexc(rgb(c))
    return Shades(
        base=safe(h),
        fill=safe(_darker(h, 4.5)),
        line=safe(_lighter(h, ROW_DARK, 6.0, start=0.4 if contrast(h, ROW_DARK) < 6.0 else 0.0)),
        rider=safe(mix(h, WHITE, 0.45)),
        icon=safe(_lighter(h, PANEL, 4.5, start=0.25)),
    )


# ---------------------------------------------------------------------------
# the Colours page's lines
# ---------------------------------------------------------------------------

def warnings(c) -> list:
    """Red lines: the colour looks like a colour that means something (empty = fine)."""
    out = []
    for name, m in MEANING.items():
        d = delta_e(c, m)
        if d < MEANING_DE:
            out.append(f"Looks like the {name} ({d:.0f} apart): that colour means something in the app")
    return out


def notes(c) -> list:
    """Grey lines: how the app handles a dark or light colour, colour-blind closeness to clash red / warning amber."""
    out = []
    s = shades(c)
    if contrast(c, PANEL) < 3.0:
        out.append("Dark on the dark panel: arrows and lines use a lighter shade")
    if luminance(c) > 0.6:
        out.append(f"Light: buttons use a darker shade ({s.fill}) so their white text reads")
    for kind in ("deuteranopia", "protanopia"):
        for name in ("clash red", "warning amber"):
            d = delta_e(cvd(c, kind), cvd(MEANING[name], kind))
            if d < CVD_DE:
                out.append(f"With {CVD_WORDS[kind]} it comes near the {name}: Blue is the colour-blind safe choice")
                return out
    return out


def preset_of(c) -> str:
    """The preset key of colour ``c`` ("" = an own colour)."""
    for k, _t, h, _tip in PRESETS:
        if same(c, h):
            return k
    return ""


def title_of(c) -> str:
    k = preset_of(c)
    return BY_KEY[k][0] if k else f"Own colour {hexc(c)}"


def company(settings: dict, name: str):
    """A set-up file's colour (``settings[name]``: "#RRGGBB" or [r, g, b] 0 … 1) as (r, g, b) 0 … 1, or None."""
    v = (settings or {}).get(name)
    if v is None:
        return None
    try:
        return floats(v)
    except (TypeError, ValueError):
        return None
