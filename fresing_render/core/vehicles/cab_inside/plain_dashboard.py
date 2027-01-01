"""Full dashboard. The independent instrument cassette sits between the two wings.
The work version keeps the original module id so existing trucks get the new fittings.
"""
import numpy as np

from ..cab_room import loft
from ..kit import Door, Model
from .driver_controls import SHELF_DEPTH, box, cluster, disc, families, knob, legend, mm, rod


def vent(ps, y, z, trim, width=104, x=0):
    first = len(ps)
    ps.append(box("VENT FRAME", trim, (3, y, z), (16, width, 54), 7, 2))
    ps.append(box("VENT THROAT", "dark", (-5, y, z), (4, width-9, 46), 2))
    for k in range(-2, 3):
        ps.append(box("VENT VANE", "grey", (-8, y, z+k*8), (6, width-16, 2), .8))
    ps.append(box("VENT TAB", "rim", (-12, y, z), (5, 23, 6), 2))
    if x:
        ps[first:] = [p.moved(t=mm((x, 0, 0))) for p in ps[first:]]


def make(v, style):
    half, h, driver = v.wide*500, v.hand, abs(v.driver_y)*1000
    front_y, front_x = np.array(v.front).T * 1000
    trim = v.finish
    edge = {"work": "grey", "comfort": "rim", "show": "chrome"}[style]
    ps, doors = [], {}
    add = ps.append
    # Reserve the engine-side space taken up by the folded hatch. Follow the
    # rounded corners at both ends, with a folded lip along the lower edge.
    def depth(y):
        return min(210, max(54, np.interp(y, front_y, front_x)-132))

    def wrap(name, mat, a, b, profile):
        ys = np.linspace(*sorted((a*h, b*h)), max(3, int((b-a)/35)+2))
        add(loft(name, mat, [mm([(x, y, z) for x, z in profile(depth(y))]) for y in ys]))

    # The rail carries the column bracket and the ducts.
    add(rod("DASH CROSS RAIL", "chassis", [(35, -half+12, -173), (35, half-12, -173)], 16, 16))
    # Mount outboard of the footwells and the cooling pack. Use the actual floor,
    # since the rounded slot height can leave a visible gap under a foot.
    floor = v.floor*1000
    for sign in (-1, 1):
        # Raised wells shift the pedals outboard. Give their shoes a clear swing.
        q = sign*(min(860, half - 33) if v.rise else driver+180)
        add(box("DASH SUPPORT", "chassis", (35, q, (floor-166)/2), (23, 36, -floor-178), 4))
        add(box("DASH FOOT", "chassis", (31, q, floor+4), (36, 62 if v.rise else 103, 9), 2))
        for end in (-1, 1):
            add(rod("DASH FOOT BOLT", "steel", [(30, q+end*(21 if v.rise else 36), floor+7), (30, q+end*(21 if v.rise else 36), floor+14)], 7, 6))
        add(box("DASH END BRACKET", "steel", (34, sign*(half-12), -144), (34, 9, 103), 3))
        add(box("DASH END CAP", "black", (27, sign*(half-5), -106), (46, 8, 177), 3))
        for z in (-55, -166):
            add(disc("DASH CAP SCREW", "steel", (4, sign*(half-5), z), 3.5, 3, n=10))
            add(disc("SCREW SOCKET", "dark", (2.4, sign*(half-5), z), 1.8, .6, n=6))

    for a, b in ((-half+8, driver-206), (driver+206, half-8)):
        wrap("DASH TOP PAD", "interior", a, b, lambda d: [
            (0, -39), (0, -21), (4, -12), (13, -5), (27, -1), (d-9, -1), (d, -8), (d, -46), (6, -46)])
        wrap("DASH RETURN", "black", a, b, lambda d: [
            (7, -47), (min(112, d), -47), (min(112, d), -73), (min(112, d)-8, -81), (24, -81), (6, -63)])
        add(box("DASH PIPING", edge, (3, h*(a+b)/2, -44), (6, b-a, 5), 2))
        if style != "work":
            add(rod("PAD WELT", trim, [(12, h*a, -5), (12, h*b, -5)], 1.4, 6))
        for y in np.arange(a+113, b-108, 237):
            x = min(depth(y-104), depth(y+104))-24
            if x < 42:
                continue
            add(box("DEMISTER OUTLET", "dark", (x, h*y, -1), (21, 208, 3), 1))
            for k in range(-5, 6):
                add(box("DEMISTER RIB", "grey", (x, h*y+k*18, .5), (18, 2, 2)))

    # Split fascia around the glove box opening. Its lid swings towards the seat.
    glove = -driver
    for a, b in ((-half+8, glove-210), (glove+210, driver-206), (driver+206, half-8)):
        wrap("LOWER FASCIA", trim, a, b, lambda d: [
            (8, -49), (22, -49), (22, -148), (34, -174), (min(112, d), -174), (min(112, d), -196), (23, -196), (10, -183)])
    y = h*glove
    add(box("GLOVE BOX LINER", "dark", (64, y, -111), (6, 420, 108), 2))
    add(box("GLOVE BOX SILL", "black", (36, y, -174), (52, 420, 12), 4))
    for s in (-1, 1):
        add(box("GLOVE BOX SIDE", "black", (37, y+s*208, -112), (56, 6, 121), 2))
        add(rod("GLOVE BOX PIN", "steel", [(-5, y+s*191, -179), (-5, y+s*215, -179)], 4))
        add(box("LID HINGE", "chassis", (5, y+s*211, -179), (26, 7, 12), 2))
    doors["glove_lid"] = Door(tuple(mm((-5, y, -179))), "y", 64)
    add(box("GLOVE BOX LID", trim, (-6, y, -116), (12, 412, 129), 5, 2, "glove_lid"))
    add(box("GLOVE BOX INSERT", "interior", (1, y, -117), (6, 393, 109), 2, node="glove_lid"))
    add(box("GLOVE BOX CATCH", "dark", (-13, y, -73), (6, 92, 28), 2, node="glove_lid"))
    doors["catch"] = Door(tuple(mm((-16, y, -72))), "y", 22, "glove_lid")
    add(box("CATCH HANDLE", edge, (-18, y, -67), (9, 75, 11), 4, node="catch"))
    add(box("GLOVE BOX STRIP", edge, (6, y, -190), (11, 419, 13), 4))
    for s in (-1, 1):
        end = s*h*(half-107)
        vent(ps, end, -88, edge)
        if s == 1:
            knob(ps, "LIGHT DIAL", 6, end, -149, 18, edge, doors, 90)
            add(legend("LIGHT POSITIONS", (8, end, -122), "0  A", 7))
        else:
            add(box("PASSENGER STRIP", edge, (8, end, -136), (5, 148, 11), 2))
    x, z = cluster(v.dash)
    x = max(0, x)
    # The common flange is also the hard stop for the instrument carrier.
    y = driver*h
    base = min(-66, z-86)
    shelf = min(SHELF_DEPTH, x+72)
    cheek = min(SHELF_DEPTH, x+54)
    add(box("INSTRUMENT SHELF", "black", (shelf/2-4, y, base-5), (shelf+8, 410, 10), 3))
    add(box("COLUMN MOUNT", "interior", (23, y, (base-203)/2), (36, 407, 193+base), 6))
    for s in (-1, 1):
        add(box("BINNACLE CHEEK", "black", (cheek/2+1, y+s*203, base/2-4), (cheek-2, 7, 8-base), 3))
        # Rolled wing on each side of the hood. Drop to the pad via a
        # short shoulder, leaving the instrument cartridge removable.
        rise = min(178, max(10, z+56))
        rings = []
        for dy, scale in ((200, 1), (213, .97), (224, .81), (246, .24), (265, .06), (286, 0)):
            height = rise*scale
            face = min(SHELF_DEPTH-82, max(0, x-18))*scale
            rings.append(mm([(face+u, y+s*dy, w) for u, w in
                             ((1, -22), (1, height-12), (8, height-2), (17, height),
                              (64, height-2), (78, height-12), (82, -27), (9, -27))]))
        add(loft("CLUSTER SHOULDER", "black", rings if s > 0 else rings[::-1]))
    # Centre controls. Keep the same pitch and cluster the shorter switch bank
    # between the heater and the passenger locker even in a bonnet cab.
    y = h*100
    add(box("CENTRE CARRIER", "black", (4, y, -121), (29, 313, 240), 12, 2))
    for s in (-1, 1):
        vent(ps, y+s*75, -164, edge, 109, -12)
    doors["hazard"] = Door(tuple(mm((-14, y, -164))), "slide", (.003, 0, 0))
    add(box("HAZARD KEY", "lens_red", (-14, y, -164), (12, 30, 31), 4, node="hazard"))
    add(rod("HAZARD SIGN", "plate_white", [(-20, y, -154), (-20, y+10, -171), (-20, y-10, -171)], 1, 6, node="hazard", closed=True))
    for k, label in enumerate(("HEAT", "FAN", "AIR")):
        q = y+(k-1)*86
        knob(ps, label, -11, q, -214, 17, edge, doors)
        add(legend(label+" LEGEND", (-10.5, q+30, -213), label, 6))
    for k in range(4 if style == "work" else 6):
        q = h*(-82-28*k)
        add(box("ROCKER RECESS", "dark", (7, q, -112), (9, 28, 47), 3))
        key = f"switch_{k+1}"
        doors[key] = Door(tuple(mm((2, q, -112))), "y", 7)
        add(box("ROCKER", "bezel", (1, q, -112), (12, 24, 41), 4, node=key))
        add(box("ROCKER INDEX", "mark_green" if k == 0 else "grey", (-5, q, -99), (1, 13, 3), node=key))
        add(legend("ROCKER LEGEND", (-5, q, -116), ("P", "AUX", "-", "+", "E", "M")[k], 7, node=key))
    # A recessed pocket and capped power sockets in the deeper cabs.
    # The sides taper away above the engine cover. The knee wells stay open.
    drop = min(360, 1000*(v.high-v.tunnel_high)-18)
    if drop >= 310:
        add(box("CONSOLE BACK", "dark", (65, y, -(drop+239)/2), (7, 312, drop-229), 3))
        add(box("TRAY FLOOR", "interior", (24, y, -drop+7), (93, 303, 13), 5))
        add(box("TRAY LIP", trim, (-21, y, -drop+13), (11, 303, 25), 5))
        for side in (-1, 1):
            q = y+side*151
            wrap("CONSOLE SIDE", "interior", q*h-6, q*h+6,
                 lambda d: [(-10, -222), (70, -222), (70, -drop), (0, -drop), (-24, -drop+18)])
        for k in (-1, 1):
            q = y+k*116
            add(box("SOCKET CARRIER", "black", (14, q, -258), (38, 52, 43), 6))
            add(disc("DASH SOCKET", "rim", (-5, q, -258), 15, 5))
            add(disc("SOCKET CAP", "bezel", (-10, q, -258), 13, 6))
            add(legend("SUPPLY", (-13, q, -258), "24V", 6))
    # A separate, chamfered lower edge, under the air outlets and passenger box.
    for a, b in ((-half+20, -67), (267, half-20)):
        wrap("KNEE BOLSTER", "black", a, b, lambda d: [
            (7, -180), (17, -176), (min(64, d), -176), (min(64, d), -200), (26, -200), (11, -194)])
    add(box("SWITCH STRIP", edge, (6, -160*h, -157), (9, 192, 9), 4))
    return Model(ps, doors=doors)


MODULES = tuple(families("dashboard", make, ("front", "driver_y", "hand", "dash", "tunnel_high", "floor", "rise"), original="plain_dashboard"))
