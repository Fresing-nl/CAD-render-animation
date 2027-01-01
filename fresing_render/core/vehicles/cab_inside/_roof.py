"""A cut liner follows the roof survey. Return the cloth at the vent and
carry the map light on its own bridge across the opening.
"""
import numpy as np
from ..kit import Model, tube
from ..looks.cab_materials import Choice
from ._sewn import panel
from ._trim import surface, sheet


def lining(v, drop, *, buttons=False, audio=False):
    height = surface(v.canopy)
    a, b = v.canopy[0][0][0], v.canopy[-1][0][0]
    cx, length, width = v.vent
    lamp = v.anchor[0]
    # The dome can straddle the hatch rim. The cut includes its base.
    left = max(a, min(cx-length/2-.022 if length else lamp, lamp-.078))
    right = min(b, max(cx+length/2+.022 if length else lamp, lamp+.078))
    inner = max(.206, width/2+.028)
    half = min(.837, v.wide/2-.055)
    out = []

    # Relief for the transverse bunk suspension bar at x=.58.
    shape = drop

    def drop(x, y):
        return .016+(shape(x, y)-.016)*np.clip((abs(x-.58)-.036)/.055, 0, 1)

    def bay(x0, x1, y0, y1):
        if x1-x0 < .012:
            return
        xs = np.unique([*np.linspace(x0, x1, 21), *(x for x in (.55, .61) if x0 < x < x1)])
        ys = np.linspace(y0, y1, 25)
        h = height(xs[:, None], ys)

        def at(i, j, k):
            return xs[i], ys[j], h[i, j] - (.004 if k else drop(xs[i], ys[j]))
        out.append(sheet("LINER", v.material, (len(xs), 25, 2), at))

    bay(a, left, -inner, inner)
    bay(right, b, -inner, inner)
    for s in (-1, 1):
        bay(a, b, *sorted((s*inner, s*half)))
        for y in (s*inner, s*(half-.01)):
            out.append(tube("BOUND RETURN", "trim", [(x, y, height(x, y)-drop(x, y))
                                                     for x in np.linspace(a, b, 41)], .004, 8))
        if buttons:
            def face(u, w):
                x = a+.012+u
                y = s*(inner+half)/2 + (half-inner-.024)/2-w
                return np.stack((x, y, height(x, y)-.039), -1)
            out.extend(panel("TUFTED BOLSTER", Choice(v.material, "buttons"), (b-a-.024, half-inner-.024),
                             face, depth=.012, repeat=(.235, .21)))
        if audio:
            y = s*(inner+.087)
            x = max(a+.45, min(b-.45, lamp))
            for offset in (-.26, 0, .26):
                t = x+offset
                z = height(t, y)
                for name, radius, bottom, mat in (("DRIVER RIM", .075, .089, "black"),
                                                  ("SPEAKER MESH", .063, .095, "grey")):
                    out.append(tube(name, mat, [(t, y, z-bottom), (t, y, z-.04)], radius, 32))
                for i in range(-5, 6):
                    d = (.061**2-(i*.01)**2)**.5
                    out.append(tube("GRILLE", "black", [(t+i*.01, y+k*d, z-.095) for k in (-1, 1)], .002, 6))
    return Model(out)
