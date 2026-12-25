"""What sits at the frame's rear end (task 0883e; the tail lift is 0883g's, still plain). x = 0 the end of the frame, z = 0 its upper edge."""
from __future__ import annotations

import numpy as np

from ..kit import bar, circle, plate, revolve, rounded, tube
from ..parts import facing, lamp_box, number_plate, round_lamp, tagged
from ..truck_frame import Thing
from . import _steel as S
from ._steel import rbox
from ._kit import Bench

FRONT = np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]])

FOUR = ((.62, "stop.L", "stop", "lens_red", ""), (.725, "reverse.L", "reversing", "lens_white", ""), (.83, "tail.L", "tail", "lens_red", ""), (.95, "turn_rear.L", "indicator", "lens_amber", "left"))


def lights(style):
    def make(v):
        """The lamps on arms of their own with large holes in them, the number plate with its lamp between, reflectors, the socket for a trailer."""
        b, z, L, lamps, c = Bench(v), .70 - v.frame_z, [], [], v.close
        x0 = -.012                                                    # the arms' face
        if v.near:
            holes = [circle(y, z, .036, 14 if c else 8) for y in ((.545, .44) if style == "round" else (.50,))] if c else ()
            o = rounded([(.33, z - .075), (1.03, z - .062), (1.03, z + .062), (.42, z + .075), (.42, -.10), (.33, -.10)], .015, 3 if c else 1)
            L += [plate("REAR LAMP ARM", "chassis", o, FRONT, x0, x0 + .006, holes=holes), rbox("REAR LAMP ARM EDGE", "chassis", (.030, .60, .005), (x0 + .018, .73, z + .066), 0, 0), rbox("REAR LAMP ARM EDGE", "chassis", (.030, .68, .005), (x0 + .018, .69, z - .070), 0, 0)]
            if c:
                L += [S.bolts("REAR LAMP ARM BOLT", "chassis", [(x0, .375, q) for q in (-.13, -.19, -.25)], (-1, 0, 0), .020, .013), S.hose("LAMP CABLE", "black", [(.03, .80, z), (.05, .60, z + .03), (.05, .46, z + .05), (.05, .385, -.12)], .007)]
        else:
            b.block("REAR BEAM", "chassis", (.03, 2.1, .14), (0, 0, z), 0, 0)
        if style == "round":
            for y, nm, kind, mat, fn in FOUR:                         # each lamp a cup of its own behind a domed glass, in a rubber ring
                n = v.pick(28, 12, 6)
                p = tagged(facing(revolve("REAR LAMP", mat, ([(0, .024), (.024, .021), (.040, .011), (.045, -.004), (.045, -.012)] if v.near else [(0, .020), (.046, -.012)])[::-1], n, "x", 50), -1), nm, "face")
                L.append(p.moved(np.diag([-1., -1., 1.]), (-.066, y, z)))
                L.append(S.turned("REAR LAMP RING", "rubber", [(.046, 0), (.047, -.006), (.054, -.004), (.058, .004), (.058, .016), (.052, .020), (.050, .046), (0, .050)], (-.070, y, z), (9, y, z), n) if v.near else rbox("REAR LAMP CUP", "black", (.03, .10, .10), (-.04, y, z), 0, 0))
                if c:
                    L += [S.turned("REAR LAMP LENS RING", mat, [(r, 0), (r + .002, -.0016), (r + .004, 0)], (-.066 - h, y, z), (9, y, z), n) for r, h in ((.012, .0235), (.026, .0205))]
                lamps.append(round_lamp(nm, kind, (-.066, y, z), .045, -1, function=fn))
        else:
            o = rounded([(.585, z - .075), (1.015, z - .068), (1.015, z + .068), (.585, z + .075)], .022, 4 if c else 1)
            L.append(plate("REAR LAMP HOUSING", "black", o, FRONT, -.080, -.012, .006 if c else 0))
            if v.near:
                L.append(plate("REAR LAMP RIM", "black", o, FRONT, -.094, -.079, .004 if c else 0, holes=[rounded([(y - .049, z - .054), (y + .049, z - .054), (y + .049, z + .054), (y - .049, z + .054)], .010 if c else 0, 3 if c else 0) for y, *_ in FOUR]))
            for y, nm, kind, mat, fn in FOUR:
                p, q = lamp_box("REAR LAMP", nm, kind, (.010, .094, .104), (-.0825, y, z), (-1, 0, 0), .003 if c else 0, mat, function=fn)
                L.append(p), lamps.append(q)
                if c:                                                 # behind the glass: rows of light, standing out
                    L += [tagged(rbox("REAR LAMP LINE", mat, (.004, .080, .006), (-.0885, y, z + d), .0015, 1), nm, "face") for d in np.linspace(-.036, .036, 5)]
        p, q = lamp_box("REAR REFLECTOR", "reflex.L", "reflector_red", (.010, .10, .05), (-.022, .90, z - .105), (-1, 0, 0), .004 if c else 0)
        if v.near:
            L.append(rbox("REFLECTOR HOLDER", "chassis", (.005, .115, .10), (-.014, .90, z - .090), 0, 0))
        b.pair([*L, p], [*lamps, q])
        b.lamp("REAR FOG LAMP", "rear_fog", "rear_fog", (.03, .11, .08), (-.045, .46, z), (-1, 0, 0))
        b.add(*number_plate(np.array([-.035, 0.0, z]), np.array([-1.0, 0, 0])), rbox("PLATE LAMP", "black", (.05, .20, .03), (-.055, 0, z + .075), .008, 1))
        if v.near:
            b.add(rbox("PLATE HOLDER", "chassis", (.012, .56, .150), (-.026, 0, z), .006, 1), *[rbox("PLATE HOLDER ARM", "chassis", (.005, .04, -.06 - z), (-.018, s * .22, (z - .06) / 2), 0, 0) for s in (1, -1)])
            b.lamp("PLATE LAMP", "plate", "plate", (.014, .10, .006), (-.06, 0, z + .058), (0, 0, -1), .002, "white_lamp")
        b.boxes = [((.10, 2.1, .16), (-.03, 0, z))]
        return b.done()
    return make


