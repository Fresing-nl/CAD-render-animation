"""A loader's two arms (task 0891a) with the bucket's cylinder over a rocker the other way round ("Z"): pushing it tips the bucket back.

``Plan.arm`` = the pin on the front frame; as it drives the bucket's pin is low in front of the wheels. The bucket's angle is against the ground.
"""
from __future__ import annotations

from ..kit import Model
from ..modular import Fact
from . import _loader20 as large

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, pick, rounded
from ._kit import SIDE, back_of, hooks_at, Arm, Bench, Field, Move, Node, Number, Option, Put, Ram, Rig, Shape, angle_xz, hose, linked, math, np, pinned, plate, rbox, tube  # noqa: F401


FACTS = {"quick_lock": Fact("a hydraulic tool lock is fitted", lambda lay: "coupler" in lay.has, False)}


def x_carry(v):
    return v.arm[0] + math.sqrt(large.LENGTH ** 2 - (v.arm[2] - large.CARRY) ** 2)


def pin(v) -> tuple:
    """(x, z) of the bucket's pin as it drives, metres from there to the tool's x = 0."""
    if v.lifts == 20:
        return x_carry(v), large.CARRY, large.OUT
    k = max(.55, min(1.3, v.tyre_r / .75))
    out = .24 * k + back_of(v)
    return v.face - out, .32 * k, out


def reach(v) -> tuple:
    """(length of the arms, their lowest angle, their highest, how they drive)."""
    x, _y, z = v.arm
    px, pz, _o = pin(v)
    L = math.hypot(px - x, z - pz)
    if v.lifts == 20:
        height = work(v)[0]["height"]  # An explicit out-of-range request still needs a drawable preview.
        return L, large.LOW, math.degrees(math.asin((height - z) / L)), large.REST
    return L, -math.degrees(math.asin((z - min(.22 + .03 * L / 2.45, pz - .004)) / L)), math.degrees(math.asin(min(.95, (v.height - z) / L))), -math.degrees(math.asin((z - pz) / L))


def work(v):
    x, _y, z = v.arm
    px, pz, _o = pin(v)
    L = math.hypot(px - x, z - pz)
    most = math.floor((z + L * math.sin(math.radians(47))) * 20) / 20
    if v.lifts == 20:
        most = 4.10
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
    if v.lifts == 20:
        m = (x + large.TUBE[0], 0., z + large.TUBE[1])
        low = (m[0], 0., m[2] - large.LOWER)
        high = (m[0] + large.OFFSET, 0., m[2] + large.UPPER)
        ear = (tip[0] + large.EAR[0], 0., z + large.EAR[1])
        bar = large.LINK
    nodes.append(Node("rocker", "Rocker", "arms", m, "y", lambda p, at: linked(m, low, at("bucket", ear, "arms"), bar, -1)))
    nodes.append(Node("bar", "Link", "rocker", low, "y", lambda p, at: angle_xz(at("bucket", ear, "rocker") - np.array(low))))
    puts = [Put("loader_arms", {"long": round(L, 3), "wide": round(2 * w, 3), "high": round(.34 * s, 3), "thick": round(.07 * s, 3)}, "arms", (x, 0.0, z), "arm"),
            Put("z_rocker", {"sizes": (round(low[2] - m[2], 4), round(high[2] - m[2], 4), round(low[0] - m[0], 4), round(high[0] - m[0], 4)), "wide": round(.16 * s, 3), "r": round(.055 * s, 3)}, "rocker", m, "arm"),
            Put("z_bar", {"long": round(bar, 4), "wide": round(.09 * s, 3), "r": round(.05 * s, 3)}, "bar", low, "arm"),
            Put("bucket_ears", {"wide": round(2 * w, 3), "sizes": (round(ear[0] - tip[0], 4), round(ear[2] - tip[2], 4)), "r": round(.055 * s, 3), "long": round(out - back_of(v), 3), "bend": round(hooks_at(v)[0] + .06, 3), "high": round(hooks_at(v)[2] + .06 - .15, 3)}, "bucket", tip, "arm")]
    moves = [Move("raise", "Arms at", round(down, 1), round(up, 1), "°", .5, round(rest, 1)), MOVES[1]]
    if v.lifts == 20:
        puts[0].shape = "loader20_arms"
        rams, lines = large.services(v, base, high, tip, puts)
    else:
        rams = [Ram(f"raise_{t}", f"Lifting cylinder, {t}", (base, (x + .02 * s, q * (w - .045 * s - .15 * s), z - .62 * s)), ("arms", (x + .52 * L, q * (w - .045 * s - .15 * s), z - .05 * s)), .065 * s) for q, t in ((1, "left"), (-1, "right"))]
        rams.append(Ram("tip", "Tipping cylinder", (base, (x - .02 * s, 0.0, z + .12 * s)), ("rocker", high), .075 * s))
        lines = [hose(f"arm_hose_{k + 1}", "Hose to the arms", base, (base, (x - .06, .134 * (1 - 2 * k) * s, z + .050 * s)), (0, 0, 1), ("arms", (x + .22 * L, (w - .035 * s - .016) * (1 - 2 * k), z + .02 * s)), (-1, 0, .3), .014, 1.12) for k in range(2)]
    return Rig(moves, nodes, puts, rams, lines, ("bucket", (tip[0] + out, 0.0, tip[2] - (large.DROP if v.lifts == 20 else .15))), [("arms", (x + L, 0.0, z)), ("rocker", high)])


