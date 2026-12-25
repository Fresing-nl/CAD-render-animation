"""A gantry on tyres (task 0889e): it stands over five to ten rows of containers and a truck lane and stacks them three to six high; with a hook on its trolley
it serves a yard for steel or concrete. Sizes from two makers' sheets (``tasks/0889/REF-heavy.md`` part 3).
"""
from __future__ import annotations

import numpy as np

from . import _wheels                                                                         # noqa: F401 – brings the wheel set
from ._loads import FT
from ._steel import BED, GREY, STEEL, Bench, badge, block_of_sheaves, cab, engine_house, girder, gusset, joint, ladder, lettering, railing, revolve, tube, walkway, winch
from ._straddle import CRAB, RADIUS, Corner, Number, Straddle, machine, one, shape, wheels_field

SPAN = {5: 20.4, 6: 23.6, 7: 26.5, 8: 29.4, 9: 32.3, 10: 35.2}                               # rows across beside the truck lane: from wheel to wheel
BASE, PITCH = 7.2, 2.0                                          # corner to corner (the middles of its two wheels), and between those two
LANE = 4.5
GAUGE = 7.0                                                     # between the two girders
REEVE = (1.75, .62)


def lifts(stack: int) -> float:
    return round(12.3 + 2.9 * (stack - 3), 1)


class Layout(Straddle):
    def work(self, got):
        rows, stack = round(got["rows"] or 6), round(got["stack"] or 5)
        got["rows"], got["stack"] = rows, stack
        hook = got["use"] == "hook"
        S = got["tonnes"] = got.get("tonnes") or 40
        span, H = self.auto("span", SPAN[rows]), lifts(stack)
        self.lifts = H
        twin = got["tyres"] == "sixteen"
        r, tw, gap = (.685, .37, .37 + .42) if twin else (.81, .49, 0.0)
        self.own = round(116 + .85 * (span - 23.6) + 1.8 * (H - 15.2), 0)
        y = self.y = span / 2
        self.x0, self.x1 = -BASE - PITCH / 2 - 1.75, PITCH / 2 + 1.75
        zg = self.zg = round(H + 2.35 + .80, 3)                  # the girders' middle
        self.wide, self.high = round(span + 2.4, 3), round(zg + .80 + 3.0, 3)
        for e, xc in (("f", 0.0), ("r", -BASE)):
            for i in (0, 1):
                for s in (1, -1):
                    self.corners.append(Corner(f"corner_{e}{'l' if s > 0 else 'r'}{i + 1}", xc + (.5 - i) * PITCH, s * y, s))
        ring = 2 * r + .34
        self.stand(got, dict(r=r, w=tw, n=2 if twin else 1, gap=gap, ring=ring, rr=.42, solid=0, guard=0), driven=lambda c: c.node.endswith("1"))
        self.put("gantry_frame", "frame", (0, 0, 0), y=y, zg=zg, ring=ring, rr=.42, r=r, H=H, S=S)
        # --- the trolley
        ends = (-(y - 3.1), y - 3.1)
        ty = got["trolley"] if got["trolley"] is not None else (round(ends[1] - .6, 1) if got["load"] != "none" and not hook else 0.0)
        if not ends[0] - 1e-6 <= ty <= ends[1] + 1e-6:
            self.clash(f"The trolley runs {ends[1]:.1f} m to either side of the middle", "trolley", "span", "rows")
            ty = float(np.clip(ty, *ends))
        got["trolley"] = round(ty, 3)
        mid = self.middle_x = -BASE / 2
        zt = zg + .80 + .12
        self.moves("trolley", (mid, ty, zt), "y", ends[0] - ty, ends[1] - ty)
        self.put("gantry_trolley", "trolley", (mid, ty, zt), node="trolley", hook=hook, S=S)
        if not hook:
            self.put("gantry_cab", "cab", (mid - 2.35, ty - 1.95, zg - .80 - 2.55), node="trolley")
        else:
            self.put("gantry_cab", "cab", (mid - 2.35, ty - 1.95, zg - .80 - 2.55), node="trolley")
        zu = zt + .20
        load, tall, legs = got["load"], 0.0, 0.0
        if not hook:
            ft = {"box20": 20, "box40": 40}.get(load, 40)
            tall = 2.591 if load != "none" else 0.0
        else:
            tall = 1.6 if load != "none" else 0.0
            legs = 3.2 if load != "none" else 0.0
        top = H + (.9 if hook else 0.0)
        lift = got["lift"] if got["lift"] is not None else (3.2 if load != "none" else 7.0)
        most = round(top - tall - legs, 3)
        if lift > most + 1e-6:
            self.clash(f"It lifts to {top:g} m: with this load {most:.1f} m under it", "lift", "stack", "load")
            lift = most
        got["lift"] = round(lift, 3)
        z = lift + tall + legs
        self.moves("hoist", (mid, ty, z), "z", -(z - max(.3, tall + legs)), top - z, on="trolley")
        self.moves("rope", (mid, ty, zu), "z", 0, 0, on="trolley")
        if not hook:
            self.put("spreader", "hoist", (mid, ty, z), node="hoist", ft=ft, reeve=REEVE)
            zs = z + .42 + .75
            P = [(x + e, y_ * 1.45, x + e * .5, y_ + q * .19) for x in (REEVE[0], -REEVE[0]) for y_ in (REEVE[1], -REEVE[1]) for e in (-.12, .12) for q in (1, -1)]
            if load != "none":
                self.put("box", "load", (mid, ty, lift), node="hoist", ft=ft, high=2.591, mat="red_hose")
        else:
            k = (S / 40.0) ** .35
            self.put("yard_hook", "hoist", (mid, ty, z), node="hoist", tonnes=S, axis="y")
            zs = z + 1.40 * k
            P = [(x, (i - 1.5) * .13 * k, x, (i - 1.5) * .13 * k) for x in (.27 * k, -.27 * k) for i in range(4)]
            if load != "none":
                a = 3.0
                self.put("girder", "load", (mid, ty, lift), node="hoist", long=14.0, high=tall)
                self.put("legs", "sling", (mid, ty, z), node="hoist", p=tuple((q * a, s * .30, -legs - .02) for q in (1, -1) for s in (1, -1)))
        self.put("ropes", "rope", (mid, ty, zu), node="rope", p=tuple(tuple(round(float(c), 4) for c in q) for q in P), long=round(zu - zs, 4), r=.013)
        self.size_box = (FT[ft], 2.591) if not hook else None


