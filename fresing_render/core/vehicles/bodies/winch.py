"""Mobile winch, made again (task 0894g; the first one: 0883i): a cable-pulling winch on the truck's bed.

What it does decides where everything stands. The rope comes in over the sheave at the rear, runs over the metre wheel onto two grooved capstans, goes round both of
them ``turns`` times – half a groove sideways on every straight, so it never climbs –, and leaves them without any pull for the store drum, where a guide on a
crossed screw lays it turn beside turn. ``shape(v)`` works all of it out from the pull; ``reeving`` is the rope's own way, so the rope drawn is one line from the
hook to the drum.
"""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ..truck_frame import Body, Field, Number, Option
from ._service import SUB, WORKS, Yard, own_colour, circle, math, np, rect, rounded, turn
from ._special import floor, rails_strong

DECK = SUB + .12
Y = 1.23


def shape(v):
    """Rope, capstans, store and places, from the pull it is built for and the metres of rope aboard."""
    F, L = float(v.pull or 100), v.length
    dia = float(np.interp(F, [30, 50, 100, 150, 200], [.010, .013, .016, .019, .022]))
    R = float(np.interp(F, [30, 50, 100, 200], [.20, .23, .28, .33]))
    turns = 5 if F < 50 else 6 if F < 100 else 7
    pitch = dia + .012
    two = v.stores == "two"
    mid = -.04 + turns * pitch / 2                                                                # the store stands where the rope leaves the front capstan, so it fans out to both sides alike
    core, dr = .23, L - .36
    for wide in (.34, .42, .50) if two else (.62, .70, .78, .86):                               # as narrow as the length allows: the rope then comes to its drum straighter
        ys = (mid - (wide + .20) / 2, mid + (wide + .20) / 2) if two else (mid,)
        left, r = float(v.rope or 500) / len(ys), core                                          # layers: what the metres need on this drum
        n = int((wide - .01) / (dia * 1.02))
        while left > 0:
            left -= n * 2 * math.pi * (r + dia / 2)
            r += dia * .90
        flange = max(.44, r + .06)
        hood = 1.16
        ds = hood + .08 + flange
        dg = ds + flange + .15
        d2 = dg + .16 + R
        d1 = d2 + 2 * R + .16
        spare = dr - d1 - R - .19 - .08                                                          # what is left between the rear capstan and the sheave
        if spare > .10:
            break
    far = min(.60, max(0.0, spare - .26))                                                       # the longer the bed, the longer the way from the capstans to the guide
    d1, d2 = d1 + far, d2 + far
    zc = DECK + .20 + R
    y0 = -.04 - turns * pitch / 2
    return SimpleNamespace(F=F, L=L, dia=dia, r=dia / 2, R=R, turns=turns, pitch=pitch, wide=wide, ys=ys, core=core, wound=r, flange=flange, n=n, hood=hood, ds=ds, zd=DECK + .13 + flange, dg=dg, d1=d1, d2=d2, zc=zc, y0=y0,
                           dr=dr, mid=mid, df=d2 - .6 * R, panel=min(d1 + .37, L - .36), zr=zc + R - .19 + dia / 2, Rs=.19, top=max(DECK + 1.30, DECK + .13 + 2 * flange + .10))


def arc(d, z, r, a0, a1, y, n):
    return [(d + r * math.cos(a), y, z + r * math.sin(a)) for a in np.linspace(a0, a1, n)]


def reeving(g, n=9):
    """The rope round both capstans, from the rear to the store: in over the rear one, round the front of the front one, back below, round the rear one …"""
    r = g.R + g.r
    out = [arc(g.d1, g.zc, r, math.pi / 2, math.pi / 2, g.y0 - g.pitch / 2, 1)]
    for k in range(g.turns):
        y = g.y0 + k * g.pitch
        out.append(arc(g.d2, g.zc, r, math.pi / 2, 3 * math.pi / 2, y, n))
        out.append(arc(g.d1, g.zc, r, -math.pi / 2, math.pi / 2, y + g.pitch / 2, n))
    out.append(arc(g.d2, g.zc, r, math.pi / 2, math.pi / 2, g.y0 + g.turns * g.pitch, 1))
    return [p for part in out for p in part]


def make(v):
    b, g = Yard(v), shape(v)
    b.keep = ("DECK", "EDGE BEAM", "CAPSTAN", "LOAD ROPE", "SPADE", "LEG", "SHEAVE CHEEK", "ROPE SHEAVE", "ROPE GUIDE", "STORED ROPE")
    m = {"body": WORKS, "yellow": "yellow_hose", "orange": "orange_plate", "blue": "service_blue", "grey": "machine_grey"}[v.machine]
    work = v.pose == "work"
    deck(b, v, g)
    power(b, v, g, m)
    store(b, v, g, m)
    capstans(b, v, g, m)
    if b.near:
        fairlead(b, v, g, m)
    head(b, v, g, m, work)
    rope(b, v, g, work)
    hold(b, v, g, m, work)
    stand(b, v, g, m)
    if v.canopy == "yes":
        cover(b, v, g, work)
    else:
        if v.drive == "truck":                                                                    # no hood to put the lamps on: a frame behind the cab
            for s in (1, -1):
                b.beam("LAMP FRAME", "chassis", (.05, s * 1.0, DECK), (.05, s * 1.0, DECK + 1.24), .06, .06, .006)
            b.beam("LAMP FRAME", "chassis", (.05, -1.03, DECK + 1.21), (.05, 1.03, DECK + 1.21), .06, .06, .006)
            b.beacon(.05, -.45, DECK + 1.24, "body_beacon")
            b.work_lamp(.11, .75, DECK + 1.23, "deck_work", both=True)
        else:
            b.beacon(.55, -.45, DECK + 1.24, "body_beacon")
            b.work_lamp(g.hood + .03, .45, DECK + 1.10, "deck_work", both=True)
    b.boxes = [((g.L, 2.46, .16), (-g.L / 2, 0, DECK - .06)), ((1.05, 1.6, 1.24), (-.62, 0, DECK + .62)), ((g.d1 - g.d2 + 2 * g.R, .7, 2 * g.R), (-(g.d1 + g.d2) / 2, 0, g.zc))]
    b.logo = [(s, -.62, DECK + .92, .74, .20, .805) for s in (1, -1)] if v.canopy == "no" else [(s, -g.L / 2, DECK + 1.05, .5 * g.L, .4, Y - .003) for s in (1, -1)]
    return own_colour(b.done(1))


