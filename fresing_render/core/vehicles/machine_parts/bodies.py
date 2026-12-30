"""Chassis and counterweights (task 0891a), plain ones of the right size: 0891c – g make them in detail."""
from __future__ import annotations

from ..kit import Model
from . import forklift_35 as F35, telehandler_17 as T17
from .masts import beside_front
from ._kit import back_of, FRONT, SIDE, TOP, bent, Bench, Body, Shape, Weight, arch, block, cast, math, np, plate, rbox, revolve, rounded, tube  # noqa: F401

SIZES = ("wheelbase", "width", "rear", "nose", "under", "floor", "deck", "seat", "room", "arm", "arm_wide", "tyre_r", "tyre_w", "rear_r", "rear_w", "clear")


def split(v) -> float:
    """x where the hood of a forklift ends and its counterweight begins."""
    return -.66 * v.wheelbase


def forklift(v):
    """Hood, floor and front of a forklift; the counterweight closes it at the back."""
    if v.look == F35.LOOK:
        return F35.body(v)
    b, W, r, u = Bench(v), v.width, v.tyre_r, v.under
    x0, x1 = split(v), -.31 * v.wheelbase
    half = W * .44
    b.add(cast(v, "HOOD", "body", [(rounded([(x0 - .02, u + .06), (x1, u + .06), (x1, v.deck - .06), (x1 - .07, v.deck), (x0 - .02, v.deck)], [0, .03, .03, .06, 0], v.pick(6, 4, 1)), SIDE, -half, half)], .022))
    inner = beside_front(v)[1]                                        # the mast's tilting cylinders go beside it
    at = lambda z: v.nose - .17 * (z - r)                             # noqa: E731    the dash leans back as far as the mast can
    b.add(cast(v, "FRONT", "black", [(rounded([(x1 - .02, u), (v.nose, u + .02), (v.nose, r), (at(v.floor), v.floor), (at(v.deck) - .02, v.deck - .02), (at(v.deck) - .10, v.deck - .02), (at(v.floor) - .10, v.floor), (x1 - .02, v.floor)], [0, .03, .015, .015, .02, .02, .03, 0], v.pick(5, 3, 1)), SIDE, -inner, inner)], .018))
    b.add(rbox("FLOOR MAT", "rubber", (at(v.floor) - .10 - x1, 2 * inner - .05, .012), ((at(v.floor) - .10 + x1) / 2, 0, v.floor + .004), .004, 1))
    y0 = v.arm_wide / 2 + .012
    for s in (1, -1):                                                 # fenders over the front wheels, a step behind them
        R = r + .05
        front = math.degrees(math.acos(min(.98, max(.2, (v.face - back_of(v) - .10) / R))))          # clear of the mast's bars, leaning back too
        a = np.radians(np.linspace(max(12.0, front), 150, v.pick(20, 12, 5)))
        o = [(R * math.cos(t), r + R * math.sin(t)) for t in a]
        o += [((R + .022) * math.cos(t), r + (R + .022) * math.sin(t)) for t in a[::-1]]
        b.add(plate("FENDER", "body", np.array(o), SIDE, *sorted((s * y0, s * (W / 2 - .004))), .003 if v.near else 0))
        if v.near:                                                    # it hangs on the front plate
            b.add(tube("FENDER ARM", "black", bent([(-.80 * R, s * (inner - .03), r + .10 * R), (-.80 * R, s * (inner - .03), r + .60 * R + .04), (-.80 * R, s * (y0 + .06), r + .60 * R + .04)], .03), .012, 8))
        xs = -r - .10
        if xs - x1 > .10:
            b.add(rbox("STEP", "black", (xs - x1 - .02, W / 2 - inner - .02, .03), ((xs + x1) / 2, s * (inner + W / 2) / 2, (u + v.floor) / 2 + .05), .008, 1), rbox("STEP HANGER", "black", (.02, W / 2 - inner - .05, (v.floor - u) / 2), (x1 + .02, s * (inner + W / 2) / 2, (3 * v.floor + u) / 4 - .02), .003, 1))
    b.boxes = [((v.nose - x0, 2 * half * .9, v.deck - u - .2), ((v.nose + x0) / 2, 0, (v.deck + u) / 2 - .1))]
    return b.done(1)


