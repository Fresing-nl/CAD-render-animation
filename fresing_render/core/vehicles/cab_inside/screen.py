"""The centre console swivels towards the driver. Map and signs are our own."""
import math

import numpy as np

from ..kit import Door, Model
from .driver_controls import backlight, box, families, knob, legend, mm, rod


def display(style):
    lit, marks = [], []
    if style == "work":
        lit += [legend("RADIO", (-1, 0, 25), "ROAD FM", 18), legend("FREQUENCY", (-1, 0, -1), "98.6 MHz", 12)]
        for i in range(-10, 11):
            marks.append(box("TUNING SCALE", "grey", (-1, i*8, -29), (1, 1, 14 if i%5 == 0 else 6)))
        marks.append(box("TUNER", "lens_red", (-2, 16, -26), (2, 3, 22)))
    elif style == "comfort":
        # A map on the left, next turn and distance on the right.
        for k in range(-2, 3):
            marks.append(rod("SIDE ROAD", "grey", [(-1, 4, 15*k-11), (-1, 97, 15*k+9)], 1.1, 6))
        for y in (16, 45, 73):
            marks.append(rod("CROSS STREET", "grey", [(-1, y+18, -48), (-1, y, 49)], 1.4, 6))
        lit.append(rod("ROUTE", "plate_white", [(-2, 62, -43), (-2, 54, -8), (-2, 23, -1), (-2, 14, 44)], 2, 8))
        marks.append(rod("POSITION", "yellow_hose", [(-4, 65, -32), (-4, 58, -20), (-4, 54, -35)], 2, 6))
        lit += [legend("NEXT TURN", (-1, -50, 13), "A 17", 14), legend("DISTANCE", (-1, -50, -12), "2.4 km", 12),
                legend("ARRIVAL", (-1, -50, -38), "ETA 15:20", 9)]
        lit.append(rod("TURN ARROW", "plate_white", [(-2, -30, 29), (-2, -30, 40), (-2, -64, 40)], 2))
        lit.append(rod("ARROW HEAD", "plate_white", [(-2, -57, 47), (-2, -65, 40), (-2, -57, 33)], 2))
    else:
        lit += [legend("TRIP", (-1, 0, 39), "TRIP  284 km", 12), legend("CONSUMPTION", (-1, 0, -37), "24.8 L/100 km", 10)]
        for i, h in enumerate((16, 21, 30, 27, 17, 14, 26, 32, 28, 19, 25, 30, 27, 21, 22)):
            lit.append(box("TRIP HISTORY", "plate_white", (-1, 84-i*12, h/2-18), (1, 7, h)))
    return lit, marks


def make(v, style):
    # Positive y is left. Turn the face, never reflect its lettering.
    a = -.135*v.hand
    R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    at = mm((-46, 0, 12))
    ps = [box("MEDIA CASE", "black", (8, 0, 0), (12, 303, 133), 5, 2),
          box("MEDIA TRIM", v.finish, (3, 0, 0), (8, 294, 127), 3),
          box("MEDIA GLASS", "gloss", (0, 0, 0), (3, 212, 114), .9)]
    doors = {}
    for s in (-1, 1):
        knob(ps, "VOLUME" if s > 0 else "SELECT", -2, s*127, -34, 13, "rim", doors)
        for k, label in enumerate(("1", "2", "3") if s > 0 else ("+", "-", "M")):
            z = 44-23*k
            node = f"key_{'left' if s > 0 else 'right'}_{k}"
            doors[node] = Door((0, s*.127, z*.001), "slide", (.002, 0, 0))
            ps.append(box("MEDIA KEY "+label, "black", (-3, s*127, z), (7, 27, 20), 3, node=node))
            ps.append(legend("MEDIA KEY MARK", (-6.5, s*127, z), label, 8, node=node))
    lit, marks = display(style) if v.power == "on" else ([], [])
    lamps = [backlight(lit, "media", (-46, 0, 12), 208, 112)] if lit else []
    for d in doors.values():
        d.pivot = tuple(at+R@d.pivot)
        if d.how == "slide":
            d.far = tuple(R@d.far)
    parts = [p.moved(R, at) for p in ps+[q.moved(t=(-.00065, 0, 0)) for q in lit+marks]]
    parts.append(box("MEDIA BRACKET", "chassis", (-20, 0, 12), (34, 106, 82), 4))
    return Model(parts, doors=doors, lamps=lamps)


MODULES = tuple(families("screen", make, ("hand",), display=True))
