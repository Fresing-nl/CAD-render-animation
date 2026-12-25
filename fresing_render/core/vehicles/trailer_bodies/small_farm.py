"""Bodies for a farm, and the container a hook pulls onto its rails (task 0884i). Real sizes: tasks/0884/REF-trailers.md i.
x = 0 the bed's front edge, z = 0 its top. What tips has the node "tip"."""
from __future__ import annotations

import math

import numpy as np

from ..chassis import _steel as S
from ..spec import Field, Option
from ..trailer_chassis._kit import Bench, Door, revolve
from ..trailer_frame import Body
from . import _small as K, _tools as G

FARM = (("farm", "It is made for the farm frame"),)
_opt = lambda i, label, *o: Field(i, label, tuple(Option(*q) for q in o))                              # noqa: E731
_FILL = Field("filled", "Loaded with", tuple(Option(*o) for o in G.FILLED[:-1]))
TILT = 50.0


# --------------------------------------------------------------------------------------------- the tipper
def farm_tipper(v):
    s = Bench(v, zone=1)
    L, w, H, z = v.long, v.wide / 2, v.height, .16
    up = v.tip == "up"
    s.box("BODY FLOOR", "body", (.004, L), (-w + .03, w - .03), (z - .012, z), .003, 0, node="tip")
    for d in np.linspace(.12, L - .12, max(4, round(L / (.55 if s.near else 1.6)))):
        s.box("BODY BEARER", "body", (d - .035, d + .035), (-w + .05, w - .05), (z - .10, z - .012), .005, node="tip")
    s.box("BODY RUNNER", "body", (.05, L - .05), (.36, .48), (.003, z - .10), .005, both=True, node="tip")
    lean = .05                                                        # the walls lean out a little; pressed ribs stiffen them
    for q in (1, -1):
        s.add(S.loft("BODY WALL", "body", [(s.x(d), [(q * (w - lean - .006), z), (q * (w - .006), z + H - .003), (q * (w - .030), z + H - .003), (q * (w - lean - .030), z)]) for d in (.002, L - .04)], node="tip"))
        for d in np.linspace(.04, L - .10, max(3, round(L / (.62 if s.near else 1.8)))):
            s.add(S.loft("BODY RIB", "body", [(s.x(e), [(q * (w - lean - .010), z - .08), (q * w, z + H - .02), (q * (w - .02), z + H - .02), (q * (w - lean - .03), z - .08)]) for e in (d - .04, d + .04)], node="tip"))
        s.box("BODY RIM", "body", (-.01, L - .02), K.span(q, w - .075, w), (z + H - .09, z + H), .012, node="tip")
    s.box("BODY FRONT", "body", (0, .025), (-w + lean + .02, w - lean - .02), (z, z + H - .02), .004, 0, node="tip")
    s.box("BODY RIM", "body", (-.008, .07), (-w + .073, w - .073), (z + H - .088, z + H - .001), .012, node="tip")
    for y in (-w * .5, 0, w * .5):
        s.box("BODY RIB", "body", (-.04, .004), (y - .05, y + .05), (z - .02, z + H - .06), .008, node="tip")
    s.box("FRONT WINDOW", "smoke", (-.003, .029), (-.36, .36), (z + H * .62, z + H * .84), .003, 0, node="tip")
    # the tailgate: hinged at the top, two rams lift it; in it a slide for grain
    s.box("TAILGATE", "body", (L - .035, L), (-w + lean + .01, w - lean - .01), (z + .005, z + H - .03), .006, 0, node="tailgate")
    for y in np.linspace(-w + .18, w - .18, 5 if s.near else 2):
        s.box("TAILGATE RIB", "body", (L, L + .045), (y - .04, y + .04), (z + .02, z + H - .05), .008, node="tailgate")
    s.box("GRAIN SLIDE", "steel", (L + .046, L + .058), (-.24, .24), (z + .05, z + .46), .003, node="tailgate")
    s.tube("SLIDE LEVER", "steel", [(L + .06, .10, z + .44), (L + .10, .10, z + .62), (L + .10, -.14, z + .62)], .010, 6, node="tailgate")
    s.m.doors["tailgate"] = Door((s.x(L - .02), 0.0, z + H - .02), "y", -(TILT + 8.0), "tip")
    for q in (1, -1):
        s.tube("TAILGATE RAM", "chassis", [(L - .80, q * (w + .0), z + H * .62), (L - .28, q * (w + .0), z + H * .88)], .032, 12 if v.close else 6, node="tip")
        s.tube("TAILGATE RAM ROD", "chrome", [(L - .28, q * (w + .0), z + H * .88), (L - .05, q * (w + .0), z + H - .02)], .018, 8, node="tip")
    if v.filled != "none":
        G.heap(s, .04, L - .05, w - lean - .03, z + H * (.80 if not up else .30), z + H * (1.10 if not up else .52), v.filled, "tip", 2 if not up else 1)
    if v.cover == "rolled":
        s.tube("ROLLED COVER", "tarp", [(.05, w - .02, z + H + .06), (L - .05, w - .02, z + H + .06)], .055, 12, node="tip")
    s.m.doors["tip"] = Door((s.x(L - .22), 0.0, -.02), "y", TILT)
    if up:                                                            # the ram: from the frame up to the floor
        a = np.array([L * .42, -.16])
        q = np.array([L * .30, z - .06]) - np.array([L - .22, -.02])
        t = math.radians(TILT)
        b = np.array([L - .22, -.02]) + np.array([q[0] * math.cos(t) + q[1] * math.sin(t), -q[0] * math.sin(t) + q[1] * math.cos(t)])
        for k, r in enumerate((.095, .080, .065, .050)):
            c, e = a + (b - a) * k / 4, a + (b - a) * (k + 1) / 4
            s.tube("TIP RAM", "chrome" if k else "body", [(c[0], 0, c[1]), (e[0], 0, e[1])], r, 20 if v.close else 10)
    return s.ready([(0, L, w, 0, z + H)])