PLATES = .13                            # how far the bolted-on plates stand out behind the casting


def weight(v, sort="cast"):
    """A forklift's counterweight from its hood to ``v.rear``, with the room for the steered wheels."""
    if sort == "cast" and v.look == F35.LOOK:
        return F35.weight(v)
    x0, x1, u, top = v.rear + (PLATES if sort == "plates" else 0.0), split(v), v.under, v.deck
    W, wb, r = v.width * .955, v.wheelbase, v.rear_r
    long = x1 - x0
    if sort == "round":
        side = rounded([(x1, u), (x1, top), (x0 + .55 * long, top), (x0 + .02, top * .72), (x0, top * .45), (x0 + .06, u)], [0, .02, .25, .20, .15, .05], v.pick(9, 5, 1))
        plan = rounded([(x1, -W / 2), (x0 + .45 * long, -W / 2), (x0, -W * .30), (x0, W * .30), (x0 + .45 * long, W / 2), (x1, W / 2)], [0, .3 * W, .22 * W, .22 * W, .3 * W, 0], v.pick(10, 6, 2))
    else:
        side = rounded([(x1, u), (x1, top), (x0 + .16, top - .008), (x0, top - .20), (x0, .42 * top), (x0 + .10, u)], [0, .02, .10, .07, .06, .05], v.pick(7, 4, 1))
        plan = rounded([(x1, -W / 2), (x0 + .30, -W / 2), (x0, -W * .32), (x0, W * .32), (x0 + .30, W / 2), (x1, W / 2)], [0, .16, .12, .12, .16, 0], v.pick(8, 5, 2))
    b = Bench(v)
    pair = v.run == "three"
    room = [block(-wb - r - .16, -wb + r + .16, 2 * r + .30, -1, u + .30)] if pair else arch(-wb, r, r + .07, max(min(v.clear - .025, W / 2 - v.rear_w - .10), .04), 1.0, v.pick(48, 28, 12))
    holes = [*room, block(x0 - .1, x0 + .10, .24, .44 * top, .58 * top)] if v.near else room[:1] if pair else []
    b.add(cast(v, "COUNTERWEIGHT", "body", [(side, SIDE, -W / 2, W / 2), (plan, TOP, 0, 3)], .030 if sort != "round" else .045, holes))
    if v.near:
        b.add(tube("TOW PIN", "steel", [(x0 + .04, 0, .42 * top), (x0 + .04, 0, .62 * top)], .016, 10))
    if sort == "plates":                                              # extra plates bolted on, up to ``v.rear``
        b.add(*(rbox("WEIGHT PLATE", "chassis", (.07, W * .62, top * .34), (x0 + .02 - .035 - .075 * k, 0, top * .60), .012, 1) for k in range(2)))
    b.boxes = [((long, W * .9, top - u - .1), ((x0 + x1) / 2, 0, (top + u) / 2))]
    return b.done(1)


def block_weight(v):
    """The rounded weight at the back of a turning or a long machine, as wide as the machine."""
    x0, W, z0, z1 = v.rear, v.width * .96, v.floor - .02, v.deck - .04
    L = max(.35, min(.9, .16 * W + .35))
    side = rounded([(x0 + L, z0), (x0 + L, z1), (x0 + .08, z1), (x0, z1 - .14), (x0, z0 + .16), (x0 + .10, z0)], [0, .02, .06, .06, .06, .06], v.pick(6, 4, 1))
    plan = rounded([(x0 + L, -W / 2), (x0 + .26, -W / 2), (x0, -W * .26), (x0, W * .26), (x0 + .26, W / 2), (x0 + L, W / 2)], [0, .20, .3, .3, .20, 0], v.pick(9, 5, 2))
    b = Bench(v)
    b.add(cast(v, "COUNTERWEIGHT", "body", [(side, SIDE, -W / 2, W / 2), (plan, TOP, 0, 9)], .035))
    b.boxes = [((L * .9, W * .85, z1 - z0), (x0 + L * .55, 0, (z0 + z1) / 2))]
    return b.done(1)