MOVES = (Move("raise", "Arms at", -60.0, 60.0, "°", .5, -40.0), Move("tip", "Bucket tipped back", -45.0, 36.0, "°", 1.0, 34.0))


@drawn
def arms(v):
    """Both arms from the pin at 0 to the bucket's pin at (``long``, 0): thick plates with cast eyes, the tube between them with the rocker's ears."""
    L, h, w, t = v.long, v.high, v.wide / 2, v.thick / 2
    s = h / .34
    k_ = L / 2.72                                                     # drawn from a real one, 2.72 m from pin to pin: straight below, a hump where the rocker's tube is, down to the bucket in a neck
    e = .43 * h
    o = rounded([(-e, -e), (.67 * k_, -.40 * h), (1.42 * k_, -.34 * h), (1.93 * k_, -.262 * k_), (2.36 * k_, -.20 * k_), (L + e * .9, -e), (L + e * .9, e), (2.36 * k_, .165 * k_), (2.02 * k_, .165 * k_), (1.52 * k_, .40 * k_), (1.24 * k_, .425 * k_), (.16 * k_, e * 1.05), (-e, e)],
                [e, 2.0 * k_, .8 * k_, .22 * k_, .8 * k_, e, e, .5 * k_, .30 * k_, .26 * k_, .22 * k_, .6 * k_, e], pick(10, 9, 1))
    out, m, c = [], (.56 * L, .20 * s), (.52 * L, -.05 * s)
    heavy = v._module.id == "loader20_arms"
    if heavy:
        m, c = large.TUBE, large.LIFT
    for q in BOTH:
        out.append(X.slab("LIFT ARM", "body", o, SIDE, q * w - t, q * w + t, pick(.007, 0, 0), seg=1))
        for x, z, r in ((0, 0, .125 * s), (L, 0, .108 * s)):
            out += X.boss("ARM EYE", (x, q * w, z), t + .014 * s, r) if X.near() else []
        out += X.pin("ARM PIN", (0, q * w, 0), t + .034 * s, .052 * s, q, 60) + X.pin("BUCKET PIN", (L, q * w, 0), t + .034 * s, .047 * s, q, 170) if X.near() else []
        # the lifting cylinder's pin on the inner side, in a boss of its own
        y0, y1 = q * (w - t), q * (w - .27 * s)
        out.append(tube("CYLINDER PIN", "castiron", [(c[0], y0, c[1]), (c[0], y1, c[1])], .052 * s, pick(24, 10, 5)))
        if X.near():
            out += [X.turned("PIN EYE", "body", [(.052 * s, 0), (.10 * s, 0), (.115 * s, -.03 * s), (.115 * s, -.045 * s), (.052 * s, -.045 * s)], pick(28, 12, 5)).moved(np.diag([1.0, -1.0, -1.0]) if q > 0 else np.eye(3), (c[0], y0 - q * .045 * s, c[1]))]
        # hose clamps and pipes along the inner side
        if heavy:
            if K.close():
                # Doubler over the weld to the tube. A larger bore carries the replaceable bush.
                y = q * (w+t)
                doubler = rounded([(.87,-.019),(1.72,-.09),(2.07,.062),(1.65,.346),(1.30,.33)], .08, 3)
                out.append(X.slab("ARM DOUBLER","body",doubler,SIDE,*sorted((y,y+q*.012)),.003,seg=1))
                out.append(X.tube("FILLET WELD","body",[(u,y+q*.003,z) for u,z in doubler[::2]],.006,4,closed=True))
                out += X.shim((0,0,0), .059, .095, *sorted((y+q*.014,y+q*.020)))
            continue
        zl = .30 * h
        out += X.few(X.pipe([(.10 * L, q * (w - t - .022), zl * .2), (.34 * L, q * (w - t - .022), zl), (.52 * L, q * (w - t - .022), zl * 1.5)], .012, .10), X.clamp((.26 * L, q * (w - t), zl * .72), (0, -q, 0), (1, 0, .3), 1, .03, .012))
        out += []
    r = .095 * s
    out.append(X.turned("CROSS TUBE", "body", [(r * .8, -w + t - .002), (r, -w + t - .002), (r, w - t + .002), (r * .8, w - t + .002)], pick(36, 14, 6)).moved(t=(m[0], 0, m[1])))
    if X.near():
        for q in BOTH if K.close() else ():                           # collars where the tube meets the arms, the rocker's two ears on it
            out.append(X.turned("CROSS TUBE", "body", [(r * .9, 0), (r + .030 * s, 0), (r + .004, .035 * s), (r * .9, .035 * s)], pick(32, 14, 5)).moved(np.diag([1.0, -q, -q * 1.0]), (m[0], q * (w - t), m[1])))
            out.append(X.slab("ROCKER EYE", "body", rounded([(m[0] - .19 * s, m[1] - .16 * s), (m[0] + .19 * s, m[1] - .16 * s), (m[0] + .12 * s, m[1] + .14 * s), (m[0] - .12 * s, m[1] + .14 * s)], .10 * s, pick(7, 3, 1)), SIDE, *sorted((q * .125 * s, q * .165 * s)), pick(.004, 0, 0), seg=1))
        out += X.pin("ROCKER PIN", (m[0], 0, m[1]), .195 * s, .055 * s, 1, 90)
    M = Model(X.flat(out))
    M.far = [plate("LIFT ARM", "body", [(-.3 * h, -.3 * h), (.72 * L, -.5 * h), (L + .3 * h, 0), (.56 * L, .8 * h), (-.3 * h, .3 * h)], SIDE, q * w - t, q * w + t, 0) for q in BOTH]
    return M


