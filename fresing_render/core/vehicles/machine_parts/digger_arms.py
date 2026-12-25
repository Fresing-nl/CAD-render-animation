"""A digger's arm (task 0891a): a boom in one or two pieces, an offset beside it, the stick, and the bucket on its two links.

Drawn with everything lying forward in one line. Angles: the boom above level, the stick against the boom (0 = straight on, down is minus), the
tool against the stick. The bucket's cylinder pushes a rocker, a bar takes the rocker to the bucket: both are worked out from the bucket's angle.
"""
from __future__ import annotations

from ..kit import Model
from ._kit import SIDE, Arm, Bench, Field, Move, Node, Number, Option, Put, Ram, Rig, Shape, angle_xz, hose, linked, math, np, pinned, plate, rbox, rounded, tube  # noqa: F401


def scale(v) -> float:
    """1 = a machine of 22 t: a boom of 5.70 m."""
    return dict(v.n).get("boom", 5.7) / 5.7


def work(v):
    bad, B = [], 5.7 * scale(v)
    lo, hi = round(.34 * B, 1), round(.62 * B, 1)
    stick = v.stick
    if stick is None:
        stick = round(.51 * B, 1)
    elif not lo - 1e-6 <= stick <= hi + 1e-6:
        bad.append((f"To this boom goes a stick of {lo:g} to {hi:g} m, not {stick:g}", ("stick",)))
        stick = min(hi, max(lo, stick))
    if v.offset == "yes" and B > 5.0:
        bad.append(("A boom that swings beside the machine is made for diggers up to 10 t", ("offset",)))
    return {"stick": stick}, bad


def bits(s) -> dict:
    """The bucket's linkage, metres at scale 1: from the stick's end pin."""
    k = max(s, .30)
    return {"rocker": (-.46 * k, .055 * k), "arm": (-.46 * k, .50 * k), "ear": (.02 * k, .42 * k), "bar": .47 * k}