# --------------------------------------------------------------------------------------------- the deck
def deck(b, v, g):
    L, y = g.L, Y
    b.subframe()
    b.bearers(.04, L - .06, y - .05, (SUB, DECK - .008), .55)
    b.box("DECK", "deck_alu", (.02, L - .02), (-y + .045, y - .045), (DECK - .008, DECK), 0)
    b.box("EDGE BEAM", "body", (0, L), (y - .050, y), (DECK - .120, DECK + .012), .010, 2, both=True)
    for d in (0, L - .05):
        b.box("EDGE BEAM", "body", (d, d + .05), (-y + .045, y - .045), (DECK - .120, DECK + .012), .010, 2)
    for a, e in ((.05, L - .06),):
        b.chequer((a, e), (.90, y - .06), DECK, "deck_alu", .105, both=True)
    b.chequer((g.d1 + g.R + .1, L - .06), (-.86, .86), DECK, "deck_alu", .105)
    for d in np.arange(.55, L - .4, 1.1) if b.close else ():                                    # lashing rings let into the edge
        b.sheet("LASHING BOWL", "dark", rounded(rect(d - .055, DECK - .095, d + .055, DECK - .015, 0), .02, 3), "side", y - .001, y + .0012, both=True)
        b.pipe("LASHING RING", "galv", [(d - .035, y + .002, DECK - .035), (d - .030, y + .010, DECK - .080), (d + .030, y + .010, DECK - .080), (d + .035, y + .002, DECK - .035)], .007, 6, both=True)
    b.side_markers(y + .001, DECK - .054)
    b.tape(.2, L - .2, y + .001, DECK - .098, .025)
    b.tape_rear(L + .001, .50, 1.10, DECK - .054)
    # a rail to hold on to at the rear, and a ladder: clipped to the left one on the road, leaning on the edge at work
    if v.canopy == "no" and b.near:
        for s in (1, -1) if g.panel < L - .92 else (1,):
            b.pipe("HAND RAIL", "galv", [(L - .10, s * (y - .10), DECK), (L - .10, s * (y - .10), DECK + 1.0), (L - .62, s * (y - .10), DECK + 1.0), (L - .62, s * (y - .10), DECK)], .019, 10, bend=.09)
            b.pipe("HAND RAIL", "galv", [(L - .10, s * (y - .10), DECK + .52), (L - .62, s * (y - .10), DECK + .52)], .014, 8)
            for d in (L - .10, L - .62):
                b.box("RAIL FOOT", "galv", (d - .04, d + .04), (s * (y - .10) - .04, s * (y - .10) + .04), (DECK, DECK + .010), 0)
    if b.near:
        ladder(b, v, g)
    if v.used != "new" and b.close:
        for k in range(4 if v.used == "worked" else 9):
            b.stain(g.d2 + (L - g.d2 - .5) * ((k * .618) % 1), -.35 + .75 * ((k * .377 + .2) % 1), DECK + .0025, .10 + .05 * (k % 3), k + 3)
        for s in (1, -1):
            G = np.array([[(-d, s * (y + .0005), z) for z in np.linspace(DECK - .118, DECK + .008, 5)] for d in np.linspace(.02, L - .02, 24)])
            b.crust(G, np.tile([0, s * 1.0, 0], (*G.shape[:2], 1)), .30 if v.used == "worked" else .62, .003, 7, .10, where=lambda u, w: (1 - w) * (.35 + .65 * u), mat="mud", name="DRIED MUD")


def ladder(b, v, g):
    """An aluminium ladder of five rungs, long enough to stand on the ground beside the bed."""
    d, y = g.L - .36, Y
    if v.pose == "work":                                                                         # two hooks over the edge, its feet 35 cm out
        p, q = np.array([0, y + .035, DECK + .06]), np.array([0, y + .38, -v.frame_z + .01])
        for s in (-1, 1):
            b.beam("LADDER SIDE", "alu", p + (d + s * .18, 0, 0), q + (d + s * .18, 0, 0), .025, .058, .004)
            b.pipe("LADDER HOOK", "galv", [(d + s * .18, y + .04, DECK + .03), (d + s * .18, y - .02, DECK + .024), (d + s * .18, y - .06, DECK + .020)], .008, 6)
            b.box("LADDER FOOT", "rubber", (d + s * .18 - .022, d + s * .18 + .022), (y + .345, y + .415), (-v.frame_z, -v.frame_z + .05), .006)
        for k in range(5):
            c = p + (q - p) * (.10 + .20 * k)
            b.pipe("LADDER RUNG", "alu", [(d - .18, c[1], c[2]), (d + .18, c[1], c[2])], .015, 8)
        return
    d = g.L - .67 if v.canopy == "no" else g.L - .11
    for q in (y - .13, y - .49):
        b.box("LADDER SIDE", "alu", (d - .029, d + .029), (q - .012, q + .012), (DECK + .004, DECK + 1.34), .004)
        b.box("LADDER FOOT", "rubber", (d - .035, d + .035), (q - .020, q + .020), (DECK, DECK + .05), .006)
    for k in range(5):
        b.pipe("LADDER RUNG", "alu", [(d, y - .49, DECK + .13 + .27 * k), (d, y - .13, DECK + .13 + .27 * k)], .015, 8)
    for z in (.40, .85):
        b.box("LADDER CLIP", "black", (d + .028, d + .062), (y - .15, y - .08), (DECK + z, DECK + z + .03), .004)


# --------------------------------------------------------------------------------------------- what drives it
def power(b, v, g, m):
    a, e, w, hz = .10, g.hood, .80, DECK + 1.24
    n = 4 if b.close else 2
    if v.drive == "truck":                                                                       # the truck's own engine: an oil tank with its cooler and the pump on the gearbox
        b.box("OIL TANK", m, (a, .72), (-.78, .10), (DECK + .06, DECK + .92), .03, 3)
        b.box("OIL TANK FOOT", "chassis", (a + .04, .68), (-.74, .06), (DECK, DECK + .065), 0)
        if b.near:
            b.lathe("TANK FILTER", "grey", [(0, 0), (.055, 0), (.055, .05), (.075, .055), (.075, .13), (.06, .15), (0, .15)], (.30, -.20, DECK + .915), "z", 18)
            b.lathe("TANK CAP", "black", [(0, 0), (.04, 0), (.045, .02), (.045, .055), (0, .06)], (.52, -.58, DECK + .915), "z", 16)
            b.sheet("LEVEL GLASS", "steel", rounded(rect(.30, DECK + .30, .36, DECK + .58, 0), .02, 3), "side", .098, .112)
            b.sheet("LEVEL GLASS", "oil_film", rounded(rect(.318, DECK + .33, .342, DECK + .55, 0), .01, 2), "side", .11, .114)
        b.box("OIL COOLER", "black", (a, .30), (.20, .80), (DECK + .16, DECK + .86), .012, 2)
        for q in np.arange(.225, .785, .028 if b.close else .07) if b.near else ():
            b.box("COOLER FIN", "grey", (.298, .308), (q, q + .008), (DECK + .20, DECK + .82), 0)
        b.lathe("COOLER FAN", "black", [(0, 0), (.24, 0), (.24, .05), (.225, .05), (.225, .012), (0, .012)], (.36, .50, DECK + .51), "x", 30)
        b.box("VALVE BLOCK", "steel", (.78, .98), (-.60, -.20), (DECK + .10, DECK + .26), .006)
        for k in range(4 if b.near else 0):
            b.box("SOLENOID", "black", (.80 + .045 * k, .83 + .045 * k), (-.62 - .06, -.60), (DECK + .15, DECK + .21), .004)
        pipes(b, v, g, (.88, -.60))
        return
    o = rounded([(a, DECK + .08), (e, DECK + .08), (e, hz - .10), (e - .16, hz), (a + .10, hz), (a, hz - .08)], [.02, .02, .10, .12, .10, .08], n)
    b.sheet("ENGINE HOOD", m, o, "side", -w, w, .025)
    b.box("HOOD FOOT", "chassis", (a + .02, e - .02), (-w + .05, w - .05), (DECK, DECK + .085), 0)
    if not b.near:
        return
    for s in (1, -1):
        y0 = s * w
        f = lambda t: tuple(sorted((y0 - s * .001, y0 + s * t)))                                 # noqa: E731, B023
        mid = (a + e) / 2
        for p, q in ((a + .06, mid - .012), (mid + .012, e - .06)):
            b.sheet("HOOD DOOR", m, rounded(rect(p, DECK + .16, q, hz - .20, 0), .035, n), "side", *f(.010), .004)
            for z in np.arange(DECK + .30, DECK + .62, .040 if b.close else .08):
                b.sheet("LOUVRE", "dark", [(p + .06, z), (q - .06, z), (q - .06, z + .016), (p + .06, z + .016)], "side", *f(.0112))
                if b.close:
                    lip = [(y0 + s * .009, z + .014), (y0 + s * .024, z + .004), (y0 + s * .024, z + .008), (y0 + s * .009, z + .021)]
                    b.sheet("LOUVRE LIP", m, lip, "front", p + .055, q - .055)
        with b.other_side(s < 0):
            for d in (mid - .075, mid + .075):
                b.latch(d, w + .010, DECK + .72, True)
            for d in (a + .055, e - .055):
                for z in (DECK + .26, hz - .32):
                    b.hinge(d, w + .012, z, False, .008, .07)
    if v.canopy == "yes":                                                                        # under a roof the exhaust goes down beside the hood and out below the bed
        b.pipe("EXHAUST", "steel", [(.38, .50, hz - .01), (.38, .50, hz + .09), (.38, .90, hz + .09), (.38, .90, DECK - .16)], .034, 12, bend=.08)
    else:
        b.lathe("EXHAUST", "steel", [(0, 0), (.036, 0), (.036, .26), (.030, .26), (.030, .02), (0, .02)], (.38, .50, hz - .01), "z", 16)
        b.sheet("EXHAUST FLAP", "steel", circle(.41, .50, .040, 12), "top", hz + .252, hz + .258)
    pipes(b, v, g, (1.0, -w))
    b.lathe("FUEL CAP", "black", [(0, 0), (.045, 0), (.048, .01), (.048, .035), (.040, .042), (0, .042)], (.78, -.52, hz), "z", 18)
    for q in np.arange(-.60, .61, .030 if b.close else .08):                                       # the radiator looks to the winch
        b.box("RADIATOR BAR", "black", (e - .002, e + .008), (q - .006, q + .006), (DECK + .22, hz - .22), 0)
    b.box("RADIATOR", "dark", (e - .004, e + .001), (-.63, .63), (DECK + .20, hz - .20), 0)
    for s in (1, -1):
        b.pipe("LIFTING EYE", "steel", [(.58, s * .30 - .04, hz - .005), (.58, s * .30 - .03, hz + .06), (.58, s * .30 + .03, hz + .06), (.58, s * .30 + .04, hz - .005)], .010, 8, bend=.02)


