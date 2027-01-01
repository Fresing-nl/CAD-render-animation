"""What every bus has (task 0888a, plain): roof and floor in equal sections, axles, wheels."""
from __future__ import annotations

import numpy as np

from ..bus_frame import Shape
from ..bus_kit import shoulder
from ..kit import Model
from ..truck_kit import truck_wheel
from ..wheels import steel_truck, tyre
from ._kit import Bench, bar, flat, part, rbox, revolve, tube


def roof(v):
    """The roof's shell from one side's upper edge to the other's, its lining and the lights in it."""
    if v.fairing:
        return edged(v)
    b, L, h = Bench(v), v.length, v.half
    t = np.radians(np.linspace(0, 90, v.pick(7, 4, 2)))
    rise = v.roof_z - v.edge - .015
    arc = [(h - .22 + .22 * np.cos(a), v.edge + rise * np.sin(a)) for a in t]
    outer = [*arc, (0, v.roof_z), *((-y, z) for y, z in arc[::-1])]
    inner = [(-h + .05, v.edge), (h - .05, v.edge)]
    b.add(bar("ROOF PANEL", "body", [(0, 0, 0), (-L, 0, 0)], [*outer, *inner], [0, 1.0, 0], caps=False))
    if b.near:
        z = v.edge - .004
        b.add(flat("CEILING", "headliner", [(0, h - .06, z), (0, -h + .06, z), (-L, -h + .06, z), (-L, h - .06, z)][::-1]))
    return b.done()


def edged(v):
    """A roof with a painted edge along both sides; what stands on the roof lies between them. Its line is the front's (``bus_kit.shoulder``)."""
    b, L, h, top = Bench(v), v.length, v.half, v.roof_z + v.fairing
    P = shoulder(h, top, n=v.pick(15, 7, 3), inner=1.05)
    k = int(np.argmax(P[:, 1] > v.edge))
    s = (v.edge - P[k - 1, 1]) / (P[k, 1] - P[k - 1, 1]) if k else 0
    if k:
        P = np.concatenate([[P[k - 1] + s * (P[k] - P[k - 1])], P[k:]])
    P[0, 1] += .004 if b.near else 0
    g = 0.0                                                            # one long moulding: only the ends have a joint before it
    rows = [("ROOF EDGE PANEL", "body", P, g)]
    if b.near:                                                         # its edge towards the roof, dark behind the joints
        q = P[-1]
        rows += [("ROOF EDGE PANEL", "body", np.array([q, q + [-.006, -.004], q + [-.009, -.012], (q[0] - .012, v.roof_z)]), g), ("ROOF JOINT", "dark", P - [.012, .008], 0)]
        rows += [("ROOF PANEL", "white_lamp" if v.fairing > .1 else "body", np.array([(1.045, v.roof_z), (.95, v.roof_z + .012), (0, v.roof_z + .022)]), 0)]
    else:
        rows += [("ROOF PANEL", "white_lamp" if v.fairing > .1 else "body", np.array([P[-1], (P[-1, 0], v.roof_z), (0, v.roof_z + .02)]), 0)]
    for name, mat, Q, g in rows:
        n = len(Q)
        V = np.concatenate([np.stack([np.full(n, x), Q[:, 0], Q[:, 1]], 1) for x in (-g, -L + g)])
        i = np.arange(n - 1)
        T = np.concatenate([np.stack([i, i + 1, n + i + 1], 1), np.stack([i, n + i + 1, n + i], 1)])
        f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        p = part(name, mat, V, T if f[:, 2].sum() > 0 else T[:, ::-1], 50)
        b.pair([p])
    if b.near:
        z = v.lining if v.full else v.edge - .004
        if v.full:
            b.block("CEILING", "headliner", (L, 2.10, .016), (-L / 2, 0, z + .008), 0, 0)
            b.pair([bar("CANT RAIL LINING", "headliner", [(0, 0, 0), (-L, 0, 0)],
                        [(1.05, z), (h - .06, v.edge - .004), (h - .05, v.edge + .005), (1.05, z + .016)], [0, 1., 0])])
        else:
            b.add(flat("CEILING", "headliner", [(0, h - .06, z), (0, -h + .06, z), (-L, -h + .06, z), (-L, h - .06, z)][::-1]))
            for y in (1.02, -1.02):
                b.add(flat("ROOF JOINT", "dark", [(0, y - .2, z), (-L, y - .2, z), (-L, y + .2, z), (0, y + .2, z)]))
    return b.done()


def floor(v):
    """The middle of the floor and the box below it, between the wheels."""
    b, L, z = Bench(v), v.length, v.floor_z
    b.add(rbox("FLOOR", "grey", (L, 1.20, .035), (-L / 2, 0, z - .0175), 0, 0) if b.near else flat("FLOOR", "grey", [(0, -.6, z), (0, .6, z), (-L, .6, z), (-L, -.6, z)]))
    if z - .04 - v.skirt > .06:
        b.add(rbox("UNDERBODY", "chassis", (L, 1.10, z - .04 - v.skirt - .02), (-L / 2, 0, (z - .04 + v.skirt + .02) / 2), 0, 0))
    return b.done()