def boom_carrier(v):
    """A telehandler's frame: the spine, the tower the boom hangs in, the engine's box on the right, fenders."""
    if v.look == T17.LOOK:
        return T17.body(v)
    b, W, (hx, hy, hz) = Bench(v), v.width, v.arm
    u, s = v.under, v.tyre_r / .6
    y = min(.42 * W / 2.38 + .02, v.clear - .025)
    b.add(cast(v, "FRAME", "chassis", [(rounded([(v.rear + .12, u + .12), (v.rear + .35, u), (v.nose - .30, u), (v.nose, u + .10), (v.nose, u + .46 * s), (v.nose - .28, u + .54 * s), (v.rear + .12, u + .54 * s)], .04, v.pick(5, 3, 1)), SIDE, -y, y)], .02))
    slot = v.arm_wide / 2 + .035                                      # two cheeks, the boom between them
    for q in (1, -1):
        o = rounded([(hx + 1.0 * s, u + .40 * s), (hx + .75 * s, hz - .34 * s), (hx + .20, hz + .16), (hx - .22, hz + .14), (hx - .34, hz - .20), (hx - .30, u + .40 * s)], .08, v.pick(6, 3, 1))
        b.add(plate("TOWER", "body", o, SIDE, *sorted((hy + q * slot, hy + q * (slot + .045))), .006 if v.near else 0))
    b.add(rbox("TOWER FOOT", "body", (.95 * s, 2 * slot + .02, .12), (hx + .22 * s, hy, u + .56 * s), .01, 1), rbox("TAIL", "body", (max(abs(v.rear - hx) - .26, .06), W * .55, .42 * s), ((v.rear + hx - .26) / 2, 0, u + .56 * s), .03, 2))
    x0, x1, y1, z0, z1 = v.flap
    ym = hy - slot - .10                                              # the engine beside the boom
    b.add(cast(v, "HOOD", "body", [(rounded([(x0, z0), (x1, z0), (x1 + .10, z0 + .25), (x1, z1 - .12), (x1 - .25, z1), (x0, z1)], [.05, .06, .06, .08, .1, .06], v.pick(6, 4, 1)), SIDE, y1, ym)], .025))
    if v.near:
        b.add(*(rbox("HOOD SLOT", "black", (.45 * (x1 - x0), .012, .03), (x0 + .32 * (x1 - x0), y1 + .002, z), .004, 1) for z in np.linspace(z0 + .22, z1 - .30, 4)))
    b.add(rbox("ENGINE ARM", "chassis", (x1 - x0 - .2, max(-y1 - y + .06, .06), .10), ((x0 + x1) / 2, (-y + y1) / 2, z0 + .10), .01, 1))
    fenders(b, v)
    b.boxes = [((v.nose - v.rear, 2 * y, .5 * s), ((v.nose + v.rear) / 2, 0, u + .27 * s)), ((x1 - x0, abs(y1 - ym), z1 - z0), ((x0 + x1) / 2, (y1 + ym) / 2, (z0 + z1) / 2))]
    return b.done(1)


def fenders(b, v, axles=None, low=None):
    W = v.width
    for x in axles or (0.0, -v.wheelbase):
        r = v.tyre_r if x == 0 else v.rear_r
        R = r + .10
        a = np.radians(np.linspace(35, 145, v.pick(14, 8, 4)))
        o = [(x + R * math.cos(t), r + R * math.sin(t)) for t in a] + [(x + (R + .014) * math.cos(t), r + (R + .014) * math.sin(t)) for t in a[::-1]]
        for s in (1, -1):
            b.add(plate("FENDER", "black", np.array(o), SIDE, *sorted((s * (W / 2 - v.tyre_w), s * (W / 2 - .01))), 0))
            if v.near:                                                # what holds it: up from the frame beside the tyre, however that is turned, and out
                y = min(v.clear, W / 2 - v.tyre_w) - .035
                b.add(tube("FENDER ARM", "chassis", bent([(x, s * (y - .16), low if low is not None else v.under + .40 * v.tyre_r), (x, s * y, low if low is not None else v.under + .40 * v.tyre_r), (x, s * y, r + R + .03), (x, s * (W / 2 - v.tyre_w * .5), r + R + .03)], .05), .020, 8))


