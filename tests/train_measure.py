"""What a drawn train vehicle really measures, beside the real one (task 0905b; ``tasks/0905/REF-looks.md`` says where each number comes from).

    ~/venv/bin/python tests/train_measure.py            the tables for the picture page: sizes, steps in depth"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy  # noqa: E402,F401  (brings mathutils)
import numpy as np  # noqa: E402

# what, the real size in mm, where it is from: O = published, S = standard, P = measured in photos (± 50), and how far ours may be from it
LOCO = [("Length over buffers", 18980, "O", 5), ("Height, pantographs down", 4248, "O", 60), ("Width over the handrails", 3012, "O", 30), ("Bogie middles apart", 9500, "O", 2), ("Axles in a bogie apart", 3000, "O", 2),
        ("Wheel", 1250, "O", 2), ("Wheels, back to back", 1360, "S", 2), ("Wheel rim, width", 135, "S", 6), ("Buffer middles apart", 1750, "S", 2), ("Buffer middles above the rail", 1055, "S", 10), ("Buffer head, width", 450, "S", 10),
        ("Buffer head, height", 340, "S", 10), ("Buffer, length", 620, "S", 15), ("Head lamps apart", (1000, 9999), "S", 0), ("Head lamps above the rail", (1500, 2000), "S", 0), ("Tail lamps above the rail", (1500, 2000), "S", 0), ("Contact head, width", 1950, "S", 10),
        ("Cab roof above the rail", 3860, "P", 20), ("Machine roof above the rail", 3550, "P", 20), ("Door, width", 660, "P", 30), ("Door, height", 1640, "P", 30), ("Door window, width", 430, "P", 30), ("Door window, height", 570, "P", 30),
        ("Handrails, length", 1730, "P", 30), ("Lower edge of the body above the rail", 1340, "P", 40), ("Lower edge of the frame above the rail", 950, "P", 20)]

WAGON = [("Length over buffers", 19740, "O", 5), ("Bogie middles apart", 14200, "O", 2), ("Axles in a bogie apart", 1800, "O", 2), ("Wheel", 920, "O", 2), ("Wheels, back to back", 1360, "S", 2), ("Containers stand on, above the rail", 1155, "O", 2),
         ("Frame between the buffer plates, length", (18400, 18600), "O", 0), ("Buffer middles above the rail", 1055, "S", 10), ("40 ft container, length", 12192, "S", 3), ("20 ft container, length", 6058, "S", 3), ("Container, width", 2438, "S", 2),
         ("Container, height", 2591, "S", 2), ("Pins for a 40 ft container, apart", 11985, "S", 10), ("Number on a container, height of a letter", (100, 9999), "S", 0)]


# task 0905c1: the heavy electric locomotive of the 1970s
SEVENTY = [("Length over buffers", 19490, "O", 5), ("Height, pantographs down", 4478, "O", 70), ("Axles, first to last", 13660, "O", 5), ("Axles in a bogie, first to last", 4450, "O", 2), ("Bogie middles apart", 9210, "P", 5), ("Wheel", 1250, "O", 2),
           ("Body, width", 3110, "O", 10), ("Buffer middles apart", 1750, "S", 2), ("Buffer head, width", 565, "P", 15), ("Head lamps apart", (1300, 1400), "P", 0), ("Head lamps above the rail", 1494, "P", 15), ("Top lamp above the rail", 2700, "P", 20),
           ("Cab roof above the rail", 3930, "P", 20), ("Lower edge of the side", 850, "P", 15), ("Lower edge of the front", 1310, "P", 25), ("Line round it, above the rail", 1810, "P", 10), ("Door, width", 870, "P", 30), ("Door, height", 1645, "P", 30),
           ("Pane, width", 960, "P", 30), ("Pane, height", 670, "P", 30), ("Air filters, length", 3620, "P", 40), ("Air filters, height", 690, "P", 30), ("Side window, width", 1030, "P", 40)]


# task 0905c1: the six-axle diesel with a low round roof
LOW = [("Length over buffers", 21350, "O", 5), ("Height", (3900, 3910), "O", 45), ("Bogie middles apart", 13140, "O", 5), ("Axles in a bogie, first to last", 4150, "O", 2), ("Wheel", 1066, "O", 2), ("Body, width", 2640, "O", 30),
       ("Buffer middles apart", 1750, "S", 2), ("Buffer head, width", 570, "P", 20), ("White lamps apart", 2054, "P", 20), ("Red lamps apart", 1534, "P", 20), ("Lamps above the rail", 1636, "P", 15), ("Top lamp above the rail", 3384, "P", 60),
       ("Pane, width", 975, "P", 50), ("Pane, height", 770, "P", 40), ("Nose, upper edge", 2360, "P", 40), ("Nose, lower edge", 1335, "P", 25), ("Apron above the rail", 180, "P", 20), ("Lower edge of the side", 1660, "P", 20), ("Door, width", 640, "P", 30),
       ("Radiator, height", 1170, "P", 40), ("Side window, height", 700, "P", 60), ("Fuel tank, length", 4400, "P", 150)]
LOW_STEPS = [("Pane behind its rubber", "front", (.128, 2.80), "SCREEN FRAME", "WINDSCREEN", 12), ("Visor before the pane", "front", (.60, 3.53), "VISOR", "CAB FRONT", 90), ("Nose before the front", "front", (.50, 2.37), "CAB NOSE", "CAB FRONT", 0), ("Lamp plate before the nose", "front", (.66, 1.95), "LAMP PLATE", "CAB NOSE", 10),
             ("Apron under the nose", "front", (.55, 1.0), "APRON", "CHIN", 200), ("Door behind the side", "side", (6.775, 2.6), "CAB SIDE", "CAB DOOR", 30), ("Handrail before the side", "side", (6.752, 2.5), "DOOR RAIL", "CAB SIDE", 40),
             ("Radiator frame behind the side", "side", (-5.0, 1.90), "BODY SIDE", "RADIATOR FRAME", 4), ("Blades behind their frame", "side", (-4.93, 1.935), "RADIATOR FRAME", "RADIATOR BLADE", 5), ("Sill behind the side", "side", (0.0, 1.62), "BODY SIDE", "BODY SILL", 8)]


# task 0905c1: the three-axle shunter with a cab right across and two hoods
SHUNT = [("Length over buffers", 10350, "O", 5), ("Width", 3080, "O", 60), ("Height, with its exhaust", 4225, "O", 35), ("Wheel", 1000, "O", 2), ("Axles, first to last", 4400, "P", 100), ("Buffer middles apart", 1750, "S", 2), ("Walkway above the rail", 1430, "P", 10),
         ("Frame, lower edge", 810, "P", 15), ("Cab, length", 2030, "P", 60), ("Side window's sill", 3160, "P", 40), ("Edge of the roof", 3830, "P", 40), ("Long hood, top", 3300, "P", 30), ("Short hood, top", 3490, "P", 40), ("Rail beside the cab", 2820, "P", 40), ("Rail further on", 2470, "P", 40),
         ("White lamps above the rail", 1930, "P", 30), ("Lowest step", 520, "P", 40)]
SHUNT_STEPS = [("Lamp's collar before its housing", "front", (.765, 2.02), "HEAD LAMP RING", "LAMP HOUSING", 15), ("Housing before the hood", "front", (.93, 1.72), "LAMP HOUSING", "HOOD END", 700), ("Mesh behind its frame", "front", (.45, 2.8), "RADIATOR FRAME", "RADIATOR MESH", 4), ("Guard behind the beam", "front", (1.2, .81), "BUFFER BEAM", "GUARD", 30),
               ("Door before the hood", "side", (1.0, 2.2), "HOOD DOOR", "HOOD", 10), ("Hood behind the cab's side", "side", (.05, 2.2), "CAB SIDE", "HOOD", 500), ("Rail before the hood", "side", (2.0, 2.48), "SIDE RAIL", "HOOD DOOR", 400), ("Pane behind its rubber", "side", (-1.0, 3.30), "SIDE GLASS RUBBER", "SIDE GLASS", 8),
               ("Wheel behind the frame", "side", (2.2, .82), "FRAME SIDE", "WHEEL TREAD", 500)]


def loco(design="rail_electric"):
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import modular, train_frame as F
    sp = V.new(F.module("start", design.removeprefix("rail_")).kind, design=design)
    lay = F.FRAME.layout(sp)
    return lay, [(p, modular.placed(modular.model_of(p, "close", False, F.BUDGET), p)) for p in lay.pieces()]


def box(pieces, *names, x=None, y=None, z=None, whole=False):
    """The box round the points of the parts of these names, those inside x / y / z ranges, metres."""
    Q = [q.V for _p, m in pieces for q in m.parts if (q.name in names if whole else q.name.startswith(names))]
    assert Q, names
    Q = np.concatenate(Q)
    for i, r in enumerate((x, y, z)):
        Q = Q if r is None else Q[(Q[:, i] >= r[0]) & (Q[:, i] <= r[1])]
    assert len(Q), names
    return Q.min(0), Q.max(0)


def sizes(design="rail_electric") -> dict:
    """{what: millimetres} for ``LOCO``."""
    lay, ps = loco(design)
    b = lambda *n, **k: box(ps, *n, **k)                                                                    # noqa: E731
    span = lambda q, i: (q[1][i] - q[0][i]) * 1000                                                           # noqa: E731
    all_ = box(ps, "")
    left, front = (.3, 3), (lay.length / 2 - 1.2, lay.length)
    head, tread, rail = b("BUFFER HEAD", y=left, x=front), b("WHEEL TREAD", y=(0, 2), x=(4, 8)), b("DOOR RAIL", y=left, x=(5, 8))
    lamps, door, pane, contact = b("HEAD LAMP LENS", x=(7, 11), z=(1.85, 2.6)), b("CAB DOOR", y=left, x=(4, 9)), b("DOOR GLASS", y=left, x=(4, 9), whole=True), b("PANTO HORN")
    side = b("FRAME SIDE", x=(-6, 6))
    lamp = b("HEAD LAMP LENS", y=left, x=(7, 11), z=(1.85, 2.6))
    ax = sorted({round(float(q.x), 3) for q in lay.axle_list()}) if hasattr(lay.axle_list()[0], "x") else sorted({round(float(q[0]), 3) for q in lay.axle_list()})
    wheel = b("WHEEL TREAD", y=(0, 2), x=(ax[-1] - .7, ax[-1] + .7))
    return {"Length over buffers": span(all_, 0), "Height, pantographs down": all_[1][2] * 1000, "Width over the handrails": span(b("DOOR RAIL"), 1), "Bogie middles apart": (ax[-1] + ax[-2] - ax[0] - ax[1]) * 500,
            "Axles in a bogie apart": (ax[-1] - ax[-2]) * 1000, "Wheel": tyre(ps, wheel), "Wheels, back to back": wheel[0][1] * 2000, "Wheel rim, width": span(wheel, 1), "Buffer middles apart": (head[0][1] + head[1][1]) * 1000,
            "Buffer middles above the rail": (head[0][2] + head[1][2]) * 500, "Buffer head, width": span(head, 1), "Buffer head, height": span(head, 2), "Buffer, length": (head[1][0] - b("BUFFER FLANGE", y=left, x=front)[0][0]) * 1000,
            "Head lamps apart": (lamp[0][1] + lamp[1][1]) * 1000, "Head lamps above the rail": (lamps[0][2] + lamps[1][2]) * 500, "Tail lamps above the rail": sum(q[2] for q in b("HEAD LAMP GLASS", x=(7, 11))) * 500, "Contact head, width": span(contact, 1),
            "Cab roof above the rail": b("CAB SIDE")[1][2] * 1000, "Machine roof above the rail": b("ROOF HATCH")[1][2] * 1000, "Door, width": span(door, 0), "Door, height": span(door, 2), "Door window, width": span(pane, 0), "Door window, height": span(pane, 2),
            "Handrails, length": span(rail, 2), "Lower edge of the body above the rail": b("CAB SIDE")[0][2] * 1000, "Lower edge of the frame above the rail": side[0][2] * 1000}



def seventy_sizes(design="rail_electric_six") -> dict:
    """{what: millimetres} for ``SEVENTY``."""
    lay, ps = loco(design)
    b = lambda *n, **k: box(ps, *n, **k)                                                                    # noqa: E731
    span = lambda q, i: (q[1][i] - q[0][i]) * 1000                                                           # noqa: E731
    ax = sorted({round(float(q.x), 3) for q in lay.axle_list()})
    all_, left, front = b(""), (.3, 3), (lay.length / 2 - 1.4, lay.length)
    wheel, lamp, head = b("WHEEL TREAD", y=(0, 2), x=(ax[-1] - .7, ax[-1] + .7)), b("HEAD LAMP RING", y=(.3, .79), x=front), b("BUFFER HEAD", y=left, x=front)
    door, pane, blades, glass, top = b("CAB DOOR", y=left, x=(4, 9)), b("WINDSCREEN EDGE", y=(0, 3), x=front), b("FILTER FRAME", y=left, x=(2, 7)), b("SIDE WINDOW RUBBER", y=left, x=(0, 1.25)), b("HEAD LAMP RING", y=(-.2, .2), x=front)
    nose = b("CAB NOSE", y=(-.4, .4), x=front)
    return {"Length over buffers": span(all_, 0), "Height, pantographs down": all_[1][2] * 1000, "Axles, first to last": (ax[-1] - ax[0]) * 1000, "Axles in a bogie, first to last": (ax[-1] - ax[-3]) * 1000, "Bogie middles apart": (ax[-2] - ax[1]) * 1000,
            "Wheel": tyre(ps, wheel), "Body, width": span(b("BODY SIDE"), 1), "Buffer middles apart": (head[0][1] + head[1][1]) * 1000, "Buffer head, width": span(head, 1), "Head lamps apart": (lamp[0][1] + lamp[1][1]) * 1000,
            "Head lamps above the rail": (lamp[0][2] + lamp[1][2]) * 500, "Top lamp above the rail": (top[0][2] + top[1][2]) * 500, "Cab roof above the rail": b("CAB SIDE")[1][2] * 1000, "Lower edge of the side": b("BODY SIDE")[0][2] * 1000,
            "Lower edge of the front": nose[0][2] * 1000, "Line round it, above the rail": (b("BELT BEAD")[0][2] + b("BELT BEAD")[1][2]) * 500, "Door, width": span(door, 0), "Door, height": span(door, 2), "Pane, width": span(pane, 1), "Pane, height": span(pane, 2),
            "Air filters, length": span(blades, 0), "Air filters, height": span(blades, 2), "Side window, width": span(glass, 0)}


def low_sizes(design="rail_diesel_six") -> dict:
    """{what: millimetres} for ``LOW``."""
    lay, ps = loco(design)
    b = lambda *n, **k: box(ps, *n, **k)                                                                    # noqa: E731
    span = lambda q, i: (q[1][i] - q[0][i]) * 1000                                                           # noqa: E731
    ax = sorted({round(float(q.x), 3) for q in lay.axle_list()})
    left, front, X = (.3, 3), (lay.length / 2 - 1.4, lay.length), lay.length / 2
    wheel, head = b("WHEEL TREAD", y=(0, 2), x=(ax[-1] - .7, ax[-1] + .7)), b("BUFFER HEAD", y=left, x=front)
    white, red, top = b("HEAD LAMP RING", y=(.9, 1.3), x=front), b("HEAD LAMP RING", y=(.6, .9), x=front), b("HEAD LAMP RING", y=(-.2, .2), x=front)
    mid = lambda q, i: (q[0][i] + q[1][i]) * 500                                                             # noqa: E731
    pane, nose, door = b("WINDSCREEN EDGE", y=(0, 3), x=front), b("CAB NOSE", x=(0, 11)), b("CAB DOOR", y=left, x=(4, X))
    return {"Length over buffers": span(b(""), 0), "Height": b("ROOF SHEET")[1][2] * 1000, "Bogie middles apart": (ax[-2] - ax[1]) * 1000, "Axles in a bogie, first to last": (ax[-1] - ax[-3]) * 1000, "Wheel": tyre(ps, wheel), "Body, width": span(b("BODY SIDE"), 1),
            "Buffer middles apart": (head[0][1] + head[1][1]) * 1000, "Buffer head, width": span(head, 1), "White lamps apart": 2 * mid(white, 1), "Red lamps apart": 2 * mid(red, 1), "Lamps above the rail": mid(white, 2), "Top lamp above the rail": mid(top, 2),
            "Pane, width": span(pane, 1), "Pane, height": span(pane, 2), "Nose, upper edge": nose[1][2] * 1000, "Nose, lower edge": nose[0][2] * 1000, "Apron above the rail": b("APRON")[0][2] * 1000, "Lower edge of the side": b("BODY SIDE")[0][2] * 1000, "Door, width": span(door, 0),
            "Radiator, height": span(b("RADIATOR FRAME"), 2), "Side window, height": span(b("SIDE GLASS FRAME"), 2), "Fuel tank, length": span(b("FUEL TANK", "TANK END"), 0)}


def shunter_sizes(design="rail_shunter_new") -> dict:
    """{what: millimetres} for ``SHUNT``."""
    lay, ps = loco(design)
    b = lambda *n, **k: box(ps, *n, **k)                                                                    # noqa: E731
    span = lambda q, i: (q[1][i] - q[0][i]) * 1000                                                           # noqa: E731
    ax = sorted({round(float(q.x), 3) for q in lay.axle_list()})
    left, front, X = (.3, 3), (lay.length / 2 - 1.4, lay.length), lay.length / 2
    head, side = b("BUFFER HEAD", y=left, x=front), b("CAB FOOT")
    hood = lambda x: b("HOOD", x=x)[1][2] * 1000                                                              # noqa: E731
    return {"Length over buffers": span(b(""), 0), "Width": span(b("FRAME SIDE", "CAB FOOT"), 1), "Height, with its exhaust": b("EXHAUST")[1][2] * 1000, "Wheel": tyre(ps, b("WHEEL TREAD", y=(0, 2), x=(ax[-1] - .7, ax[-1] + .7))), "Axles, first to last": (ax[-1] - ax[0]) * 1000,
            "Buffer middles apart": (head[0][1] + head[1][1]) * 1000, "Walkway above the rail": b("WALKWAY PLATE")[1][2] * 1000, "Frame, lower edge": b("FRAME SIDE")[0][2] * 1000, "Cab, length": span(side, 0), "Side window's sill": b("CAB SIDE")[1][2] * 1000,
            "Edge of the roof": b("CAB ROOF")[0][2] * 1000, "Long hood, top": hood((0, X)), "Short hood, top": hood((-X, -1.8)), "Rail beside the cab": b("SIDE RAIL")[1][2] * 1000, "Rail further on": b("SIDE RAIL", x=(1.6, X))[1][2] * 1000,
            "White lamps above the rail": (lambda q: (q[0][2] + q[1][2]) * 500)(b("HEAD LAMP RING", y=(.5, 1.0), z=(1.76, 2.2), x=front)), "Lowest step": b("STEP")[0][2] * 1000}


def wagon_sizes(design="rail_container_60") -> dict:
    """{what: millimetres} for ``WAGON``."""
    lay, ps = loco(design)
    ax = sorted({round(float(q.x), 3) for q in lay.axle_list()})
    wheel = box(ps, "WHEEL TREAD", y=(0, 2), x=(ax[-1] - .7, ax[-1] + .7))
    span = lambda q, i: (q[1][i] - q[0][i]) * 1000                                                           # noqa: E731
    c40, c20 = ([(p, m) for p, m in ps if p.module.id == n][:1] for n in ("c40", "c20"))
    big, small, head = box(c40, "CORNER CASTING"), box(c20, "CORNER CASTING"), box(ps, "BUFFER HEAD")
    digits, P = box(c40, "BOX NUMBER", y=(1.2, 1.3)), sorted({round(float(q.V[:, 0].mean()), 3) for p, m in ps if p.module.id == "containers" for q in m.parts if q.name == "CONTAINER PIN"})
    near = lambda x: min(P, key=lambda q: abs(q - x))                                                        # noqa: E731
    pins = near(big[1][0] - .1035) - near(big[0][0] + .1035)
    return {"Length over buffers": span(box(ps, ""), 0), "Bogie middles apart": (ax[-1] + ax[-2] - ax[0] - ax[1]) * 500, "Axles in a bogie apart": (ax[-1] - ax[-2]) * 1000, "Wheel": tyre(ps, wheel), "Wheels, back to back": wheel[0][1] * 2000,
            "Containers stand on, above the rail": big[0][2] * 1000, "Frame between the buffer plates, length": span(box(ps, "LONG BEAM", "END BEAM"), 0), "Buffer middles above the rail": (head[0][2] + head[1][2]) * 500, "40 ft container, length": span(big, 0),
            "20 ft container, length": span(small, 0), "Container, width": span(big, 1), "Container, height": span(big, 2), "Pins for a 40 ft container, apart": pins * 1000,
            "Number on a container, height of a letter": span(digits, 2)}


def tyre(ps, wheel):
    """The wheel where it rolls: across the tread 70 mm outside the back of the flange, the middle of the rail's head."""
    P = np.concatenate([q.V for _p, m in ps for q in m.parts if q.name.startswith("WHEEL TREAD")])
    c = (wheel[0] + wheel[1]) / 2
    P = P[(np.abs(P[:, 0] - c[0]) < .7) & (P[:, 1] > 0)]
    y, r = P[:, 1].round(4), np.linalg.norm(P[:, [0, 2]] - c[[0, 2]], axis=1)
    ys = np.unique(y)
    return float(np.interp(wheel[0][1] + .070, ys, [r[y == q].max() for q in ys])) * 2000