def underrun(v):
    """The underrun bar: a closed section on two folding arms, end caps, slanting stripes that shine back."""
    b, d, c = Bench(v), -v.frame_z, v.close
    z = .50 + d
    b.boxes = [((.10, 2.36, .12), (.12, 0, z))]
    if not v.near:
        b.block("UNDERRUN BAR", "chassis", (.10, 2.36, .12), (.12, 0, z), 0, 0)
        return b.done()
    sec = rounded([(-.040, -.060), (.040, -.060), (.040, .060), (-.040, .060)], .012, 3 if c else 1)
    b.add(bar("UNDERRUN BAR", "chassis", [(.11, 1.17, z), (.11, -1.17, z)], sec, [1.0, 0, 0], angle=30))
    side = []
    if c:
        side += [rbox("UNDERRUN CAP", "black", (.086, .014, .126), (.11, 1.176, z), .006, 1), rbox("STRIPE BOARD", "plate_white", (.002, .56, .085), (.0692, .84, z), 0, 0)]
        for k in range(4):
            y = .60 + .14 * k
            side.append(plate("STRIPE", "lens_red", [(y, z - .042), (y + .07, z - .042), (y + .070 + .05, z + .042), (y + .05, z + .042)], FRONT, .0676, .0686))
    o = rounded([(.10, z + .055), (.19, z + .055), (.24, -.12), (.24, -.03), (.10, -.03)], .015, 2)
    side += [S.bracket("UNDERRUN ARM", "chassis", o, .433, .441, holes=[(.17, -.10, .020), (.16, z + .19, .028)] if c else ()), rbox("UNDERRUN ARM", "chassis", (.006, .07, -.04 - z), (.103, .470, (z - .0) / 2), 0, 0), rbox("UNDERRUN SHOE", "chassis", (.10, .10, .010), (.13, .47, z + .064), .002, 1)]
    if c:
        side += [S.bolts("FRAME BOLT", "chassis", [(x, .441, q) for x in (.13, .21) for q in (-.055, -.11)], (0, 1, 0), .024, .015), S.bolts("UNDERRUN BOLT", "steel", [(.13, .47 + q, z + .068) for q in (-.03, .03)], (0, 0, 1), .018, .012)]
    b.pair(side)
    return b.done()