def pipes(b, v, g, start):
    """Pressure and return in steel pipe along the bed's right edge, from the pump to the valve block beside the capstans; hoses only where something turns."""
    dm, x = (g.d1 + g.d2) / 2, -1.12
    d, y = start
    for k, z in ((0, DECK + .15), (1, DECK + .21)):
        q = .055 * k
        b.pipe("OIL PIPE", "galv", [(d - q, y + .01, z), (d - q, x + .045 * k, z), (d - q, x + .045 * k, DECK + .035), (dm - .13, x + .045 * k, DECK + .035)], .012, 4, bend=.05)
        b.gland(d - q, y, z, (0, -1, 0))
    b.box("VALVE BLOCK", "steel", (dm - .14, dm + .14), (-1.16, -1.04), (DECK + .004, DECK + .13), .006)
    for k in range(4 if b.close else 0):
        b.box("SOLENOID", "black", (dm - .12 + .065 * k, dm - .075 + .065 * k), (-1.13, -1.085), (DECK + .13, DECK + .20), .004)
    for q in range(b.close * 3):
        b.box("PIPE CLIP", "galv", (1.3 + (dm - 1.6) * q / 2, 1.33 + (dm - 1.6) * q / 2), (x - .025, x + .07), (DECK, DECK + .052), .003)


