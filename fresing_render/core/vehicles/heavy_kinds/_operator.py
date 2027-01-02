"""The hanging cab and the heat-shielded tractor cab. Local +x is where the driver looks."""
from dataclasses import replace
from types import SimpleNamespace

import numpy as np

from .. import cab_room as room
from ..kit import Door, rect
from ._steel import BED, FRONT, GREY, SIDE, TOP, Bench, axes, rbox, slab, tube


def _controls(b, x, port):
    """Use truck fittings at their own size. The pedestal swivels in the space behind the column."""
    for slot, at in (
        ("driver_seat", (-.24, .04, .102)), ("levers", (-.06, -.376, .232)),
        ("pedals", (x - .27, .04, .102)), ("wheel", (x - .40, .04, .881)),
        ("instruments", (x - .217, .04, 1.069)), ("screen", (x - .161, -.343, .92)),
        ("stalks", (x - .34, .04, .846)),
    ):
        place = room.Place("in_" + slot, at, .64, .80, 1.52, (),
                           dict(hip_high=.45, back=.30, low_back=.30, foot=.26, lean=30, dash=(.183, .084, 0)))
        part, error = room.choose(place)
        if error:
            raise ValueError(error)
        values = room.values_at(part, place, SimpleNamespace(hand=1), {"power": "off" if slot == "instruments" else "on"})
        model = part.make(values.at("full", False))
        if slot == "instruments":
            # Use the parked needles. The lit truck example reads 80 km/h.
            from ..cab_inside.driver_controls import cluster, legend, mm, tilt
            dx, dz = cluster(values.dash)
            # Reuse the seven major ticks. These are yard scales, not road instruments.
            model.parts = [p for p in model.parts if p.name != "SPEEDOMETER SCALE"]
            for i, a in enumerate(np.linspace(-.22*np.pi, 1.22*np.pi, 7)):
                point = (-7, 122+34*np.cos(a), 34*np.sin(a))
                mark = legend("SPEEDOMETER SCALE", point, str(i*(5 if port else 2)), 7)
                model.parts.append(mark.moved(tilt(22), mm((dx, 0, dz))))
            for label, h, z in (("P", 29, 22), ("HOIST" if port else "LIFT", 12, -18)):
                mark = legend("CARRIER DISPLAY", (-7, 0, z), label, h)
                model.parts.append(mark.moved(tilt(22), mm((dx, 0, dz))))
        for p in model.parts:
            # Compact seat base. Clear the track release before it rises at the front.
            if p.name == "CARRIAGE PLATE":
                p.V[p.V[:, 0] > .25, 0] -= .046
            if p.name.endswith("RETURN SPRING"):
                # Wind the tangential tails clear of the first and last turn.
                y = .038 if p.name.startswith("BRAKE") else -.102
                coil = [(.074+.008*np.cos(a), y-.005+.010*a/(6*np.pi), .032+.008*np.sin(a))
                        for a in np.linspace(0, 6*np.pi, 61)]
                p = tube(p.name, p.mat, [(.082, y-.009, .011), *coil, (.082, y+.009, .058)], .00085, 6)
            b.add(p.moved(t=at, node="body"))
        b.lamps.extend(replace(lamp, at=tuple(np.array(lamp.at)+at)) for lamp in model.lamps)
    b.block("LEVER PLINTH", "interior", (.31, .19, .13), (-.06, -.376, .167), .02)
    b.block("DASHBOARD", "interior", (.163, 1.07, .177), (x - .121, 0, .855), .025)
    for y in (-.43, .43):
        b.block("DASH BRACE", GREY, (.09, .052, .67), (x - .112, y, .437))
    for k in range(8):
        b.block("DEMISTER SLOT", "black", (.057, .009, .004), (x - .096, .34 + k*.022, .945), .002)


def _glazing(b, plane, a, end, lo, hi, depth, door=False):
    """Return lips on both faces. The gasket grips the glass inside a smaller opening."""
    node = "access" if door else "body"
    border = .048 if door else .028
    outer = rect(a, lo, end, hi, .048, 5)
    cut = rect(a+border, lo+border, end-border, hi-border, .04, 5)
    glass = rect(a+border+.012, lo+border+.012, end-border-.012, hi-border-.012, .032, 5)
    def sheet(name, mat, outline, start, stop, holes=()):
        b.add(slab(name, mat, outline, plane, depth+start, depth+stop, .0015, holes, 2, node))
    sheet("CAB DOOR" if door else "WINDOW FRAME", BED, outer, -.016, .016, (cut,))
    sheet("WINDOW RUBBER", "rubber", cut, -.011, .011, (glass,))
    sheet("SAFETY GLASS", "clear", glass, -.004, .004)
    if door:
        sheet("DOOR LINING", "interior", outer, -.022, -.016, (cut,))
        sheet("DOOR FOLD", BED, outer, .016, .019, (cut,))
        for mat, side in (("interior", -.029), (BED, .024)):
            sheet_pos = rect(a+.012, lo+.012, end-.012, lo+.245, .022, 4)
            sheet("KICK PANEL", mat, sheet_pos, side-.005, side+.005)


