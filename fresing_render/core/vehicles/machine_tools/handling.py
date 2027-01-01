"""Excavators' tools for handling (task 0908e): pallet forks on the pins, a lifting hook. The thumb: ``machine_parts/tilt_heads.py``. How each is built: ``_dig.py``."""
from __future__ import annotations

from ._dig import BOTH, FACE, SIDE, T, TURN, Bench, Field, Number, Option, Put, Rig, by, carries, dig_scale, front, hanger, hanging, load_mass, math, mid, np, nut, pieces, plain, plate, plus, put, rbox, rounded, tube       # noqa: F401

# the forks' own frame: x along the tines, z up the frame -> the tool frame: away from the cab, or towards it
AWAY = (0.0, 0.0, -1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 0.0)
TO_CAB = (0.0, 0.0, -1.0, 0.0, -1.0, 0.0, -1.0, 0.0, 0.0)


def tines(v):
    """(long, wide, thick, the frame's width, its height, between their middles, scale)"""
    s = dig_scale(v)
    L = v.long if v.long is not None else by(v, (2, 1.00), (6, 1.00), (8, 1.20), (40, 1.20), step=.05)
    return L, by(v, (2, .08), (8, .10), (16, .125), (40, .15), step=.005), by(v, (2, .035), (8, .04), (16, .05), (40, .06), step=.005), by(v, (2, 1.00), (8, 1.10), (20, 1.26), (40, 1.50)), by(v, (2, .52), (8, .60), (20, .69), (40, .75)), v.spread or .56, s


def d_forkframe(v):
    """The frame the tines hang on: 0 = the lower rear edge's middle of a tine's blade, z up. The head plate sits on its top."""
    b, (L, w, t, W, H, gap, s) = Bench(v), v.sizes
    x = -t - .035
    for z in (.055, H - .06):                                         # two bars the tines hook round
        b.add(rbox("FORK BAR", "body", (.045, W, .10), (x, 0, z), .006, 1))
    b.add(*(rbox("FRAME POST", "body", (.05, .07, H - .02), (x - .045, y, H / 2), .006, 1) for y in (-W * .46, -W * .16, W * .16, W * .46)), rbox("FRAME TOP", "body", (.20 * s + .05, max(.52 * s, W * .36), .025), (x - .04, 0, H + .0125), .004, 1))
    b.add(*(plate("FRAME GUSSET", "body", [(x - .06, H * .45), (x - .06, H), (x - .06 - .16 * s, H)], SIDE, y - .008, y + .008, 0) for y in (-W * .16, W * .16)))
    if v.near:                                                        # notches a tine's pin drops into
        b.add(*(rbox("BAR NOTCH", "dark", (.047, .012, .018), (x, y, H - .017), 0, 0) for y in np.arange(-W / 2 + .06, W / 2 - .05, .076)), *(rbox("BAR END", "castiron", (.055, .012, .13), (x, q * (W / 2 + .006), z), .002, 1) for q in BOTH for z in (.055, H - .06)))
    b.boxes += [((.06, W, H), (x - .01, 0, H / 2))]
    return b.done()


def d_tine(v):
    """One tine, bent, with its two hooks; 0 = the lower rear edge of its blade."""
    b, (L, w, t, H) = Bench(v), v.sizes
    k = v.pick(5, 3, 1)
    o = rounded([(-t, 0), (L * .75, 0), (L, t * .55), (L, t * .85), (L * .70, t), (0, t), (0, H), (-t, H)], [t * .9, 0, t * .1, t * .1, 0, t * .8, .004, .004], k)
    b.add(plate("FORK TINE", "castiron", o, SIDE, -w / 2, w / 2, .004 if v.near else 0))
    if v.near:
        b.add(rbox("TINE HOOK", "castiron", (.045 + .03, w * .8, .022), (-t - .025, 0, H + .003), .004, 1), rbox("TINE PIN", "steel", (.03, .05, .03), (-t / 2, 0, H + .014), .004, 1))
    if v.close:
        b.add(rbox("TINE STAMP", "steel", (.07, .001, .025), (-t / 2 + .0, w / 2 + .0005, H * .6), 0, 0))
    b.boxes.append(((L, w, t), (L / 2, 0, t / 2)))
    return b.done()


