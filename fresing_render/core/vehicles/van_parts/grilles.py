"""Upper grilles of the large van (task 0903c): plain, two bright bars, chrome round the edge, closed for a battery. Our own badge stands on each; the pattern is ours."""
from __future__ import annotations

import numpy as np

from ..kit import bar, revolve
from ..parts import fr_badge
from ..slots import Part
from ..van_kit import grown, sym
from ._large import FITS, LV, front

G = LV.GRILLE


def badge(d, h=.132, foot="black"):
    P, _N = d.at(0, .908)
    n = np.array([1.0, 0, .10]) / np.hypot(1, .10)
    d.out.extend(fr_badge(P + [.006, 0, 0], n, h, d.close))
    if d.near:
        d.out.append(revolve("BADGE FOOT", foot, [(0, .052), (.050, .052), (.050, 0)], 20, "x").moved([[-1, 0, 0], [0, 1, 0], [0, 0, -1]], P + [.004, 0, 0]))


def frame(d, mat, wide=.016, out=.007):
    P, N = d.s.ring(G, "front", 120 if d.close else 40)
    d.out.append(bar("GRILLE FRAME", mat, P, [(-.055, -.002), (.004, -.002), (out, .003), (out - .001, wide - .004), (-.003, wide), (-.055, .010)], N, closed=True))


def hole(d):
    d.s.sunk("GRILLE", d.s.by("front", G), .115, "black", "dark", gap=.004, r=.004)


def plain(v):
    """Lying slats of grey plastic, nothing bright."""
    d = front(v, "grille")
    hole(d)
    zs = np.arange(.802, 1.020, .036)
    d.s.across("GRILLE SLAT", "bumper_black", G, zs, [(-.040, -.004), (-.004, -.010), (.004, -.007), (.004, .004), (-.004, .008), (-.040, .004)], .014)
    d.s.upright("GRILLE FIN", "black", grown(G, -.010), [-.42, -.21, .21, .42], [(-.03, -.004), (.0, -.004), (.0, .004), (-.03, .004)], .030)
    if d.near:
        frame(d, "bumper_black")
    badge(d)
    return d.done()


def bars(v):
    """Two broad bars of satin metal, a fine mesh of diamonds behind them."""
    d = front(v, "grille")
    hole(d)
    s = d.s
    mesh(d, .050 if d.close else .075)
    s.across("GRILLE BLADE", "alu_paint", G, (.858, .957), [(-.030, -.016), (-.004, -.021), (.006, -.014), (.009, 0), (.006, .014), (-.004, .021), (-.030, .016)], .010)
    if d.near:
        frame(d, "gloss")
    badge(d)
    return d.done()


def mesh(d, step):
    """Thin rods both ways, slanting: diamonds."""
    if not d.near:
        return
    from ..van_kit import cross as area, m3
    room = area(grown(G, -.006))
    for turn in (1, -1):
        L = []
        for k in np.arange(-1.1, 1.1, step * 1.55):
            line = np.array([(k - turn * .35, .74), (k - turn * .35 + .006, .74), (k + turn * .35 + .006, 1.06), (k + turn * .35, 1.06)])
            if turn < 0:
                line = line[::-1]
            for o in (m3.CrossSection([line], m3.FillRule.NonZero) ^ room).to_polygons():
                o = np.asarray(o)
                a, b = o[np.argmin(o[:, 1])], o[np.argmax(o[:, 1])]
                if b[1] - a[1] < .02:
                    continue
                t = np.linspace(0, 1, 5 if d.close else 3)[:, None]
                Q = a + (b - a) * t
                x = d.s.front_x(Q[:, 0], Q[:, 1]) - .036
                L.append(bar("GRILLE FIN", "black", np.column_stack([x, Q]), [(-.010, -.0028), (0, -.0028), (0, .0028), (-.010, .0028)], np.array([1.0, 0, 0])))
        d.out += L


def chrome(v):
    """A bright edge all round, bright lines on the two blades."""
    d = front(v, "grille")
    hole(d)
    s = d.s
    blade = [(-.034, -.012), (-.006, -.020), (.004, -.012), (.006, .004), (-.002, .017), (-.034, .012)]
    s.upright("GRILLE FIN", "black", grown(G, -.010), [k * .046 for k in range(-13, 14)], [(-.022, -.0035), (.0, -.002), (.0, .002), (-.022, .0035)], .046)
    s.across("GRILLE FIN", "black", G, (.817, .907, .995), [(-.016, -.004), (0, -.003), (0, .003), (-.016, .004)], .050)
    s.across("GRILLE BLADE", "gloss", G, (.862, .952), blade, .012)
    s.across("GRILLE LINE", "chrome", G, (.858, .948), [(-.004, -.006), (.003, -.006), (.0045, 0), (.003, .006), (-.004, .006)], .004, short=.012)
    frame(d, "chrome", .020, .009)
    badge(d, foot="gloss")
    return d.done()


def closed(v):
    """No air is needed up here: a shut panel in the van's colour, a dark field with a line of our green round the badge."""
    d = front(v, "grille")
    s = d.s
    field = sym([(0, .846), (.470, .850), (.520, .905), (.470, .965), (0, .968)])
    s.cut("GRILLE FIELD", s.by("front", field), "gloss", gap=.002, r=.002, depth=.014, lift=-.003)
    s.cut("GRILLE PANEL", s.by("front", G), "body", gap=.005, r=.004, depth=.024, lift=.002)
    for z in (.857, .957):
        s.across("GRILLE LINE", "mark_green" if z < .9 else "gloss", grown(field, -.010), (z,), [(-.006, -.0025), (.002, -.0025), (.002, .0025), (-.006, .0025)], .0)
    badge(d, foot="gloss")
    return d.done()


KIT = dict(slot="grille", fits=FITS)
MODULES = (
    Part("grille_plain", "Plain", plain, **KIT, weight=8),
    Part("grille_bars", "Two bars", bars, **KIT, weight=3),
    Part("grille_chrome", "Chrome edges", chrome, **KIT, weight=4),
    Part("grille_closed", "Closed, for a battery van", closed, **KIT, weight=1),
)
