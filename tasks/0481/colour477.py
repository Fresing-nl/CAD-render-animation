"""PROTOTYPE of task 0477 (findings only, never merged): one colour picked by the user -> every shade the app needs.

No Blender here (the build would put this in ``core/colours.py``). Run it to print the table of the report:

    python3 tasks/0477/colour477.py

* ``shades(hex)``   -> the shades worked out from ONE colour (see ``Shades``)
* ``contrast(a, b)`` WCAG 2 contrast ratio of two colours (1 … 21)
* ``problems(hex)`` plain-word warnings: reads badly on the dark panel, looks like a colour that MEANS something
  (clash red, warning amber, Blender's selection orange, the picking magenta, the measuring blue), or sits too close to
  a marker colour the side-panel overlays look for in the pixels (then ``safe(hex)`` nudges it)
* ``cvd(hex, kind)`` the colour as a person with deuteranopia / protanopia / tritanopia sees it (Machado 2009, full
  strength) – to check that the highlight stays apart from clash red for them too
"""

from __future__ import annotations

import colorsys
from dataclasses import dataclass

# ---------------------------------------------------------------------------
# the presets: Fresing Green first (the default), then a few that stay apart from the colours that MEAN something
# ---------------------------------------------------------------------------

PRESETS = (   # key, title, colour, why
    ("green", "Fresing Green", "#479B29", "the company colour (site, logo, lessons since 0168)"),
    ("blue", "Blue", "#3D8BEB", "colour-blind safe: stays apart from clash red and warning amber for red-green "
                                "colour blindness (Fresing Green does not)"),
    ("violet", "Violet", "#8E6FD1", "apart from green, red, amber and the picking magenta, also when colour-blind"),
    ("blender", "Blender blue", "#4772B3", "Blender's own blue – the app's buttons and menus as they are today"),
)
DEFAULT = "#479B29"

# Blender 5.2.3's dark theme (measured, task 0244 + 0477): the greys the colours sit on
PANEL = "#303030"           # the side panel's ground
ROW_DARK = "#262626"        # 0244's darker function row
BUTTON = "#545454"          # a plain button
WHITE = "#FFFFFF"           # button text

# colours that MEAN something and stay as they are (meaning colours)
MEANING = {
    "clash red": "#FF1408",             # blender/clash.py RED
    "warning amber": "#FAA826",         # lifting AMBER (0.98, 0.66, 0.15)
    "error red": "#E63836",             # lifting RED (0.90, 0.22, 0.21)
    "Blender's selection orange": "#ED5700",   # theme view_3d.object_selected
    "picking magenta": "#FF1ACC",       # blender/hover.py COLOUR
    "measuring blue": "#1AC7FF",        # blender/measure.py LINE
    "joint arrow yellow": "#FFC71A",    # blender/joint_show.py ARROW
}
# marker colours the overlays look for in the side panel's pixels (highlight.MARKS + 0244's three)
MARKERS = {
    "lesson button": (255, 0, 255), "lesson field": (255, 255, 0), "lesson header": (0, 255, 255),
    "lesson top": (0, 0, 255), "lesson end": (0, 255, 0),
    "0244 step": (255, 0, 128), "0244 function": (0, 128, 255), "0244 fold": (128, 255, 0),
    "0481 function with sub-functions": (128, 0, 255), "0481 closed fold": (255, 128, 0),   # task 0481
}
MARK_TOL = 8                # highlight.NEAR keeps 5 bits of each channel: within 7 counts as the marker


def rgb(h: str) -> tuple:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexc(c) -> str:
    return "#" + "".join(f"{max(0, min(255, round(v))):02X}" for v in c[:3])


def _lin(v: float) -> float:
    v /= 255.0
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def luminance(h) -> float:
    r, g, b = rgb(h) if isinstance(h, str) else h
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast(a, b) -> float:
    x, y = sorted((luminance(a), luminance(b)))
    return (y + 0.05) / (x + 0.05)