# --------------------------------------------------------------------------------------------- the bale bed
def bale_bed(v):
    s = Bench(v, zone=1)
    L, w, H = v.long, v.wide / 2, v.height
    n = max(6, round(2 * w / .20)) if s.near else 1
    for a, b in zip(np.linspace(-w + .06, w - .06, n + 1)[:-1], np.linspace(-w + .06, w - .06, n + 1)[1:]):
        s.box("BED PLANK", "wood", (.05, L - .05), (a + .003, b - .003), (-.008, .030), .003, 0)
    s.box("BED EDGE", "body", (0, L), (w - .06, w), (-.10, .036), .008, both=True)
    for d in (.0, L - .05):
        s.box("BED EDGE", "body", (d, d + .05), (-w + .06, w - .06), (-.10, .036), .008)
    for d in np.linspace(.25, L - .25, max(4, round(L / (.7 if s.near else 2)))):
        s.box("BED BEARER", "body", (d - .035, d + .035), (-w + .04, w - .04), (-.095, -.010), .005)
    for d, i in ((.05, 1), (L - .05, -1)):                            # racks at both ends that the bales lean on
        for y in np.linspace(-w + .08, w - .08, 4):
            s.tube("RACK POST", "body", [(d, y, .02), (d - i * .02, y, H)], .030, 10 if s.v.close else 5)
        for z in np.linspace(.35, H, max(3, round(H / .42))):
            s.tube("RACK BAR", "body", [(d - i * .02 * z / H, -w + .06, z), (d - i * .02 * z / H, w - .06, z)], .024, 10 if s.v.close else 5)
        for q in (1, -1):
            s.tube("RACK BRACE", "body", [(d, q * (w - .08), H * .55), (d + i * .42, q * (w - .08), .03)], .022, 6)
    for d in np.linspace(.5, L - .5, max(3, round(L / 1.4))) if s.near else ():
        s.tube("LASHING LUG", "steel", [(d - .045, w + .004, -.05), (d - .045, w + .022, -.02), (d + .045, w + .022, -.02), (d + .045, w + .004, -.05)], .007, 6, both=True)
    return s.ready([(0, L, w, -.10, .03), (0, .1, w * .8, 0, H), (L - .1, L, w * .8, 0, H)])