def rig(v, base) -> Rig:
    s, (x, y, z), S = scale(v), v.arm, v.stick
    B, two, off = 5.7 * s, v.pieces == "2", v.offset == "yes" and scale(v) < .88
    h = .62 * s
    nodes = [Node("boom", "Boom", base, (x, y, z), "y", lambda p, at: p["raise"])]
    puts, last, x1 = [], "boom", x
    w = round(.44 * s, 3)
    crook = .30 * B                                                   # the gooseneck's highest point is this far on
    up = .16 * B
    if two:
        f = .46 * B
        puts.append(Put("digger_boom", {"long": round(f, 3), "high": round(h, 3), "wide": w, "part": 0, "bend": round(up, 3)}, "boom", (x, y, z), "arm"))
        nodes.append(Node("boom_2", "Boom, front piece", "boom", (x + f, y, z + up), "y", lambda p, at: p["knee"]))
        puts.append(Put("digger_boom", {"long": round(B - f, 3), "high": round(h, 3), "wide": round(w * .92, 3), "part": 1, "bend": round(up, 3)}, "boom_2", (x + f, y, z + up), "arm"))
        last = "boom_2"
    else:
        puts.append(Put("digger_boom", {"long": round(B, 3), "high": round(h, 3), "wide": w, "part": 2, "bend": round(up, 3)}, "boom", (x, y, z), "arm"))
    x1 = x + B
    if off:                                                           # a piece that swings sideways, one after it that swings back
        q = .22 * B
        nodes += [Node("offset", "Offset", last, (x1 + .14 * s, y, z), "z", lambda p, at: p["offset"]), Node("offset_2", "Offset, front pin", "offset", (x1 + .14 * s + q, y, z), "z", lambda p, at: -p["offset"])]
        puts += [Put("swing_link", {"long": round(q, 3), "high": round(h * .55, 3), "wide": round(w * .7, 3), "r": round(.05 * s, 3)}, "offset", (x1 + .14 * s, y, z), "arm"), Put("swing_fork", {"long": round(.14 * s, 3), "high": round(h * .55, 3), "wide": round(w * .7, 3), "r": round(.05 * s, 3)}, last, (x1, y, z), "arm"),
                 Put("swing_fork", {"long": round(-.20 * s, 3), "high": round(h * .55, 3), "wide": round(w * .7, 3), "r": round(.05 * s, 3)}, "offset_2", (x1 + .34 * s + q, y, z), "arm")]
        x1, last = x1 + .34 * s + q, "offset_2"
    nodes.append(Node("stick", "Stick", last, (x1, y, z), "y", lambda p, at: p["stick"]))
    puts.append(Put("digger_stick", {"long": round(S, 3), "high": round(.52 * s, 3), "wide": round(w * .72, 3), "bend": round(.62 * s, 3)}, "stick", (x1, y, z), "arm"))
    xe = x1 + S
    k = bits(s)
    P = lambda q: (xe + q[0], y, z + q[1])                            # noqa: E731
    nodes.append(Node("bucket", "Tool", "stick", (xe, y, z), "y", lambda p, at: p["curl"]))
    nodes.append(Node("rocker", "Rocker", "stick", P(k["rocker"]), "y", lambda p, at: linked(P(k["rocker"]), P(k["arm"]), at("bucket", P(k["ear"]), "stick"), k["bar"], 1)))
    nodes.append(Node("bar", "Link", "rocker", P(k["arm"]), "y", lambda p, at: angle_xz(at("bucket", P(k["ear"]), "rocker") - np.array(P(k["arm"])))))
    ws = w * .72
    puts += [Put("rocker", {"long": round(k["arm"][1] - k["rocker"][1], 4), "wide": round(ws + .02, 3), "r": round(.055 * s, 3)}, "rocker", P(k["rocker"]), "arm"), Put("link_bar", {"long": round(k["bar"], 4), "wide": round(ws - .05 * s, 3), "r": round(.055 * s, 3)}, "bar", P(k["arm"]), "arm")]
    r = .075 * s
    rams = []
    yb = w / 2 + .06 * s + r * 1.2                                    # outside the plates that hold the boom
    low = (x + .62 * s, z - .40 * s)
    puts.append(Put("ram_feet", {"wide": round(2 * yb, 3), "r": round(r, 4), "high": round(max(low[1] - v.floor, .02), 3)}, base, (low[0], y, low[1]), "arm"))
    if two:
        for q, t in ((1, "left"), (-1, "right")):
            rams.append(Ram(f"raise_{t}", f"Boom cylinder, {t}", (base, (low[0], y + q * yb, low[1])), ("boom", (x + .32 * B, y + q * yb, z + .60 * up)), r))
        rams.append(Ram("knee", "Cylinder of the front piece", ("boom", (x + .10 * B, y, z + up * .35 + h * .75)), ("boom_2", (x + .46 * B + .10 * B, y, z + up + h * .80)), r))
        stick_foot = ("boom_2", (x + .60 * B, y, z + up * .75 + h * .72))
        across = [("boom", x + .32 * B, z + .60 * up)]
    else:
        for q, t in ((1, "left"), (-1, "right")):
            rams.append(Ram(f"raise_{t}", f"Boom cylinder, {t}", (base, (low[0], y + q * yb, low[1])), ("boom", (x + .43 * B, y + q * yb, z + .80 * up)), r))
        stick_foot = ("boom", (x + .46 * B, y, z + up + h * .72))
        across = [("boom", x + .43 * B, z + .80 * up)]
    for nm, px, pz in across:
        puts.append(Put("cross_pin", {"wide": round(2 * yb + 2.4 * r, 3), "r": round(.05 * s, 3)}, nm, (px, y, pz), "arm"))
    if off:
        stick_foot = ("offset_2", (x1 - .14 * s, y, z + .95 * s))
        puts.append(Put("post", {"high": round(.95 * s, 3), "wide": round(ws * .8, 3), "r": round(.06 * s, 3)}, "offset_2", (x1 - .14 * s, y, z), "arm"))
        rams.append(Ram("offset", "Offset cylinder", ("boom", (x + .72 * B, y - w * .5 - .10 * s, z + up * .55)), ("offset", (x1 - .20 * s - .06 * B, y - w * .35 - .16 * s, z)), .05 * s, (0.0, 0.0, 1.0)))
    ear = (x1 - .48 * s, y, z + .40 * s) if not off else (x1 + .42 * s, y, z + .62 * s)
    rams.append(Ram("stick", "Stick cylinder", stick_foot, ("stick", ear), r))
    rams.append(Ram("curl", "Bucket cylinder", ("stick", (x1 + .10 * S, y, z + .62 * s)), ("rocker", P(k["arm"])), .060 * s))
    lines = []
    for j, q in enumerate((1, -1)):
        lines.append(hose(f"boom_hose_{j + 1}", "Hose to the boom", base, (base, (x - .10 * s, y + q * w * .22, z + .22 * s)), (0, 0, 1), ("boom", (x + .16 * B, y + q * w * .22, z + (.066 if two else .05) * B + h * .38 + .04)), (-1, 0, .1), .020 * max(s, .5), 1.10))
        a = (last, (x1 - .55 * s, y + q * (w / 2 + .05 * s), z + .10 * s)) if not off else (last, (x1 - .12 * s, y + q * ws * .55, z + .60 * s))
        lines.append(hose(f"stick_hose_{j + 1}", "Hose to the stick", last, a, (1, 0, .5), ("stick", (x1 + .55 * s, y + q * (w / 2 + .05 * s), z + .16 * s)), (-1, 0, 1), .016 * max(s, .5), 1.10))
    moves = [MOVES[0], *([MOVES[1]] if two else []), *([MOVES[2]] if off else []), MOVES[3], MOVES[4]]
    marks = [("boom", (x + crook, y, z + up + h * .5)), (last, (x1, y, z)), ("stick", (xe, y, z))]
    feels = [("boom", (x + a * B, y + q * yb, z + c * up - .55 * h)) for a, c in (((.10, .2), (.20, .45), (.30, .75), (.44, 1.0)) if two else ((.12, .2), (.20, .5), (.28, .75), (.36, .95), (.46, 1.0))) for q in (1, -1)]
    feels += [("boom", (x + (.32 if two else .43) * B, y + q * yb, z + (.60 if two else .80) * up - 1.3 * r)) for q in (1, -1)]
    return Rig(moves, nodes, puts, rams, lines, ("bucket", (xe, y, z)), marks, feels)


