"""A loader's two arms (task 0891a) with the bucket's cylinder over a rocker the other way round ("Z"): pushing it tips the bucket back.

``Plan.arm`` = the pin on the front frame; as it drives the bucket's pin is low in front of the wheels. The bucket's angle is against the ground.
"""
from __future__ import annotations

from ..kit import Model
from ._kit import SIDE, back_of, hooks_at, Arm, Bench, Field, Move, Node, Number, Option, Put, Ram, Rig, Shape, angle_xz, hose, linked, math, np, pinned, plate, rbox, rounded, tube  # noqa: F401


def pin(v) -> tuple:
    """(x, z) of the bucket's pin as it drives, metres from there to the tool's x = 0."""
    k = max(.55, min(1.3, v.tyre_r / .75))
    out = .24 * k + back_of(v)
    return v.face - out, .32 * k, out


def reach(v) -> tuple:
    """(length of the arms, their lowest angle, their highest, how they drive)."""
    x, _y, z = v.arm
    px, pz, _o = pin(v)
    L = math.hypot(px - x, z - pz)
    return L, -math.degrees(math.asin((z - .22) / L)), math.degrees(math.asin(min(.95, (v.height - z) / L))), -math.degrees(math.asin((z - pz) / L))


def work(v):
    x, _y, z = v.arm
    px, pz, _o = pin(v)
    L = math.hypot(px - x, z - pz)
    most = math.floor((z + L * math.sin(math.radians(47))) * 20) / 20
    if v.height is None:
        return {"height": most}, []
    bad = [] if z + .30 <= v.height <= most + .005 else [(f"These arms lift the bucket's pin to between {z + .30:.2f} and {most:.2f} m, not {v.height:g}", ("height",))]
    return {"height": min(most, max(z + .30, v.height))}, bad


def rig(v, base) -> Rig:
    (x, y, z), (L, down, up, rest), out = v.arm, reach(v), pin(v)[2]
    s = L / 2.45
    w = v.arm_wide / 2                                                # the arms' middles
    nodes = [Node("arms", "Lifting arms", base, (x, 0.0, z), "y", lambda p, at: p["raise"])]
    tip = (x + L, 0.0, z)
    nodes.append(Node("bucket", "Tool", "arms", tip, "y", lambda p, at: p["tip"] - p["raise"]))
    # the rocker on the cross tube halfway, its lower end tied to the bucket above its pin
    m = (x + .56 * L, 0.0, z + .20 * s)
    low, high = (m[0] + .02 * s, 0.0, m[2] - .42 * s), (m[0] - .02 * s, 0.0, m[2] + .48 * s)
    ear = (tip[0] - .16 * s, 0.0, tip[2] + .38 * s)
    bar = math.hypot(ear[0] - low[0] - .04 * s, ear[2] - low[2])
    nodes.append(Node("rocker", "Rocker", "arms", m, "y", lambda p, at: linked(m, low, at("bucket", ear, "arms"), bar, -1)))
    nodes.append(Node("bar", "Link", "rocker", low, "y", lambda p, at: angle_xz(at("bucket", ear, "rocker") - np.array(low))))
    puts = [Put("loader_arms", {"long": round(L, 3), "wide": round(2 * w, 3), "high": round(.34 * s, 3), "thick": round(.07 * s, 3)}, "arms", (x, 0.0, z), "arm"),
            Put("z_rocker", {"sizes": (round(low[2] - m[2], 4), round(high[2] - m[2], 4), round(low[0] - m[0], 4), round(high[0] - m[0], 4)), "wide": round(.16 * s, 3), "r": round(.055 * s, 3)}, "rocker", m, "arm"),
            Put("z_bar", {"long": round(bar, 4), "wide": round(.09 * s, 3), "r": round(.05 * s, 3)}, "bar", low, "arm"),
            Put("bucket_ears", {"wide": round(2 * w, 3), "sizes": (round(ear[0] - tip[0], 4), round(ear[2] - tip[2], 4)), "r": round(.055 * s, 3), "long": round(out - back_of(v), 3), "bend": round(hooks_at(v)[0] + .06, 3), "high": round(hooks_at(v)[2] + .06 - .15, 3)}, "bucket", tip, "arm")]
    rams = [Ram(f"raise_{t}", f"Lifting cylinder, {t}", (base, (x + .02 * s, q * (w - .045 * s - .15 * s), z - .62 * s)), ("arms", (x + .52 * L, q * (w - .045 * s - .15 * s), z - .05 * s)), .065 * s) for q, t in ((1, "left"), (-1, "right"))]
    rams.append(Ram("tip", "Tipping cylinder", (base, (x - .02 * s, 0.0, z + .12 * s)), ("rocker", high), .075 * s))
    lines = [hose(f"arm_hose_{k + 1}", "Hose to the arms", base, (base, (x - .06, .14 * (1 - 2 * k) * s, z + .05 * s)), (0, 0, 1), ("arms", (x + .22 * L, .14 * (1 - 2 * k) * s, z + .02 * s)), (-1, 0, .3), .014, 1.12) for k in range(2)]
    moves = [Move("raise", "Arms at", round(down, 1), round(up, 1), "°", .5, round(rest, 1)), MOVES[1]]
    return Rig(moves, nodes, puts, rams, lines, ("bucket", (tip[0] + out, 0.0, tip[2] - .15)), [("arms", (x + L, 0.0, z)), ("rocker", high)])


