"""Blackout divider on twin tracks. Gathered and drawn are two cloth cuts
with the same number of pleats. A day cab has just the sliding sun shades.
"""
import math

import numpy as np

from ..kit import Door, Model, box_cage, part, rbox, tris, tube
from ..spec import Field, Option
from .sleeper import finish, screw, sets

POSITION = Field("folds", "Curtains", (Option("tied", "Tied back"), Option("drawn", "Drawn", 0)))


def drape(out, doors, v, trim, s, half, top, track, length):
    cloth, shell, edge, pull = finish(v, trim)
    tied = v.folds == "tied"
    n = 9
    x = track + s*.013
    width = .155 if tied else half-.006
    node = "left" if s > 0 else "right"
    travel = half-width-.025 if tied else -.008
    doors[node] = Door((x, s*half, top), "slide", (0, -s*travel, 0))

    def point(u, t):
        waist = math.exp(-((t-.42)/.14)**2) if tied else 0
        wave = math.sin(2*math.pi*n*u + .32*math.sin(5*t+7*u))
        y = half-.022-width*u*(1-.49*waist) + .008*math.sin(4*t)
        z = top-length*(1-t) + .007*(1-t)*math.cos(19*u)
        return x + (.010 if tied else .011)*wave*(1-.73*waist), s*y, z

    def fold(i, j, k):
        a, b, c = point((j if s < 0 else 8*n-j)/(8*n), k/14)
        return a + .002*(i-.5), b, c
    V, F, _ = box_cage(2, 8*n+1, 15, fold)
    out.append(part("PRIVACY CURTAIN", cloth, V, tris(F), 75, node))
    for j in range(n+1):
        a, b, c = point(j/n, 1)
        out.append(rbox("CURTAIN RUNNER", "black", (.01, .012, .025), (a, b, c+.01), .003, 1, node))
    for u in (0, 1):
        out.append(tube("CURTAIN BINDING", edge, [point(u, t) for t in np.linspace(0, 1, 15)], .003, 6, node))
    out.append(tube("BOTTOM HEM", edge, [point(u, 0) for u in np.linspace(0, 1, 8*n+1)], .002, 6, node))
    if tied:
        y = s*(half-.054)
        z = top-.58*length
        for sign in (-1, 1):
            out.append(rbox("TIE BACK", edge, (.007, .103, .041), (x+.009*sign, y, z), .003, 1, node))
        out.append(tube("CURTAIN SNAP", pull, [(x+.012, y, z), (x+.016, y, z)], .008, 10, node))


def make(v, trim):
    cloth, shell, edge, pull = finish(v, trim)
    out, doors = [], {}
    half = min(v.half-.02, v.wide/2-.022)
    if v.divider:
        # In a short sleeper the bed comes right up to the seat. Screen
        # its back window instead of hanging cloth through the lifting bed.
        if v.openings:
            points = np.array([p for _, ring in v.openings for p in ring])
            half = max(abs(points[:, 0]))+.052
            track, top = .042-v.deep, -.048
            length = min(v.high-.07, np.ptp(points[:, 1])+.055)
        else:
            track, top = -.008, -.108
            length = min(v.high-.015, v.divider-.022) + top
        out.append(rbox("DIVIDER TRACK", shell, (.052, 2*half, .018), (track, 0, top+.026), .005, 1))
        for s in (-1, 1):
            if v.openings:
                out.append(rbox("TRACK SADDLE", shell, (.032, .04, .044),
                                (track-.014, s*(half-.02), top+.026), .004, 1))
            else:
                out.append(rbox("TRACK SADDLE", shell, (.026, v.half-half, .034),
                                (track-.018, s*(v.half+half)/2, top+.026), .005, 1))
            out.append(rbox("TRACK STOP", pull, (.052, .017, .029), (track, s*(half-.0085), top+.02), .003, 1))
            out.extend(screw(track+.026, s*(half-.0085), top+.02))
            drape(out, doors, v, trim, s, half, top, track, length)
    # A pair of independently lowered rigid shades with the handles facing the driver.
    ys, xs = zip(*v.front)
    for s in (-1, 1):
        y = s*.47
        x = min(np.interp(.754, ys, xs), xs[4]-.14)-.058
        node = "shade_l" if s > 0 else "shade_r"
        out.append(rbox("SHADE CASSETTE", shell, (.035, .567, .035), (x, y, -.056), .008, 2))
        seat = float(np.interp(.67, ys, xs))
        out.append(rbox("SHADE MOUNT", "black", (seat-x, .034, .024), ((seat+x)/2, s*.67, -.055), .005, 1))
        out.append(rbox("SHADE OVERLAP", cloth, (.005, .528, .062), (x+.007, y, -.104), .002, 1))
        out.append(rbox("SUN SHADE", cloth, (.008, .528, .115), (x, y, -.129), .004, 1, node))
        out.append(rbox("SHADE HANDLE", edge, (.018, .095, .022), (x-.004, y, -.184), .005, 1, node))
        for side in (-1, 1):
            out.append(rbox("SHADE GUIDE", "black", (.012, .009, .18), (x, y+side*.267, -.16), .002, 1))
        doors[node] = Door((x, y, -.056), "slide", (0, 0, -.057))
    return Model(out, doors=doors)


MODULES = tuple(sets("in_curtains", make, ("front", "divider", "half", "openings"), (POSITION,)))