MOVES = (Move("raise", "Boom at", -45.0, 55.0, "°", 1.0, 38.0), Move("knee", "Front piece bent", -75.0, 0.0, "°", 1.0, -35.0), Move("offset", "Arm to the left", -55.0, 55.0, "°", 1.0),
         Move("stick", "Stick bent", -150.0, -32.0, "°", 1.0, -140.0), Move("curl", "Bucket turned", -125.0, 25.0, "°", 1.0, -95.0))


# --------------------------------------------------------------------------------------------- its shapes
def boom(v):
    """From the pin at 0 to the one at (``long``, 0); ``part`` 2 = in one piece with its crook, 0 / 1 = the lower and the front of two."""
    b, L, h, w, up = Bench(v), v.long, v.high, v.wide, v.bend
    if v.part == 2:
        o = [(-.09 * h - .06, -.16 * h), (.10 * L, -.10 * h + up * .10), (.34 * L, up - .62 * h), (.50 * L, up - .55 * h), (L - .02, -.24 * h), (L + .16 * h, 0), (L, .24 * h), (.52 * L, up + .42 * h), (.34 * L, up + .36 * h), (.08 * L, .32 * h), (-.12 * h, .22 * h)]
        ends = ((0, 0), (L, 0))
    elif v.part == 0:
        o = [(-.09 * h - .06, -.16 * h), (.25 * L, up * .10), (L - .04, up - .30 * h), (L + .20 * h, up), (L, up + .28 * h), (.55 * L, up * .75 + .42 * h), (.10 * L, .32 * h), (-.12 * h, .22 * h)]
        ends = ((0, 0), (L, up))
    else:
        o = [(-.18 * h, -.10 * h), (0, -.30 * h), (.30 * L, -.34 * h - up * .20), (L - .02, -up - .22 * h), (L + .16 * h, -up), (L, -up + .24 * h), (.40 * L, .10 * h + .20 * h), (.06 * L, .42 * h), (-.16 * h, .20 * h)]
        ends = ((0, 0), (L, -up))
    p = plate("BOOM", "body", rounded(o, [min(.12 * h, .06)] * len(o), v.pick(8, 5, 1)), SIDE, -w / 2, w / 2, .012 * min(1, h) if v.near else 0)
    b.add(p, *(pinned(v, "BOOM PIN", (q[0], 0, q[1]), w / 2 + .05, .10 * h) for q in ends))
    b.far = [plate("BOOM", "body", o, SIDE, -w / 2, w / 2, 0)]
    return b.done()