# steps in depth: what, from where one looks, the point, the piece in front, the piece behind it, at least so many millimetres
STEPS = [("Windscreen behind its black frame", "front", (.62, 2.545), "SCREEN MASK", "WINDSCREEN", 12), ("Cowl with the wiper bearings behind the frame", "front", (.62, 2.395), "SCREEN MASK", "COWL", 30),
         ("Grille blades behind their frame", "front", (.30, 2.02), "HATCH", "GRILLE BLADE", 15), ("Dark behind the grille", "front", (.30, 2.02), "HATCH", "GRILLE", 60), ("Lamp behind its cover", "front", (1.128, 1.965), "HEAD LAMP COVER", "HEAD LAMP REFLECTOR", 40),
         ("Steel beam behind the buffer boxes", "front", (.40, 1.0), "BUFFER BOX FRONT", "END BEAM", 100), ("Buffer head before the box", "front", (.875, 1.05), "BUFFER HEAD", "BUFFER BOX FRONT", 400),
         ("Door glass behind the side", "side", (6.72, 3.08), "CAB DOOR", "DOOR GLASS", 12), ("Bowl behind the door handle", "side", (6.95, 1.90), "CAB DOOR", "DOOR HANDLE BOWL", 15), ("Handrail before the side", "side", (6.295, 2.0), "DOOR RAIL", "CAB SIDE", 50),
         ("Step in the frame", "side", (6.74, 1.24), "FRAME SIDE", "POCKET", 120), ("Frame behind the side", "side", (3.0, 1.15), "BODY SIDE", "FRAME SIDE", 8),         ("Roof louvres in their frame", "side", (5.30, 3.35), "LOUVRE POST", "LOUVRE BLADE", 15), ("Bogie frame behind the side", "side", (4.75, .96), "FRAME SIDE", "BOGIE SIDE", 200), ("Wheel behind the bogie frame", "side", (5.70, .62), "BOGIE SIDE", "WHEEL", 100)]


