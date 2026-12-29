"""What the ends of both old buses share (task 0888d): panes in rubber, square lamps, a bumper that is a bar of its own, lamps in a row at the rear."""
from __future__ import annotations

import numpy as np

from ..bus_kit import dress, lamp_over, resample, revolve, tagged
from . import city_ends
from .city_ends import lying, skirt_mat

RUBBER = [(-.014, -.022), (.006, -.022), (.013, -.014), (.014, .004), (.008, .018), (-.014, .018)]        # (out, across): the rubber round a pane


def form(*a, **kw):
    """The ends' form; its room reaches further back, for a front that goes back far at its corners."""
    f = city_ends.form(*a, **kw)
    f.rear -= .18
    return f


def ring(e, s, outline, look="front", name="SCREEN RUBBER", mat="black", section=RUBBER, n=150):
    """Rubber (or a bright strip) all along an outline."""
    q = resample(np.pad(np.asarray(outline, float), ((0, 0), (0, 1))), n if e.close else n * 3 // 5 if e.near else 12, True)[:, :2]
    if e.near:
        s.strip(name, mat, q, section, look, closed=True)


def square(e, s, L, lamps, nm, kind, y, z, wide, high, mat="lens_glass", rim="chrome", fn="", out=.006, name="HEAD LAMP"):
    """A square lamp in a rim (the left one)."""
    P, N = s.line([(y, z)], "front")
    if rim and e.near:
        L.append(dress(s.S, name + " RIM", rim, P[0] + N[0] * (out - .004), N[0], (wide + .022, high + .022, .020), .008))
    q = tagged(dress(s.S, name, mat, P[0] + N[0] * (out + .004), N[0], (wide, high, .020), .006), nm, "face")
    L.append(q), lamps.append(lamp_over(nm, kind, [q], (1, 0, 0), function=fn))


def round_one(e, s, L, lamps, nm, kind, y, z, r, mat, fn="", name="REAR LAMP"):
    P, N = s.line([(y, z)], "front")
    q = tagged(revolve(name, mat, [(0, .012), (.6 * r, .011), (.92 * r, .006), (r, 0)], 28 if e.close else 14, "x").moved(lying(N[0]), P[0] + N[0] * .002), nm, "face")
    L.append(q), lamps.append(lamp_over(nm, kind, [q], (1, 0, 0), function=fn))


def bumper(e, s, v, z, high, out=.075, half=39.0, c=(-1.15, 0.0), dark="black"):
    """A bar of steel round the end, a rubber strip along it when the bus has strips."""
    h, r = high / 2, .022
    m = skirt_mat(v, dark)
    s.girdle("BUMPER", m, z, c, half, [(-.030, -h), (out - r, -h), (out, -h + r), (out, h - r), (out - r, h), (-.030, h)] if e.near else [(-.02, -h), (out, -h), (out, h), (-.02, h)])
    if v.bumper == "strips" and e.near:
        s.girdle("BUMPER STRIP", "black", z, c, half - .5, [(out - .004, -.026), (out + .012, -.022), (out + .014, 0), (out + .012, .022), (out - .004, .026)])


def slats(e, s, name, mat, y0, y1, zs, section=((-.004, -.011), (.010, -.009), (.013, 0), (.010, .009), (-.004, .011))):
    """Thin bars across the face."""
    for z in zs if e.near else list(zs)[::3]:
        s.strip(name, mat, [(y, z) for y in np.linspace(y0, y1, 13)], list(section), "front")
