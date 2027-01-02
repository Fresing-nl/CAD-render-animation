"""A straddle carrier for containers (task 0889e): it drives over a row of boxes with one between its legs, and sets it on one, two or three others.

Sizes from a maker's sheet (``tasks/0889/REF-heavy.md`` part 3): 3.47 m between the legs, 7.7 m between its outer wheels, lifts to 9.1 or 12.0 m.
"""
from __future__ import annotations

import numpy as np

from . import _wheels                                                                         # noqa: F401 – brings the wheel set
from ._loads import FT
from ._steel import BED, GREY, STEEL, Bench, badge, block_of_sheaves, cab, engine_house, girder, gusset, joint, ladder, lettering, railing, revolve, tube, walkway, winch
from ._straddle import CRAB, RADIUS, Corner, Number, Straddle, machine, one, shape, wheels_field

BOX = {"normal": 2.591, "high": 2.896}
OVER = {"one": (6.2, 9.6, 63), "two": (9.1, 12.5, 69), "three": (12.0, 15.7, 72)}          # lifts to, high, own weight
CLEAR, SIDE_WIDE, XS = 3.47, .70, (0.0, -2.0, -5.7, -7.7)
R, TW = .75, .43
REEVE = (1.75, .62)                                              # where the ropes come down on the spreader


class Layout(Straddle):
    limit = 55.0

    def work(self, got):
        lifts, high, self.own = OVER[got["over"]]
        self.lifts = lifts
        y = self.y = CLEAR / 2 + SIDE_WIDE / 2
        self.zt = zt = lifts + 1.70                              # the middle of the top girders
        self.x0, self.x1, self.wide, self.high = -9.0, 1.3, 2 * y + SIDE_WIDE + .60, high
        for i, x in enumerate(XS):
            for s in (1, -1):
                self.corners.append(Corner(f"corner_{i + 1}{'l' if s > 0 else 'r'}", x, s * y, s))
        self.stand(got, dict(r=R, w=TW, n=1, gap=0.0, ring=2 * R + .36, rr=.30, solid=0, guard=0), driven=lambda c: c.x in XS[1:3])
        self.put("straddle_cab", "cab", (.52, -(y + .02), zt - 2.75))
        box, high_ = got["load"], BOX[got.get("box_high", "normal")]
        ft = {"box20": 20, "box40": 40}.get(box, round(got.get("spreader") or 40) if got.get("spreader") in (20, 30, 40) else 40)
        got["spreader"] = ft
        tall = high_ if box != "none" else 0.0
        lift = got["lift"] if got["lift"] is not None else (.60 if box != "none" else round(lifts - 1.0, 1))
        most = lifts - tall
        if lift > most + 1e-6:
            self.clash(f"It lifts to {lifts:g} m: with this box {most:.1f} m under it" if tall else f"It lifts to {lifts:g} m", "lift", "over", "load")
            lift = most
        got["lift"] = round(lift, 3)
        z, mid = lift + tall, (XS[0] + XS[-1]) / 2
        self.middle_x = mid
        zu = zt - .13                                             # the upper sheaves hang between the top girders: room for the lower ones at the top
        self.moves("hoist", (mid, 0, z), "z", -(z - (tall if box != "none" else .30)), lifts - z)
        self.moves("rope", (mid, 0, zu), "z", 0, 0)
        self.put("spreader", "hoist", (mid, 0, z), node="hoist", ft=ft, reeve=REEVE)
        zs = z + .42 + .75
        P = [(x, y_ + e, x, y_ + e) for x in (REEVE[0], -REEVE[0]) for y_ in (REEVE[1], -REEVE[1]) for e in (-.24, -.14, .14, .24)]
        P = [(a, b_, c, y0 + np.sign(b_ - y0) * .19) for (a, b_, c, _d), y0 in zip(P, [q for x in (1, 1) for q in (REEVE[1],) * 4 + (-REEVE[1],) * 4])]
        self.put("straddle_frame", "frame", (0, 0, 0), y=y, zt=zt, drop=round(zu-zs, 4), lifts=lifts, over={"one": 1, "two": 2, "three": 3}[got["over"]])
        self.put("ropes", "rope", (mid, 0, zu), node="rope", reeve=REEVE, p=tuple(tuple(map(float, q)) for q in P), long=round(zu - zs, 4), r=.012)
        if box != "none":
            self.put("box", "load", (mid, 0, lift), node="hoist", ft=ft, high=high_, mat={"red": "red_hose", "green": "mark_green", "grey": "panel_grey"}[got.get("box_look", "red")])
            self.size_box = FT[ft], high_