SEVENTY_STEPS = [("Pane behind its bright frame", "front", (.62, 2.80), "SCREEN FRAME", "WINDSCREEN", 12), ("Lamp's ring before the front", "front", (.672, 1.40), "HEAD LAMP RING", "CAB NOSE", 20), ("Lamp plate before the front", "front", (.82, 1.40), "LAMP PLATE", "CAB NOSE", 12),
                 ("Beam before the dark under the front", "front", (.60, 1.28), "BUFFER STEP EDGE", "CHIN", 200), ("Buffer head before the beam", "front", (.875, 1.05), "BUFFER HEAD", "END BEAM", 500), ("Door behind the side", "side", (7.17, 2.6), "CAB SIDE", "CAB DOOR", 15),
                 ("Door glass behind the door", "side", (7.35, 2.80), "CAB DOOR", "DOOR GLASS", 10), ("Steps cut into the side", "side", (7.25, 1.60), "CAB SIDE", "STEP POCKET", 140), ("Handrail before the side", "side", (7.06, 2.4), "DOOR RAIL", "CAB SIDE", 50),
                 ("Filter frame behind the side", "side", (2.86, 3.0), "BODY SIDE", "FILTER FRAME", 10), ("Filter blades behind their frame", "side", (2.92, 3.0), "FILTER FRAME", "FILTER BLADE", 8), ("Window behind its rubber", "side", (1.16, 3.0), "SIDE WINDOW RUBBER", "SIDE WINDOW GLASS", 15),
                 ("Ribs before the side", "side", (4.5, 2.17), "BODY RIB", "BODY SIDE", 6), ("Bogie frame behind the side", "side", (5.7, .87), "BODY SIDE", "BOGIE SIDE", 200), ("Wheel behind the bogie frame", "side", (4.90, .62), "AXLE BOX", "WHEEL", 100)]