@drawn
def z_rocker(v):
    """The rocker: a cast lever, thick in the middle, a fork at both ends."""
    r, (z0, z1, x0, x1) = v.r, v.sizes
    n = pick(9, 4, 1)
    o = rounded([(x0 - 1.15 * r, z0 - 1.15 * r), (x0 + 1.15 * r, z0 - 1.15 * r), (2.0 * r, 0), (x1 + 1.15 * r, z1 + 1.15 * r), (x1 - 1.15 * r, z1 + 1.15 * r), (-2.0 * r, 0)], [1.1 * r, 1.1 * r, 3 * r, 1.1 * r, 1.1 * r, 3 * r], n)
    h = v.wide / 2
    out = [X.slab("ROCKER", "castiron", o, SIDE, q * h - .34 * r, q * h + .34 * r, pick(.007, .004, 0), seg=pick(2, 1, 1)) for q in BOTH]
    if X.near():
        out += [X.turned("ROCKER", "castiron", [(.9 * r, -h), (1.55 * r, -h), (1.55 * r, h), (.9 * r, h)], pick(30, 14, 5)), rbox("ROCKER WEB", "castiron", (.55 * r, 2 * h, z1 - 5.2 * r), (x1 * .6, 0, (z1 - .8 * r) / 2), 0, 0),
                rbox("ROCKER WEB", "castiron", (.55 * r, 2 * h, -z0 - 4.2 * r), (x0 * .6, 0, (z0 - .2 * r) / 2), 0, 0)]
    for q in ((x0, 0, z0), (x1, 0, z1)):
        out += X.pin("ROCKER PIN", q, h + .62 * r, .52 * r, 1, 90 if q[2] > 0 else -90)
    return Model(X.flat(out))