def deck(v):
    """The upper deck's floor and the ceiling under it, open over the stairs (they are on the driver's side = the left)."""
    b, L, z, w = Bench(v), v.length, v.upper_z, v.half - .05
    cut = [0.0, *(q for h in v.hole for q in h), -L]
    parts = [(x0, x1, .47 if n % 2 else w) for n, (x0, x1) in enumerate(zip(cut, cut[1:])) if x0 - x1 > .001]
    for x0, x1, y in parts:
        if b.near:
            b.add(rbox("DECK FLOOR", "grey", (x0 - x1, y + w, .06), ((x0 + x1) / 2, (y - w) / 2, z - .03), 0, 0))
            b.add(flat("CEILING", "headliner", [(x0, y, z - .061), (x1, y, z - .061), (x1, -w, z - .061), (x0, -w, z - .061)][::-1]))
        else:
            b.add(flat("DECK FLOOR", "grey", [(x0, -w, z), (x0, y, z), (x1, y, z), (x1, -w, z)]))
        if y < w and b.near:                                           # a wall with a rail along the opening
            b.add(rbox("STAIR WALL", "interior", (x0 - x1, .025, .62), ((x0 + x1) / 2, .455, z + .31), 0, 0))
            b.rail("GRAB BAR", "alu", [(x0, .455, z + .84), (x1, .455, z + .84)], .016, 8)
    return b.done()


def axle(v):
    b, z = Bench(v), v.axle_z
    if v.twin or v.driven:                                             # a portal axle: its beam lies below the wheels' middle
        b.add(tube("REAR AXLE", "castiron", [(0, -.62, z), (0, -.50, z - .20), (0, .50, z - .20), (0, .62, z)], .06, 14 if v.near else 6))
        if v.driven:
            b.add(revolve("DIFFERENTIAL", "castiron", [(0, -.09), (.10, -.085), (.17, -.04), (.17, .04), (.12, .085), (0, .09)], 12 if v.near else 6).moved(t=(0, -.52, z - .15)))
    else:
        b.add(tube("FRONT AXLE", "castiron", [(0, -v.track + .2, z), (0, -.6, z - .20), (0, .6, z - .20), (0, v.track - .2, z)], .055, 10))
    return b.done()


def wheel(v):
    """A bus is looked at from the kerb: a round tyre with the rings on its side wall, a disc with large holes."""
    if not v.near:                                                     # in traffic: a tyre and a disc in it
        r, w, q = v.tyre_r, v.tyre_w / 2, v.rim_r
        deep = w - (.12 if v.twin else .03)
        return Model([revolve("TYRE", "rubber", [(q, -w), (r * .97, -w), (r, 0), (r * .97, w), (q, w), (q, deep)], 12, angle=50), revolve("RIM", "alu" if v.rim in ("alloy", "cover") else "rim", [(q, deep), (0, deep + .03)], 12, angle=50)])
    k = 32
    out = [tyre(v.tyre_r, v.tyre_w, v.rim_r + .016, k, True, truck=True, block=.022 if v.tread == "site" else .010)] + truck_wheel(v.rim, v.rim_r, v.tyre_w, True, dish=v.twin)
    if v.twin:
        turn = np.diag([-1., -1., 1.])
        out += [tyre(v.tyre_r, v.tyre_w, v.rim_r + .016, 24, False).moved(turn, (0, -v.tyre_w - .03, 0)), out[1].moved(turn, (0, -v.tyre_w - .03, 0))]
    if v.close:
        R, w, r = v.tyre_r, v.tyre_w, v.rim_r + .016
        out[0] = tyre(R, w, r, 96, True, truck=True, block=0)
        h, b = R - r, w / 2
        for q, y, wide in ((.30, .974, .0022), (.36, .985, .0022), (.70, .977, .0035)):                   # the rings pressed on its side wall
            c = r + q * h
            out.append(revolve("TYRE RING", "rubber", [(c - wide, y * b - .002), (c - .6 * wide, y * b + .0022), (c + .6 * wide, y * b + .0022), (c + wide, y * b - .002)], 72))
    elif v.near:
        out[0] = tyre(v.tyre_r, v.tyre_w, v.rim_r + .016, 36, True, truck=True, block=0)
    if v.near and v.rim == "steel":
        k = next(i for i, p in enumerate(out) if p.name == "RIM")
        old = truck_wheel(v.rim, v.rim_r, v.tyre_w, True, dish=v.twin)
        out[k:k + len(old)] = steel_truck(v.rim_r, v.tyre_w, True, v.twin, 72 if v.close else 32, .028, "black")
    return Model(out)


MODULES = (
    Shape("roof", "Roof", roof, asks=("length", "half", "edge", "roof_z", "fairing")), Shape("floor", "Floor", floor, asks=("length", "floor_z", "skirt")), Shape("deck", "Upper deck", deck, asks=("length", "half", "upper_z", "hole")),
    Shape("axle", "Axle", axle, asks=("axle_z", "driven", "twin", "track")), Shape("wheel", "Wheel", wheel, asks=("tyre_r", "tyre_w", "rim_r", "rim", "tread", "twin")),
)