def low_frame(v):
    """Under a part that turns: the frame between the wheels or tracks, and the ring."""
    b, W, u = Bench(v), v.width, v.under
    x, _y, z = v.ring
    R = min(.62, .24 * W + .06)
    top = z - .10
    if v.run == "tracks":
        gap = W - 2 * v.tyre_w
        y = gap / 2 + v.tyre_w * .30
        b.add(cast(v, "FRAME", "chassis", [(rounded([(x - R * 1.15, -y), (x - R * 1.15, y), (x + R * 1.15, y), (x + R * 1.15, -y)], .08, 3), TOP, max(u, v.tyre_r * .85), top)], .02))
    else:
        y = min(.42, v.clear - .025)
        back = v.legs[1][1] - .06 if len(v.legs) > 1 else -v.wheelbase - .75 * v.tyre_r - .14
        b.add(cast(v, "FRAME", "chassis", [(rounded([(back, u + .06), (-v.wheelbase - .5, u), (.45, u), (v.nose, u + .06), (v.nose, top - .08), (v.nose - .12, top), (back + .14, top), (back, top - .1)], .04, v.pick(5, 3, 1)), SIDE, -y, y)], .02))
        fenders(b, v)
    b.add(revolve("SLEW RING", "steel", [(R * .8, top), (R, top), (R, z - .005), (R * .8, z - .005)], v.pick(64, 32, 10), "z", closed=True).moved(t=(x, 0, 0)))
    b.boxes = [((v.wheelbase, 2 * y, max(top - u, .1)), (-v.wheelbase / 2, 0, (top + u) / 2))]
    return b.done(1)


def house(v):
    """The upper part of a digger: floor plate, the engine's hood behind, the arm's foot, tanks on the right."""
    b, W, (x, _y, z) = Bench(v), v.width * .96, v.ring
    (hx, hy, hz), w = v.arm, v.arm_wide
    x0 = v.rear + max(.35, min(.9, .16 * v.width * .96 + .35)) - .02
    front = v.seat[0] + v.room[0] / 2
    bay, xb = w * 1.14, min(front, hx + 1.41 * w + .16)               # beside the arm: room for its cylinders; before it the frame ends early
    b.add(rbox("UPPER FRAME", "chassis", (xb - x0, W * .97, .12), ((xb + x0) / 2, 0, z + .06), .02, 1))
    for y0, y1 in ((hy + bay, W * .485), (-W * .485, hy - bay)):
        if y1 - y0 > .10 and front - xb > .05:
            b.add(rbox("UPPER FRAME", "chassis", (front - xb + .02, y1 - y0, .12), ((front + xb) / 2, (y0 + y1) / 2, z + .06), .02, 1))
    xh = v.seat[0] - v.room[0] / 2 - .06
    if hx - .6 * w > x0 + .6:                                         # (a digger's arm stands before the hood, a boom that slides out over it)
        xh = min(xh, hx - .78 * w)
    zt = v.deck
    if xh - x0 > .15:
        b.add(cast(v, "HOOD", "body", [(rounded([(x0, z + .12), (xh, z + .12), (xh, zt), (x0, zt)], [.02, .02, .08, .08], v.pick(6, 4, 1)), SIDE, -W / 2, W / 2)], .03))
        if v.near:
            b.add(*(rbox("HOOD SLOT", "black", (.35 * (xh - x0), .012, .03), ((x0 + xh) / 2, s * (W / 2 + .001), q), .004, 1) for s in (1, -1) for q in np.linspace(z + .40, zt - .25, 5)))
    yr = hy - bay                                             # the tank and tool boxes on the right of the arm
    if yr + W / 2 > .15:
        b.add(cast(v, "TANKS", "body", [(rounded([(xh + .02, z + .12), (front - .10, z + .12), (front - .10, zt - .42), (front - .40, zt - .05), (xh + .02, zt - .05)], [.02, .05, .08, .10, .02], v.pick(6, 4, 1)), SIDE, -W / 2, yr)], .03))
    for s in (1, -1):
        o = rounded([(hx - .62 * w - .10, z + .10), (hx + .62 * w + .45, z + .10), (hx + .24, hz + .16), (hx - .16, hz + .14)], .06, v.pick(6, 3, 1))
        yy = hy + s * (w / 2 + .035)
        b.add(plate("ARM FOOT", "body", o, SIDE, yy - .017, yy + .017, .004 if v.near else 0))
    b.boxes = [((xh - x0, W * .9, zt - z), ((x0 + xh) / 2, 0, (zt + z) / 2))]
    return b.done(1)