def stick(v):
    """From its pin at 0 to the tool's at (``long``, 0), its tail with the cylinder's ear behind the pin."""
    b, L, h, w, s = Bench(v), v.long, v.high, v.wide, v.bend / .62
    o = [(-.56 * s, .36 * s), (-.50 * s, .47 * s), (-.38 * s, .49 * s), (.12 * L, .44 * s), (L * .60, .20 * s), (L + .02 * s, .075 * s), (L + .08 * s, 0), (L + .02 * s, -.075 * s), (.55 * L, -.14 * s), (.06 * L, -.20 * s), (-.10 * s, -.14 * s)]
    b.add(plate("STICK", "body", rounded(o, [.04 * s] * len(o), v.pick(8, 5, 1)), SIDE, -w / 2, w / 2, .010 * min(1, s) if v.near else 0), pinned(v, "STICK PIN", (0, 0, 0), w / 2 + .07 * s, .055 * s), pinned(v, "TOOL PIN", (L, 0, 0), w / 2 + .07 * s, .042 * s))
    e = rounded([(.10 * L - .10 * s, .36 * s), (.10 * L - .06 * s, .68 * s), (.10 * L + .06 * s, .68 * s), (.10 * L + .16 * s, .36 * s)], .03 * s, 3)
    for q in (1, -1):
        b.add(plate("CYLINDER EAR", "body", e, SIDE, q * .085 * s - .012 * s, q * .085 * s + .012 * s, 0))
    b.far = [plate("STICK", "body", o[1::2], SIDE, -w / 2, w / 2, 0)]
    return b.done()


def rocker(v):
    """Two arms from the pin at 0 up to the one at (0, ``long``)."""
    b, L, y, r = Bench(v), v.long, v.wide / 2 + v.r * .35, v.r
    for s in (1, -1):
        b.add(plate("ROCKER", "castiron", rounded([(-r, -r), (r, -r), (r, L + r), (-r, L + r)], r * .95, v.pick(8, 5, 1)), SIDE, s * y - r * .28, s * y + r * .28, .003 if v.near else 0))
    b.add(pinned(v, "ROCKER PIN", (0, 0, L), y + r * .4, r * .55), pinned(v, "ROCKER PIN", (0, 0, 0), y + r * .4, r * .55))
    return b.done()


def link_bar(v):
    b, L, r = Bench(v), v.long, v.r
    for s in (1, -1):
        b.add(plate("LINK", "castiron", rounded([(-r, -r), (L + r, -r), (L + r, r), (-r, r)], r * .95, v.pick(8, 5, 1)), SIDE, s * v.wide * .34 - r * .30, s * v.wide * .34 + r * .30, .003 if v.near else 0))
    return b.done()


