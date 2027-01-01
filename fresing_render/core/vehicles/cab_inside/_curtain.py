"""Gathered cloth, fitted blinds and bound pelmets."""
import numpy as np
from ..kit import Model, rbox, tube
from ._trim import sheet


def pleats(v, x, run, drop, *, side=False):
    out = []
    half = min(v.half-.056, 1.042)
    for s in (-1, 1):
        y = s*half
        def at(i, j, k):
            u, w = j/72, k/12
            bow = np.exp(-((w-.43)/.16)**2)
            a = .002*i+.011*np.cos(16*np.pi*u+.42*w)*(1-.68*bow)
            b = (u-.5)*run*(1-.38*bow)
            z = -.047-drop*(1-w)+.004*np.cos(12*u)*(1-w)
            return (x+b, y-a, z) if side else (x+a, y-s*run/2+b, z)
        out.append(sheet("GATHERED CLOTH", v.material, (2, 73, 13), at))
        for j in range(0, 73, 9):
            a, b, _ = at(0, j, 12)
            out.append(rbox("GLIDER", "black", (.014, .014, .027), (a, b, -.039), .003, 1))
        out.append(rbox("TIE BAND", "cab_smooth", (.66*run, .036, .038) if side else (.036, .66*run, .038),
                        (x, y if side else y-s*run/2, -.047-.57*drop), .009, 2))
    return out


def pelmet(v, fringe):
    ys, xs = zip(*v.front)

    def edge(y):
        return np.interp(y, ys, xs)-.147-.30*max(0., abs(y)-.78)

    def length(y):
        return .125+.035*np.cos(8*np.pi*y/1.025) if fringe else .10

    def fold(i, j, k):
        y = 2.05*(j/192-.5)
        return edge(y)+.007*i, y, -.006-length(y)*(1-k/4)
    out = [sheet("PELMET", v.material, (2, 193, 5), fold)]
    for k in (0, 4):
        out.append(tube("BRAID", "cab_herringbone", [fold(0, j, k) for j in range(193)], .004, 7))
    if fringe:
        for j in range(193):
            x, y, z = fold(0, j, 0)
            out.append(tube("FRINGE", "cab_herringbone", [(x, y, z), (x-.004, y, z-.045)], [.002, .004], 5))
    return Model(out)