def frame(v, d):
    b = Bench(v)
    y, zt, w = d.y, d.zt, .44
    zr = 2 * R + .36
    zb = zr + .10 + .24                                          # the wheel beam's middle
    legs = (-1.0, -6.7)
    xm = (XS[0] + XS[-1]) / 2
    for s in (1, -1):
        # Keep the inner flange at W1/2. Leave space outside for the supply duct.
        beam_y, beam_w = (s*(y-.025), .59) if v.full else (s*y, .62)
        girder(b, "WHEEL BEAM", (.62, beam_y, zb), (-8.32, beam_y, zb), (beam_w, .48), ribs=9)
        for x in XS:
            if v.near:
                b.add(revolve("RING SEAT", BED, [(0, zr + .12), (.28, zr + .12), (.33, zr), (0, zr)], v.pick(30, 14, 8), "z").moved(t=(x, s * y, 0)))
            if v.full:
                boot = [(.128 if i % 2 else .104, zb+.32+.021*i) for i in range(15)]
                b.add(revolve("SPRING BOOT", "rubber", boot, 24, "z").moved(t=(x, s*y, 0)))
                b.add(tube("SPRING PISTON", "chrome", [(x, s*y, h) for h in (zr+.02, zb+.33)], .062, 20))
                b.add(tube("STEERING MOTOR", GREY, [(x, s*y, h) for h in (zr, zr+.11)], .216, 24))
                b.add(tube("STEERING INLET", "black", [(x, s*y, zr+.05), (x, s*2.35, zr+.05)], .021))
            if v.close:                                          # the spring of each wheel, seen on the outside
                b.add(revolve("SPRING CYLINDER", GREY, [(0, .52), (.085, .52), (.095, .50), (.095, .06), (.12, .05), (.12, 0), (0, 0)], 20, "z").moved(t=(x, s * y, zb + .24)))
        if v.near and not v.full:                                # the rod that steers all four together, and its cylinder
            yo = s * (y + .36)
            b.add(tube("STEER ROD", STEEL, [(XS[0] - .1, yo, zr + .03), (XS[-1] + .1, yo, zr + .03)], .032, v.pick(12, 6, 4)))
            b.add(tube("STEER CYLINDER", GREY, [(xm - .7, yo, zr + .03), (xm + .55, yo, zr + .03)], .065, v.pick(16, 8, 5)))
            for x in XS:
                b.block("STEER LEVER", GREY, (.12, .30, .05), (x - .05, s * (y + .25), zr + .03), 0, 0)
        for x in legs:
            girder(b, "LEG", (x, s * y, zb + .22), (x, s * y, zt - .28), (.92, .50), (.78, .46), up=(0, 1, 0), ribs=5 + 2 * d.over)
            for z in ((zb + zt) / 2, ):
                joint(b, (x, s * y, z), (0, 0, 1), (.85, .48), up=(0, 1, 0))
            for a in (1, -1):
                gusset(b, (x + a * .46, s * y, zb + .24), (a, 0, 0), (0, 0, 1), .55)
                gusset(b, (x + a * .39, s * y, zt - .30), (a, 0, 0), (0, 0, -1), .39 if v.full and x == legs[0] and s < 0 and a > 0 else .75)
            if v.near:                                           # the rail the spreader runs along, on the inside
                b.block("GUIDE RAIL", STEEL, (.10, .06, zt - zb - 1.0), (x, s * (y - .27), (zt + zb) / 2 + .1), 0, 0)
        girder(b, "TOP GIRDER", (.95, s * y, zt), (-8.55, s * y, zt), (w, .60), ribs=9)
        if d.over == 3:                                          # the tall one has a tie half way
            girder(b, "TIE", (legs[0] - .4, s * y, zb + (zt - zb) * .45), (legs[1] + .4, s * y, zb + (zt - zb) * .45), (.26, .34), ribs=3)
    for x in (*legs, -3.85):
        girder(b, "CROSS GIRDER", (x, y - w / 2 + .01, zt), (x, -y + w / 2 - .01, zt), (.50 if x != -3.85 else .34, .58), ribs=3, far=x != -3.85)
        for s in (1, -1):
            if x != -3.85:
                joint(b, (x, s * (y - w / 2 - .30), zt), (0, 1, 0), (.50, .58))
    for x in (.70, -8.30):
        girder(b, "END GIRDER", (x, y - w / 2 + .01, zt + .06), (x, -y + w / 2 - .01, zt + .06), (.28, .40), ribs=2, far=False)
    z = zt + .33
    # on top: winches in the middle, engine house at the rear, a cooler in front, walkways with railings round it
    for x in (REEVE[0], -REEVE[0]):
        for q in (REEVE[1], -REEVE[1]):                         # the upper sheaves
            for e in (-.19, .19):
                if v.near and not v.full:
                    block_of_sheaves(b, (xm + x, q + e, zt - .03), .17, 1, .10, axis="x")
            b.block("SHEAVE BEAM", GREY, (.22, .70, .16), (xm + x, q, zt + .24), 0, 0)
    b.block("WINCH BED", GREY, (3.6, 1.5, .10), (xm + .2, 0, z + .05), 0, 0)
    winch(b, (xm + .55, .38, z + .52), .30, 1.35, "x")
    winch(b, (xm - .55, -.38, z + .52), .30, 1.35, "x")
    if v.full:
        from ._diesel import package
        package(b, (-7., 0, z+.02), 2.70, 2.30, 1.18, port=True)
    else:
        engine_house(b, -8.35, -5.65, -1.15, 1.15, z + .02, z + 1.40, doors=4)
    if v.full:
        from ._service import reeving, switchboard
        from ._pantograph import supply
        reeving(b, z, REEVE)
        supply(b, d)
        switchboard(b, z)
    else:
        b.block("CABINET", "panel_grey", (.95, 1.9, 1.15), (-.35, .12, z + .60), .02 if v.close else 0, 1)
    if v.near and not v.full:
        for k in (-1, 0, 1):
            b.block("CABINET DOOR", "panel_grey", (.02, .58, 1.0), (.135, .12 + k * .62, z + .60), .006 if v.close else 0, 1)
            b.block("CABINET LATCH", "black", (.02, .03, .14), (.15, .12 + k * .62 + .22, z + .60), 0, 0)
    e = y + .30
    for s in (1, -1):
        if v.full:
            from ._service import deck
            deck(b, s, y, z)
            continue
        walkway(b, -8.6, 1.0, s * (e - .30) - .38, s * (e - .30) + .38, z)
        if v.near:
            railing(b, [(1.0, s * (e + .06), z), (-8.6, s * (e + .06), z)] if s > 0 else [(-6.2, s * (e + .06), z), (1.0, s * (e + .06), z)])
    walkway(b, .30, 1.02, -e + .70, e - .70, z)
    if v.near and not v.full:
        railing(b, [(1.0, e + .06, z), (1.0, -e - .06, z)])
        railing(b, [(-8.6, e + .06, z), (-8.6, -e - .06, z)])
    if not v.full:
        ladder(b, (legs[1] - .72, -y, zb + .28), z, (1, 0, 0))        # up the rear right leg, from a step on the wheel beam
    if v.near:
        # Between the two middle wheels a climber stays clear of the turning forks.
        step = -4.60 if v.full else legs[1]-.72
        edge = -y-(.32 if v.full else .33)
        b.add(tube("STEP", "yellow_hose", [(step-.2, edge, zb), (step-.2, edge, .55),
                   (step+.2, edge, .55), (step+.2, edge, zb)], .02, 7))
        for q in (.55, .85, 1.15, 1.45, 1.75):
            b.block("STEP", "yellow_hose", (.40, .06, .03), (step, edge, q), 0, 0)
    for x in (() if v.full else (.02, 1.02)):                                        # the arms the cab hangs on
        b.block("CAB ARM", BED, (.12, .16, .62), (x, -y, zt - .55), .01 if v.close else 0, 1)
    # words, lamps, stripes
    for s in (1, -1):
        badge(b, (-3.85, s * (y + w / 2 + .012), zt), (0, s, 0), .42)
        for x in legs:
            lettering(b, "40t", (x, s * (y + .262), zb + 1.35), (0, s, 0), .24, board=True)
        for x, a in ((.62, 1), (-8.32, -1)):
            for i in range(4):
                b.block("CORNER STRIPE", "yellow_hose" if i % 2 else "black", (.012, .155, .47), (x + a * .004, s * y - .31 + .155 * (i + .5), zb), 0, 0) if v.near else None
            b.lamp("WORK LAMP", f"work_{'f' if a > 0 else 'r'}{'l' if s > 0 else 'r'}", "work", (.12, .24, .18), (x + a * .30, s * y, zt - .42), (.6 * a, 0, -.8), .02, "white_lamp")
        b.lamp("DRIVING LAMP", f"dipped_{'l' if s > 0 else 'r'}", "work", (.08, .22, .14), (.72, s * y, zb + .12), (1, 0, -.15), .02, "white_lamp")
        b.lamp("TAIL LAMP", f"tail_{'l' if s > 0 else 'r'}", "tail", (.04, .20, .10), (-8.36, s * y, zb + .14), (-1, 0, 0), .01, "lens_red")
        b.lamp("BEACON", f"beacon_{'l' if s > 0 else 'r'}", "beacon", (.13, .13, .17), (.92 if s > 0 else -8.5, s * y, z + (1.285 if v.full else 1.22)), (1, 0, 0), .05, "lens_amber")
    if v.full:
        from ._service import portal, lamps
        portal(b, d, z)
        lamps(b)
    return b.done()