def _access(b, x, w, h, port):
    # The portal has a side landing. The tractor is entered from the rear deck.
    if port:
        a, end, d, plane = -x+.062, .10, w-.02, SIDE
        hinge, free, sign = a, end-.072, 1
        def xyz(u, z, offset=0):
            return u, d+offset, z
    else:
        a, end, d, plane = -.16, w-.062, -x+.02, FRONT
        hinge, free, sign = a, end-.072, -1
        def xyz(u, z, offset=0):
            return d+offset, u, z
    _glazing(b, plane, a, end, .119, h-.114, d, True)
    pivot = xyz(hinge, .119, sign*.067)
    b.doors["access"] = Door(pivot, "z", 86.)
    for z in (.32, h-.34):
        for i in (-1, 0, 1):
            b.add(tube("HINGE KNUCKLE", GREY, [xyz(hinge, z+i*.043+dz, sign*.067) for dz in (-.02, .02)],
                       .022, 16, node="access" if i == 0 else "body"))
        b.add(tube("HINGE LEAF", GREY, [xyz(hinge, z, sign*.067), xyz(hinge+.024, z, sign*.012)], .013, 12, "access"))
        b.add(tube("HINGE FOOT", GREY, [xyz(hinge, z-.043, sign*.067), xyz(hinge-.023, z-.043)], .012, 12))
        b.add(tube("HINGE PIN", "steel", [xyz(hinge, z+dz, sign*.067) for dz in (-.075, .075)], .009, 12))
    for side in (-1, 1):
        b.add(tube("PULL HANDLE", "black", [xyz(free, z, side*q) for q, z in
                   ((.012, .85), (.08, .85), (.08, 1.07), (.012, 1.07))], .014, 12, "access"))
    b.add(rbox("LOCK", GREY, (.074, .076, .107), xyz(free+.027, .96), .009, 2, "access"))
    b.add(tube("LOCK STRIKER", "steel", [xyz(end+.011, z) for z in (.91, 1.02)], .009, 12))
    # A rotary check on the upper pin limits opening.
    b.add(tube("DOOR CHECK", GREY, [xyz(hinge, z, sign*.067) for z in (h-.185, h-.08)], .036, 20))


def station(b, at, height, port=False):
    """Dimensions measured from the deck. Looking across the portal, ahead in the tractor."""
    q = Bench(b.v)
    x, w, h = (.594, .66, height) if port else (.80, .675, height)
    floor = rect(-x, -w, x, w, .052, 6)
    window = rect(.012, -.54, x-.06, .54, .032, 4)
    q.add(slab("CAB FLOOR", GREY, floor, TOP, .0, .09, .005, (window,) if port else (), 2))
    if port:
        q.add(slab("FLOOR GLASS", "clear", window, TOP, .067, .09, .004))
        for y in (-.48, -.20, .20, .48):
            q.block("HEEL BAR", "steel", (x-.04, .025, .02), (x/2, y, .092), .004)
    q.block("FLOOR MAT", "rubber", (x, 2*w-.1, .012), (-x/2, 0, .096), .004)
    q.block("ROOF", BED, (2*x+.04, 2*w+.035, .10), (.02 if port else 0, 0, h-.05), .04, 4)
    q.block("HEADLINER", "interior", (2*x-.12, 2*w-.115, .034), (0, 0, h-.115), .012)
    for side in (-1, 1):
        for u in (-x+.028, x-.028):
            q.block("CAB POST", BED, (.056, .056, h-.18), (u, side*(w-.028), h/2), .016, 3)
        if side > 0 and port:
            _glazing(q, SIDE, .111, x-.056, .10, h-.104, w-.02)
        else:
            _glazing(q, SIDE, -x+.056, x-.056, .10, h-.104, side*(w-.02))
    _glazing(q, FRONT, -w+.056, w-.056, .10, h-.104, x-.018)
    _glazing(q, FRONT, -w+.056, w-.056 if port else -.171, .10, h-.104, -x+.018)
    _access(q, x, w, h, port)
    _controls(q, x, port)
    q.add(tube("WIPER ARM", "black", [(x, -.35, h-.07), (x+.023, -.35, h-.15), (x+.023, .06, h-.66)], .009, 10))
    q.block("WIPER BLADE", "rubber", (.022, .02, .68), (x+.012, .06, h-.66), .006)
    if not port:
        from ._protection import hot_cab
        hot_cab(q, x, w, h)
    R = axes((0, 1, 0) if port else (1, 0, 0))
    b.add(*(p.moved(R, at) for p in q.out))
    for lamp in q.lamps:
        b.lamps.append(replace(lamp, at=tuple(R@lamp.at+at), aim=tuple(R@lamp.aim)))
    for key, door in q.doors.items():
        b.doors[key] = Door(tuple(R@door.pivot+at), door.how, door.far)