@drawn
def z_bar(v):
    """The link to the bucket: a cast bar with an eye at each end."""
    L, r = v.long, v.r
    h = v.wide / 2
    body = X.slab("LINK", "castiron", rounded([(-1.25 * r, -1.25 * r), (1.0 * r, -1.25 * r), (2.4 * r, -.72 * r), (L - 2.4 * r, -.72 * r), (L - 1.0 * r, -1.25 * r), (L + 1.25 * r, -1.25 * r), (L + 1.25 * r, 1.25 * r), (L - 1.0 * r, 1.25 * r), (L - 2.4 * r, .72 * r), (2.4 * r, .72 * r), (1.0 * r, 1.25 * r), (-1.25 * r, 1.25 * r)],
                                             [1.2 * r, .8 * r, 1.5 * r, 1.5 * r, .8 * r, 1.2 * r, 1.2 * r, .8 * r, 1.5 * r, 1.5 * r, .8 * r, 1.2 * r], pick(7, 3, 1)), SIDE, -h * .92, h * .92, pick(.010, .005, 0), seg=pick(2, 1, 1))
    out = [body]
    if X.near():
        out += [q for x in (0, L) for q in X.boss("LINK EYE", (x, 0, 0), h, 1.30 * r, mat="castiron")]
    return Model(X.flat(out))


@drawn
def bucket_ears(v):
    """What is welded to the bucket or the coupler: plates on both sides of each arm, a pair in the middle for the link."""
    r, (x, z), w = v.r, v.sizes, v.wide / 2
    out = []
    n = pick(7, 3, 1)
    xe = v.long - .02
    for y, up in ((w - 2.05 * r, 0), (-w + 2.05 * r, 0), (1.62 * r, 1), (-1.62 * r, 1)):
        o = [(-1.5 * r, -1.5 * r), (xe, -2.4 * r), (xe, z * .85), (x + 1.35 * r, z + 1.35 * r), (x - 1.35 * r, z + 1.35 * r)] if up else [(-1.7 * r, -1.7 * r), (xe, -2.4 * r), (xe, 3.2 * r), (-1.7 * r, 1.7 * r)]
        rr = [1.4 * r, .01, .01, 1.3 * r, 1.3 * r] if up else [1.65 * r, .01, .01, 1.65 * r]
        out.append(X.slab("BUCKET EAR", "castiron", rounded(o, rr, n), SIDE, y - .32 * r, y + .32 * r, pick(.004, 0, 0), seg=1))
    out += X.pin("BUCKET PIN", (x, 0, z), 2.15 * r, .56 * r, 1, 120)
    out.append(rbox("EAR PLATE", "castiron", (.03, 2 * max(w - r, v.bend), v.high + r + .07), (v.long - .015, 0, (v.high - r - .07 - .05) / 2), pick(.004, 0, 0), pick(1, 0, 0)))
    return Model(X.flat(out))


MODULES = (
    Arm("loader", "Loader arms", None, asks=("arm", "arm_wide", "face", "tyre_r", "lifts", "waist", "quick_lock", "drive"), work=work, rig=rig, moves=MOVES, head="coupler", gives=("scoops",),
        stands={"half": {"raise": .5}, "up": {"raise": 1.0}, "out": {"raise": .8, "tip": (-30.0,)}}, fields=(Number("height", "Bucket's pin up to", 1.5, 7.0, .05),)),
    *large.SHAPES,
    Shape("loader20_arms", "20 t lifting arms", arms, asks=("long", "wide", "high", "thick")),
    Shape("loader_arms", "Lifting arms", arms, version=2, asks=("long", "wide", "high", "thick")), Shape("z_rocker", "Rocker", z_rocker, version=2, asks=("sizes", "wide", "r")),
    Shape("z_bar", "Link", z_bar, version=2, asks=("long", "wide", "r")), Shape("bucket_ears", "Bucket ears", bucket_ears, version=2, asks=("sizes", "wide", "r", "long", "bend", "high")))
