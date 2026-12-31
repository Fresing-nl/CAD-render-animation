"""Private names. The mesh gets rows of the app's sign type, never a person's name."""
from unicodedata import normalize

import numpy as np

from .. import kit, spec
from ..bus_letters import FONT
from ..looks.cab_things import LOOKS
from ._draw import Drawing

FORMS = ("registration", "engraved", "wood", "lacquer", "backlit", "neon", "flag", "pennant")
STYLES = ("block", "heavy", "slanted", "narrow", "round", "dotted")
COLOURS = ("cab_cream", "cab_ink", "cab_honey", "cab_claret", "cab_ocean", "cab_sky")
NAMES = ("Riva", "Loek", "Miko", "Pim", "Sanne", "Elin", "Otis", "Mara", "Timo", "Nova", "Milo", "Yara")
WIDTH = {"medium": 292, "small": 232, "large": 352}
MARKS = {"́": ("00010", "00100"), "̀": ("01000", "00100"), "̈": ("01010", "00000"),
         "̂": ("00100", "01010"), "̃": ("01001", "10110"), "̊": ("00100", "01010"),
         "̌": ("01010", "00100"), "̧": ("00100", "01000")}
ACCENTS = "áéíóúýàèìòùäëïöüÿâêîôûãẽĩõũñåůčšžřěňçø"
PERSON = ("driver", "passenger", "second", "third")


def pick(i, label, options):
    return spec.Field(i, label, tuple(spec.Option(k, k.replace("cab_", "").title()) for k in options))


TEXT = spec.Text("name", "Name", most=48, letters="".join(FONT) + " " + ACCENTS + ACCENTS.upper(), shape=True)
FIELDS = (TEXT, pick("form", "Plate", FORMS), pick("style", "Lettering", STYLES),
          pick("size", "Size", WIDTH), pick("ink", "Letters", COLOURS),
          pick("ground", "Background", COLOURS[1:] + COLOURS[:1]))
OPTIONS = tuple(spec.Option(i, label, fields=FIELDS) for i, label in zip(
    PERSON, ("Driver", "Passenger", "Second passenger", "Third passenger")))


def rows(c):
    if c == " ":
        return (0,) * 10
    base, *marks = normalize("NFD", c.replace("ø", "o").replace("Ø", "O"))
    glyph = FONT[base]
    line = [int(glyph[i:i+5], 2) for i in range(0, 35, 5)]
    if c in "øØ":
        line = [v | (1 << min(4, i-1)) if i else v for i, v in enumerate(line)]
    top, tail = [0, 0, 0], [0, 0]
    if marks:
        mark = [int(v, 2) for v in MARKS[marks[0]]]
        if marks[0] == "̧":
            tail = mark
        elif base.islower():
            top[-1], line[:2] = mark[0], [mark[1], 0]
        else:
            top[:2] = mark
    return tuple(top + line + tail)


def values(who, own, seed):
    data = {f.id: own.get(f.id, f.options[0].id) for f in FIELDS[1:]}
    name = TEXT.tidy(own.get("name")) or NAMES[(int(seed) + PERSON.index(who)) % len(NAMES)]
    return dict(data, glyphs=tuple(rows(c) for c in name))


def letters(glyphs, style, width, height, centre):
    """Fit the actual ink bounds, accents included. Union adjoining strokes before extrusion."""
    dot, slant = style == "dotted", style == "slanted"
    cells = []
    x = 0
    for letter in glyphs:
        points = [(j, 6-i) for i, row in enumerate(letter) for j in range(5) if row & (16 >> j)]
        if points:
            left = min(a for a, _ in points)
            cells.extend((x+a-left, b) for a, b in points)
            x += max(a for a, _ in points)-left+2
        else:
            x += 3
    r = .37 if dot else .65 if style == "heavy" else .525
    outlines = []
    for x, z in cells:
        if dot:
            outlines.append(kit.circle(x, z, r, 4 if len(cells) > 560 else 6))
        else:
            outlines.append([(x-r,z-r), (x+r,z-r), (x+r,z+r), (x-r,z+r)])
    cs = kit.m3.CrossSection(outlines, kit.m3.FillRule.NonZero).simplify(.001)
    if style == "round":
        cs = cs.offset(.32, kit.m3.JoinType.Round, 2, 8).offset(-.32).simplify(.025)
    if slant:
        cs = cs.transform([[1, .24, 0], [0, 1, 0]])
    x0, z0, x1, z1 = cs.bounds()
    ratio = .66 if style == "narrow" else 1
    scale = .001 * min(width / ((x1-x0)*ratio), height/(z1-z0))
    return cs.translate((-(x0+x1)/2, -(z0+z1)/2)).scale((scale*ratio, scale)).translate((0, centre*.001))


def light_colour(key):
    rgb = LOOKS[key][0]
    return tuple(c/max(rgb) for c in rgb)


