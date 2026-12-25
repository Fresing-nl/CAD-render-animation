"""The free deck of a heavy transport ship (task 0890b): plates that have carried much, lines to lay a load by, covers of the tanks in rows, eyes to lash to."""
import numpy as np

from .. import fit as F, plain as PL, ship_kit as K, steel_house as S
from ...vehicles.kit import part
from ..model import Model
from ..ship_frame import Deck, Thing, Unit
from .deck_things import SIDE, X


E = np.array


def _line(quads):
    """Flat painted strips a hair over the deck: [(x0, x1, y0, y1)]."""
    V, T = [], []
    for x0, x1, y0, y1 in quads:
        n = len(V)
        V += [(x0, y0, .008), (x1, y0, .008), (x1, y1, .008), (x0, y1, .008)]
        T += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    return E(V, float), E(T, int)


def _laydown(v):
    l, w = v.bed / 2, v.wide / 2
    parts, many = [], []
    fr = .8
    xs = np.arange(-np.floor(l / (6 * fr)), np.floor(l / (6 * fr)) + 1) * 6 * fr
    if K.light():
        q = [(-l, l, -.08, .08)]
        return Model([part("DECK LINE", "mark", *_line(q), 20)])
    q, x = [], -l
    while x < l:                                                        # the middle line, worn away here and there
        d = 2.2 + 3.0 * S.pick(int(x * 10), 1)
        q.append((x, min(l, x + d), -.06, .06))
        x += d + (.10 if S.pick(int(x * 10), 2) < .7 else .9)
    for s in (-1, 1):
        q += [(x - .04, x + .04, s * (w - .9) - .35, s * (w - .9) + .35) for x in xs] + [(x - .03, x + .03, s * .0 - .5, s * .0 + .5) for x in (xs if s > 0 else ())]
        q += [(a, a + 3.9, s * (w - 2.05) - .05, s * (w - 2.05) + .05) for a in np.arange(-l + .5, l - 4, 4.0) if S.pick(int(a * 10), s) < .82]
    parts.append(part("DECK LINE", "mark", *_line(q), 20))
    if v.close:
        for x in (q for q in xs[::2] if abs(q) < l - .6):
            for s in (-1, 1):
                parts += F.letters(str(int(round((x + 400) / fr)) % 400), .42, lambda a, b, x=x, s=s: ((x + s * b * 1.0 + .3, s * (w - 1.5) - s * a, .0), (0, 0, 1)), name="FRAME MARK")
    rows = [y for y in np.arange(-3, 4) * 7.0 if abs(y) < w - 2.5]
    n = max(2, round(2 * l / 11))
    cx = -l + (np.arange(n) + .5) * 2 * l / n
    many += [("deck_cover", {}, [(x + 1.6, y + .9, 0, 0.0) for x in cx for y in rows]), ("lash", {}, [(x, y, 0, 0.0) for x in xs[1:-1:1] for y in (*rows, w - 1.0, -w + 1.0)])]
    many += [("deck_plug", {}, [(x - 1.2, y - .6, 0, 0.0) for x in cx for y in rows])]
    return Model(S._joined([p for p in parts if p]), many=K.gather(many))


def _stores(v):
    """What the riding crew left at the foot of the wall: their containers on frames, stacks of plate, timber for the next load, a basket."""
    parts, many = [], []
    if K.light():
        return Model([PL.slab("STORES", "white", -3.0, 3.0, -1.2, 1.2, 0, 2.6, 0)])
    for x, y, tone in ((4.8, -3.0, "white"), (4.8, -.2, "orange"), (-2.4, -3.0, "box")):
        parts += [PL.slab("SKID", "gear", x - 3.1, x + 3.1, y + g - .1, y + g + .1, 0, .22, .01) for g in (-1.0, 1.0)]
        many.append(("container", {"long": 6.06, "tone": tone}, [(x, y, .22, 0.0)]))
    for i, (x, y) in enumerate(((-2.6, .2), (4.9, 3.0), (.3, 3.0), (-4.6, 3.1))):
        if i % 2:
            for j in range(4):
                parts += [PL.slab("TIMBER", "timber", x - 1.8, x + 1.8, y - 1.0 + g * .52, y - 1.0 + g * .52 + .30, .02 + j * .31, .02 + j * .31 + .29, .01) for g in range(4) if (g + j * 3 + i) % 7]
        else:
            parts += [PL.slab("PLATES", "steel", x - 1.6 + .1 * g, x + 1.7 - .1 * (g % 2), y - .9, y + .9 - .08 * g, .15 + .07 * g, .19 + .07 * g, 0) for g in range(6)] + [PL.slab("PLATES", "timber", x + a, x + a + .15, y - .9, y + .9, 0, .15, 0) for a in (-1.1, 0, 1.1)]
    parts += [PL.slab("BASKET", "yellow", -7.4, -6.0, -3.6, -1.6, 0, .12, .01)] + [PL.tube("BASKET", "yellow", [(-7.4, -3.6, z), (-6.0, -3.6, z), (-6.0, -1.6, z), (-7.4, -1.6, z)], .035, 6, closed=True) for z in (.4, .7, 1.0)] + [PL.tube("BASKET", "yellow", [(x, y, .1), (x, y, 1.0)], .035, 6) for x in (-7.4, -6.7, -6.0) for y in (-3.6, -1.6)]
    parts += [PL.tube("HOSE", "rubber", [(-6.6 + .8 * np.cos(a) + .02 * a, 1.2 + .8 * np.sin(a), .06 + .012 * a) for a in np.linspace(0, 18, 60)], .05, 5)]
    return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))


def _cover(_v):
    """A manhole: a ring, its lid with bolts round it."""
    if K.light():
        return Model([PL.cyl("MANHOLE", "gear", (0, 0, 0), (0, 0, .03), .36, 8)])
    return Model([PL.cyl("MANHOLE", "steel", (0, 0, -.005), (0, 0, .022), .42, 24), PL.cyl("MANHOLE LID", "laydeck", (0, 0, .02), (0, 0, .045), .34, 24), *[PL.cyl("MANHOLE BOLT", "steel", (.37 * np.cos(a), .37 * np.sin(a), .02), (.37 * np.cos(a), .37 * np.sin(a), .055), .022, 6) for a in np.arange(12) * np.pi / 6]])


def _plug(_v):
    """A sounding pipe's plug and an air pipe's flush lid."""
    return Model([PL.cyl("DECK PLUG", "bronze", (0, 0, -.005), (0, 0, .02), .09, 14), PL.cyl("DECK PLUG", "steel", (.5, .1, -.005), (.5, .1, .018), .17, 18)])


MODULES = (Deck("laydown", "Free deck to carry on", _laydown, asks=("bed", "wide"), weight=0, least=6, centred=False, size=lambda v: (v.bed, v.wide, .06), rooms=lambda v: ((-v.bed / 2, v.bed / 2, -v.wide / 2, v.wide / 2, 0, .06),), floor=lambda v: (-v.bed / 2, v.bed / 2, v.wide / 2, .06),
                mass=lambda v: .02 * v.bed * v.wide, posts=lambda v: ()),
           Thing("heavy_stores", "Containers and timber of the crew", _stores, where="edge", likes=.96, most=2, ships=(130, 320), weight=0, size=lambda v: (15.6, 8.6, 2.9), mass=lambda v: 25.0, far="white", fields=(SIDE, X)),
           Unit("deck_cover", "Manhole", _cover, size=lambda v: (.9, .9, .1)), Unit("deck_plug", "Deck plugs", _plug, size=lambda v: (.8, .5, .1)))