def ram_feet(v):
    """What the boom's two cylinders stand on: a pair of plates each, from the pins at 0 down to the floor."""
    b, r, h = Bench(v), v.r, v.high
    for s in (1, -1):
        for q in (1, -1):
            y = s * v.wide / 2 + q * r * 1.25
            b.add(plate("CYLINDER FOOT", "body", rounded([(-1.6 * r, -h - .01), (2.0 * r, -h - .01), (r, r), (-r, r)], r * .6, v.pick(6, 4, 1)), SIDE, y - r * .16, y + r * .16, 0))
        b.add(tube("CYLINDER PIN", "castiron", [(0, s * v.wide / 2 - r * 1.5, 0), (0, s * v.wide / 2 + r * 1.5, 0)], r * .5, v.pick(16, 10, 5)))
    return b.done()


def cross_pin(v):
    return Model([pinned(v, "CYLINDER PIN", (0, 0, 0), v.wide / 2, v.r)])


def swing_link(v):
    b, L, h, w = Bench(v), v.long, v.high, v.wide
    b.add(rbox("OFFSET", "body", (L - .10 * w, w * .55, h * .62), (L / 2, 0, 0), .02 if v.near else 0, 2 if v.near else 0))
    for x in (0, L):
        b.add(tube("OFFSET BOSS", "body", [(x, 0, -h * .32), (x, 0, h * .32)], w * .36, v.pick(24, 14, 6)), tube("OFFSET PIN", "castiron", [(x, 0, -h * .56), (x, 0, h * .56)], v.r, v.pick(18, 12, 6)))
    b.add(rbox("CYLINDER EAR", "body", (.30 * w + .06, .30 * w, h * .16), (-.24 * w - .12 * L, -.30 * w, 0), .006, 1))
    return b.done()


def swing_fork(v):
    """What holds an offset pin: a fork from x = 0 forward (or, ``long`` < 0, back) to the upright pin."""
    b, L, h, w = Bench(v), v.long, v.high, v.wide
    x0, x1 = sorted((0.0 if L > 0 else .10 * abs(L), L))
    for s in (1, -1):
        b.add(rbox("OFFSET FORK", "body", (x1 - x0 + .5 * w, w * .62, h * .14), ((x0 + x1) / 2, 0, s * h * .44), .01, 1))
    return b.done()


def post(v):
    return Model([rbox("CYLINDER POST", "body", (v.r * 2.2, v.wide * .5, v.high), (0, 0, v.high / 2), .01, 1), pinned(v, "CYLINDER PIN", (0, 0, v.high), v.wide * .5, v.r * .6)])


MODULES = (
    Arm("digger", "Digger arm", None, asks=("n", "arm", "floor", "lifts"), work=work, rig=rig, moves=MOVES, head="pins", gives=("digs",), stands={"half": {"raise": (30.0,), "stick": (-95.0,), "curl": (-60.0,)}, "up": {"raise": (50.0,), "stick": (-60.0,), "curl": (-60.0,), "knee": (-20.0,)}, "out": {"raise": (15.0,), "stick": (-50.0,), "curl": (-50.0,), "knee": (-25.0,)}},
        fields=(Field("pieces", "Boom", (Option("1", "In one piece", 4), Option("2", "In two pieces", 1))), Number("stick", "Stick", .8, 4.5, .1), Field("offset", "Swings beside the machine", (Option("no", "No", 4), Option("yes", "Yes", 1))))),
    Shape("digger_boom", "Digger's boom", boom, asks=("long", "high", "wide", "part", "bend")), Shape("digger_stick", "Digger's stick", stick, asks=("long", "high", "wide", "bend")),
    Shape("rocker", "Rocker", rocker, asks=("long", "wide", "r")), Shape("link_bar", "Link", link_bar, asks=("long", "wide", "r")), Shape("ram_feet", "Cylinder feet", ram_feet, asks=("wide", "r", "high")), Shape("cross_pin", "Cylinder pin", cross_pin, asks=("wide", "r")),
    Shape("swing_link", "Offset piece", swing_link, asks=("long", "high", "wide", "r")), Shape("swing_fork", "Offset fork", swing_fork, asks=("long", "high", "wide", "r")), Shape("post", "Cylinder post", post, asks=("high", "wide", "r")))