def drawbar(low):
    def make(v):
        """A drawbar coupling: the plate, the housing with its spring, the funnel mouth, the pin with its lever – in the end member, or on a frame under it."""
        b, c = Bench(v), v.close
        z = -.41 if low else -.135
        if not v.near:
            b.block("TOW COUPLING", "castiron", (.24, .30, .22), (-.14, 0, z), .04, 1)
            return b.done()
        n = 24 if c else 12
        if low:                                                       # the frame it hangs in
            b.pair([S.bracket("DRAWBAR FRAME", "chassis", rounded([(.01, -.26), (.36, -.26), (.30, z - .10), (.01, z - .10)], .03, 2), .300, .312, holes=[(.16, z + .02, .045)] if c else ()), rbox("DRAWBAR FRAME", "chassis", (.34, .12, .010), (.18, .35, -.268), .002, 1)])
            b.add(plate("DRAWBAR BEAM", "chassis", rounded([(-.33, z - .11), (.33, z - .11), (.33, z + .12), (-.33, z + .12)], .02, 2), FRONT, .0, .014, holes=[circle(s * .23, z, .035, 14) for s in (1, -1)] if c else ()))
        b.add(plate("DRAWBAR PLATE", "castiron", rounded([(-.105, z - .085), (.105, z - .085), (.105, z + .085), (-.105, z + .085)], .025, 3), FRONT, -.022, -.002, .003))
        if c:
            b.add(S.bolts("DRAWBAR BOLT", "steel", [(-.022, s * .080, z + q * .060) for s in (1, -1) for q in (1, -1)], (-1, 0, 0), .030, .020))
        b.add(S.turned("TOW COUPLING", "castiron", [(0, 0), (.062, 0), (.062, .035), (.052, .05), (.052, .085), (0, .085)], (-.020, 0, z), (-9, 0, z), n), rbox("TOW COUPLING", "castiron", (.13, .115, .17), (-.150, 0, z + .010), .020, 2 if c else 1))
        R = lambda hy, hz: S.ring(hy, hz, 2.8, n, 0, z)                                               # noqa: E731 – the mouth: a funnel, open and hollow
        b.add(S.loft("TOW COUPLING MOUTH", "castiron", [(-.195, R(.062, .050)), (-.215, R(.075, .058)), (-.290, R(.165, .110)), (-.300, R(.172, .116)), (-.302, R(.166, .110)), (-.292, R(.156, .102)), (-.220, R(.062, .046)), (-.205, R(.050, .036))], angle=35, caps=False), rbox("TOW COUPLING THROAT", "dark", (.004, .11, .085), (-.216, 0, z), 0, 0),
              S.turned("TOW PIN", "steel", [(0, 0), (.022, .004), (.025, .02), (.025, .19), (0, .19)], (-.225, 0, z - .095), (-.225, 0, 9), 14 if c else 7), S.turned("TOW COUPLING HEAD", "castiron", [(.040, 0), (.046, .01), (.046, .055), (.030, .075), (0, .078)], (-.175, 0, z + .09), (-.175, 0, 9), n))
        b.add(tube("TOW LEVER", "castiron", [(-.175, .03, z + .125), (-.175, .085, z + .135), (-.160, .20, z + .20), (-.160, .24, z + .22)], [.012, .012, .010, .010], 8 if c else 5), S.turned("TOW LEVER GRIP", "red_hose", [(0, 0), (.015, .003), (.015, .075), (0, .08)], (-.160, .215, z + .207), (-.160, .40, z + .305), 10 if c else 6))
        if c:
            b.add(rbox("TOW COUPLING RIB", "castiron", (.10, .010, .06), (-.24, 0, z - .105), .003, 1), rbox("TOW COUPLING SIGN", "stainless", (.05, .002, .03), (-.150, -.0585, z + .03), 0, 0))
        for y, mat in ((-.24, "red_hose"), (-.33, "yellow_hose")):    # beside it the trailer's air and its sockets
            b.add(S.turned("COUPLING HEAD", mat, [(0, 0), (.028, 0), (.036, .008), (.036, .030), (.022, .036), (.022, .05), (0, .05)], (.0, y, -.135 if not low else -.12), (-9, y, -.135 if not low else -.12), n))
        b.add(*[rbox("SOCKET", "black", (.05, .085, .085), (-.028, y, -.135 if not low else -.12), .010, 1) for y in (.24, .34)], *[rbox("SOCKET LID", "black", (.010, .078, .068), (-.058, y, -.118 if not low else -.103), .004, 1) for y in (.24, .34)])
        return b.done()
    return make