def mix(a: str, b: str, t: float) -> str:
    ra, rb = rgb(a), rgb(b)
    return hexc([ra[i] + (rb[i] - ra[i]) * t for i in range(3)])


def _lab(h):
    r, g, b = (_lin(v) for v in (rgb(h) if isinstance(h, str) else h))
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
    "tritanopia": ((1.255528, -0.076749, -0.178779), (-0.078411, 0.930809, 0.147602), (0.004733, 0.691367, 0.303900)),
}


def cvd(h: str, kind: str) -> str:
    lin = [_lin(v) for v in rgb(h)]
    out = []
    for row in _CVD[kind]:
        v = max(0.0, min(1.0, sum(row[i] * lin[i] for i in range(3))))
        out.append(255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055))
    return hexc(out)


# ---------------------------------------------------------------------------
# one colour -> the shades
# ---------------------------------------------------------------------------

@dataclass
class Shades:
    base: str       # the colour itself: the 3D highlights (joint shown, lesson glow, 0476's row parts), lesson outline
    fill: str       # Blender's theme accent: the main button, ticked boxes, the selected list row, menu hover – white
    #                 text on it reads (>= 4.5 : 1), darkened from base when needed
    line: str       # arrows and lines drawn ON the dark panel (0244's arrows, the open function's line): >= 4.5 : 1
    #                 against the darker rows, lightened from base when needed (Fresing Green -> 0244's #8cc46f-ish)
    rider: str      # the lighter shade of the 3D highlight (a stack's riders in joint_show)
    icon: str       # the one coloured detail of the Make icons (today's blue ACCENT 98,160,230): like ``line``


def _lighter(h: str, against: str, need: float, start: float = 0.0) -> str:
    t = start
    while t < 0.9 and contrast(mix(h, WHITE, t), against) < need:
        t += 0.02
    return mix(h, WHITE, t)


def _darker(h: str, need: float) -> str:
    """Lower the lightness (HLS) until white text reads; keeps the hue."""
    r, g, b = (v / 255 for v in rgb(h))
    hh, ll, ss = colorsys.rgb_to_hls(r, g, b)
    while ll > 0.05:
        c = hexc([v * 255 for v in colorsys.hls_to_rgb(hh, ll, ss)])
        if contrast(c, WHITE) >= need:
            return c
        ll -= 0.01
    return hexc([v * 255 for v in colorsys.hls_to_rgb(hh, ll, ss)])


def shades(h: str) -> Shades:
    h = hexc(rgb(h))
    return Shades(
        base=h,
        fill=_darker(h, 4.5),
        line=_lighter(h, ROW_DARK, 6.0, start=0.4 if contrast(h, ROW_DARK) < 6.0 else 0.0),
        rider=mix(h, WHITE, 0.45),
        icon=_lighter(h, PANEL, 4.5, start=0.25),
    )


# ---------------------------------------------------------------------------
# checks
# ---------------------------------------------------------------------------

def near_marker(h: str):
    c = rgb(h)
    for name, m in MARKERS.items():
        if max(abs(c[i] - m[i]) for i in range(3)) <= MARK_TOL:
            return name
    return None


def greyed_like(h: str):
    """The lesson highlight also looks for a GREYED button's marker when it finds none (``highlight.find_marks``
    ``greyed``): two channels within 6 of each other and 40 above the third. A colour like that would be taken for it."""
    c = rgb(h)
    for name, m in MARKERS.items():
        if not name.startswith("lesson") or m.count(255) != 2:
            continue
        hi = [i for i in range(3) if m[i] == 255]
        lo = m.index(0)
        if abs(c[hi[0]] - c[hi[1]]) <= 6 and min(c[hi[0]], c[hi[1]]) - c[lo] >= 40:
            return name + " (greyed)"
    return None


