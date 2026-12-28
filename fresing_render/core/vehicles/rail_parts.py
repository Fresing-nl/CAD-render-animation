"""What rail gear looks like (task 0907a): one axle at the end of a vehicle, from the numbers of ``core/rail_gear.End``.

``draw(bench, end, tag, …)`` draws it raised, as it is on the road, on a place in the bench's own coordinates. Four nodes move: ``rail_f`` (the arm, about
its hinge), ``rail_f_axle`` (the wheelset, rides on the arm), ``rail_f_ram`` (the rams' barrels, about their feet) and ``rail_f_rod`` (their rods, about the
eyes); at the rear ``rail_r`` … Who moves them: ``blender/road_rail.py``.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from .. import rail_gear as G
from .chassis import _steel as S
from .kit import SIDE, Door, circle, plate, rounded, tube

HALF = 1.360 / 2                                # from the middle to a wheel's inner face (EN 13715: 1360 mm between the wheels)
ARM = .505                                      # the middle of an arm, beside the frame's rail
RAMS = .25                                      # the rams stand between the rails
COLOURS = {"yellow": "yellow_hose", "black": "black", "grey": "galv", "vehicle": "body"}        # the arms' colour; "vehicle" follows the paint of the cab
NAMES = {"": "Rail gear", "_axle": "Rail wheels", "_ram": "Rail gear's rams", "_rod": "Rail gear's rods"}


def moving(tag: str) -> dict:
    """What moves, in plain words, for ``Module.moving``."""
    end = {"rail_f": "front", "rail_r": "rear"}[tag]
    return {tag + k: f"{v}, {end}" for k, v in NAMES.items()}


def words(node: str) -> str:
    return {**moving("rail_f"), **moving("rail_r")}.get(node, "Rail gear's beams")


def looks(holes: bool = True) -> tuple:
    """What differs from one real rail gear to the next, as choices of a truck's or a van's thing; ``holes`` = the standard of the wheels."""
    from .spec import Field, Option
    webs = (Option("holes", "With holes", 1), Option("solid", "Closed", 1))
    return (Field("colour", "Colour of the arms", (Option("yellow", "Yellow", 6), Option("black", "Black", 2), Option("grey", "Galvanised", 1), Option("vehicle", "As the vehicle", 2))),
            Field("web", "Rail wheels", webs if holes else webs[::-1]))


def wheel(r: float, close: bool, near: bool, node: str, small: bool = False, holes: bool = True) -> list:
    """The left rail wheel, its middle at (0, 0, 0): tread, flange on the inner side, a web with or without holes, the hub."""
    f, a = r + G.FLANGE, HALF
    tread = [(r - .034, a + .004), (f - .010, a), (f, a + .008), (f - .002, a + .018), (f - .013, a + .027), (r + .003, a + .038), (r + .001, a + .072), (r - .002, a + .118), (r - .009, a + .126), (r - .034, a + .126)]
    if not near:
        return [S.kit.revolve("RAIL WHEEL", "steel", [(r, a), (r, a + .126), (0, a + .126)], 8, "y", 40, node)]
    k = 6 if holes else 0
    at = [(.60 * r * math.cos(q), .60 * r * math.sin(q)) for q in np.arange(k) * 2 * math.pi / 6]
    if not close:                                                                   # from 5 m: one round piece, its holes drawn dark on it
        n = (20 if holes else 22) if small else 32                                                     # many corners round, few steps across: the outline is what one sees
        disc = [(0, a + .074), (r - .034, a + .074), (r - .032, a + .126), (r - .003, a + .126), (r, a + .036), (f, a + .024), (f - .002, a + .004), (0, a + .004)]
        out = [S.kit.revolve("RAIL WHEEL", "steel", disc, n, "y", 40, node)]
        for x, z in at:                                            # one face each: nothing of them is seen from the back
            h = plate("RAIL WHEEL HOLE", "dark", circle(x, z, .13 * r, 5 if small else 9), SIDE, a + .075, a + .077, 0, node)
            out.append(replace(h, T=h.T[h.N[h.T].mean(1)[:, 1] > .9]))
        return out + [S.kit.revolve("RAIL WHEEL HUB", "castiron", [(.36 * r, a + .073), (.27 * r, a + .118), (.24 * r, a + .140), (0, a + .140)], 10 if small else 14, "y", 50, node)]
    n = 30 if small else 44
    out = [S.kit.revolve("RAIL WHEEL", "steel", tread, n, "y", 32, node, closed=True)]
    out.append(plate("RAIL WHEEL WEB", "castiron", circle(0, 0, r - .030, n), SIDE, a + .052, a + .072, 0 if small else .003, node, [circle(x, z, .125 * r, 10 if small else 16) for x, z in at]))
    out.append(S.turned("RAIL WHEEL HUB", "castiron", [(0, a + .02), (.36 * r, a + .02), (.36 * r, a + .085), (.27 * r, a + .118), (.24 * r, a + .150), (0, a + .150)], (0, 0, 0), (0, 1, 0), 28, 30, node))
    c = [(.29 * r * math.cos(q), a + .088, .29 * r * math.sin(q)) for q in np.arange(8) * math.pi / 4]
    return out + [S.bolts("RAIL WHEEL BOLT", "steel", c, (0, 1, 0), .018, .012, node)]


def draw(b, e: G.End, tag: str, at=(0.0, 0.0), carrier: str = "beam", motor: bool = False, paint: str = "yellow_hose", small: bool = False, holes: bool = True) -> None:
    """``at`` = (x, z) of the bench's zero in the vehicle's frame. ``carrier``: "beam" = a cross beam on the bumper's face (it stands wholly outside), "frame" =
    plates down from the frame's rails (under a truck's body). ``motor`` = with a hydraulic motor on each wheel. ``small`` = a van's: fewer
    triangles (its things have a lower limit)."""
    v, w = b.v, e.way
    close, near = v.close, v.near
    n = (14 if small else 20) if close else 9
    H = np.array([e.hinge[0] - at[0], 0.0, e.hinge[1] - at[1]])
    c, s = math.cos(e.up), math.sin(e.up)
    turn = np.array([[w * c, 0, -w * s], [0, w, 0], [s, 0, c]])                       # arm's own (along, across, above) -> here, raised
    here = np.diag([w, w, 1.0])                                                      # outwards, across, up -> here
    fixed, arm, axle, ram, rod = [], [], [], [], []

    def both(L):
        return [*L, *(p.mirrored() for p in L)]
    # ---- the arms: a boss round the hinge, one round the axle, an eye for the ram, joined by a tube
    r0, r1, L = .062, .068, e.arm
    ex, ez = e.eye
    lean = near and not close                                                        # from 5 m: plain bars, the wheels get the triangles
    box, bare = S.kit.rbox, lambda q: [(q, -ARM), (q, ARM)]                          # noqa: E731
    if lean:
        ends = lambda x, rr: S.kit.revolve("RAIL GEAR BOSS", paint, [(0, -.046), (rr, -.046), (rr, .046), (0, .046)], 8, "y", 30).moved(t=(x, ARM, 0))       # noqa: E731
        arm += both([box("RAIL GEAR ARM", paint, (L, .064, .125), (L / 2, ARM, 0), 0, 0), ends(L, r1 + .006), *(() if small else (ends(0, r0 + .008),)),
                     box("RAM EYE", paint, (.07, .075, ez + .06 if ez < .10 else ez + .03), (ex, RAMS, ez / 2 + (.0 if ez < .10 else .010)), 0, 0), box("RAIL BRAKE", "chassis", (.085, .075, .10), (L - .62 * e.r, HALF - .070, .0), 0, 0)])
        arm += [S.kit.revolve("RAIL GEAR TUBE", paint, bare(.048), 8, "y", 60).moved(t=(0.0 if ez > .10 else max(ex - .02, .10), 0, 0)), S.kit.revolve("RAIL AXLE TUBE", "chassis", [(.046, -HALF + .03), (.046, HALF - .03)], 8, "y", 60).moved(t=(L, 0, 0))]
    elif near:
        o = rounded([(-r0, -r0), (.45 * L, -.070), (L - .02, -r1), (L + r1, -r1 * .8), (L + r1, r1 * .8), (L - .02, r1), (.55 * L, .055), (r0, r0 * 1.05), (-r0, r0)], .035, 4 if close else 1)
        side = [S.bracket("RAIL GEAR ARM", paint, o, ARM - .032, ARM + .032, holes=[(.42 * L, .0, .020)] if close else (), bevel=.004 if close else 0),
                S.turned("RAIL GEAR BOSS", paint, [(0, -.045), (r0 + .008, -.045), (r0 + .008, .045), (0, .045)], (0, ARM, 0), (0, ARM + 1, 0), n),
                S.turned("AXLE BOSS", paint, [(0, -.050), (r1 + .006, -.050), (r1 + .006, .050), (0, .050)], (L, ARM, 0), (L, ARM + 1, 0), n)]
        eye = rounded([(-.055, -.02), (.10, -.02), (ex + .035, ez + .010), (ex + .018, ez + .036), (ex - .030, ez + .030)] if ez > .10 else [(ex - .09, .0), (ex + .09, .0), (ex + .030, ez + .030), (ex - .030, ez + .030)], .014, 3 if close else 1)
        for y in (RAMS - .042, RAMS + .042):
            side.append(S.bracket("RAM EYE", paint, eye, y - .008, y + .008))
        side.append(S.turned("RAM PIN", "steel", [(0, -.058), (.017, -.058), (.017, .058), (0, .058)], (ex, RAMS, ez), (ex, RAMS + 1, ez), 12 if close else 6))
        arm += both(side)
        cross = 0.0 if ez > .10 else max(ex - .02, .10)                              # the tube the rams press on
        arm.append(S.turned("RAIL GEAR TUBE", paint, [(0, -ARM), (.048, -ARM), (.048, ARM), (0, ARM)], (cross, 0, 0), (cross, 1, 0), n))
        arm.append(S.turned("RAIL AXLE TUBE", "chassis", [(0, -HALF + .03), (.046, -HALF + .03), (.046, HALF - .03), (0, HALF - .03)], (L, 0, 0), (L, 1, 0), n))
        arm += both([S.rbox("RAIL BRAKE", "chassis", (.085, .075, .10), (L - .62 * e.r, HALF - .070, .0), .010, 3)])
        if close:
            arm += both([S.bolts("RAIL GEAR BOLT", "steel", [(q, ARM + .032, 0) for q in (.24 * L, .60 * L)], (0, 1, 0), .022, .014),
                         S.hose("BRAKE HOSE", "rubber", [(.02, ARM + .05, .05), (.35 * L, ARM + .055, .075), (.8 * L, ARM + .05, .070), (L - .62 * e.r, HALF - .070, .055)], .007),
                         S.rbox("GREASE NIPPLE", "steel", (.012, .012, .022), (0, ARM, r0 + .018), .003, 1)])
    else:
        arm += both([S.kit.rbox("RAIL GEAR ARM", paint, (L + .12, .064, .13), (L / 2, ARM, 0), 0, 0)])
    # ---- the wheels, their brake discs, motors
    left = wheel(e.r, close, near, "body", small, holes)
    if lean and small:
        pass
    elif lean:
        left.append(S.kit.revolve("RAIL BRAKE DISC", "disc", [(0, -.009), (.70 * e.r, -.009), (.70 * e.r, .009), (0, .009)], 10, "y", 30).moved(t=(0, HALF - .070, 0)))
    elif near:
        left.append(S.turned("RAIL BRAKE DISC", "disc", [(.05, -.009), (.70 * e.r, -.009), (.70 * e.r, .009), (.05, .009)], (0, HALF - .070, 0), (0, HALF + 1, 0), 20 if small else 32))
    if near and motor:
        arm += both([S.turned("RAIL MOTOR", "chassis", [(0, 0), (.085, 0), (.085, .09), (.060, .11), (.060, .15), (0, .15)], (L, HALF - .03, 0), (L, HALF - 1, 0), n)])
    axle += both(left)
    # ---- the rams: barrels on the vehicle, rods on the arm
    foot = np.array([(e.foot[0] - e.hinge[0]) * w, 0.0, e.foot[1] - e.hinge[1]])
    here_eye = np.array([ex * c - ez * s, 0.0, ex * s + ez * c])
    d = here_eye - foot
    D = float(np.linalg.norm(d))
    d /= D
    out = D - .055                                                                   # the barrel ends there
    if lean:
        y = np.array([0, RAMS, 0])
        ram += both([tube("RAIL RAM", "black", [foot + y - .02 * d, foot + y + out * d], .036, 8)])
        rod += both([tube("RAIL RAM ROD", "chrome", [here_eye + y - (D - .045) * d, here_eye + y], .017, 5)])
    elif near:
        y = np.array([0, RAMS, 0])
        ram += both([S.turned("RAIL RAM", "black", [(0, -.030), (.030, -.030), (.036, .0), (.036, .03), (.034, .035), (.034, out - .03), (.039, out - .028), (.039, out), (.018, out + .004), (0, out + .004)], foot + y, foot + y + d, 30)])
        rod += both([S.turned("RAIL RAM ROD", "chrome", [(0, .045 - D), (.017, .045 - D), (.017, -.030), (0, -.030)], here_eye + y, here_eye + y + d, 14 if close else 6),
                     S.turned("RAIL RAM ROD EYE", "steel", [(0, -.024), (.031, -.024), (.031, .024), (0, .024)], here_eye + y, here_eye + y + [0, 1, 0], 16 if close else 7)])
    # ---- what holds it
    if carrier == "beam":
        z1 = foot[2]
        if near:
            fixed.append(S.rbox("RAIL GEAR BEAM", "chassis", (.085, 1.22, .12), (-.065, 0, .075), .010, 3 if close else 1))
        if near:
            o = rounded([(-.105, .0), (-.03, -.070), (.055, -.055), (.062, .035), (-.02, .15), (-.105, .15)], .02, 3 if close else 1)
            fixed += both([S.bracket("HINGE PLATE", "chassis", o, q - .010, q + .010) for q in (ARM - .060, ARM + .060)])
            fixed += both([S.turned("HINGE PIN", "steel", [(0, -.080), (.026, -.080), (.026, .080), (0, .080)], (0, ARM, 0), (0, ARM + 1, 0), 14 if close else 6)])
            up = rounded([(-.105, .10), (-.03, .10), (foot[0] + .032, z1 + .032), (foot[0] - .032, z1 + .032), (-.105, z1 - .04)], .012, 3 if close else 1)
            fixed += both([S.bracket("RAM POST", "chassis", up, q - .007, q + .007) for q in (RAMS - .050, RAMS + .050)])
            fixed += both([S.rbox("GEAR CARRIER", "chassis", (.34, .09, .10), (-.26, .40, .075), .008, 1)])      # back through the bumper to the frame
            if close:
                fixed += both([S.turned("RAM PIN", "steel", [(0, -.064), (.015, -.064), (.015, .064), (0, .064)], foot + [0, RAMS, 0], foot + [0, RAMS + 1, 0], 12)])
                fixed += both([S.bolts("BEAM BOLT", "steel", [(-.022, ARM + q, .075 + k) for q in (-.10, .085) for k in (-.035, .035)], (1, 0, 0), .024, .016)])
    else:
        top = at[1] - e.hinge[1] - .02                                               # the frame's rail, 0.27 m high, its outside at 0.425
        if near:
            o = rounded([(-.13, top), (.13, top), (.13, top - .24), (.070, -.050), (.0, -.078), (-.070, -.050), (-.13, top - .24)], .03, 4 if close else 1)
            fixed += both([S.bracket("HINGE PLATE", "chassis", o, .428, .442, holes=[(0, top - .30, .034)] if close and top > .40 else ()),
                           S.turned("HINGE PIN", "steel", [(0, .40), (.028, .40), (.028, ARM + .060), (0, ARM + .060)], (0, 0, 0), (0, 1, 0), 14 if close else 6)])
            fixed.append(S.rbox("RAIL GEAR BEAM", "chassis", (.10, .85, .09), (foot[0] - .02, 0, top - .30), .008, 1))
            fixed += both([S.bracket("RAM POST", "chassis", rounded([(foot[0] - .07, top - .27), (foot[0] + .05, top - .27), (foot[0] + .032, foot[2] - .032), (foot[0] - .032, foot[2] - .032)], .010, 2 if close else 1), q - .007, q + .007) for q in (RAMS - .050, RAMS + .050)])
            if close:
                fixed += both([S.turned("RAM PIN", "steel", [(0, -.064), (.015, -.064), (.015, .064), (0, .064)], foot + [0, RAMS, 0], foot + [0, RAMS + 1, 0], 12)])
                fixed += both([S.bolts("HINGE PLATE BOLT", "steel", [(q, .442, top - k) for q in (-.09, 0, .09) for k in (.05, .19)], (0, 1, 0), .024, .016)])
    # ---- everything to its place, the moving pieces to their nodes
    hub, eye_, ft = H + turn @ [L, 0, 0], H + here @ here_eye, H + here @ foot
    b.add(*(p.moved(here, H) for p in fixed), *(p.moved(turn, H, node=tag) for p in arm), *(p.moved(turn, hub, node=tag + "_axle") for p in axle),
          *(p.moved(here, H, node=tag + "_ram") for p in ram), *(p.moved(here, H, node=tag + "_rod") for p in rod))
    t3 = lambda q: tuple(round(float(x), 5) for x in q)                              # noqa: E731
    b.doors[tag] = Door(t3(H), "y", -70.0 * w)
    b.doors[tag + "_axle"] = Door(t3(hub), "y", 360.0, on=tag)
    if near:
        b.doors[tag + "_ram"], b.doors[tag + "_rod"] = Door(t3(ft), "y", -30.0 * w), Door(t3(eye_), "y", -30.0 * w)
    b.boxes += [((2 * e.r, 1.62, 2 * e.r), t3(hub))]