def loader_rear(v):
    """A wheel loader's rear half: engine hood, frame, the hinge."""
    b, W, u, wb = Bench(v), v.width, v.under, v.wheelbase
    x1 = v.waist + .12
    s = v.tyre_r / .75
    y = min(W / 2 - v.rear_w - .10, .62 * s)
    b.add(rbox("REAR FRAME", "chassis", (x1 - .30 - v.rear, 2 * min(y, .42 * s), .50 * s), ((x1 - .30 + v.rear) / 2, 0, u + .25 * s), .03, 2))
    xh = v.seat[0] - v.room[0] / 2 - .04
    b.add(rbox("HINGE POST", "chassis", (.09, .56 * s, v.floor - .08 - u), (v.waist - .30, 0, (u + v.floor - .08) / 2), .012, 1), rbox("ENGINE", "chassis", (.80 * (xh - v.rear), 1.1 * min(y, .42 * s), v.floor - u), ((v.rear + xh) / 2, 0, (u + v.floor) / 2), .03, 1),
          rbox("FLOOR BEAM", "chassis", (v.waist - .30 - xh + .1, .56 * s, .10), ((v.waist - .30 + xh - .1) / 2, 0, v.floor - .13), .012, 1))
    b.add(cast(v, "HOOD", "body", [(rounded([(v.rear, v.floor - .1), (xh, v.floor - .1), (xh, v.deck), (v.rear + .20, v.deck - .10), (v.rear, v.deck - .45)], [.06, .02, .03, .15, .12], v.pick(7, 4, 1)), SIDE, -y - .02, y + .02)], .035))
    if v.near:
        b.add(*(rbox("HOOD SLOT", "black", (.40 * (xh - v.rear), .012, .035), ((v.rear + xh) / 2 - .1, q * (y + .021), z), .004, 1) for q in (1, -1) for z in np.linspace(v.floor + .15, v.deck - .40, 5)))
    b.add(rbox("FLOOR", "chassis", (v.room[0] + .05, v.room[1], .10), (v.seat[0], v.seat[1], v.floor - .06), .01, 1))
    for z in (u + .10 * s, v.floor - .18):
        b.add(rbox("HINGE EAR", "chassis", (.46, .30 * s, .05), (v.waist - .10, 0, z), .01, 1), tube("HINGE PIN", "castiron", [(v.waist, 0, z - .09), (v.waist, 0, z + .09)], .055 * s, v.pick(24, 14, 6)))
    fenders(b, v, (-wb,))
    b.boxes = [((xh - v.rear, 2 * y, v.deck - v.floor), ((xh + v.rear) / 2, 0, (v.deck + v.floor) / 2))]
    return b.done(1)


def loader_front(v):
    """Its front half: the tower for the arms, between the wheels."""
    b, u, (ax, _y, az), w = Bench(v), v.under, v.arm, v.arm_wide / 2
    s = v.tyre_r / .75
    x0, x1 = v.waist, v.nose
    y = w - .035 * s - .045                                           # just inside the arms
    for q in (1, -1):
        o = rounded([(x0 + .28 * s, u + .05), (x1, u + .05), (x1, u + .40 * s), (ax + .28 * s, az + .10 * s), (ax - .16 * s, az + .16 * s), (ax - .22 * s, az - .10 * s), (x0 + .28 * s, v.floor - .12)], .06, v.pick(6, 3, 1))
        b.add(plate("FRONT FRAME", "body", o, SIDE, q * y - .02, q * y + .02, .006 if v.near else 0))
    b.add(rbox("FRONT FRAME", "body", (x1 - x0 - .34 * s, 2 * y, .10), ((x1 + x0 + .34 * s) / 2, 0, u + .12), .02, 1), rbox("FRONT PLATE", "body", (.05, 2 * y, .20 * s), (x1 - .04, 0, u + .15 * s), .01, 1))
    for z in (u + .19 * s, v.floor - .27):
        b.add(rbox("HINGE EAR", "body", (.40 * s, .24 * s, .05), (x0 + .16 * s, 0, z), .01, 1))
    fenders(b, v, (0.0,))
    b.boxes = [((x1 - x0, 2 * y, az - u), ((x1 + x0) / 2, 0, (az + u) / 2))]
    return b.done(1)