# --------------------------------------------------------------------------------------------- the slurry tank
def slurry(v):
    """A round tank on the frame, a hatch, a suction arm on the left, a plate or a boom that spreads behind."""
    s = Bench(v, zone=1)
    L, r = v.long, v.height / 2
    zc = r + .10
    skin = {"galv": "galv", "painted": "body"}[v.look]
    G.shell(s, "TANK", skin, .28, L - .28, zc, r, 72 if v.close else 40 if s.near else 14, .20)
    for d in np.linspace(.42, L - .42, max(3, round(L / 1.15))):
        G.hoop(s, d, zc, r, .06, .014, skin)
    for d in np.linspace(.75, L - .75, max(2, round(L / 1.8))):
        for q in (1, -1):
            s.side_plate("TANK SADDLE", skin, [(d - .16, -.12), (d + .16, -.12), (d + .12, r * .40), (d - .12, r * .40)], K.span(q, .48, .50), both=False)
            s.box("TANK FOOT", skin, (d - .18, d + .18), K.span(q, .36, .58), (.0, .020), .004)
    # on top: the hatch and a sight tube at the front
    s.add(revolve("TANK HATCH RING", skin, [(.26, -.02), (.30, -.02), (.30, .09), (.26, .09)], v.pick(32, 20, 8), "z", closed=True).moved(t=(s.x(L * .42), 0, zc + r)))
    s.add(revolve("TANK HATCH", skin, [(0, .125), (.18, .120), (.31, .100), (.31, .088), (0, .088)], v.pick(32, 20, 8), "z", node="hatch").moved(t=(s.x(L * .42), 0, zc + r)))
    s.m.doors["hatch"] = Door((s.x(L * .42 + .31), 0.0, zc + r + .09), "y", 105.0)
    # at the front: the pump, its pipes and a ladder
    s.add(S.turned("PUMP", "castiron", [(0, 0), (.15, 0), (.17, .03), (.17, .34), (.15, .37), (0, .37)], (s.x(-.05), -.18, .22), (s.x(-.05), 1, .22), v.pick(28, 16, 8)))
    s.tube("PUMP PIPE", "galv", [(-.05, .10, .38), (-.05, .10, zc + r * .3), (-.05, .10, zc + r + .12), (.35, .10, zc + r + .12), (.55, .10, zc + r - .04)], .040, 12, spline=4)
    if s.near:
        for y in (-.42, -.14):
            s.tube("LADDER SIDE", "galv", [(.05, y - .1, .10), (.05, y - .1, zc + r * .95), (.55, y - .1, zc + r + .05)], .016, 6)
        for z in np.arange(.30, zc + r * .9, .28):
            s.tube("LADDER RUNG", "galv", [(.05, -.52, z), (.05, -.24, z)], .013, 6)
        s.tube("SIGHT TUBE", "clear", [(.0, .42, zc - r * .62), (.0, .42, zc + r * .62)], .022, 10)
    # the suction arm: along the left side for the road, swung out to reach a pit
    d0, z0, y = .85, zc - r * .30, r + .045
    reach = min(4.0, L * .62)
    s.tube("SUCTION PIPE", "galv", [(d0, r * .93, z0), (d0, y + .10, z0)], .085, 16 if v.close else 8)
    s.tube("SUCTION ARM", "galv", [(d0, y + .10, z0), (d0 + .22, y + .10, z0 + .10), (d0 + reach * .55, y + .10, z0 + .30), (d0 + reach, y + .10, z0 + .10)], .080, 16 if v.close else 8, node="arm", spline=5)
    s.tube("SUCTION HOSE", "rubber", [(d0 + reach * .55, y + .10, z0 + .30), (d0 + reach * .72, y + .10, z0 + .28)], .098, 14 if v.close else 8, node="arm")
    s.add(S.turned("SUCTION CONE", "rubber", [(.08, 0), (.10, 0), (.17, .20), (.155, .20)], (s.x(d0 + reach - .02), y + .10, z0 + .10), (s.x(d0 + reach + 1), y + .10, z0 - .1), v.pick(24, 14, 7), node="arm"))
    s.tube("ARM RAM", "chassis", [(d0 + .05, r * .92, z0 + .30), (d0 + .75, y + .02, z0 + .28)], .030, 10)
    s.box("ARM REST", skin, (d0 + reach * .82, d0 + reach * .86), (r * .80, y + .20), (z0 - .02, z0 + .03), .005)
    s.m.doors["arm"] = Door((s.x(d0), y + .10, z0), "z", -95.0)
    # what spreads
    s.tube("OUTLET", "galv", [(L - .30, 0, zc - r * .55), (L + .06, 0, zc - r * .55), (L + .20, 0, zc - r * .40)], .080, 14 if v.close else 8, spline=3)
    s.box("SLIDE VALVE", "steel", (L - .02, L + .02), (-.14, .14), (zc - r * .55 - .14, zc - r * .55 + .26), .010)
    if v.spreads == "plate":
        s.add(S.loft("SPLASH PLATE", "galv", [(s.x(L + .24 + .20 * k), [(-.12 - .20 * k, zc - r * .40 + .10 + .04 * k), (.12 + .20 * k, zc - r * .40 + .10 + .04 * k), (.12 + .20 * k, zc - r * .40 + .115 + .04 * k), (-.12 - .20 * k, zc - r * .40 + .115 + .04 * k)]) for k in (0, 1)]))
    else:                                                             # a boom with hoses, folded along both sides of the tank's end
        z = .10
        s.box("BOOM MIDDLE", "body", (L + .28, L + .42), (-1.05, 1.05), (z, z + .14), .010)
        s.add(revolve("SPREADER HEAD", "galv", [(0, 0), (.24, 0), (.26, .04), (.26, .26), (.20, .32), (0, .32)], v.pick(28, 16, 8), "z").moved(t=(s.x(L + .35), 0, z + .20)))
        s.box("BOOM HOLDER", "body", (L - .10, L + .30), (.30, .42), (-.12, z + .06), .008, both=True)
        for q, i in ((1, "boom_l"), (-1, "boom_r")):
            reach2 = min(2.1, zc + r - z)
            s.box("BOOM WING", "body", (L + .30, L + .40), K.span(q, .97, 1.05), (z + .16, z + reach2), .010, node=i)
            for k in range(7 if s.near else 0):
                h = z + .28 + (reach2 - .3) * k / 7
                s.tube("BOOM HOSE", "black", [(L + .42, q * 1.01, h), (L + .47, q * 1.09, h + .02), (L + .47, q * 1.25, h - .02)], .020, 6, node=i)
            s.m.doors[i] = Door((s.x(L + .35), q * 1.01, z + .14), "x", -q * 90.0)
        for k in range(8 if s.near else 0):
            y0 = -.91 + .26 * k
            s.tube("BOOM HOSE", "black", [(L + .43, y0, z + .10), (L + .50, y0, z + .02), (L + .50, y0, z - .30)], .020, 6)
    return s.ready([(.1, L - .1, r * .7, .1, 2 * r), (d0, d0 + reach, r + .15, z0 - .05, z0 + .3)])


