"""Rim in the YZ plane. Only the shaft and shroud stay on the cab."""
from functools import partial
import math
import numpy as np

from .. import kit
from . import _column_boot, _column_lift, _column_tube
from ._front import finish, fitting, menu
from .driver_controls import box, disc, mm, rod, tilt

COLUMNS = {"tube": _column_tube, "boot": _column_boot, "lift": _column_lift}


def wheel(key, title, diameter, grip, angles, **features):
    fields = (menu("column", "Column", ("tube", "Exposed tube"), ("boot", "Square boot"),
                   ("lift", "Telescoping shroud")),
              finish("leather rubber wood", "grip", label="Rim"),
              finish("plastic metal", "brushed", "spokes", "Spokes"),
              finish("skin plastic metal", "sprayed", "housing", "Column finish"))
    draw = partial(make, diameter=diameter, grip=grip, angles=angles, **features)
    return fitting("wheel", key, title, draw, fields, ("lean", "dash", "floor"))


def make(v, diameter, grip, angles, dish=0, flat=False, slotted=False, wings=False, pad=False):
    R = tilt(v.lean)
    radius = (diameter-grip)/2
    a = np.arange(120)*math.tau/120
    z = radius*np.sin(a)
    if flat:
        z = np.maximum(z, 35-radius)
    def ring(x, scale):
        return np.stack((a*0+x, radius*scale*np.cos(a), scale*z), axis=-1)
    ps = [rod("STEERING RIM", v.material, ring(-dish, 1), grip/2, 20, closed=True),
          disc("STEERING BOSS", "black", (14, 0, 0), 45, 42, n=40),
          disc("HORN BEZEL", v.spokes, (-7, 0, 0), 46, 9, n=40)]
    if grip > 26:
        ps.append(rod("RIM WELT", "dark", ring(-dish-6, 1-(grip/2-1)/radius), 1.6, 8, closed=True))
    doors = {"wheel_horn": kit.Door(tuple(R @ mm((-15, 0, 0))), "slide", tuple(.002*R[:, 0]), "steer")}
    if pad or wings:
        ps.append(kit.rbox("HORN PAD", "black", mm((44, 210 if pad else 160, 155 if pad else 124)),
                           mm((-26, 0, -8)), .021, 5, "wheel_horn",
                           taper=lambda p: p*np.column_stack((np.ones(len(p)), .91+2.7*p[:, 2], np.ones(len(p))))))
        for z in (-22, -18):
            ps.append(rod("HORN GROOVE", "grey", [(-48, -54, z+4), (-48, 0, z), (-48, 54, z+4)], 1.1, 8, "wheel_horn"))
        ps.append(disc("HORN MEDALLION", "bezel", (-48, 0, 12), 21, 3, "wheel_horn", 40))
        for z in (8, 14):
            ps.append(rod("HORN MARK", v.spokes, [(-50, -14, z+5), (-50, 0, z), (-50, 14, z+5)], 1.2, 8, "wheel_horn"))
    else:
        ps.append(disc("HORN BUTTON", "black", (-18, 0, 0), 42, 16, "wheel_horn", 40))
        for r in (35, 27):
            ps.append(disc("HORN RING", v.spokes if r == 35 else "black", (-28 if r == 27 else -26, 0, 0), r, 2, "wheel_horn", 40))
    for i, angle in enumerate(angles):
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        M = np.array(((1, 0, 0), (0, c, -s), (0, s, c)))
        # A real through slot with radiused ends. The angle of the dish is independent of the grip.
        if slotted:
            outline = kit.rect(.029, -.023, .216, .023, .012)
            hole = kit.rect(.074, -.009, .180, .009, .009)
            plate = kit.plate("SLOTTED SPOKE", v.spokes, outline, np.roll(np.eye(3), 1, axis=0),
                              -.005, .005, .001, holes=(hole,))
            ps.append(plate.moved(M))
            for y in (58, 193):
                ps.append(disc("SPOKE RIVET", "steel", (-5, y, 0), 5, 3, n=12).moved(M))
        else:
            width = 32 if pad or wings else 18
            end_r = radius-35 if flat and angle == 270 else radius
            path = [(0, 34, 0), (-.18*dish, 78, 0), (-dish, end_r-1, 0)]
            ps.append(rod("WHEEL SPOKE", v.spokes, path, [width, width*.83, grip*.42], 16).moved(M))
            ps.append(rod("SPOKE INLAY", "black", [(-width, 35, 0), (-.18*dish-width*.83, 78, 0),
                                                    (-dish-grip*.42, end_r-9, 0)], 2, 8).moved(M))
        if wings and i < 2:
            y = c*122
            ps.append(box("BUTTON WING", v.material, (-26, y, 0), (23, 75, 55), 9, 3))
            for k in (-1, 0, 1):
                at = (-40, y+k*21, 0)
                node = f"thumb_{i}_{k+1}"
                doors[node] = kit.Door(tuple(R @ mm(at)), "slide", tuple(.002*R[:, 0]), "steer")
                ps.append(box("WING KEY", "bezel", at, (8, 18, 36), 3, 2, node))
                ps.append(box("KEY INDEX", "plate_white", (-44, at[1], 6), (1, 9, 2), node=node))
    ps = [p.moved(R, node="steer" if p.node == "body" else p.node) for p in ps]
    gap, top, _ = np.array(v.dash)*1000
    start = R[:, 0]*94
    end = np.array([gap+12, 0, top-(177 if top > 0 else 154)])
    if v.column == "lift":
        end[2] -= 40
    ps.extend([disc("STEERING SHAFT", "steel", (63, 0, 0), 17, 66).moved(R),
               disc("SWITCH HOUSING", "black", (68, 0, 0), 47, 59, n=32).moved(R),
               rod("COLUMN KNUCKLE", "chassis", [start+[0, -37, 0], start+[0, 37, 0]], 26)])
    if v.column == "boot":
        ps.append(rod("UPPER SHAFT", "steel", [start, end], 26))
        start, end = end, np.array([v._got.get("boot_x", gap+130), 0, v.floor*1000+4.5])
    COLUMNS[v.column].draw(ps, start, end, v.housing)
    return kit.Model(ps, doors=doors, steer=((0., 0., 0.), tuple(-R[:, 0])))
