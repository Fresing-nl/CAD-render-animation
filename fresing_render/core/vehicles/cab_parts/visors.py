"""Sun visors (task 0903b): a blade over the windscreen, held by feet on the roof's edge – slim, deep, tinted, or with round extra lamps under it."""
from __future__ import annotations

import numpy as np

from ..parts import round_lamp
from ..slots import Part
from ._draw import Draw, blocks, bowl, colours, loft, rbox, sheet, smoothstep, studs, tube

ASKS = ("outline", "bow", "lean")


def blade(d, name, mat, line, thick=.012, end=.55, short=.0, node="body"):
    """The visor: a line (out, up) swept across; towards the ends it comes back and gets lower."""
    n = d.v.pick(31, 17, 7)
    ys = np.linspace(d.a0 + short, d.a1 - short, n)
    m = max(4, int(len(line) * d.v.pick(1, .7, .4)))
    L = np.asarray(line, float)
    s = np.linspace(0, 1, len(L))
    L = np.stack([np.interp(np.linspace(0, 1, m), s, L[:, k]) for k in (0, 1)], 1)
    rows = []
    for y in ys:
        k = 1 - (1 - end) * smoothstep((abs(y) / d.a1 - .72) / .28)
        q = L.copy()
        q[:, 0] = L[0, 0] + (L[:, 0] - L[0, 0]) * k
        q = sheet(q, thick)
        rows.append(np.stack([q[:, 0], np.full(len(q), y), q[:, 1]], 1))
    d.put(loft(name, mat, rows, angle=35))


def feet(d, places, out=.05, b=.06):
    points = [(k*a, b) for a in places for k in (1, -1)]
    d.put(blocks("SUN VISOR FOOT", "black", points, (out+.03, .030, .050), out/2-.012, .006, 1))
    if d.v.close:
        d.put(blocks("VISOR GASKET", "rubber", points, (.012, .091, .061), 0, .003, 1),
              blocks("VISOR FLANGE", "steel", points, (.006, .084, .055), .008, .002, 1))
        d.put([p.moved(t=(.011, 0, 0)) for p in studs("VISOR SCREW", "steel",
               [(y+dy, z) for y, z in points for dy in (-.03, .03)], .007, .005)])


def flat(v):
    """A slim blade that stands out over the screen and drops a little."""
    d = Draw(v)
    blade(d, "SUN VISOR", v.colour, [(.030, .105), (.080, .102), (.135, .085), (.185, .050), (.210, .010)], .012)
    if v.colour != "smoke":
        blade(d, "SUN VISOR EDGE", "gloss" if v.colour != "gloss" else "chrome", [(.207, .014), (.215, -.004), (.216, -.012)], .008)
    feet(d, (.30 * d.wide, .10 * d.wide), .06, .085)
    return d.done()


def deep(v):
    """A deep visor, down over the upper edge of the glass, with a fold along it."""
    d = Draw(v)
    blade(d, "SUN VISOR", v.colour, [(.030, .150), (.090, .146), (.165, .120), (.205, .075), (.205, .066), (.222, .058), (.238, -.010), (.240, -.066)], .014, .50)
    blade(d, "SUN VISOR EDGE", "black", [(.237, -.062), (.240, -.076), (.238, -.083)], .010, .50)
    feet(d, (.32 * d.wide, .12 * d.wide), .08, .125)
    return d.done()


def tinted(v):
    """A clear visor of dark plastic held by slim clamps: light still comes through."""
    d = Draw(v)
    blade(d, "SUN VISOR", "smoke", [(.050, .130), (.105, .112), (.150, .072), (.178, .015), (.186, -.050)], .007, .55, .02)
    d.put(blocks("SUN VISOR FOOT", "black", [(k * a * d.wide, .116) for a in (.06, .22, .38) for k in (1, -1)], (.115, .024, .020), .045, .005, 1))
    if v.near:
        d.put(blocks("SUN VISOR FOOT CAP", "chrome", [(k * a * d.wide, .126) for a in (.06, .22, .38) for k in (1, -1)], (.022, .022, .014), .088, .005, 1))
    return d.done()


def lamps(v):
    """A painted visor with four round extra headlamps let into it and a small position lamp at either end."""
    d = Draw(v)
    blade(d, "SUN VISOR", v.colour, [(.020, .160), (.100, .158), (.175, .140), (.205, .112), (.205, -.020), (.196, -.045)], .016, .45)
    r = .058
    for i, a in enumerate((.115, .275)):
        for k, side in ((1, "L"), (-1, "R")):
            c = d.at(k * a * d.wide, .045, .214)
            nm = f"visor_{i + 1}.{side}"
            d.parts += bowl("SUN VISOR LAMP", nm, c, r, .045, 1, False)
            d.lamps.append(round_lamp(nm, "main", c, r))
            if v.near:
                from ._draw import circle, cross, soft
                d.free([p.moved(t=c) for p in soft("SUN VISOR LAMP RIM", "chrome", cross(circle(0, 0, r + .010, 32)) - cross(circle(0, 0, r + .001, 32)), .008, .03, .004)])
    for k, side in ((1, "L"), (-1, "R")):
        a, nm = k * .39 * d.wide, f"visor_end.{side}"
        g = d.put(rbox("SUN VISOR END LAMP", "white_lamp", (.012, .090, .018), (.186, a, .045), .004, 1))
        d.glow(nm, "outline_front", g)
    feet(d, (.33 * d.wide, .02 * d.wide), .08, .135)
    if v.close:
        for k in (-1, 1):
            a = k*.33*d.wide
            d.put(tube("VISOR LOOM", "rubber", [(-.02, a, .115), (.10, a, .115),
                                                (.13, a, .061), (.16, a, .047),
                                                (.16, k*.115*d.wide, .047)], .005, 7))
    return d.done()


VISOR = dict(version=2, slot="visor", asks=ASKS, fits=("truck", "now"), wide=(1.8, 2.5), high=(.18, .4))
MODULES = (
    Part("visor_flat", "Flat", flat, **VISOR, weight=2, fields=(colours("body", "black", "gloss", "smoke"),)),
    Part("visor_deep", "Deep", deep, **VISOR, weight=1.5, fields=(colours("body", "black", "gloss"),)),
    Part("visor_tinted", "Tinted", tinted, **VISOR, weight=2),
    Part("visor_lamps", "With extra lamps", lamps, **VISOR, weight=1, fields=(colours("body", "black", "chrome"),)),
)