def frame(v, d):
    b = Bench(v)
    y, zg, xc = d.y, d.zg, (0.0, -BASE)
    g, hg = .72, 1.60
    zs = d.ring + .52                                            # the sill's middle
    xg = (-BASE / 2 + GAUGE / 2, -BASE / 2 - GAUGE / 2)
    c = .008 if v.close else 0
    for s in (1, -1):
        girder(b, "SILL BEAM", (PITCH / 2 + 1.0, s * y, zs), (-BASE - PITCH / 2 - 1.0, s * y, zs), (.70, .84), ribs=11)
        for x0 in xc:
            for i in (.5, -.5):
                x = x0 + i * PITCH
                if v.near:
                    b.add(revolve("RING SEAT", BED, [(0, d.ring + .11), (.40, d.ring + .11), (.45, d.ring), (0, d.ring)], v.pick(34, 14, 8), "z").moved(t=(x, s * y, 0)))
                    b.add(tube("STEER CYLINDER", GREY, [(x - .1, s * (y - .46), d.ring + .22), (x + (.95 if i < 0 else -.95), s * (y - .46), d.ring + .22)], .055, v.pick(14, 7, 5)))
        for x0, x1 in zip(xc, xg):
            foot, head = (x0 - np.sign(x0 + BASE / 2) * .25, s * y, zs + .40), (x1, s * y, zg - hg / 2 + .02)
            girder(b, "LEG", foot, head, (1.05, .62), (.86, .62), up=(0, 1, 0), ribs=9)
            for f in (.06, .52, .95):
                p = np.array(foot) + (np.array(head) - foot) * f
                joint(b, p, np.array(head) - foot, (1.05 - .19 * f, .62), up=(0, 1, 0))
            for a in (1, -1):
                gusset(b, (foot[0] + a * .52, s * y, zs + .42), (a, 0, 0), (0, 0, 1), .8)
            gusset(b, (x1, s * (y - .31), zg - hg / 2), (0, -s, 0), (0, 0, -1), 1.9, .04)
        # a tie high up between the two legs of a side
        zt = zg - hg / 2 - 1.1
        girder(b, "LEG TIE", (xg[0] - .3, s * y, zt), (xg[1] + .3, s * y, zt), (.42, .60), ribs=5)
        for x, a in ((xg[0], -1), (xg[1], 1)):
            gusset(b, (x + a * .42, s * y, zt - .30), (a, 0, 0), (0, 0, -1), 1.0)
    for x, a in zip(xg, (1, -1)):
        girder(b, "MAIN GIRDER", (x, y + 1.0, zg), (x, -y - 1.0, zg), (g, hg), ribs=15)
        for q in (1, -1):
            joint(b, (x, q * (y - 2.3), zg), (0, 1, 0), (g, hg))
        if v.near:                                               # rail, stops, a tray for the cables, a walkway on the outer side
            b.block("TROLLEY RAIL", STEEL, (.075, 2 * y + 1.4, .10), (x, 0, zg + hg / 2 + .05), 0, 0)
            for q in (1, -1):
                b.block("RAIL STOP", "yellow_hose", (.30, .16, .55), (x, q * (y + .65), zg + hg / 2 + .27), c, 1)
        walkway(b, *sorted((x + a * (g / 2 + .03), x + a * (g / 2 + .80))), -y - .9, y + .9, zg + hg / 2 - .30)
        if v.near:
            railing(b, [(x + a * (g / 2 + .78), -y - .9, zg + hg / 2 - .30), (x + a * (g / 2 + .78), y + .9, zg + hg / 2 - .30)], every=1.9)
            for q in np.linspace(-y - .6, y + .6, round(2 * y / 2.4)):
                b.add(tube("WALKWAY BRACKET", BED, [(x + a * g / 2, q, zg + hg / 2 - .95), (x + a * (g / 2 + .74), q, zg + hg / 2 - .38)], .035, 6))
    # power: the engine house on the left sill, the switch room on the right one
    zf = zs - .10
    for s in (1, -1):
        for x in (-BASE / 2 + 1.5, -BASE / 2 - 1.5):
            girder(b, "BRACKET", (x, s * y, zf - .20), (x, s * (y + 1.55), zf - .20), (.20, .24), far=False)
    engine_house(b, -BASE / 2 - 2.05, -BASE / 2 + 2.05, y + .42, y + 1.72, zf - .06, zf + 1.95, doors=5)
    engine_house(b, -BASE / 2 - 1.75, -BASE / 2 + 1.75, -y - 1.60, -y - .42, zf - .06, zf + 2.15, doors=4, exhaust=False, name="SWITCH ROOM")
    # the way up: ladders in flights with a landing between, on the rear left leg's outer side
    levels = np.linspace(zs + .45, zg + hg / 2 - .30, 2 + int((zg - zs) / 6.5))
    for i, (p, q) in enumerate(zip(levels, levels[1:])):
        f = (p - zs - .4) / max(zg - zs, 1)
        x = -BASE + .25 + (xg[1] + BASE - .25) * min(1, f) - .75 - (.0 if i % 2 else .62)
        ladder(b, (x, -(y + .02), p + .02), q, (1, 0, 0) if False else (0, 1, 0), off=.10)
        if i < len(levels) - 2:
            walkway(b, x - .5, x + 1.3, -y - .85, -y + .35, q)
            if v.near:
                railing(b, [(x + 1.3, -y - .85, q), (x - .5, -y - .85, q), (x - .5, -y + .35, q)])
                for e in (-.4, 1.1):
                    b.add(tube("LANDING STRUT", BED, [(x + e, -y - .75, q - .08), (x + .9, -y - .2, q - .95)], .035, 6))
    walkway(b, xg[1] - 1.15, xg[1] - .36, -y - .95, -y - .85, zg + hg / 2 - .30)
    if v.close:                                                  # cables and pipes up a leg and along the sills
        for i in range(3):
            for s in (1, -1):
                b.add(tube("PIPE", STEEL, [(.4, s * (y - .40), zs + .12 + .06 * i), (-BASE - .4, s * (y - .40), zs + .12 + .06 * i)], .016, 7))
        b.add(tube("CABLE DUCT", "galv", [(-BASE + .85, y - .36, zs + .4), (xg[1] + .48, y - .36, zg - hg / 2)], .06, 8))
    # words, lamps, stripes
    for x, look, a in ((xg[0], (1, 0, 0), 1), (xg[1], (-1, 0, 0), -1)):
        lettering(b, f"{d.S:g}t", (x + a * (g / 2 + .002), -a * y * .45, zg - .30), look, .62, board=True)
        badge(b, (x + a * (g / 2 + .045), a * y * .45, zg - .30), look, .80)
    k = 0
    for s in (1, -1):
        for x, a in ((PITCH / 2 + 1.0, 1), (-BASE - PITCH / 2 - 1.0, -1)):
            if v.near:
                for i in range(5):
                    b.block("CORNER STRIPE", "yellow_hose" if i % 2 else "black", (.012, .14, .80), (x + a * .004, s * y - .35 + .14 * (i + .5), zs), 0, 0)
                b.add(revolve("BUFFER", "black", [(0, .30), (.13, .30), (.16, .24), (.12, 0), (0, 0)], v.pick(20, 10, 6), "x").moved(np.diag([a, 1., 1]) if a > 0 else np.diag([-1., -1, 1]), (x, s * y, zs)))
            b.lamp("BEACON", f"beacon_{k}", "beacon", (.14, .14, .18), (x - a * .15, s * (y + .15), zs + .52), (1, 0, 0), .05, "lens_amber")
            k += 1
        for x, a in zip(xg, (1, -1)):
            for q in (.28, .72):
                b.lamp("FLOOD LAMP", f"work_{k}", "work", (.30, .36, .14), (x + a * .15, s * y * q, zg - hg / 2 - .09), (0, -.1 * s, -1) if False else (.05, -.1 * s, -.99), .02, "white_lamp")
                k += 1
    return b.done()