# --------------------------------------------------------------------------------------------- the roll-off container
def _inner(v):
    return v.height


def roll_container(v):
    """The open container for rubble: runners below, ribs, two doors behind, the eye for the hook in front."""
    s = Bench(v, zone=1)
    L, H = v.long, v.height
    w, z = 1.25, .17
    for y in (.53, -.53):
        s.box("CONTAINER RUNNER", "body", (.22, L), (y - .055, y + .055), (.005, z), .008)
    for d in np.linspace(.12, L - .12, max(4, round(L / (.60 if s.near else 2)))):
        s.box("CROSS MEMBER BEAM", "body", (d - .035, d + .035), (-w + .04, w - .04), (.07, z - .003), .004)
    s.box("CONTAINER FLOOR", "steel", (.05, L - .04), (-w + .063, w - .063), (z, z + .006), 0, 0)
    for q in (1, -1):
        s.box("CONTAINER WALL", "body", (.03, L - .05), K.span(q, w - .066, w - .060), (z - .001, z + H - .003), 0, 0)
        for d in np.linspace(.06, L - .10, max(4, round(L / (.58 if s.near else 1.8)))):
            s.box("CONTAINER RIB", "body", (d - .035, d + .035), K.span(q, w - .062, w - .003), (.05, z + H - .05), .010)
        s.box("CONTAINER RIM", "body", (.0, L - .03), K.span(q, w - .085, w), (z + H - .08, z + H), .014)
        for d in np.linspace(.4, L - .5, max(4, round(L / .7))) if s.near else ():
            s.tube("NET HOOK", "body", [(d, q * w, z + H - .22), (d, q * (w + .022), z + H - .24), (d, q * (w + .022), z + H - .19)], .006, 5)
    s.box("CONTAINER FRONT", "body", (.028, .04), (-w + .063, w - .063), (z - .002, z + H - .004), 0, 0)
    s.box("CONTAINER RIM", "body", (.002, .08), (-w + .083, w - .083), (z + H - .078, z + H - .001), .014)
    h = min(1.42, z + H - .10)                                        # the bow the hook takes: its eye 1.57 m above the ground beam's foot
    for q in (1, -1):
        s.box("HOOK BOW", "body", (-.03, .05), K.span(q, .13, .22), (.02, h + .10), .010)
    s.tube("HOOK EYE", "steel", [(-.13, -.15, h), (-.13, .15, h)], .025, 14 if v.close else 6)
    for q in (1, -1):
        s.side_plate("HOOK EYE PLATE", "body", [(.03, h - .16), (-.14, h - .05), (-.17, h + .02), (-.12, h + .05), (.03, h + .12)], K.span(q, .15, .175), both=False)
    s.add(revolve("CONTAINER ROLLER", "steel", [(0, -.09), (.085, -.09), (.085, .09), (0, .09)], v.pick(24, 14, 6), "y").moved(t=(s.x(L - .12), .72, .088)), both=True)
    G.door_leaves(s, L, 2 * w - .04, z - .02, z + H - .01, "body", far=265.0, thick=.05, bars=1, zone=1, lining="body")
    if v.filled != "none":
        G.heap(s, .06, L - .07, w - .07, z + H * .72, z + H * 1.02, v.filled, peaks=3, lumps=.06)
    if v.cover == "net":
        m = 9 if s.near else 3
        for y in np.linspace(-w, w, m):
            s.tube("NET", "mark_green", [(0, y, z + H + .015), (L * .5, y, z + H + .012 + (.10 if abs(y) < w * .8 else 0)), (L, y, z + H + .015)], .005, 4, spline=6)
        for d in np.linspace(0, L, round(L / (.30 if v.close else .5)) if s.near else 4):
            s.tube("NET", "mark_green", [(d, -w, z + H + .014), (d, -w * .6, z + H + .06), (d, w * .6, z + H + .06), (d, w, z + H + .014)], .005, 4, spline=3)
    return s.ready([(0, L, w, 0, z + H)])