def steps(design="rail_electric", rows=None) -> list:
    """[(what, how far apart in mm, at least)]: rays from in front or from the left, the first hit on each of the two pieces nearest the point."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    _lay, ps = loco(design)
    out = []
    for what, way, at, first, second, least in rows or STEPS:
        d, got = (0, 1) if way == "front" else (1, 0), []
        for name in (first, second):
            best = None
            for _p, m in ps:
                for q in m.parts:
                    if q.name != name:
                        continue
                    tree = BVHTree.FromPolygons(q.V.tolist(), q.T.tolist())
                    for r in np.arange(0, .26, .02):
                        for a in np.linspace(0, 6.283, 1 if r == 0 else 16, endpoint=False):
                            o = [0.0, 0.0, at[1] + r * np.sin(a)]
                            o[d[0]], o[d[1]] = 12.0, at[0] + r * np.cos(a)
                            hit = tree.ray_cast(Vector(o), Vector((-1, 0, 0) if way == "front" else (0, -1, 0)))
                            if hit[0] is not None and hit[0][d[0]] > 0 and (best is None or r < best[0] or r == best[0] and hit[0][d[0]] > best[1]):
                                best = (r, hit[0][d[0]])
                        if best and best[0] <= r:
                            break
            got.append(best and best[1])
        out.append((what, None if None in got else round((got[0] - got[1]) * 1000), least))
    return out


def table(got=None, rows=None):
    got, rows = got or sizes(), rows or LOCO
    out = []
    for n, real, src, most in rows:
        ours = round(float(got[n]))
        off = ours - real if not isinstance(real, tuple) else min(0, ours - real[0]) + max(0, ours - real[1])
        out.append((n, real, ours, off, src, abs(off) <= most))
    return out


SHEETS = {"electric": (sizes, LOCO, STEPS), "container_60": (wagon_sizes, WAGON, None), "electric_six": (seventy_sizes, SEVENTY, SEVENTY_STEPS), "diesel_six": (low_sizes, LOW, LOW_STEPS), "shunter_new": (shunter_sizes, SHUNT, SHUNT_STEPS)}

if __name__ == "__main__":
    for name in sys.argv[1:] or SHEETS:
        measure, rows, deep = SHEETS[name]
        print(name)
        for n, real, ours, off, src, good in table(measure(f"rail_{name}"), rows):
            print(f"{n:44s} {real if isinstance(real, int) else ' - '.join(map(str, real)):>12} {ours:7,d} {off:+5d}  {src}{'' if good else '  !!'}")
        for what, mm, least in steps(f"rail_{name}", deep) if deep else ():
            print(f"{what:48s} {mm!s:>6}  (at least {least}){'' if mm is not None and mm >= least else '  !!'}")