def make(v):
    d = Drawing(v.ink)
    w, h = WIDTH[v.size], 64
    form = v.form
    pennant = form == "pennant"
    flag = form == "flag"
    metal = form == "engraved"
    bg = {"engraved": "cab_nickel", "wood": "cab_walnut", "pennant": "cab_felt"}.get(form, v.ground)
    rim = {"registration": "black", "lacquer": "chrome", "wood": "cab_walnut", "neon": "gloss",
           "backlit": "bezel", "pennant": "cab_honey"}.get(form, "cab_nickel")
    for s in (-1, 1):
        y = s*w*.31
        step = 74 if s == getattr(v, "step_side", 0) else 0
        d.box("ADHESIVE FOOT", "rubber", (22, 32, 3), (0, y, step+1.5))
        d.box("SPRING CLIP", "cab_nickel", (6, 12, v.rise+8-step), (-5, y, (v.rise+10+step)/2))
    z = v.rise
    if pennant:
        d.pipe("PENNANT ROD", "cab_nickel", [(0, -w/2, z+h), (0, w/2, z+h)], 3)
        path = [(-w/2,z+h), (-w/2,z+14), (0,z), (w/2,z+14), (w/2,z+h)]
        d.panel("WOVEN PENNANT", bg, path, -3, 5)
        d.pipe("BOUND HEM", rim, [(5, a, b) for a, b in path], 1.6)
        for s in (-1, 1):
            d.box("ROD POST", rim, (5, 5, h), (-5, s*w*.31, z+h/2))
    else:
        d.box("PLATE FRAME", rim, (10, w, h), (0, 0, z+h/2), 4, 3)
        if metal:
            # One enamel backing shows through every cutout. Avoid thousands of hidden
            # individual inserts on a long dotted inscription.
            d.box("NAME LETTERS", v.ink, (.3, w-9, h-9), (5.15, 0, z+h/2), .1)
            face = d.box("PLATE FACE", bg, (.7, w-7, h-7), (5.65, 0, z+h/2), .28)
        else:
            face = d.box("PLATE FACE", bg, (2, w-7, h-7), (5, 0, z+h/2), .9)
        for s in (-1, 1):
            d.pipe("DOME RIVET", "steel", [(6, s*(w/2-9), z+32), (7.5, s*(w/2-9), z+32)], 2.8, 12)
        if form == "registration":
            path = kit.rect(6-w/2, z+6, w/2-6, z+h-6, 4)
            d.pipe("ROLLED BORDER", v.ink, [(6, a, b) for a, b in path], 1, loop=True)
        if form == "wood":
            for j in range(6):
                d.pipe("GRAIN", "wood", [(6, a, z+8+j*9+np.sin(.08*a+j)) for a in np.linspace(13-w/2,w/2-13,24)], .24, 5)
        if flag:
            for s in (-1, 1):
                for i, mat in enumerate(("cab_ocean", "cab_cream", "cab_claret")):
                    d.box("FLAG STRIPE", mat, (1, 30, 13), (6.5, s*(w/2-30), z+19+13*i), 0)
        if form == "backlit":
            d.lamp("cab_plate", [face], light_colour(bg), (1, 0, 0))
    ink = letters(v.glyphs, v.style, w-(100 if flag else 32), 38 if pennant else 44, z+(37 if pennant else 32))
    if metal:
        cut = kit.prism(ink, kit.FRONT, .005, .007)
        d.parts[d.parts.index(face)] = kit.solid("ENGRAVED FACE", bg, kit.manifold(face)-cut)
        return d.model()
    front = .005 if pennant else .006
    text = kit.solid("NAME LETTERS", v.ink, kit.prism(ink, kit.FRONT, front, front+.0012))
    d.parts.append(text)
    if form == "neon":
        path = kit.rect(6-w/2, z+6, w/2-6, z+h-6, 7)
        halo = d.pipe("NEON BORDER", v.ink, [(7, a, b) for a, b in path], 1.4, loop=True)
        d.lamp("cab_neon", [text, halo], light_colour(v.ink), (1, 0, 0))
    if form in ("neon", "backlit"):
        shift = -52*getattr(v, "step_side", 0)
        d.pipe("LAMP LEAD", "black", [(-6, shift, z+8), (-9, shift, z), (-9, shift+12, 8), (-7, shift+22, 4)], 1.1)
        d.box("DASH SOCKET", "bezel", (8, 13, 6), (-6, shift+22, 3))
    return d.model()


def problem(entries):
    """Keep the text out of diagnostics, even if a damaged project is handed in."""
    if isinstance(entries, (tuple, list)):
        for e in entries:
            parsed = spec.entry(e)
            if parsed and not TEXT.takes(parsed[1].get("name")):
                return "unsupported name lettering (use Latin letters and common accents, up to 48 characters)"
    return "invalid name plate choice"