def trolley(v, d):
    """The trolley: its frame on four wheels, winch, motors under a hood; the upper sheaves hang through it. Its zero: the rails' top, the middle."""
    b = Bench(v)
    G, L = GAUGE, 3.1
    c = .01 if v.close else 0
    for y in (L / 2 - .2, -L / 2 + .2):
        girder(b, "TROLLEY BEAM", (G / 2 + .35, y, .42), (-G / 2 - .35, y, .42), (.32, .56), ribs=5)
    for x in (G / 2, -G / 2):
        girder(b, "TROLLEY END", (x, L / 2, .42), (x, -L / 2, .42), (.34, .50), ribs=1)
        for y in (L / 2 - .25, -L / 2 + .25):
            b.add(revolve("TROLLEY WHEEL", STEEL, [(0, .09), (.20, .09), (.24, .08), (.24, .055), (.21, .05), (.21, -.05), (.24, -.055), (.24, -.08), (.20, -.09), (0, -.09)], v.pick(28, 12, 6), "x").moved(t=(x, y, .21)))
    for x in (1.9, -1.9):
        girder(b, "TROLLEY SLEEPER", (x, L / 2 - .3, .42), (x, -L / 2 + .3, .42), (.24, .44), far=False)
    if not d.hook:
        for x in (REEVE[0], -REEVE[0]):
            for y in (REEVE[1] * 1.45, -REEVE[1] * 1.45):
                block_of_sheaves(b, (x, y, .20), .24, 2, .30, axis="y")
    else:
        k = (d.S / 40.0) ** .35
        block_of_sheaves(b, (0, 0, .20), .28 * k, 4, .58 * k, axis="y")
    winch(b, (.35, .72, 1.25), .42, 2.2, "x")
    winch(b, (-.35, -.72, 1.25), .42, 2.2, "x")
    b.block("WINCH BED", GREY, (4.6, 2.5, .08), (0, 0, .73), 0, 0)
    engine_house(b, -3.35, -2.05, -1.15, 1.15, .76, 2.55, doors=2, exhaust=False, name="TROLLEY HOUSE")
    b.block("HOOD", "panel_grey", (1.0, 1.7, .95), (2.65, 0, 1.24), .05 if v.close else 0, 2, far=True)
    walkway(b, -G / 2 - .1, G / 2 + .1, L / 2 + .02, L / 2 + .62, .72)
    walkway(b, -G / 2 - .1, G / 2 + .1, -L / 2 - .62, -L / 2 - .02, .72)
    if v.near:
        railing(b, [(-G / 2 - .1, L / 2 + .60, .72), (G / 2 + .1, L / 2 + .60, .72), (G / 2 + .1, -L / 2 - .60, .72), (-G / 2 - .1, -L / 2 - .60, .72)], every=1.8, closed=True)
        for x in (-1.75, -2.95):                                # what the cab hangs on
            for y in (-2.55, -1.55):
                b.block("CAB HANGER", BED, (.12, .12, 2.05), (x, y, -.62), c, 1)
        b.block("CAB HANGER", BED, (1.4, .14, .18), (-2.35, -1.60, .30), c, 1)
        b.block("CAB HANGER", BED, (1.4, .14, .18), (-2.35, -2.55, .30), c, 1)
        for y in (-2.45,):
            girder(b, "CAB OUTRIGGER", (-2.0, -L / 2 + .2, .30), (-2.0, -2.6, .30), (.16, .20), far=False), girder(b, "CAB OUTRIGGER", (-2.7, -L / 2 + .2, .30), (-2.7, -2.6, .30), (.16, .20), far=False)
    return b.done()


