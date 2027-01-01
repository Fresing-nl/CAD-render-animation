"""What stands on the roof, hangs at the rear and along the sides (task 0888a, plain; what opens: 0888b). Sizes: REF-buses.md, part 5."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from ..bus_frame import Field, Number, Option, Thing
from ..bus_kit import hollow, swing
from ..bus_open import Opens
from ..kit import Door as Hinge
from ._kit import Bench, part, rbox, revolve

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


COVER = Field("cover", "Cover", (Option("with", "With covers", 5), Option("without", "Without: one sees what is there", 1)))
LETTERS = "abcdefghi"                   # a lid each


def covered(b, name, L, w, h, n, node, share, joint=.006):
    """A housing on the roof: a low frame, over it ``n`` lids side by side along the bus, each hinged at its left edge."""
    v, t = b.v, .055
    if not b.near:
        b.block(name, "body", (L, w, h), (-L / 2, 0, h / 2), 0, 0, far=True)
        return
    for y in (-1, 1):
        b.add(rbox("ROOF FRAME", "body", (L, .028, h - t), (-L / 2, y * (w / 2 - .020), (h - t) / 2), .004, 0))
    for x in (-.014, -L + .014):
        b.add(rbox("ROOF FRAME", "body", (.028, w - .05, h - t), (x, 0, (h - t) / 2), .004, 0))
    b.boxes = [((L, w, h), (-L / 2, 0, h / 2))]
    soft = v.close or n <= 4
    for k in range(n):
        q, d = f"{node}_{LETTERS[k]}", L / n
        lid_ = rbox(name, "body", (d - joint, w, t), (-d * (k + .5), 0, h - t / 2), .016 if soft else 0, v.pick(3, 1, 0) if soft else 0, node=q)
        b.add(*hollow(lid_))
        if v.close:                                                    # two locks, a rib pressed into it
            for x in (-.22, .22):
                b.add(rbox("ROOF LOCK", "black", (.05, .035, .008), (-d * (k + .5) + x * d, -w / 2 + .055, h + .002), .002, 1, node=q))
        b.doors[q] = Hinge((0.0, w / 2 - .012, h - t), "x", -62.0)
    swing(b, {q: share for q in b.doors})


def packs(v):
    b = Bench(v)
    if v.cover == "with":
        covered(b, "BATTERY COVER", v.length, 2.05, .26, whole(v.packs), "battery_cover", v.open_roof)
    elif not b.near:
        b.block("BATTERY COVER", "alu", (v.length, 1.9, .23), (-v.length / 2, 0, .115), 0, 0, far=True)
    return b.done()


def air(v):
    """The air conditioning: under its lid, in which two grilles let the fans blow out."""
    b, L, w, h = Bench(v), v.length, 1.90, .20
    if v.cover == "with":
        covered(b, "ROOF COOLER", L, w, h, 1, "roof_cover", 0.0)
        for k in (-1, 1) if b.near else ():
            x, r = -L / 2 + k * .28 * L, .25
            rows = [(revolve("ROOF GRILLE", "black", [(r + .02, 0), (r + .016, .008), (r, .008), (r - .004, .001), (0, .001)], 40, "z"), 0)]
            rows += [(revolve("ROOF GRILLE", "dark", [(q + .007, .001), (q + .005, .006), (q - .005, .006), (q - .007, .001)], 32, "z"), 0) for q in np.arange(.05, r - .01, .034)] if v.close else []
            rows += [(rbox("ROOF GRILLE", "black", (2 * r, .012, .006), (0, 0, .007), 0, 0), a) for a in ((0, 60, 120) if v.close else ())]
            for p, a in rows:
                c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
                p.node = "roof_cover_a"
                b.add(p.moved(np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]), (x, 0, h)))
        swing(b, {"roof_cover_a": v.open_roof})
    elif not b.near:
        b.block("ROOF COOLER", "alu", (L, 1.8, .20), (-L / 2, 0, .10), 0, 0, far=True)
    return b.done()


def smooth(v):
    """The air conditioning of a coach: a long flat housing with a hump on its middle, both ends run out softly."""
    b, L, w, h = Bench(v), v.length, 1.86, .275
    if v.cover == "without":
        return air(v)
    n, m = v.pick(26, 12, 5), v.pick(22, 11, 5)
    x = np.linspace(0, 1, n)
    ease = lambda q: (lambda t: t * t * (3 - 2 * t))(np.clip(q, 0, 1))                                                       # noqa: E731
    low = np.sqrt(np.clip(1 - (1 - np.clip(np.minimum(x * L / .75, (1 - x) * L / .75), 0, 1)) ** 2.2, 0, 1))
    s = .04 + .56 * low + .40 * ease(np.minimum(x * L - .85, (1 - x) * L - .85) / .50)                                       # a long flat housing, a hump on its middle
    a = np.linspace(0, np.pi, m)
    y, z = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .45, np.sin(a) ** .55
    V = np.concatenate([np.stack([np.full(m, -q * L), y * w / 2 * (.80 + .20 * k), z * h * k], 1) for q, k in zip(x, s)])
    i = np.arange(m - 1)
    T = np.concatenate([np.concatenate([np.stack([k * m + i, (k + 1) * m + i, (k + 1) * m + i + 1], 1), np.stack([k * m + i, (k + 1) * m + i + 1, k * m + i + 1], 1)]) for k in range(n - 1)])
    ends = [np.array([(o + j, o + j + 1, o) for j in range(1, m - 1)]) for o in (0, (n - 1) * m)]
    T = np.concatenate([T, ends[0], ends[1][:, ::-1]])
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    p = part("ROOF COOLER", "body", V, T if f[:, 2].sum() > 0 else T[:, ::-1], 40, node="roof_cover_a")
    b.add(p)
    b.boxes = [((L - .9, w, h), (-L / 2 - .15, 0, h / 2))]
    if b.near:
        b.add(replace(p, name="ROOF COOLER BACK", mat="dark", V=p.V * [1, .985, .97], T=p.T[:, ::-1], N=-p.N))
        for k in range(v.pick(9, 5, 0)):                               # slots at its rear where the warm air leaves
            q = rbox("ROOF GRILLE", "black", (.018, 1.05, .008), (-L + 1.42 + .055 * k, 0, h + .0015), .002 if v.close else 0, v.pick(1, 0, 0))
            q.node = "roof_cover_a"
            b.add(q)
    b.doors["roof_cover_a"] = Hinge((0.0, w / 2 - .05, .02), "x", -62.0)
    swing(b, {"roof_cover_a": v.open_roof})
    return b.done()


def over(name, h, deep=.98):
    """What lies under such a lid, as ``Opens`` needs it."""
    return lambda v: [(-v.length + .035, -.035, -deep, deep, .004, h)]


BARE = lambda v: v.cover == "without"                                                                                         # noqa: E731
PACKS = Opens("roof", {f"battery_cover_{c}": "Cover of the batteries" for c in LETTERS}, "pack_room", over("pack", .195, .985), bare=BARE, nth=lambda v: whole(v.packs))
AIR = Opens("roof", {"roof_cover_a": "Cover of the air conditioning"}, "cooler_room", over("air", .142, .91), bare=BARE)
AIR_LONG = Opens("roof", AIR.nodes, "cooler_room", lambda v: [(-v.length + 1.25, -1.25, -.80, .80, .004, .19)], bare=BARE)
HYBRID = Opens("roof", {"battery_cover_a": "Cover of the battery"}, "pack_room", over("pack", .195, .81), bare=BARE, nth=lambda v: 1)


def small_pack(v):
    b = Bench(v)
    if v.cover == "with":
        covered(b, "BATTERY COVER", v.length, 1.70, .26, 1, "battery_cover", v.open_roof)
    elif not b.near:
        b.block("BATTERY COVER", "alu", (v.length, 1.55, .20), (-v.length / 2, 0, .10), 0, 0, far=True)
    return b.done()


BOTTLES = Opens("roof", {"bottle_cover_a": "Cover of the bottles", "bottle_cover_b": "Cover of the bottles"}, "bottle_room", lambda v: [(-v.length + .035, -.035, -.96, .96, .004, .40)], bare=BARE)


def bottles(h):
    """Gas or hydrogen in long bottles side by side, under two lids or open (what is there: ``rooms.bottle_room``)."""
    def make(v):
        b, L = Bench(v), v.length
        if v.cover == "with":
            covered(b, "BOTTLE COVER", L, 2.0, h, 2, "bottle_cover", v.open_roof)
        elif not b.near:
            b.block("BOTTLE COVER", "white_lamp" if v.power == "gas" else "black", (L, 1.9, .38), (-L / 2, 0, .20), 0, 0, far=True)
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


HELD = ("energy_roof", "The batteries are not on the roof here: say so under Drive")
MODULES = (
    Thing("batteries", "Batteries", packs, asks=("length", "open_roof"), room=lambda v: .10 + PACK * whole(v.packs), high=lambda v: .26, wide=lambda v: 2.05, mass=lambda v: .52 * whole(v.packs), most=1, each=True, grow="packs", likes=5, mount="rear",
          fields=(Number("packs", "Packs", 2, 9, 1, ""), COVER), opens=(PACKS,), moving=PACKS.nodes, needs=(("battery", "Batteries on the roof belong to a battery bus"), HELD), weight=2),
    Thing("battery_small", "Hybrid battery", small_pack, asks=("length", "open_roof"), room=lambda v: 1.2, high=lambda v: .26, wide=lambda v: 1.7, mass=.35, each=True, fields=(COVER,), opens=(HYBRID,), moving=HYBRID.nodes, needs=(("hybrid", "This battery belongs to a hybrid bus"), HELD)),
    Thing("gas_bottles", "Gas bottles", bottles(.45), asks=("length", "power", "open_roof"), room=lambda v: 3.4, high=lambda v: .45, wide=lambda v: 2.0, mass=.75, most=2, each=True, fields=(COVER,), opens=(BOTTLES,), moving=BOTTLES.nodes, needs=(("gas", "Gas bottles belong to a gas bus"),)),
    Thing("hydrogen_bottles", "Hydrogen bottles", bottles(.45), asks=("length", "power", "open_roof"), room=lambda v: 3.2, high=lambda v: .45, wide=lambda v: 2.0, mass=.70, most=2, each=True, fields=(COVER,), opens=(BOTTLES,), moving=BOTTLES.nodes, needs=(("hydrogen", "Hydrogen bottles belong to a hydrogen bus"),)),
    Thing("aircon", "Air conditioning", air, asks=("length", "open_roof"), room=lambda v: 2.1, high=lambda v: .20, wide=lambda v: 1.9, mass=.22, each=True, weight=4, fields=(COVER,), opens=(AIR,), moving=AIR.nodes),
    Thing("aircon_long", "Air conditioning, smooth housing", smooth, asks=("length", "open_roof"), room=lambda v: 4.8, high=lambda v: .28, wide=lambda v: 1.86, mass=.24, most=1, each=True, weight=4, fields=(COVER,), fits=("coach",), not_for=("old", "double"), opens=(AIR_LONG,), moving=AIR_LONG.nodes),
    Thing("rails", "Charging rails", rails, asks=("length",), room=lambda v: 1.4, high=lambda v: .20, wide=lambda v: 1.3, mass=.05, mount="front", gives=("rails",), needs=(("battery", "Charging rails belong to a battery bus"), ("-arm", "The bus has a charging arm of its own"))),
    Thing("arm", "Charging arm", arm, asks=("length",), room=lambda v: 1.7, high=lambda v: .28, wide=lambda v: 1.1, mass=.12, mount="front", gives=("arm",), weight=.4, needs=(("battery", "A charging arm belongs to a battery bus"), ("-rails", "The bus has charging rails, the arm is on the pole"))),
    box("hatch", "Roof hatch", "ROOF HATCH", .90, .80, .06, most=3, mass=.01, weight=2),
    box("antenna", "Antenna", "ANTENNA", .22, .10, .07, "black", mount="front", weight=2),
    Thing("bike_rack", "Bicycle rack", rack, where="rear", room=lambda v: .55, slots=("back",), mass=.06, weight=.3, needs=(("-double", "Behind a bus with two decks a bicycle rack covers the flap of the engine"),)),
    Thing("ski_box", "Ski box", ski, where="rear", room=lambda v: .575, slots=("back",), mass=.18, weight=.5, fits=("coach",), not_for=("old",)),
    Thing("tow_bar", "Tow bar", ball, where="rear", room=lambda v: .12, slots=("low",), mass=.04, weight=.3, gives=("ball",), fits=("coach", "regional")),
    Thing("advert", "Advertising frame", advert, where="side", asks=("length",), room=lambda v: v.metres or 2.0, tall=lambda v: .62, most=4, mass=.02, grow="", fields=(Number("metres", "Length", .8, 4.0, .1),), fits=("service", "old_city")),
)