def lift(v):
    """A tail lift, folded up against the doors."""
    b, d = Bench(v), -v.frame_z
    b.block("TAIL LIFT PLATE", "alu", (.07, 2.44, 1.65), (-.16, 0, .92), .015, 1, far=True)
    b.pair([rbox("TAIL LIFT ARM", "chassis", (.75, .08, .12), (.20, .55, .55 + d), .015, 1), rbox("TAIL LIFT ARM", "chassis", (.08, .08, 1.0 - .4), (-.12, .55, .82 + d), .015, 1)])
    b.block("UNDERRUN BAR", "chassis", (.10, 2.30, .12), (.02, 0, .47 + d), .015, 1)
    return b.done()


def boards(v):
    """The marker boards of a wide or long load: red and white, slanting."""
    b = Bench(v)
    parts = [rbox("MARKER BOARD", "plate_white", (.02, .42, .42), (-.12, .95, .05), .004, 1)]
    for k in (-.14, 0.0, .14):
        parts.append(rbox("MARKER STRIPE", "lens_red", (.004, .42, .07), (-.132, .95, .05 + k), 0, 0))
    b.pair(parts)
    return b.done()


low = ("frame_z",)
MODULES = (
    Thing("lamps", "Lamps, flat", lights("long"), weight=6, where="rear", asks=low, slots=("lamps",), gives=("lamps",), room=lambda v: .13),
    Thing("lamps_round", "Lamps, round", lights("round"), weight=1, where="rear", asks=low, slots=("lamps",), gives=("lamps",), room=lambda v: .08),
    Thing("underrun", "Underrun bar", underrun, weight=5, where="rear", asks=low, slots=("low",), mass=.05, needs=(("rigid", "A tractor's rear stays free for the trailer"),)),
    Thing("drawbar", "Drawbar coupling, high", drawbar(False), weight=2, where="rear", slots=("middle",), gives=("drawbar",), room=lambda v: .31, mass=.15, needs=(("rigid", "A tractor pulls a semi-trailer, not one with a drawbar"),)),
    Thing("drawbar_low", "Drawbar coupling, low", drawbar(True), weight=1, where="rear", slots=("middle",), gives=("drawbar",), room=lambda v: .31, mass=.20, needs=(("rigid", "A tractor pulls a semi-trailer, not one with a drawbar"),)),
    Thing("tail_lift", "Tail lift", lift, weight=2, where="rear", asks=low, slots=("floor", "low"), room=lambda v: .20, mass=1.0, needs=(("floor", "A tail lift needs a loading floor at the rear"),)),
    Thing("boards_rear", "Marker boards", boards, weight=0, where="rear", slots=("boards",), gives=("marks",), room=lambda v: .15),
)