def the_cab(v, d):
    b = Bench(v)
    cab(b, (0, 0, 0), (1.9, 1.6, 2.25), (1, 0, 0), side=-1)
    return b.done()


for _i, _l, _m in (("gantry_frame", "Portal", frame), ("gantry_trolley", "Trolley", trolley), ("gantry_cab", "Cab", the_cab)):
    shape(_i, _l, _m)

_F = (one("use", "It works with", "Size", ("boxes", "A spreader, for containers", 5), ("hook", "A hook, for a yard", 2)), Number("rows", "Containers side by side, and a truck lane", 5, 10, 1, "", True, "Size"),
      Number("span", "From wheel to wheel", 16.0, 38.0, .1, "m", True, "Size"), Number("stack", "It sets a container on", 3, 6, 1, "others", True, "Size"),
      one("tyres", "Wheels", "Size", ("eight", "Eight, large", 3), ("sixteen", "Sixteen, smaller", 2)))
_BOX = one("load", "It carries", "What hangs in it", ("box40", "A 40-foot container", 5), ("box20", "A 20-foot container", 3), ("none", "Nothing", 2))
_GIRDER = one("load", "It carries", "What hangs in it", ("girder", "A concrete girder", 3), ("none", "Nothing", 2))
_TONNES = Number("tonnes", "Lifts", 20, 100, 5, "t", True, "Size")
_P = (Number("trolley", "Trolley, from the middle to the left", -16.0, 16.0, .1, "m", True, "How it stands"), Number("lift", "Height under it", 0.0, 22.0, .1, "m", True, "What hangs in it"))
_W = wheels_field("straight", "left", "right", "crab", "cross", "spot")


def fields(sp):
    more = (RADIUS,) if sp.get("wheels") in ("left", "right") else (CRAB,) if sp.get("wheels") == "crab" else ()
    hook = sp.get("use") == "hook"
    return (*_F, *((_TONNES,) if hook else ()), _GIRDER if hook else _BOX, *_P, _W, *more)


KIND, DESIGN_, FRAME = machine("yard_gantry", "Gantry on tyres", "Stands over rows of containers or a yard; its trolley runs across the top", Layout, fields,
                               lambda lay: f"Gantry on tyres, {lay.got['span']:g} m wide" + (f", one over {lay.got['stack']:g}" if lay.got["use"] != "hook" else ", with a hook"),
                               "RAL 1007", order=("crab", "radius", "lift", "trolley", "tyres", "wheels", "load", "tonnes", "span", "stack", "rows", "use"), lead=("use", "rows"),
                               lucky={"rows": [(5, 1), (6, 4), (7, 3), (8, 2)], "stack": [(3, 1), (4, 3), (5, 4), (6, 1)]})
KINDS = (KIND,)
DESIGNS = (DESIGN_,)