def scissor_base(v):
    """A scissor lift's chassis: a flat box between the wheels, a ladder at the back."""
    b, W, u = Bench(v), v.width, v.under
    y = W / 2 - max(v.tyre_w, v.rear_w) - .02
    room = arch(0.0, v.tyre_r, v.tyre_r + .03, max(v.clear - .02, .05), 1.0, v.pick(40, 24, 12)) if v.near and v.clear < y else []      # the front wheels turn into it
    b.add(cast(v, "CHASSIS", "body", [(rounded([(v.rear, u), (v.nose, u), (v.nose, v.deck - .06), (v.rear, v.deck - .06)], .03, v.pick(5, 3, 1)), SIDE, -y, y)], .015, room))
    for x in (v.rear + .03, v.nose - .03):
        b.add(rbox("BUMPER", "body", (.06, W - .02, .10), (x, 0, v.deck - .11), .012, 1))
    if v.near:
        b.add(*(rbox("COVER", "black", (.50 * v.wheelbase, .010, .22), (-v.wheelbase / 2, q * (y + .002), (u + v.deck) / 2), .008, 1) for q in (1, -1)))
        b.add(*(tube("LADDER", "body", [(v.rear - .02, -.18, z), (v.rear - .02, .18, z)], .012, 8) for z in (u + .10, v.deck - .10)))
    (x0, _y0, z0), w = v.arm, v.arm_wide / 2 - .0225                  # what the scissor stands on: a foot at its fixed end, rails for its rollers
    if v.near:
        for s in (1, -1):
            b.add(rbox("SCISSOR FOOT", "body", (.14, .045, z0 - .045 - v.deck + .08), (x0, s * w, (z0 - .045 + v.deck - .08) / 2), .004, 1),
                  rbox("SCISSOR RAIL", "body", (.72 * (v.face - x0), .045, z0 - .052 - v.deck + .08), (x0 + .68 * (v.face - x0), s * (w - .06), (z0 - .052 + v.deck - .08) / 2), .004, 1))
    b.boxes = [((v.nose - v.rear, 2 * y, v.deck - u), ((v.nose + v.rear) / 2, 0, (v.deck + u) / 2))]
    return b.done(1)


LIFT = (*SIZES, "run")
MODULES = (
    Body("forklift", "Forklift's body", forklift, version=2, budget=F35.MOST["body"], asks=(*SIZES, "lifts", "face", "top", "look")), Body("boom_carrier", "Frame with a boom", boom_carrier, version=2, budget=T17.MOST["body"], asks=(*SIZES, "flap", "top", "look", "n")), Body("house", "Turning upper part", house, asks=(*SIZES, "ring"), base="low_frame"),
    Body("loader", "Loader's two halves", loader_rear, asks=(*SIZES, "waist"), base="loader_front"), Body("scissor", "Flat chassis", scissor_base, asks=(*SIZES, "face")),
    Shape("low_frame", "Frame under the ring", low_frame, asks=(*SIZES, "ring", "run", "legs")), Shape("loader_front", "Loader's front half", loader_front, asks=(*SIZES, "waist")),
    Weight("cast", "Cast, square", weight, version=2, weight=5, budget=F35.MOST["weight"], asks=(*LIFT, "top", "look")), Weight("round", "Cast, round", lambda v: weight(v, "round"), weight=3, asks=LIFT), Weight("short", "Short", lambda v: weight(v, "short"), weight=1, asks=LIFT, back=lambda v: -.10, holds=.88),
    Weight("plates", "With extra plates", lambda v: weight(v, "plates"), weight=1, asks=LIFT, holds=1.15, back=lambda v: PLATES), Weight("block", "Rounded block", block_weight, weight=5, asks=SIZES))