MOVES = (Move("raise", "Arms at", -60.0, 60.0, "°", .5, -40.0), Move("tip", "Bucket tipped back", -45.0, 36.0, "°", 1.0, 34.0))


def arms(v):
    """Both arms from the pin at 0 to the bucket's pin at (``long``, 0), with the tube between them."""
    b, L, h, w, t = Bench(v), v.long, v.high, v.wide / 2, v.thick / 2
    o = [(-.32 * h, -.30 * h), (.30 * L, -.42 * h), (.72 * L, -.50 * h), (L - .02, -.30 * h), (L + .26 * h, -.05 * h), (L + .16 * h, .26 * h), (.78 * L, .34 * h), (.56 * L, .80 * h), (.30 * L, .58 * h), (-.05 * h, .34 * h), (-.34 * h, .20 * h)]
    for s in (1, -1):
        b.add(plate("LIFT ARM", "body", rounded(o, .05 * h + .02, v.pick(8, 5, 1)), SIDE, s * w - t, s * w + t, .008 if v.near else 0), *(pinned(v, "ARM PIN", (x, s * w, 0), t + .04, .15 * h) for x in (0, L)))
        b.add(tube("ARM PIN", "castiron", [(.52 * L, s * (w - t), -.05 * h / .34), (.52 * L, s * (w - .27 * h / .34), -.05 * h / .34)], .10 * h, v.pick(18, 12, 5)))
    b.add(tube("CROSS TUBE", "body", [(.56 * L, -w, .20 * h / .34), (.56 * L, w, .20 * h / .34)], .22 * h, v.pick(24, 14, 6)))
    b.far = [plate("LIFT ARM", "body", [o[0], o[2], o[5], o[7], o[9]], SIDE, s * w - t, s * w + t, 0) for s in (1, -1)]
    return b.done()


def z_rocker(v):
    b, r, (z0, z1, x0, x1) = Bench(v), v.r, v.sizes
    o = rounded([(x0 - r, z0 - r), (x0 + r, z0 - r), (1.5 * r, 0), (x1 + r, z1 + r), (x1 - r, z1 + r), (-1.5 * r, 0)], [r, r, .02, r, r, .02], v.pick(8, 5, 1))
    for s in (1, -1):
        b.add(plate("ROCKER", "castiron", o, SIDE, s * v.wide / 2 - .3 * r, s * v.wide / 2 + .3 * r, .004 if v.near else 0))
    b.add(*(pinned(v, "ROCKER PIN", q, v.wide / 2 + .4 * r, .5 * r) for q in ((x0, 0, z0), (x1, 0, z1))), pinned(v, "ROCKER PIN", (0, 0, 0), v.wide / 2 + .5 * r, 1.5 * r))
    return b.done()


def z_bar(v):
    b, L, r = Bench(v), v.long, v.r
    b.add(plate("LINK", "castiron", rounded([(-r, -r), (L + r, -r), (L + r, r), (-r, r)], r * .95, v.pick(8, 5, 1)), SIDE, -v.wide / 2, v.wide / 2, .004 if v.near else 0))
    return b.done()


def bucket_ears(v):
    """What is welded to the bucket: a plate at each arm's inner side, one in the middle for the link."""
    b, r, (x, z), w = Bench(v), v.r, v.sizes, v.wide / 2
    for y, up in ((w - 2.0 * r, 0), (-w + 2.0 * r, 0), (1.6 * r, 1), (-1.6 * r, 1)):
        o = [(-r, -r), (v.long - .02, -2 * r), (v.long - .02, z * .8), (x + r, z + r), (x - r, z + r)] if up else [(-r, -r), (v.long - .02, -2 * r), (v.long - .02, 3 * r), (-r, r)]
        b.add(plate("BUCKET EAR", "castiron", rounded(o, r * .8, v.pick(6, 4, 1)), SIDE, y - .3 * r, y + .3 * r, .003 if v.near else 0))
    b.add(pinned(v, "BUCKET PIN", (x, 0, z), 2.0 * r, .5 * r), rbox("EAR PLATE", "castiron", (.03, 2 * max(w - r, v.bend), v.high + r + .12), (v.long - .015, 0, (v.high - r - .12) / 2), .004, 1))
    return b.done()


MODULES = (
    Arm("loader", "Loader arms", None, asks=("arm", "arm_wide", "face", "tyre_r", "lifts"), work=work, rig=rig, moves=MOVES, head="coupler", gives=("scoops",),
        stands={"half": {"raise": .5}, "up": {"raise": 1.0}, "out": {"raise": .8, "tip": (-30.0,)}}, fields=(Number("height", "Bucket's pin up to", 1.5, 7.0, .05),)),
    Shape("loader_arms", "Lifting arms", arms, asks=("long", "wide", "high", "thick")), Shape("z_rocker", "Rocker", z_rocker, asks=("sizes", "wide", "r")),
    Shape("z_bar", "Link", z_bar, asks=("long", "wide", "r")), Shape("bucket_ears", "Bucket ears", bucket_ears, asks=("sizes", "wide", "r", "long", "bend", "high")))
