"""What stands on the roof, hangs at the rear and along the sides, and the mirrors (task 0888a, plain). Sizes: REF-buses.md, part 5."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from ..bus_frame import Mirror, Number, Thing
from ..parts import mirror as head
from ._kit import Bench, loft, part, rbox, revolve, tube

PACK = .72                              # metres of the roof one pack of batteries takes


def lid(name, mat="body", deep=.0, ribs=0):
    """A box on the roof: ``v.length`` long, as wide and high as the thing says."""
    def make(v, w, h):
        b, L = Bench(v), v.length
        b.block(name, mat, (L, w, h), (-L / 2, 0, h / 2), min(.05, h / 3) if b.near else 0, v.pick(3, 1, 0), far=h > .15)
        for k in range(ribs if v.close else 0):
            b.block("ROOF GRILLE LINE", "black", (.03, w * .8, .006), (-L * (k + 1) / (ribs + 1), 0, h + .001), 0, 0)
        return b.done()
    return make


def box(i, label, name, long, w, h, mat="body", ribs=0, **kw):
    draw = lid(name, mat, 0, ribs)
    return Thing(i, label, lambda v: draw(v, w, h), asks=("length",), room=lambda v: long, high=lambda v: h, wide=lambda v: w, **kw)


def whole(n) -> int:
    """A number of packs from a text: it may be 3.0."""
    return int(round(n or 1))


def packs(v):
    b, L = Bench(v), v.length
    b.block("BATTERY COVER", "body", (L, 2.05, .26), (-L / 2, 0, .13), .05 if b.near else 0, v.pick(3, 1, 0), far=True)
    for k in range(1, whole(v.packs)) if v.close else ():
        b.block("BATTERY JOINT", "black", (.012, 2.0, .004), (-.05 - PACK * k, 0, .2605), 0, 0)
    return b.done()


def bottles(n, r, name, mat):
    def make(v):
        b, L = Bench(v), v.length
        for k in range(n):
            y = (k - (n - 1) / 2) * (2 * r + .04)
            b.rail(name, mat, [(-.02, y, r + .03), (-.12, y, r + .03), (-L + .12, y, r + .03), (-L + .02, y, r + .03)], r, v.pick(20, 12, 5))
        b.block("BOTTLE COVER", "body", (.05, 2.0, 2 * r + .08), (-.025, 0, r + .04), .02 if b.near else 0, 1 if b.near else 0)
        b.boxes = [((L, n * (2 * r + .04), 2 * r + .05), (-L / 2, 0, r + .03))]
        return b.done()
    return make


def rails(v):
    b, L = Bench(v), v.length
    for y in (.55, .30, -.30, -.55):
        b.block("CHARGING RAIL", "alu", (L - .1, .05, .04), (-L / 2, y, .16), .005 if b.near else 0, 1 if b.near else 0)
    for x in (-.15, -L + .15):
        b.block("RAIL HOLDER", "black", (.06, 1.3, .13), (x, 0, .07), 0, 0)
    return b.done()


def arm(v):
    b, L = Bench(v), v.length
    b.block("ARM FOOT", "black", (.8, .9, .12), (-L / 2, 0, .06), .01 if b.near else 0, 1 if b.near else 0)
    for y in (.35, -.35):
        b.rail("CHARGING ARM", "alu", [(-.2, y, .16), (-L + .2, y, .22)], .025, 8)
    b.block("CHARGING ARM HEAD", "black", (.35, 1.1, .05), (-.25, 0, .24), 0, 0)
    return b.done()


def rack(v):
    """Two bicycles across, folded down."""
    b = Bench(v)
    for y in (.45, -.45):
        b.rail("RACK FRAME", "galv", [(0, y, .62), (-.52, y, .62), (-.52, y, .80)], .022, 8)
    for x in (-.18, -.40):
        b.block("RACK RAIL", "alu", (.09, 1.55, .03), (x, 0, .64), 0, 0)
    b.boxes = [((.55, 1.55, .20), (-.275, 0, .71))]
    return b.done()


def ski(v):
    b = Bench(v)
    b.block("SKI BOX", "body", (.50, 1.90, 1.65), (-.31, 0, 1.38), .10 if b.near else 0, v.pick(4, 2, 0), far=True)
    b.lamp("SKI BOX LAMP", "box_tail.L", "tail", (.02, .12, .10), (-.565, .80, 1.10), (-1, 0, 0), .01, both=True)
    b.lamp("SKI BOX LAMP", "box_stop.L", "stop", (.02, .12, .10), (-.565, .80, 1.22), (-1, 0, 0), .01, both=True)
    b.lamp("SKI BOX LAMP", "box_turn.L", "indicator", (.02, .12, .10), (-.565, .80, 1.34), (-1, 0, 0), .01, "lens_amber", both=True, function="left")
    b.block("SKI BOX FOOT", "chassis", (.30, .10, .10), (-.05, 0, .50), 0, 0)
    return b.done()


def ball(v):
    b = Bench(v)
    b.rail("TOW BAR", "chassis", [(.10, 0, .34), (-.09, 0, .34), (-.09, 0, .38)], .02, 10)
    b.block("TOW BALL", "steel", (.05, .05, .05), (-.09, 0, .40), .024 if b.near else 0, 3 if b.near else 0)
    return b.done()


def advert(v):
    b, L = Bench(v), v.length
    b.block("ADVERT FRAME", "alu", (L, .02, .62), (-L / 2, .010, 0), .004 if b.near else 0, 1 if b.near else 0)
    b.block("ADVERT PLATE", "white_lamp", (L - .06, .004, .56), (-L / 2, .0215, 0), 0, 0)
    return b.done()


def mirrors(v):
    b, z = Bench(v), min(v.edge, v.upper_z or 9.0, 3.1) - .22
    arms = [tube("MIRROR ARM", "black", [(-.10, v.half - .16, z + .12), (.16, v.half + .02, z + .16), (.24, v.half + .10, z + .06), (.24, v.half + .10, z - .06)], .022, 10 if b.near else 4)]
    b.pair([*arms, *(p.moved(t=(.24, v.half - .05, z - .28)) for p in head(.52, .26, .14, near=v.close))] if b.near else [rbox("MIRROR ARM", "black", (.14, .26, .50), (.20, v.half + .08, z - .26), 0, 0)])
    return b.done()


def cameras(v):
    """Two short arms at the upper edge of the front corners, a camera in each looking back along the side."""
    b, z = Bench(v), min(v.edge - .13, v.upper_z + .03 if v.upper_z else 9.0, 3.04)
    if not b.near:
        b.pair([rbox("MIRROR CAMERA", "black", (.15, .32, .09), (-.57, v.half + .145, z), 0, 0)])
        return b.done()
    x, y = -.57, v.half                                                  # behind the joint of the front, on the flat of the side
    rows = [(.004, .150, .050, 0, 0), (.05, .125, .044, .01, .004), (.14, .105, .038, .015, .010), (.21, .130, .044, .010, .012), (.27, .165, .050, 0, .010), (.295, .150, .040, 0, .008), (.302, .10, .022, 0, .006)]
    n = v.pick(20, 12, 6)
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    sq = lambda q: np.sign(q) * np.abs(q) ** .55                                                                              # noqa: E731
    rings = [np.stack([x + dx - long / 2 * sq(np.cos(t)), np.full(n, y + out), z + dz + high * sq(np.sin(t))], 1) for out, long, high, dx, dz in rows]
    last = rings[-1]
    body = [loft("MIRROR CAMERA", "black", rings, 45), part("MIRROR CAMERA", "black", np.concatenate([last, [last.mean(0)]]), np.array([(k, (k + 1) % n, n) for k in range(n)]), 45)]
    eye = [revolve("MIRROR CAMERA EYE", m, [(0, d), (r, d), (r, 0)], 16, "x").moved([[-1, 0, 0], [0, 1, 0], [0, 0, -1]], (x - .080, y + .262, z + .010)) for m, r, d in (("bezel", .020, .006), ("gloss", .013, .010))]
    body = [p if np.einsum("ij,ij->", p.V[p.T[:, 0]] - [x, y + .16, z], np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])) > 0 else replace(p, T=p.T[:, ::-1], N=-p.N) for p in body]
    b.pair([*body, *eye])
    return b.done()


HELD = ("energy_roof", "The batteries are not on the roof here: say so under Drive")
MODULES = (
    Thing("batteries", "Batteries", packs, asks=("length",), room=lambda v: .10 + PACK * whole(v.packs), high=lambda v: .26, wide=lambda v: 2.05, mass=lambda v: .52 * whole(v.packs), most=1, each=True, grow="packs", likes=5, mount="rear",
          fields=(Number("packs", "Packs", 2, 9, 1, ""),), needs=(("battery", "Batteries on the roof belong to a battery bus"), HELD), weight=2),
    box("battery_small", "Hybrid battery", "BATTERY COVER", 1.2, 1.7, .26, mass=.35, needs=(("hybrid", "This battery belongs to a hybrid bus"), HELD)),
    Thing("gas_bottles", "Gas bottles", bottles(5, .18, "GAS BOTTLE", "white_lamp"), asks=("length",), room=lambda v: 3.4, high=lambda v: .42, wide=lambda v: 2.0, mass=.75, most=2, needs=(("gas", "Gas bottles belong to a gas bus"),)),
    Thing("hydrogen_bottles", "Hydrogen bottles", bottles(5, .19, "HYDROGEN BOTTLE", "black"), asks=("length",), room=lambda v: 3.2, high=lambda v: .44, wide=lambda v: 2.1, mass=.70, most=2, needs=(("hydrogen", "Hydrogen bottles belong to a hydrogen bus"),)),
    box("aircon", "Air conditioning", "ROOF COOLER", 2.1, 1.9, .20, ribs=6, mass=.22, each=True, weight=4),
    Thing("rails", "Charging rails", rails, asks=("length",), room=lambda v: 1.4, high=lambda v: .20, wide=lambda v: 1.3, mass=.05, mount="front", gives=("rails",), needs=(("battery", "Charging rails belong to a battery bus"), ("-arm", "The bus has a charging arm of its own"))),
    Thing("arm", "Charging arm", arm, asks=("length",), room=lambda v: 1.7, high=lambda v: .28, wide=lambda v: 1.1, mass=.12, mount="front", gives=("arm",), weight=.4, needs=(("battery", "A charging arm belongs to a battery bus"), ("-rails", "The bus has charging rails, the arm is on the pole"))),
    box("hatch", "Roof hatch", "ROOF HATCH", .90, .80, .06, most=3, mass=.01, weight=2),
    box("antenna", "Antenna", "ANTENNA", .22, .10, .07, "black", mount="front", weight=2),
    Thing("bike_rack", "Bicycle rack", rack, where="rear", room=lambda v: .55, slots=("back",), mass=.06, weight=.3, needs=(("-double", "Behind a bus with two decks a bicycle rack covers the flap of the engine"),)),
    Thing("ski_box", "Ski box", ski, where="rear", room=lambda v: .575, slots=("back",), mass=.18, weight=.5, fits=("coach",), not_for=("old",)),
    Thing("tow_bar", "Tow bar", ball, where="rear", room=lambda v: .12, slots=("low",), mass=.04, weight=.3, gives=("ball",), fits=("coach", "regional")),
    Thing("advert", "Advertising frame", advert, where="side", asks=("length",), room=lambda v: v.metres or 2.0, tall=lambda v: .62, most=4, mass=.02, grow="", fields=(Number("metres", "Length", .8, 4.0, .1),), fits=("service", "old_city")),
    Mirror("mirrors", "Mirrors", mirrors, asks=("half", "edge", "upper_z"), weight=3), Mirror("cameras", "Cameras", cameras, asks=("half", "edge", "upper_z"), not_for=("old",)),
)
