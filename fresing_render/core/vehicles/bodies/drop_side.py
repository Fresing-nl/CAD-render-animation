"""Drop sides with stakes between them (task 0883h; one by one, cover, rings: 0893c). Every side folds down on its hinges."""
import numpy as np

from ..kit import Door
from ..truck_frame import Body, Field, Number, Option, Several
from . import _goods as W_, _loads as G
from ._open import FILL, GUARDED, HALF, LOOSE, MORE, RINGS, TRACK, Bed, bed, cargo, flat_floor, full, headboard, holds, hoops, loose, rear_lid, side_panel, stake
from .flat import HIGH, laid, reaches

TOP = .28
W = 2 * HALF
SINGLE = tuple(Option(f"{q}{k}", f"{name} {k}", 0) for q, name in (("l", "Left"), ("r", "Right")) for k in (1, 2, 3, 4)) + (Option("rear", "Rear", 0),)


def down(v) -> set:
    """Which boards are down: "l1" … counted from the front, "rear"."""
    if v.sides == "single":
        return {x if isinstance(x, str) else x[0] for x in v.down or ("l1",)}
    n = range(1, 5)
    return {f"l{k}" for k in n if v.sides in ("left", "open")} | {f"r{k}" for k in n if v.sides in ("right", "open")} | ({"rear"} if v.sides in ("rear", "open") else set())


def front(v):
    return v.head_height or max(1.0, (v.side_height or .60) + .25)


def fields_of(L):
    """How many drop sides one behind the other: none longer than 2.6 m."""
    return max(1, int(np.ceil((L - .2) / 2.6)))


def make(v):
    s, L, h = Bed(v), v.length, v.side_height or .60
    mat = {"alu": "alu", "paint": "body", "wood": "wood"}[v.look]
    bed(s, 0.0, L, W, TOP, "chassis" if v.look != "paint" else "body", rings=True if v.rings_side is None else v.rings_side, track=v.track == "rail")
    headboard(s, W, TOP, front(v), mat=mat)
    n, let = int(v.panels or fields_of(L)), down(v)
    at = np.linspace(.09, L - .06, n + 1)
    z, y = TOP + .014, HALF - .028
    tall = h if v.stakes != "tall" else 1.60
    for k, d in enumerate(at):
        if k == 0 or v.stakes == "none" and k < n:                                   # (the rear corners hold the rear board: they stay)
            continue
        for q in (1, -1):
            stake(s, float(d) - (.02 if k == n else 0), q * (HALF - .014), z, z + tall)
    gap = .046
    shares = {}
    for k in range(n):
        a, b = float(at[k]) + (gap if k else .012), float(at[k + 1]) - (gap if k < n - 1 else .066)
        for q, side in (("l", 1), ("r", -1)):
            node = f"side_{q}{k + 1}"
            side_panel(s, a, b, y, z, h, mat, node, side=side)
            s.m.doors[node] = Door((s.x(a), side * (y + .008), z - .012), "x", -174.0 * side)
            shares[node] = 1.0 if f"{q}{k + 1}" in let else 0.0
    zone, s.zone, t = s.zone, 2, L - .012                                     # the rear wall
    n0 = s.count
    m = max(1, round(h / .20)) if s.near else 1
    for k in range(m):
        s.box("DROP SIDE", mat, (t - .030, t - .002), (-HALF + .10, HALF - .10), (z + h * k / m + .0025, z + h * (k + 1) / m - .0025), .007)
    if s.near:
        s.box("DROP SIDE RIM", mat, (t - .034, t + .002), (-HALF + .098, HALF - .098), (z + h - .032, z + h + .004), .009)
        for q in (-.85, -.28, .28, .85):
            s.box("DROP HINGE", "galv", (t - .004, t + .012), (q - .03, q + .03), (z - .055, z + .13), .004)
            s.pin("DROP HINGE PIN", t + .010, (q - .045, q + .045), z - .012, .011)
        for q in (1, -1):
            s.box("DROP LATCH", "galv", (t - .002, t + .014), (q * (HALF - .15) - .035, q * (HALF - .15) + .035), (z + h - .165, z + h - .055), .005)
    for p in s.m.parts[n0:]:
        p.node = "side_rear"
    s.m.doors["side_rear"] = Door((s.x(t + .010), 0.0, z - .012), "y", 174.0)
    shares["side_rear"] = 1.0 if "rear" in let else 0.0
    s.zone = zone
    if v.cargo in LOOSE:
        f = full(v)
        G.heap(s, .11, L - .05, HALF - .045, TOP + h * (.62 * f if not let else .02), TOP + (h * .62 + .42) * f, v.cargo)
    else:
        laid(s, v.cargo, .12, reaches(v, .12, L - .10), W, TOP + .001)
    if v.hoops != "none":
        hoops(s, .09, L - .06, W - .02, z + h, _cover(v), v.hoops == "cloth")
    boxes = [(0, L, HALF, .10, TOP + (h if not let else 0)), (0, .08, HALF, TOP, TOP + 1.0)] + ([(.15, L - .1, 1.15, TOP, TOP + 1.1)] if v.cargo != "empty" else [])
    if v.hoops == "cloth":
        boxes[2:] = [(.1, L - .1, HALF - .02, TOP + h, _cover(v))]
    return s.finish(boxes, shares)