def _tipped(v):
    t, L, H = math.radians(TILT), v.long, v.height + .16
    return (L - .22) * math.sin(t) + H * math.cos(t) + .12


_TIP_AWAY = {("tip", "up"): {"tip": 1.0, "tailgate": 1.0}, ("gate", "open"): {"tailgate": .40}}
_ROLL_AWAY = {("doors", "rear"): {"door_rl": 1.0, "door_rr": 1.0}}
_SLURRY_AWAY = {("arm", "out"): {"arm": 1.0}, ("boom", "out"): {"boom_l": 1.0, "boom_r": 1.0}, ("hatch", "open"): {"hatch": 1.0}}
_s = lambda i, label, a, b: Field(i, label, (Option(*a, 1), Option(*b, 0)))                            # noqa: E731

MODULES = (
    Body("farm_tipper", "Farm tipper", G.opens(_TIP_AWAY)(farm_tipper), weight=.3, asks=("long", "wide", "height"), height=(.7, 2.2, .01, 1.5), closed=False, dense=.5, needs=FARM, gives=("open",),
         fields=(_FILL, _opt("cover", "Cover", ("none", "None", 2), ("rolled", "Rolled up along the side", 1))), high=lambda v: _tipped(v) if v.tip == "up" else v.height + .16 + max(.13 if v.cover == "rolled" else 0, .10 * v.height + .03 if v.filled != "none" else 0) + (.10 if v.gate == "open" else 0),
         states=(_s("tip", "Body", ("down", "Down"), ("up", "Tipped")), _s("gate", "Tailgate", ("shut", "Shut"), ("open", "Lifted a little"))), away=_TIP_AWAY, special=lambda v: v.tip == "up" or v.gate == "open",
         back=lambda v: v.height + .35 if v.tip == "up" or v.gate == "open" else .11, aside=lambda v: .035, mass=lambda v: .10 + v.long * (.10 + .11 * v.height), moving={"tip": "Body", "tailgate": "Tailgate"}),
    Body("bale_bed", "Bed for bales, a rack at each end", bale_bed, weight=.3, asks=("long", "wide", "height"), height=(.9, 2.2, .01, 1.5), closed=False, dense=.25, gives=("open", "bales"), high=lambda v: v.height + .03, mass=lambda v: .10 + .11 * v.long, usual={"edge": ()}),
    Body("slurry", "Slurry tank", G.opens(_SLURRY_AWAY)(slurry), weight=.3, asks=("long", "wide", "height"), height=(1.5, 1.9, .01, 1.9), dense=1.0, needs=FARM,
         fields=(_opt("look", "Tank", ("galv", "Galvanised", 2), ("painted", "Painted", 1)), _opt("spreads", "Spreads with", ("plate", "A plate that throws", 1), ("boom", "A boom with hoses", 1))),
         high=lambda v: v.height + .10 + (.24 if v.hatch != "open" else .78), states=(_s("arm", "Suction arm", ("in", "Along the tank"), ("out", "Swung out")), _s("boom", "Boom", ("in", "Folded"), ("out", "Out to both sides")), _s("hatch", "Hatch", ("shut", "Shut"), ("open", "Open"))),
         away=_SLURRY_AWAY, special=lambda v: v.arm == "out" or v.boom == "out" or v.hatch == "open", aside=lambda v: 4.2 if v.arm == "out" else 2.2 if v.boom == "out" and v.spreads == "boom" else max(0.0, v.height / 2 + .32 - v.wide / 2), back=lambda v: .56 if v.spreads == "boom" else .50,
         out=lambda v: .18, mass=lambda v: .6 + .42 * v.long * v.height / 1.9, moving={"arm": "Suction arm", "boom_l": "Boom, left", "boom_r": "Boom, right", "hatch": "Hatch"}),
    Body("roll_container", "Roll-off container", G.opens(_ROLL_AWAY)(roll_container), weight=.4, asks=("long", "wide", "height"), height=(.9, 2.4, .01, 1.6), closed=False, dense=.9, needs=(("rails", "It is pulled onto rails"),),
         fields=(_FILL, _opt("cover", "Over it", ("none", "Nothing", 2), ("net", "A net", 1))), high=lambda v: v.height + .17 + (.16 if v.cover == "net" else .06 if v.filled != "none" else 0), states=(_s("doors", "Rear doors", ("shut", "Shut"), ("rear", "Open")),), away=_ROLL_AWAY,
         special=lambda v: v.doors != "shut", aside=lambda v: .12 if v.doors != "shut" else 0.0, back=lambda v: .10, out=lambda v: .18, mass=lambda v: .55 + v.long * (.12 + .16 * v.height), moving={"door_rl": "Rear door, left", "door_rr": "Rear door, right"}),
)
