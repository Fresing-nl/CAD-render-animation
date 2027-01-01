"""Private names. The mesh gets outline indices, never a person's name."""
import numpy as np

from .. import kit, spec
from ..bus_letters import FONT
from ..looks.cab_things import LOOKS
from ._draw import Drawing, finish
from ._type import embroidery, letters, neon

FORMS = ("registration", "engraved", "wood", "lacquer", "backlit", "neon", "flag", "pennant")
STYLES = ("block", "heavy", "slanted", "narrow", "round", "dotted")
COLOURS = ("cab_cream", "cab_ink", "cab_honey", "cab_claret", "cab_ocean", "cab_sky")
NAMES = ("Riva", "Loek", "Miko", "Pim", "Sanne", "Elin", "Otis", "Mara", "Timo", "Nova", "Milo", "Yara")
WIDTH = {"medium": 292, "small": 232, "large": 352}
ACCENTS = "áéíóúýàèìòùäëïöüÿâêîôûãẽĩõũñåůčšžřěňçø"
PERSON = ("driver", "passenger", "second", "third")


def pick(i, label, options):
    return spec.Field(i, label, tuple(spec.Option(k, k.replace("cab_", "").title()) for k in options))


TEXT = spec.Text("name", "Name", most=48, letters="".join(FONT) + " " + ACCENTS + ACCENTS.upper(), shape=True)
STYLE_NAMES = ("Number plate", "Serif", "Script", "Narrow", "Round sans", "Stencil")
LETTERING = spec.Field("style", "Lettering", tuple(spec.Option(k, label) for k, label in zip(STYLES, STYLE_NAMES)))
FIELDS = (TEXT, pick("form", "Plate", FORMS), LETTERING,
          pick("size", "Size", WIDTH), pick("ink", "Letters", COLOURS),
          pick("ground", "Background", COLOURS[1:] + COLOURS[:1]))
OPTIONS = tuple(spec.Option(i, label, fields=FIELDS) for i, label in zip(
    PERSON, ("Driver", "Passenger", "Second passenger", "Third passenger")))


def rows(c):
    """The saved alphabet keeps its order. Only numeric slots enter the drawing."""
    return (TEXT.letters.index(c),)


def values(who, own, seed):
    data = {f.id: own.get(f.id, f.options[0].id) for f in FIELDS[1:]}
    name = TEXT.tidy(own.get("name")) or NAMES[(int(seed) + PERSON.index(who)) % len(NAMES)]
    return dict(data, glyphs=tuple(rows(c) for c in name))


def light_colour(key):
    rgb = LOOKS[key][0]
    return tuple(c/max(rgb) for c in rgb)


def make(v):
    d = Drawing(v.ink, getattr(v, "crowded", False))
    w, h = WIDTH[v.size], 64
    form = v.form
    pennant = form == "pennant"
    flag = form == "flag"
    metal = form == "engraved"
    bg = {"engraved": "cab_nickel", "wood": "cab_plate_walnut", "pennant": finish("cab_twill", "cab_plate_felt")}.get(form, v.ground)
    rim = {"registration": "black", "lacquer": "chrome", "wood": "cab_plate_walnut", "neon": "gloss",
           "backlit": "bezel", "pennant": "cab_honey"}.get(form, "cab_nickel")
    for s in (-1, 1):
        y = s*w*.31
        step = 74 if s == getattr(v, "step_side", 0) else 0
        d.box("ADHESIVE FOOT", "rubber", (22, 32, 3), (0, y, step+1.5))
        d.box("SPRING CLIP", "cab_nickel", (6, 12, v.rise+8-step), (-5, y, (v.rise+10+step)/2))
    z = v.rise
    if pennant:
        d.pipe("PENNANT ROD", "cab_nickel", [(0, -w/2, z+h), (0, w/2, z+h)], 3)
        edge = w/2-1.6
        path = [(-edge,z+h), (-edge,z+14), (0,z+1.6), (edge,z+14), (edge,z+h)]
        d.panel("WOVEN PENNANT", bg, path, 3.4, 5)
        d.pipe("BOUND HEM", rim, [(5, a, b) for a, b in path], 1.6)
        for s in (-1, 1):
            y = s*w*.31
            d.box("ROD POST", rim, (5, 5, h), (-5, y, z+h/2))
            d.pipe("CLOTH LOOP", rim, [(4, y, z+h-5), (4, y, z+h), (0, y, z+h+3),
                   (-4, y, z+h), (-4, y, z+h-4)], .95)
    else:
        d.box("PLATE FRAME", rim, (10, w, h), (0, 0, z+h/2), 4, 3)
        if metal or form == "wood":
            # One enamel backing shows through every cutout. Avoid thousands of hidden
            # individual inserts on a long inscription.
            d.box("NAME LETTERS", v.ink, (.3, w-9, h-9), (5.15, 0, z+h/2), .1)

        else:
            face = d.box("PLATE FACE", bg, (2, w-7, h-7), (5, 0, z+h/2), .9)
        for s in (-1, 1):
            d.pipe("DOME RIVET", "steel", [(6, s*(w/2-9), z+32), (7.5, s*(w/2-9), z+32)], 2.8, 12)
        if form == "registration":
            path = kit.rect(6-w/2, z+6, w/2-6, z+h-6, 4)
            d.pipe("ROLLED BORDER", v.ink, [(6, a, b) for a, b in path], 1, loop=True)
        if form == "wood":
            for j in (0, 5):
                d.pipe("GRAIN", "wood", [(6.8, a, z+7+j*10+np.sin(.08*a+j)) for a in np.linspace(13-w/2,w/2-13,24)], .24, 5)
        if flag:
            for s in (-1, 1):
                for i, mat in enumerate(("cab_ocean", "cab_cream", "cab_claret")):
                    d.box("FLAG STRIPE", mat, (1, 30, 13), (6.5, s*(w/2-30), z+19+13*i), 0)
        if form == "backlit":
            d.lamp("cab_plate", [face], light_colour(bg), (1, 0, 0))
    ink = letters(v.glyphs, v.style, w-(100 if flag else 32), 38 if pennant else 44, z+(37 if pennant else 32))
    if metal or form == "wood":
        # Cut through the thin facing to the contrasting bottom of the recess.
        edge = kit.cross(np.array(kit.rect(3.5-w/2, z+3.5, w/2-3.5, z+h-3.5, 3))*.001)
        cut = kit.prism(edge-ink, kit.FRONT, .0053, .006 if metal else .0069)
        title = "ENGRAVED FACE" if metal else "ROUTED FACE"
        d.parts.append(kit.solid(title, bg, cut))
        return d.model()
    if form == "neon":
        if d.crowded:
            # At this size the glow reads as a single raised luminous face.
            text = kit.solid("NAME LETTERS", v.ink, kit.prism(ink, kit.FRONT, .006, .0067))
            d.parts.append(text)
        else:
            text = neon(d, ink)
        d.lamp("cab_neon", [text], light_colour(v.ink), (1, 0, 0))
    else:
        front = .005 if pennant else .006
        relief = .00055 if pennant else .002 if form in ("registration", "lacquer") else .00055
        d.parts.append(kit.solid("NAME LETTERS", v.ink, kit.prism(ink, kit.FRONT, front, front+relief)))
        if pennant:
            embroidery(d, ink)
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