# --------------------------------------------------------------------------------------------- the store
def store(b, v, g, m):
    """The drum, its frame, motor and band brake, and the guide that lays the rope: two bars, the crossed screw between them, a block with four rollers."""
    d, z, R, w = g.ds, g.zd, g.flange, g.wide
    seg = 32 if b.close else 20
    for k, y in enumerate(g.ys):
        thin = k == 1                                                                           # the second one: a light plastic pilot rope
        dia, look = (.014, "sheath_orange") if thin else (g.dia, "wire_rope")
        with b.move("rope_drum" if k == 0 else f"rope_drum_{k + 1}", (d, y, z), "y", 360.0, 0.0):
            for s in (-1, 1):
                q = y + s * (w / 2 + .006)
                lite = [circle(d + (g.core + .5 * (R - g.core)) * math.cos(t), z + (g.core + .5 * (R - g.core)) * math.sin(t), .31 * (R - g.core), 10) for t in np.linspace(0, 2 * math.pi, 7)[:-1]] if b.near else ()
                b.sheet("DRUM FLANGE", m, circle(d, z, R, seg), "side", q - .006, q + .006, .002, holes=lite)
                b.lathe("DRUM RIM", m, [(R - .010, -.021), (R + .006, -.021), (R + .006, .021), (R - .010, .021), (R - .010, -.021)], (d, q + s * .012, z), "y", seg // 2)
                b.lathe("DRUM HUB", "steel", [(0, 0), (.085, 0), (.085, .035), (.055, .045), (0, .045)] if s > 0 else [(0, 0), (.085, 0), (.085, -.035), (.055, -.045), (0, -.045)], (d, q + s * .006, z), "y", 18)
                b.bolts([(d + .068 * math.cos(t), q + s * .041, z + .068 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 7)[:-1]], r=.008) if s > 0 else None
            n = max(1, int((w - .004) / (dia * 1.02))) if b.close else 8 if b.near else 1
            p = (w - .002) / n
            new = n - int(turns_on_top(g)) if k == 0 and b.close else n                          # the layer being laid: turn beside turn from the left up to the guide
            up = lambda q: g.wound + (g.dia if q >= new else 0)                                  # noqa: E731
            prof = [(g.core * .6, -w / 2)]
            for q in range(n):
                a = -w / 2 + q * p
                prof += [(up(q) - p * .40, a), (up(q) - p * .05, a + p * .26), (up(q) - p * .05, a + p * .74), (up(q) - p * .40, a + p)][:None if b.close else 2]      # round on top, a groove to the next
            prof += [(g.core * .6, w / 2)]
            b.lathe("STORED ROPE", look, prof, (d, y, z), "y", 16, angle=62)
    y0, y1 = g.ys[0] - w / 2 - .10, g.ys[-1] + w / 2 + .10
    b.pipe("STORE SHAFT", "steel", [(d, y0 - .05, z), (d, y1 + .05, z)], .030, 14)
    for q in (y0, y1):
        o = rounded([(d - R * .80, DECK), (d + R * .80, DECK), (d + .10, z + .10), (d - .10, z + .10)], [.02, .02, .08, .08], 5 if b.close else 2)
        b.box_beam("STORE FRAME", "chassis", [tuple(c) for c in o], q - .030, q + .030)
        b.lathe("DRUM BEARING", "castiron", [(0, -.05), (.05, -.05), (.075, -.035), (.075, .035), (.05, .05), (0, .05)], (d, q, z), "y", 18)
        b.box("STORE FOOT", "chassis", (d - R * .80 - .05, d + R * .80 + .05), (q - .06, q + .06), (DECK, DECK + .014), .003)
        b.bolts([(d + s * (R * .80 + .025), q + c, DECK + .014) for s in (-1, 1) for c in (-.04, .04)], "z", .011)
    # the slack-pull motor right, the chain to the crossed screw behind its guard left
    b.lathe("STORE MOTOR", "black", [(0, 0), (.055, 0), (.055, -.07), (.045, -.08), (.045, -.17), (0, -.17)], (d, y0 - .05, z), "y", 16)
    for q in (-.022, .022):
        b.hose([(d + q, y0 - .20, z - .030), (d + q, y0 - .24, z - .20), (d + q * 1.6, min(-1.0, y0 - .30), DECK + .30), (d + q * 1.6, -1.10, DECK + .05)], .010)
        b.gland(d + q, y0 - .20, z - .055)
    dg, zg = g.dg, slack(g)[1]
    b.sheet("CHAIN GUARD", m, rounded([(d - .07, z - .07), (dg - .05, zg - .16), (dg + .06, zg - .16), (dg + .06, zg - .03), (dg - .05, zg - .02), (d - .07, z + .07)], .05, 4 if b.close else 2), "side", y1 + .055, y1 + .095, .004)
    for q in (y0, y1):
        b.box("GUIDE POST", "chassis", (dg - .035, dg + .035), (q - .025, q + .025), (DECK, zg + .10), .006)
        b.box("GUIDE POST", "chassis", (dg - .07, dg + .07), (q - .05, q + .05), (DECK, DECK + .012), 0) if b.near else None
    for q, r in ((zg - .145, .013), (zg - .045, .013), (zg - .095, .016)):
        b.pipe("GUIDE BAR" if r < .015 else "GUIDE SCREW", "chrome" if r < .015 else "steel", [(dg, y0, q), (dg, y1, q)], r, 12)
    if b.close:                                                                                  # the crossed groove of the screw, both ways round
        for s in (1, -1):
            t = np.linspace(0, 1, 67)
            b.pipe("SCREW THREAD", "dark", [(dg + .0145 * math.cos(s * 2 * math.pi * 11 * c), y0 + .03 + (y1 - y0 - .06) * c, zg - .095 + .0145 * math.sin(s * 2 * math.pi * 11 * c)) for c in t], .003, 1)
    y = slack(g)[0]
    with b.move("rope_guide", (0, 0, 0), "slide", (0, g.ys[-1] + w / 2 - .06 - y, 0), 0.0):
        b.box("ROPE GUIDE", m, (dg - .045, dg + .045), (y - .055, y + .055), (zg - .175, zg - .015), .010, 2)
        for s in (-1, 1):
            b.pipe("GUIDE ROLLER", "steel", [(dg - .02, y + s * (g.r + .017), zg - .010), (dg - .02, y + s * (g.r + .017), zg + .085)], .016, 12)
        for s in (-1, 1):
            b.pipe("GUIDE ROLLER", "steel", [(dg + .025, y - .050, zg + g.r * 0 + s * (g.r + .014)), (dg + .025, y + .050, zg + s * (g.r + .014))], .013, 12)
        for s in (-1, 1):
            b.box("GUIDE CHEEK", m, (dg - .045, dg + .045), (y + s * .055 - .005, y + s * .055 + .005), (zg - .02, zg + .09), .003)


def lay(g):
    """From one turn to the next on the drum."""
    return (g.wide - .002) / max(1, int((g.wide - .004) / (g.dia * 1.02)))


def turns_on_top(g):
    """How many turns lie in the layer being laid, from the drum's left flange to the guide."""
    return max(0.0, (g.ys[0] + g.wide / 2 - slack(g)[0]) / lay(g))


def slack(g):
    """Where the guide stands now and how high: on the line from the front capstan to the drum's wound rope."""
    z0, z1 = g.zc + g.R + g.r, g.zd + g.wound + g.r
    t = (g.df - g.dg) / (g.df - g.ds)
    return (g.ys[0] + (.12 if len(g.ys) == 1 else .06), z0 + (z1 - z0) * t)


# --------------------------------------------------------------------------------------------- the two capstans
def capstans(b, v, g, m):
    n, w = g.turns + 1, (g.turns + 1) * g.pitch
    ya = g.y0 - g.pitch                                                                          # the lowest y of the grooves
    yb = ya + (g.turns + 2) * g.pitch
    yc = ya - .045                                                                               # the gear case begins here, to the right
    R, z = g.R, g.zc
    o = rounded([(g.d2 - R - .02, DECK + .02), (g.d1 + R + .02, DECK + .02), (g.d1 + R * .72, z + R * .72), (g.d2 - R * .72, z + R * .72)], [.03, .03, .16, .16], 6 if b.close else 2)
    b.sheet("GEAR CASE", m, o, "side", yc - .30, yc, .012)
    b.box("GEAR CASE FOOT", "chassis", (g.d2 - R - .08, g.d1 + R + .08), (yc - .34, yc + .02), (DECK, DECK + .022), .004)
    b.bolts([(d, yc - .32, DECK + .022) for d in np.linspace(g.d2 - R, g.d1 + R, 7)], "z", .013)
    if b.close:
        rim = np.asarray(o)
        c = rim.mean(0)
        k = [c + (p - c) * .93 for p in rim[::max(1, len(rim) // 18)]]
        b.sheet("CASE COVER", m, [tuple(c + (p - c) * .965) for p in rim], "side", yc - .312, yc - .30, .003)
        b.bolts([(p[0], yc - .312, p[1]) for p in k], r=.010)
        for p in k:
            b.sheet("BOLT", "steel", circle(p[0], p[1], .010, 6), "side", yc - .322, yc - .311)
    for k, d in enumerate((g.d1, g.d2)):
        # the hydraulic motor with its brake, on the case; its hoses
        b.lathe("CAPSTAN GEAR", "castiron", [(0, 0), (.15, 0), (.15, -.05), (.115, -.065), (.115, -.17), (.095, -.18), (0, -.18)], (d, yc - .31, z), "y", 24)
        b.lathe("CAPSTAN MOTOR", "black", [(0, 0), (.070, 0), (.070, -.05), (.058, -.055), (.058, -.17), (0, -.17)], (d, yc - .49, z), "y", 18)
        for q in (-.03, .03):
            e = (g.d1 + g.d2) / 2 + (.075 if d > g.d2 else -.075) + q * .8
            b.hose([(d + q, yc - .64, z - .06), (d + q, yc - .66, z - .15), (d * .4 + e * .6, -.98, DECK + .26), (e, -1.07, DECK + .24), (e, -1.075, DECK + .15)], .012)
            b.gland(d + q, yc - .64, z - .085)
            b.gland(e, -1.075, DECK + .128)
        b.lathe("CAPSTAN SHAFT", "steel", [(0, 0), (.075, 0), (.075, .05), (0, .05)], (d, yc, z), "y", 18)
        off = 0 if k else -g.pitch / 2                                                           # the rear one's grooves lie half a pitch over
        with b.move(f"capstan_{k + 1}", (d, 0, z), "y", 360.0, 0.0):
            y = g.y0 + off - g.pitch / 2
            prof = [(R * .62, y - .016), (R + .035, y - .016), (R + .035, y - .004)]
            if b.near:
                for q in range(n + (1 if not k else 0) if b.close else 4):
                    p = g.pitch if b.close else w / 4
                    c = y + (q + .5) * p
                    prof += [(R + g.r * .75, c - p * .46), (R, c - g.r * .5), (R, c + g.r * .5), (R + g.r * .75, c + p * .46)] if b.close else [(R + g.r, c - p * .4), (R - g.r, c)]
            e = y + (n + (0 if k else 1)) * g.pitch
            prof += [(R + .035, e + .004), (R + .035, e + .016), (R * .80, e + .016), (R * .76, e - .05), (R * .30, e - .05), (R * .28, e + .03), (0, e + .03), (0, y - .016)]
            b.lathe("CAPSTAN", "steel", [(r, a) for r, a in prof], (d, 0, z), "y", 16, angle=45)
            if b.near:                                                                           # its dish: ribs and the ring of bolts, so one sees it turn
                for q in range(6):
                    t = math.pi * q / 3
                    c, s = math.cos(t), math.sin(t)
                    b.beam("CAPSTAN RIB", m, (d + R * .29 * c, e - .035, z + R * .29 * s), (d + R * .77 * c, e - .035, z + R * .77 * s), .012, .030, .002)
                b.bolts([(d + R * .20 * math.cos(t), e + .03, z + R * .20 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)[:-1]], r=.011)
    # the guard over them: a plate one can look through on the left, a hood over the top with a slot for the rope
    y1 = yb + .10
    o = rounded([(g.d2 - R - .10, DECK + .03), (g.d1 + R + .10, DECK + .03), (g.d1 + R + .10, z + R * .55), (g.d1 + R * .60, z + R + .10), (g.d2 - R * .60, z + R + .10), (g.d2 - R - .10, z + R * .55)], .07, 4 if b.close else 2)
    if v.guard == "yes" and b.near:
        with b.move("guard", ((g.d1 + g.d2) / 2, y1, DECK + .03), "x", -88.0, 0.0):
            inner = [tuple(c) for c in o]
            b.full_of_holes("CAPSTAN GUARD", "yellow_hose", inner, "side", y1 - .0015, y1 + .0015, r=.027, pitch=.074, n=5)
            b.pipe("GUARD FRAME", "yellow_hose", [(p[0], y1, p[1]) for p in [*o, o[0]]], .011, 4)
        for d in (g.d2 - R - .05, g.d1 + R + .05):
            b.beam("GUARD STAY", "chassis", (d, yc, DECK + .10), (d, y1, DECK + .10), .035, .035, .004)
        b.warning((g.d1 + g.d2) / 2, y1 + .002, z + R * .2, size=.07)


def fairlead(b, v, g, m):
    """Two upright rollers and one below, on an arm from the gear case: the rope leaves its groove straight, whatever way the guide stands."""
    y, z, yc = g.mid, g.zc + g.R + g.r, g.y0 - g.pitch - .045
    b.beam("FAIRLEAD ARM", m, (g.df, yc - .06, z - .085), (g.df, y + .075, z - .085), .070, .022, .003)
    b.box("FAIRLEAD ARM", m, (g.df - .035, g.df + .035), (yc - .05, yc - .03), (z - .35, z - .075), .003)
    for s in (-1, 1):
        b.lathe("FAIRLEAD ROLLER", "steel", [(0, -.074), (.024, -.074), (.018, -.03), (.016, .02), (.024, .06), (0, .06)], (g.df, y + s * (g.r + .020), z), "z", 14)
    b.pipe("FAIRLEAD ROLLER", "steel", [(g.df - .045, y - .06, z - g.r - .016), (g.df - .045, y + .06, z - g.r - .016)], .014, 10)


# --------------------------------------------------------------------------------------------- where the rope leaves
def head(b, v, g, m, work):
    """The metre wheel on the rope, the swinging sheave at the rear with the rollers that hold the rope in it."""
    y, d, z, R = g.y0 - g.pitch / 2, g.dr, g.zr, g.Rs
    zt = z + R + g.r                                                                              # the rope's height
    b.box("HEAD FOOT", "chassis", (d - .20, d + .20), (y - .20, y + .20), (DECK, DECK + .020), .004)
    b.bolts([(d + p, y + q, DECK + .020) for p in (-.16, .16) for q in (-.16, 0, .16)], "z", .014)
    b.box("HEAD POST", "chassis", (d - .085, d + .085), (y - .085, y + .085), (DECK + .02, z - R - .10), .012)
    for s in (1, -1):
        b.sheet("HEAD GUSSET", "chassis", [(d + s * .085, DECK + .02), (d + s * .18, DECK + .02), (d + s * .085, z - R - .16)], "side", y - .006, y + .006)
        b.sheet("HEAD GUSSET", "chassis", [(y + s * .085, DECK + .02), (y + s * .18, DECK + .02), (y + s * .085, z - R - .16)], "front", d - .006, d + .006)
    b.lathe("HEAD RING", "steel", [(0, 0), (.125, 0), (.125, .030), (0, .030)], (d, y, z - R - .10), "z", 24)
    with b.move("rope_sheave", (d, y, z - R - .07), "z", 45.0, 0.0):
        b.lathe("HEAD RING", m, [(0, 0), (.120, 0), (.120, .026), (0, .026)], (d, y, z - R - .070), "z", 24)
        for s in (1, -1):
            o = rounded([(d - .11, z - R - .046), (d + .11, z - R - .046), (d + .16, z + .02), (d + .20, zt + .05), (d - .15, zt + .05), (d - .13, z + .02)], [.02, .02, .10, .04, .04, .10], 5 if b.close else 2)
            b.sheet("SHEAVE CHEEK", m, o, "side", y + s * .046 - .007, y + s * .046 + .007, .002)
            b.lathe("SHEAVE NUT", "steel", [(0, 0), (.042, 0), (.042, s * .016), (.026, s * .018), (.026, s * .034), (0, s * .034)], (d, y + s * .053, z), "y", 16)
        with b.move("sheave_wheel", (d, y, z), "y", 360.0, 0.0):
            gr = R - g.r * .1
            b.lathe("ROPE SHEAVE", "castiron", [(.03, -.024), (.055, -.030), (.055, -.014), (R * .74, -.012), (R * .82, -.028), (R + g.r * 2.2, -.028), (gr, -g.r * .8), (gr - g.r * .2, 0), (gr, g.r * .8), (R + g.r * 2.2, .028), (R * .82, .028), (R * .74, .012), (.055, .014),
                                                  (.055, .030), (.03, .024), (.03, -.024)], (d, y, z), "y", 30, angle=45)
        for q in (d - .125, d + .175):
            b.pipe("KEEPER ROLLER", "steel", [(q, y - .05, zt + .032), (q, y + .05, zt + .032)], .016, 12)
    # the metre wheel: two rollers under the rope, a wheel pressed on it, its counter
    c = (g.d1 + d) / 2 - .02
    if d - g.d1 > .52:
        b.box("COUNTER POST", "chassis", (c - .03, c + .03), (y - .15, y - .09), (DECK, zt + .02), .005)
        b.sheet("COUNTER PLATE", m, rounded(rect(c - .13, zt - .11, c + .13, zt + .16, 0), .03, 4 if b.close else 2), "side", y - .075, y - .063, .002)
        for q in (-.09, .09):
            b.lathe("COUNTER ROLLER", "steel", [(0, -.02), (.032, -.02), (.026, 0), (.032, .02), (0, .02)], (c + q, y, zt - g.r - .028), "y", 16)
            b.pipe("COUNTER PIN", "steel", [(c + q, y - .07, zt - g.r - .028), (c + q, y + .026, zt - g.r - .028)], .010, 8)
        b.lathe("METRE WHEEL", "alu", [(0, -.016), (.062, -.016), (.058, 0), (.062, .016), (0, .016)], (c, y, zt + g.r + .058), "y", 22)
        b.pipe("COUNTER PIN", "steel", [(c, y - .07, zt + g.r + .058), (c, y + .026, zt + g.r + .058)], .010, 8)
        b.box("COUNTER", "black", (c - .045, c + .045), (y - .135, y - .075), (zt + g.r + .02, zt + g.r + .10), .006)
        b.hose([(c, y - .13, zt + .04), (c, y - .20, DECK + .08), (g.panel, -.78, DECK + .05), (g.panel, -.90, DECK + .12)], .006)


def rope(b, v, g, work):
    """One rope from the hook to the store."""
    y, d, zt = g.y0 - g.pitch / 2, g.dr, g.zr + g.Rs + g.r
    P = reeving(g, 9 if b.close else 5)
    b.laid("ROPE", "wire_rope", P, g.r, strands=3, steps=2.6) if b.close else b.pipe("ROPE", "wire_rope", P[:: 1], g.r, 4) if b.near else None
    yg, zg = slack(g)
    way_in = [P[-1], (g.df, g.mid, g.zc + g.R + g.r), (g.dg, yg, zg), (g.ds + .02, yg, g.zd + g.wound + g.r)]
    if b.close:                                                                                   # from the guide on round, as the turns on the drum are; then on over its top: the turn it lies in now, as far as that has come; its end runs into the turn before
        part, R = turns_on_top(g) % 1, g.wound + g.r
        b.laid("SLACK ROPE", "wire_rope", way_in[:3], g.r)
        way_in += [(g.ds - R * math.sin(2 * math.pi * q), yg + (q + .5 * max(0.0, 1 - (part - q) / .12)) * lay(g), g.zd + R * math.cos(2 * math.pi * q)) for q in np.linspace(0, part, 2 + int(part * 32))[1:]]
        b.pipe("SLACK ROPE", "wire_rope", way_in[2:], g.r, 10)
    else:
        b.laid("SLACK ROPE", "wire_rope", way_in, g.r)
    r, low = g.Rs + g.r, -v.frame_z + .04
    if work:                                                                                      # over the sheave, down to the cable it pulls
        end = g.L + 4.2
        a = math.atan2(zt - low, end - d) * 1.06
        over = [(d + r * math.sin(t), y, g.zr + r * math.cos(t)) for t in np.linspace(0, a, 7)]
        e = (end, y, low + .02)
        far = tuple(np.array(over[-1]) + (np.array(e) - np.array(over[-1])) * .25)
        b.laid("LOAD ROPE", "wire_rope", [P[0], *over, far], g.r, strands=4, steps=4)
        b.pipe("LOAD ROPE", "wire_rope", [far, e], g.r * .97, 4)
        u = np.array(e) - np.array(over[-1])
        u /= np.linalg.norm(u)
        at = lambda s: tuple(np.array(e) + (s, 0, -min(s * .10, .02) if s > .1 else 0))              # noqa: E731
        b.lathe("ROPE SOCKET", "steel", [(0, 0), (g.r * 1.6, 0), (g.r * 2.4, .10), (g.r * 2.4, .13), (0, .13)], at(-.04), (-1, 0, 0), 14)
        for k in range(2):                                                                         # the swivel: two eyes, a joint that turns
            b.pipe("SWIVEL SHACKLE", "steel", [(end + .09 + .20 * k, y - .022, low + .02), (end + .15 + .20 * k, y - .022, low + .02), (end + .165 + .20 * k, y, low + .02), (end + .15 + .20 * k, y + .022, low + .02), (end + .09 + .20 * k, y + .022, low + .02)], .009, 8)
        b.lathe("SWIVEL", "chrome", [(0, 0), (.022, 0), (.026, .015), (.026, .06), (.020, .065), (.020, .075), (.026, .08), (.026, .115), (0, .12)], (end + .165, y, low + .02), (-1, 0, 0), 16)
        R = .042
        zc = -v.frame_z + R + .004
        tail = [(end + .60, y, zc), (end + 1.5, y, zc), (end + 2.6, y + .06, zc), (end + 3.4, y + .22, zc)]
        b.pipe("PULLED CABLE", "sheath_red", tail, R, 18, spline=6)
        b.lathe("PULLING HEAD", "steel", [(0, 0), (.020, 0), (.024, .05), (R + .006, .16), (R + .006, .28), (0, .28)], (end + .345, y, low + .015), (-1, 0, 0), 20)
        return
    # on the road: over the sheave, its hook in a ring on the deck
    a = 1.45
    over = [(d + r * math.sin(t), y, g.zr + r * math.cos(t)) for t in np.linspace(0, a, 8)]
    q = over[-1]
    ring = (q[0] + .03, y, DECK + .042)
    b.laid("LOAD ROPE", "wire_rope", [P[0], *over, (ring[0], y, ring[2] + .20)], g.r)
    b.lathe("ROPE SOCKET", "steel", [(0, 0), (g.r * 2.2, 0), (g.r * 2.2, .05), (g.r * 1.4, .11), (0, .11)], (ring[0], y, ring[2] + .14), "z", 14)
    b.pipe("HOOK", "steel", [(ring[0], y, ring[2] + .15), (ring[0], y, ring[2] + .10)] + [(ring[0] + .032 * math.cos(t) - .0, y, ring[2] + .045 + .036 * math.sin(t)) for t in np.linspace(math.pi / 2, -math.pi * .85, 9)], .010, 8)
    b.pipe("DECK RING", "steel", [(ring[0], y - .045 * math.cos(t), DECK + .075 * math.sin(t)) for t in np.linspace(0, math.pi, 9)], .010, 8)


# --------------------------------------------------------------------------------------------- what holds the truck against the pull
def hold(b, v, g, m, work):
    """Two legs in guides behind the rear axle; with a spade a toothed plate between them that goes into the ground, else a foot on each."""
    d, y, L = g.L - .20, .66, g.L
    up, spade = -.42, v.hold == "spade"
    ground = -v.frame_z
    drop = up - ground + (.20 if spade else 0) - (0 if spade else .03)
    drop = max(.25, drop)
    b.box("LEG GUIDE", "chassis", (d - .075, d + .075), (y - .075, y + .075), (up + .06, DECK + .34), .012, 2, both=True)
    b.box("LEG GUIDE CAP", "chassis", (d - .085, d + .085), (y - .085, y + .085), (DECK + .34, DECK + .352), .004, both=True)
    b.box("LEG CROSS", "chassis", (d - .05, d + .05), (-y + .07, y - .07), (SUB + .002, DECK - .010), .006)
    for z in (up + .07, DECK + .02):
        b.box("LEG COLLAR", "chassis", (d - .092, d + .092), (y - .092, y + .092), (z, z + .05), .006, both=True) if b.near else None
    b.hose([(d - .05, y - .05, DECK + .36), (d - .06, y - .05, DECK + .44), (d - .16, y - .13, DECK + .22), (d - .18, y - .15, DECK + .01)], .010, both=True)
    with b.move("anchor", (0, 0, 0), "slide", (0, 0, -drop), 1.0 if work else 0.0):
        b.box("LEG", "steel", (d - .055, d + .055), (y - .055, y + .055), (up + .02, DECK + .20), .008, both=True)
        if spade:
            z0, z1 = up - .10, up + .06
            o = [(d - .045, z1), (d - .035, z1), (d + .070, z0), (d + .052, z0)]
            b.sheet("SPADE", m, o, "side", -y - .12, y + .12)
            for q in np.linspace(-y - .05, y + .05, 7) if b.near else ():
                b.sheet("SPADE TOOTH", "steel", [(d + .046, z0 + .05), (d + .066, z0 + .05), (d + .088, z0 - .085), (d + .080, z0 - .085)], "side", q - .045, q + .045)
            for q in (-y, -y / 3, y / 3, y):
                b.sheet("SPADE RIB", m, [(d - .05, z1), (d - .20, z1), (d - .20, z1 - .04), (d + .045, z0 + .06)], "side", q - .007, q + .007)
            b.box("SPADE BAR", m, (d - .20, d - .06), (-y - .05, y + .05), (z1 - .005, z1 + .010), .003)
        else:
            b.lathe("LEG BALL", "chrome", [(0, 0), (.045, 0), (.045, .06), (0, .06)], (d, y, up - .04), "z", 16, both=True)
            b.sheet("LEG FOOT", m, rounded(rect(d - .17, y - .17, d + .17, y + .17, 0), .03, 3), "top", up - .062, up - .036, .004, both=True)
            b.box("LEG FOOT RIB", m, (d - .13, d + .13), (y - .010, y + .010), (up - .036, up + .015), 0, both=True)
    if work and v.used != "new" and spade and b.close:                                             # the earth it has pushed up
        G = np.array([[(-(d + .10 + .34 * u), q, ground - .015 + .13 * math.sin(math.pi * u ** .7) * math.sin(math.pi * w) ** .4 * (.72 + .28 * math.sin(9 * w + 5 * u) * math.sin(23 * w + 2))) for u in np.linspace(0, 1, 9)] for w, q in zip(np.linspace(0, 1, 34), np.linspace(-y - .20, y + .20, 34))])
        b.bent_plate("HEAP OF EARTH", G, .01, "mud", away=(0, 0, -20))


def stand(b, v, g, m):
    """Where the man stands: on the ground beside the truck, out of the rope's line. The panel at the bed's right edge at breast height, force and metres on a screen, a printer, the stop button; rollers and pulling grips kept aboard."""
    d, y = g.panel, -.96
    b.box("PANEL POST", "chassis", (d - .05, d + .05), (y - .05, y + .05), (DECK, DECK + .22), .008)
    b.box("PANEL POST", "chassis", (d - .10, d + .10), (y - .10, y + .10), (DECK, DECK + .012), 0)
    if b.near:
        with b.set_at((d, y - .02, DECK + .32), turn("x", 10)):
            b.box("PANEL CASE", m, (-.27, .27), (-.10, .10), (-.14, .16), .015, 2)
            b.box("PANEL FACE", "dark", (-.25, .25), (-.104, -.098), (-.12, .14), .003)
            b.box("SCREEN", "gloss", (-.22, .02), (-.108, -.102), (-.02, .12), .003)
            if b.close:                                                                             # the pull over the metres, as it is written down
                q = [(-.205 + .20 * t, -.1086, .0 + .085 * (1 - math.exp(-3 * t)) * (1 + .10 * math.sin(17 * t))) for t in np.linspace(0, 1, 22)]
                b.pipe("SCREEN LINE", "mark_green", q, .0014, -2)
                for z in (.0, .10):
                    b.box("SCREEN LINE", "grey", (-.207, .003), (-.1088, -.1078), (z - .0006, z + .0006), 0)
            b.box("PRINTER", "black", (.06, .22), (-.110, -.100), (.05, .12), .003)
            b.box("PRINTER PAPER", "plate_white", (.085, .195), (-.128, -.106), (.052, .066), 0)
            for k in range(5):
                b.lathe("BUTTON", ("mark_green", "red_hose", "plate_white", "mark_blue", "black")[k], [(0, 0), (.012, 0), (.012, -.010), (0, -.011)], (-.205 + .048 * k, -.103, -.075), "y", 12)
            b.box("STOP PLATE", "yellow_hose", (.09, .19), (-.1065, -.102), (-.105, -.005), .004)
            b.lathe("STOP BUTTON", "red_hose", [(0, 0), (.014, 0), (.014, -.014), (.027, -.018), (.027, -.028), (0, -.034)], (.14, -.106, -.055), "y", 18)
            b.lathe("JOYSTICK", "black", [(0, 0), (.024, 0), (.012, -.018), (.008, -.022), (.008, -.075), (.016, -.082), (.016, -.105), (0, -.112)], (.045, -.103, -.055), "y", 14)
    b.box("PANEL ROOF", m, (d - .31, d + .31), (y - .17, y + .13), (DECK + .535, DECK + .550), .006)
    for s in (-1, 1):
        b.beam("PANEL ROOF STAY", "chassis", (d + s * .285, y + .09, DECK + .28), (d + s * .285, y + .09, DECK + .54), .025, .025, .003)
    b.hose([(d - .10, y + .06, DECK + .22), (d - .10, y + .11, DECK + .12), (d - .10, y + .13, DECK + .01)], .014)
    b.gland(d - .10, y + .13, DECK)
    # cable rollers for the trench, standing in a rack on the left; grips hanging on the hood
    if v.rollers == "yes" and b.near:
        x0, yy = g.d2 - g.R - .05, .98
        k_ = int((g.d1 + g.R + .10 - x0) / .235)
        for k in range(k_):
            cable_roller(b, x0 + .12 + .235 * k, yy, DECK + .005, m)
        for z in (DECK + .055, DECK + .30):
            b.pipe("ROLLER RACK", "galv", [(x0 - .03, yy + .14, z), (x0 + .235 * k_ + .03, yy + .14, z)], .014, 8)
        for c in (x0 - .03, x0 + .235 * k_ + .03):
            b.pipe("ROLLER RACK", "galv", [(c, yy + .14, DECK), (c, yy + .14, DECK + .34)], .014, 8)


def cable_roller(b, d, y, z, m):
    """A cable roller as it lies in the trench: a waisted roller between two loops of bent tube."""
    b.lathe("CABLE ROLLER", "yellow_hose", [(0, -.085), (.062, -.085), (.062, -.078), (.030, -.03), (.028, 0), (.030, .03), (.062, .078), (.062, .085), (0, .085)], (d, y, z + .17), "y", 9, angle=50)
    for s in (-1, 1):
        b.pipe("ROLLER FRAME", "galv", [(d - .095, y + s * .10, z + .012), (d, y + s * .10, z + .17), (d + .095, y + s * .10, z + .012)], .010, -1 if b.close else 3)
    for q in (-.095, .095):
        b.pipe("ROLLER FRAME", "galv", [(d + q, y - .10, z + .012), (d + q, y + .10, z + .012)], .010, -1 if b.close else 3)
    b.pipe("ROLLER PIN", "steel", [(d, y - .108, z + .17), (d, y + .108, z + .17)], .008, -1 if b.close else 3)


# --------------------------------------------------------------------------------------------- under a cover
def cover(b, v, g, work):
    """A roof on four posts; its sides fold up at work, the rear too, so the winch stands in a dry box on the road."""
    L, y, p, z0 = g.L, Y, .07, DECK + .015
    zt = roof_at(v, g)
    lo, hi = z0 + .004, zt - .075
    mid = L / 2
    for d in (p / 2, L - p / 2):
        b.box("COVER POST", "alu", (d - p / 2, d + p / 2), (y - p, y), (z0, zt - .02), .012, 2, both=True)
    b.box("COVER POST", "alu", (mid - .03, mid + .03), (y - .05, y - .004), (z0, zt - .02), .008, both=True)
    b.box("ROOF RAIL", "alu", (0, L), (y - p, y), (zt - .072, zt), .018, 3, both=True)
    for d in (0, L - p):
        b.box("ROOF RAIL", "alu", (d, d + p), (-y + p, y - p), (zt - .072, zt), .018, 3)
    b.box("COVER ROOF", "plate_white", (p, L - p), (-y + p, y - p), (zt - .035, zt - .008), 0)
    b.box("COVER FRONT", "body", (.010, .040), (-y + p, y - p), (z0, zt - .06), 0)
    for d in np.arange(.9, L - .3, .9) if b.near else ():
        b.box("ROOF BOW", "alu", (d - .02, d + .02), (-y + p, y - p), (zt - .070, zt - .034), 0)
    for s, tail in ((1, ".L"), (-1, ".R")):
        with b.other_side(s < 0):
            for k, (a, e) in enumerate(((p + .005, mid - .033), (mid + .033, L - p - .005))):
                with b.move(f"cover_{k + 1}{tail}", ((a + e) / 2, y + .004, hi), "x", 95.0, 88.0 if work else 0.0):
                    b.planks("COVER FLAP", "body", a, e, lo, hi, y - .010, plank=.22, rim_mat="alu", inside="plate_white")
                    for t in (a + .25, e - .25):
                        b.latch(t, y - .009, lo + .11)
                for t in (a + .15, e - .15):
                    b.hinge(t, y + .002, hi)
                if work:
                    for t in (a + .03, e - .03):
                        b.gas_spring((t, y - .06, hi - .55), (t, y + .50, hi - .045))
    w = y - p - .005
    with b.move("cover_rear", (L - .006, 0, hi), "y", 95.0, 88.0 if work else 0.0):
        with b.set_at((L - .010, 0, 0), turn("z", 90)):
            b.planks("COVER FLAP", "body", -w, w, lo, hi, 0, plank=.22, rim_mat="alu", inside="plate_white")
            for t in (-w + .3, w - .3):
                b.latch(t, .001, lo + .11)
    if work:
        for s in (1, -1):
            b.gas_spring((L - .06, s * (w - .03), hi - .55), (L + .49, s * (w - .03), hi - .045))
    b.end_lamps(L + .010, y - .16, zt - .036, -.005)
    b.beacon(.25, -.80, zt - .002, "body_beacon")
    b.beacon(L - .25, .80, zt - .002, "body_beacon_rear")
    for d in (.9, L - .9) if b.near else ():
        b.box("ROOM LAMP", "white_lamp", (d - .30, d + .30), (-.05, .05), (zt - .088, zt - .070), .006)


def bend(g):
    """How far off straight the rope comes to its guide when that stands at the end of its way, degrees."""
    return math.degrees(math.atan2(max(g.ys[-1] - g.mid, g.mid - g.ys[0]) + g.wide / 2 - .06, g.df - g.dg))


def check(v, lay):
    """Much thick rope makes a large drum: then the guide stands too near the capstans on a short bed."""
    if (lay is not None and lay.crane and "low_boom" in lay.crane.gives and lay.one("crane_at") == "behind_cab"
            and lay.one("crane_pose") in ("bed", "moving")):
        return (("The boom cylinder would hit the front of the winch body. Move the crane or raise its boom",
                 ("crane_pose", "crane_at", "crane", "body")),)
    most = 42 if v.stores == "one" else 55
    if bend(shape(v)) > most:
        for L in np.arange(v.length, 6.41, .05):
            if bend(shape(SimpleNamespace(pull=v.pull, rope=v.rope, stores=v.stores, length=float(L)))) <= most:
                return ((f"{v.rope or 500:.0f} m of rope for {v.pull or 100:.0f} kN need a body of {L:.2f} m: on a shorter one it comes to its drum too much askew", ("body_length", "body_rope", "body_pull", "body_stores")),)
    return ()


def roof_at(v, g):
    return max(DECK + 1.62, g.top + .28)


def high(v):
    g = shape(v)
    return roof_at(v, g) + .16 if v.canopy == "yes" else DECK + 1.50


FLOORS = {"winch": lambda v: [floor(DECK, .10, v.length - .10, 2.36, rails_strong(.1, v.length, 2.5), 2.5)]}
O = Option
READY = (
    Ready("orange", "Orange, dark frame", {"scheme": "one", "c1": "RAL 2011", "c2": "RAL 9016", "frame": "RAL 7021"}, {"machine": "grey"}),
    Ready("yellow_blue", "Blue truck, yellow machine", {"scheme": "one", "c1": "RAL 5010", "c2": "RAL 9016", "frame": "RAL 7021"}, {"machine": "yellow"}),
    Ready("white_blue", "White, blue machine", {"scheme": "one", "c1": "RAL 9016", "c2": "RAL 5010", "frame": "RAL 9005"}, {"machine": "blue"}),
    Ready("grid", "Grid operator: white with orange", {"scheme": "line", "c1": "RAL 9010", "c2": "RAL 2009", "frame": "RAL 7021"}, {"machine": "orange", "canopy": "yes"}),
    Ready("green", "Green, grey machine", {"scheme": "cab", "c1": "RAL 6005", "c2": "RAL 7035", "frame": "RAL 9005"}, {"machine": "grey"}),
)
MODULE = Body("winch", "Mobile winch", make, weight=0, version=2, hangs=.32, length=(4.7, 6.4, .05, 5.4), high=high, width=lambda v: 2.49, usual={"rear": ("lamps",), "left": ("side_locker",), "right": ("side_locker",)}, gives=("open", "drums"), least=lambda v: 1.0,
              fields=(Number("pull", "Pulls", 30, 200, 10, "kN"), Number("rope", "Rope aboard", 300, 1000, 100, "m"),
                      Field("canopy", "Cover over it", (O("no", "None", 6), O("yes", "Box, its sides fold up", 4))),
                      Field("stores", "Rope drums", (O("one", "One", 7), O("two", "Two: steel rope and pilot rope", 3))),
                      Field("drive", "Driven by", (O("engine", "Its own engine under a hood", 7), O("truck", "The truck's engine", 4))),
                      Field("hold", "Holds the truck", (O("spade", "Spade into the ground", 7), O("legs", "Two legs with feet", 3))),
                      Field("guard", "Guard before the capstans", (O("yes", "Perforated plate", 7), O("no", "None", 2))),
                      Field("rollers", "Cable rollers aboard", (O("yes", "Yes", 6), O("no", "No", 3))),
                      Field("machine", "The machine's colour", (O("grey", "Light grey", 5), O("body", "As the truck", 4), O("yellow", "Yellow", 3), O("orange", "Orange", 2), O("blue", "Blue", 3))),
                      Field("used", "Oil and mud", (O("worked", "Some", 6), O("new", "None: new", 3), O("dirty", "Much", 2))),
                      Field("pose", "Now", (O("road", "On the road", 9), O("work", "Pulling a cable", 0)))),
              standing=lambda v: v.pose == "work", mass=lambda v: 2.0 + .014 * (v.pull or 100) + .0011 * (v.rope or 500) + (.5 if v.canopy == "yes" else 0), asks=("bed", "frame_z"), check=check, painted={"works": "The winch"}, ready=READY)