def safe(h: str) -> str:
    """The colour nudged off every marker colour (never seen by the user: a few counts of one channel)."""
    c = list(rgb(h))
    for _ in range(6):
        if near_marker(hexc(c)):
            i = min(range(3), key=lambda k: abs(c[k] - 128))   # the channel furthest from 0 / 255 moves least visibly
            c[i] = c[i] - (MARK_TOL + 2) if c[i] > 128 else c[i] + MARK_TOL + 2
        elif greyed_like(hexc(c)):
            hi = max(range(3), key=lambda k: c[k])             # pull the two equal channels 8 apart
            c[hi] = min(255, c[hi] + 8) if c[hi] < 248 else c[hi] - 16
        else:
            break
    return hexc(c)


def cvd_notes(h: str) -> list:
    """Colour-blind notes (a grey line under the presets, not a warning): where the colour comes near clash red or
    warning amber for a person with red-green colour blindness."""
    out = []
    for kind in ("deuteranopia", "protanopia"):
        for name in ("clash red", "warning amber"):
            d = delta_e(cvd(h, kind), cvd(MEANING[name], kind))
            if d < 22:
                out.append(f"with {kind} it comes near the {name} ({d:.0f} apart)")
    return out


def problems(h: str) -> list:
    """Plain-word warnings for the Settings page (empty = fine)."""
    s = shades(h)
    out = []
    if contrast(s.base, PANEL) < 3.0:
        out.append(f"dark on the dark panel ({contrast(s.base, PANEL):.1f} : 1): the app uses a lighter shade for arrows")
    if luminance(h) > 0.75:
        out.append("very light: white text on buttons gets a darker shade")
    for name, m in MEANING.items():
        if delta_e(h, m) < 25:
            out.append(f"looks like the {name} ({delta_e(h, m):.0f} apart)")
    n = (near_marker(s.fill) or near_marker(s.line) or near_marker(s.base)
         or greyed_like(s.fill) or greyed_like(s.base))
    if n:
        out.append(f"the same as the overlay's {n} marker: nudged a little ({hexc(rgb(safe(h)))})")
    return out


def table():
    rows = []
    for key, title, h, why in PRESETS + (("red", "(test) Red", "#D93A2B", ""), ("magenta", "(test) Magenta", "#FF00FF", ""),
                                          ("orange", "(test) Orange", "#E69F00", ""), ("navy", "(test) Navy", "#1F3A6B", ""),
                                          ("teal", "(test) Teal", "#1E9C9F", "")):
        s = shades(h)
        rows.append(dict(key=key, title=title, colour=h, fill=s.fill, line=s.line, rider=s.rider, icon=s.icon,
                         white_on_fill=round(contrast(s.fill, WHITE), 2),
                         line_on_dark=round(contrast(s.line, ROW_DARK), 2),
                         base_on_panel=round(contrast(h, PANEL), 2),
                         de_clash=round(delta_e(h, MEANING["clash red"])),
                         de_clash_deut=round(delta_e(cvd(h, "deuteranopia"), cvd(MEANING["clash red"], "deuteranopia"))),
                         de_clash_prot=round(delta_e(cvd(h, "protanopia"), cvd(MEANING["clash red"], "protanopia"))),
                         problems=problems(h), cvd=cvd_notes(h)))
    return rows


if __name__ == "__main__":
    import json
    import sys
    rows = table()
    if "--json" in sys.argv:
        print(json.dumps(rows, indent=1))
    else:
        for r in rows:
            print(f"{r['title']:<16} {r['colour']} fill {r['fill']} (white {r['white_on_fill']}) line {r['line']} "
                  f"({r['line_on_dark']} on #262626) rider {r['rider']} icon {r['icon']} | base on panel "
                  f"{r['base_on_panel']} | dE clash {r['de_clash']} deut {r['de_clash_deut']} prot {r['de_clash_prot']}")
            for p in r["problems"]:
                print("    !", p)
            for p in r["cvd"]:
                print("    ~", p)