def _cover(v):
    """How high the cover is: over the load, at least 2.00 m of room."""
    return TOP + max(2.05, _load(v) + .10)


def _load(v):
    return ((v.side_height or .60) * .62 + .47) if v.cargo in LOOSE else HIGH[v.cargo]


def check(v, lay):
    n = int(v.panels or fields_of(v.length))
    if v.sides == "single":
        gone = sorted(x for x in down(v) if x != "rear" and int(x[1]) > n)
        if gone:
            yield f"This body has {n} board{'s' if n > 1 else ''} on each side: there is no number {gone[-1][1]}", ("body_down", "body_panels")
    if v.panels and (v.length - .15) / v.panels > 4.05:
        yield f"A board may be 4 m long at most: this body needs {int(np.ceil((v.length - .15) / 4.05))} on each side", ("body_panels", "body_length")


def high(v):
    h = v.side_height or .60
    return TOP + .03 + max(front(v), h + .03, 1.63 if v.stakes == "tall" else 0, _load(v), _cover(v) - TOP + .03 if v.hoops != "none" else 0)


def inside(v):
    """Its inside for loose material (0898): both sides and the rear board fold down."""
    from ... import carried_marks as cm
    if v.cargo not in dict(LOOSE):
        return ()
    h, half = v.side_height or .60, HALF - .04
    lids = [rear_lid(-v.length + .04, half, TOP, TOP + h, "Rear board", "top", 90)]
    for q, name in ((1, "Left boards"), (-1, "Right boards")):
        lids.append(cm.lid([(-.10, q * half, TOP), (-v.length + .04, q * half, TOP), (-v.length + .04, q * half, TOP + h), (-.10, q * half, TOP + h)], "top", name, 90))
    return holds(-v.length + .04, -.10, half, TOP, TOP + h, v, lids, "body")


MODULE = Body("drop_side", "Drop sides", make, weight=4, length=(3.0, 9.6, .05, 6.2), asks=("bed",), usual=GUARDED, reach=lambda v: .12 if "rear" in down(v) else 0.0, width=lambda v: 2 * HALF if not down(v) else 2.82, check=check, gives=("floor", "open"),
              fields=(Field("look", "Look", (Option("alu", "Aluminium", 4), Option("paint", "Painted", 2), Option("wood", "Wood", 1))),
                      Number("side_height", "Side height", .40, 1.00, .20),
                      Field("stakes", "Stakes", (Option("low", "As high as the sides", 4), Option("tall", "Tall, for long loads", 1), Option("none", "Taken out", 0))),
                      Field("sides", "Sides", (Option("closed", "Up", 1), Option("left", "Left side down", 0), Option("open", "All down", 0), Option("right", "Right side down", 0), Option("rear", "Rear board down", 0), Option("single", "One by one", 0))),
                      Several("down", "Boards that are down", SINGLE, True, "Body", 9),
                      cargo(("sand", "Sand"), ("gravel", "Gravel"), ("pallets", "Pallets"), ("pipes", "Steel pipes"), *loose("sand", "gravel")[2:], *W_.OPTIONS), FILL,
                      Field("hoops", "Cover", (Option("none", "None", 9), Option("cloth", "Cloth on hoops", 1), Option("bare", "Hoops, no cloth", 0))),
                      Number("panels", "Boards on each side", 1, 4, 1, "", group=MORE), Number("head_height", "Front wall's height", .30, 2.20, .05, group=MORE), RINGS, TRACK),
              says=lambda v: {"fill": 100, "panels": fields_of(v.bed), "head_height": front(v)},
              high=high, holds=inside, mass=lambda v: .45 + .21 * v.bed, standing=lambda v: bool(down(v)), floor=flat_floor(TOP))