def the_cab(v, d):
    b = Bench(v)
    if v.full:
        from ._operator import station
        station(b, (.38, .264, 0.), 2.18, port=True)
        return b.done()
    cab(b, (0, 0, 0), (1.18, 1.62, 2.18), (0, 1, 0), side=1)
    return b.done()


shape("straddle_frame", "Frame", frame, full=True)
shape("straddle_cab", "Cab", the_cab, full=True)

_F = (one("over", "It sets a box on", "Size", ("two", "Two others, lifts to 9.1 m", 4), ("three", "Three others, lifts to 12 m", 3), ("one", "One other, lifts to 6.2 m", 1)),
      one("load", "It carries", "What hangs in it", ("box40", "A 40-foot container", 5), ("box20", "A 20-foot container", 3), ("none", "Nothing", 2)))
_BOX = (one("box_high", "Container", "What hangs in it", ("normal", "2.59 m high", 3), ("high", "2.90 m high", 2)), one("box_look", "Its colour", "What hangs in it", ("red", "Red", 2), ("green", "Green", 1), ("grey", "Grey", 1)))
_NONE = (Number("spreader", "Spreader set to", 20, 40, 10, "feet", True, "What hangs in it"),)
_LIFT = Number("lift", "Height under it", 0.0, 12.0, .1, "m", True, "What hangs in it")
_W = wheels_field("straight", "left", "right", "crab")


def fields(sp):
    more = (RADIUS,) if sp.get("wheels") in ("left", "right") else (CRAB,) if sp.get("wheels") == "crab" else ()
    return (*_F, *(_NONE if sp.get("load") == "none" else _BOX), _LIFT, _W, *more)


KIND, DESIGN_, FRAME = machine("straddle_container", "Straddle carrier for containers", "Drives over rows of containers and stacks them up to four high", Layout, fields,
                               lambda lay: f"Straddle carrier, one over {lay.got['over']}", "RAL 2004", order=("box_look", "crab", "radius", "lift", "spreader", "box_high", "wheels", "load", "over"), lead=("over", "load"))
FRAME.full = True
KINDS = (KIND,)
DESIGNS = (DESIGN_,)