def forks_at(v, at):
    """Where the forks' own 0 lies, how they are turned, and the way their tines point."""
    L, w, t, W, H, gap, s = tines(v)
    q = 1 if v.way == "away" else -1
    x = -t - .035 - .04                                               # the middle of the frame's top, in the forks' frame
    return plus(at, FACE * s + H + .025, 0, mid(s) - q * x), AWAY if q > 0 else TO_CAB, q


def r_forks(v, base, at):
    L, w, t, W, H, gap, s = tines(v)
    P, R, q = forks_at(v, at)
    gap = min(max(gap, w + .05), W - w)
    Q = [plain(s, base, at), Put("handling", {"part": "forkframe", "sizes": (L, w, t, W, H, gap, s)}, base, P, "tool", rot=R)]
    Q += [Put("handling", {"part": "tine", "sizes": (L, w, t, H)}, base, plus(P, 0, e * gap / 2, 0), "tool", rot=R) for e in BOTH]
    if v.load != "none":
        Q.append(Put("load", {"part": v.load}, base, plus(P, -t, 0, q * .02), "tool", rot=R))
    return Rig([], [], Q)


def forks_box(v):
    L, w, t, W, H, gap, s = tines(v)
    P, _R, q = forks_at(v, (0, 0, 0))
    z0, z1 = sorted((P[2] - q * (t + .30 * s), P[2] + q * L))
    return (-.10 * s, -max(W / 2, .26 * s), min(z0, mid(s) - .26 * s)), (P[0], max(W / 2, .26 * s), max(z1, mid(s) + .26 * s))


def forks_mass(v):
    return by(v, (2, .11), (5, .155), (10, .20), (22, .34), (40, .45)) + load_mass(v)


def r_hook(v, base, at):
    s0 = dig_scale(v)
    s, H, N, Q = hanger(v, base, at, .20 * s0)
    k = by(v, (1.5, .75), (8, 1.2), (22, 1.8), (50, 2.4))
    R0 = plus(H, 0, 0, -.20 * s)
    Q += [put("handling", "hookeye", (s, k), "tool_ring", R0), put("jibs", "hook", (k,), "tool_ring", plus(R0, 0, 0, -.13 * s))]
    return Rig([TURN], N, Q)


def d_hookeye(v):
    """Between the turning ring and the hook's shackle: 0 = the ring's middle, the eye .13 lower."""
    b, (s, k) = Bench(v), v.sizes
    b.add(tube("EYE NUT", "castiron", [(0, 0, 0), (0, 0, -.06 * s)], .055 * s, v.pick(6, 6, 5)), *(rbox("EYE PLATE", "castiron", (.07 * s, .012 * s + .004, .11 * s), (0, q * (.070 * k + .008 * s), -.105 * s), .02 * s, 1) for q in BOTH), rbox("EYE BRIDGE", "castiron", (.07 * s, .15 * k + .045 * s, .02 * s), (0, 0, -.055 * s), .004, 1))
    return b.done()


LONG = Number("long", "Tines' length", .80, 1.60, .10)
MODULES = (
    pieces("handling", "Tools for handling", {"forkframe": d_forkframe, "tine": d_tine, "hookeye": d_hookeye}),
    T("forks_pins", "Pallet forks", r_forks, forks_box, weight=2, fields=(LONG, Number("spread", "Between the tines", .30, 1.10, .02, .56), Field("way", "Tines point", (Option("away", "Away from the cab", 3), Option("cab", "Towards the cab", 1))), carries("pallet", "cartons", "bags", "bricks", "blocks", "ibc", "timber")),
      takes=(1.8, 36.0), mass=forks_mass, asks=("n", "lifts")),
    T("lift_hook", "Lifting hook", r_hook, hanging, moves=(TURN,), weight=1.5, takes=(1.0, 95.0), mass=lambda v: by(v, (1.5, .012), (8, .035), (22, .075), (50, .14))))
